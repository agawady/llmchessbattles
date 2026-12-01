"""Single central LLM gateway connector powered by OpenRouter with strict reasoning caps."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

from engine.connectors.base import BaseLLMConnector
from engine.models import ModelConfig, MoveResponse

SYSTEM_PROMPT_CONCISE = (
    "You are a chess engine playing a serious game. "
    "Output ONLY raw JSON {\"move\":\"<UCI>\"} (e.g. {\"move\":\"e2e4\"}). "
    "Zero analysis, zero commentary, zero markdown, zero extra text."
)

SYSTEM_PROMPT_WITH_COMMENT = (
    "You are a chess engine playing a serious game. "
    "Output ONLY raw JSON: {\"move\":\"<UCI>\",\"comment\":\"<max 10 words>\"}. "
    "Use standard UCI notation (e.g. e2e4, g1f3, e1g1, e7e8q)."
)

UCI_PATTERN = re.compile(r"\b([a-h][1-8][a-h][1-8][qrbn]?)\b", re.IGNORECASE)
SAN_PATTERN = re.compile(
    r"\b(O-O-O|O-O|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?)\b"
)

# Uniform low-reasoning cascade for fair head-to-head competition at sustainable daily cost.
# If a model ignores `effort: low` and burns max_tokens into hidden reasoning (content=null),
# we automatically step down to `max_tokens: 512` -> `minimal` -> `none` -> omitted and cache it.
REASONING_CASCADE: list[Optional[dict[str, Any]]] = [
    {"effort": "low", "exclude": True},
    {"max_tokens": 512, "exclude": True},
    {"effort": "minimal", "exclude": True},
    {"effort": "none", "exclude": True},
    None,
]

TRANSIENT_HTTP_CODES = {408, 429, 500, 502, 503, 504}
TRANSIENT_BACKOFF_SECONDS = (3.0, 8.0, 15.0)
DEFAULT_OVERRIDES_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "model_overrides.json"


def load_model_overrides(path: Optional[str | Path] = None) -> dict[str, dict[str, Any]]:
    """Load per-model transport & reasoning overrides from config/model_overrides.json."""
    target = Path(path) if path is not None else DEFAULT_OVERRIDES_PATH
    if not target.exists():
        return {}
    raw = json.loads(target.read_text(encoding="utf-8"))
    overrides = raw.get("overrides", raw)
    return dict(overrides) if isinstance(overrides, dict) else {}


def extract_move_and_comment(raw_text: str) -> tuple[str, str]:
    """Robustly extract a move string and optional comment from LLM output."""
    text = raw_text.strip()

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()

    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and "move" in obj:
            return str(obj["move"]).strip(), str(obj.get("comment", "")).strip()
    except json.JSONDecodeError:
        pass

    brace_match = re.search(r"\{[^{}]*\"move\"[^{}]*\}", text, flags=re.DOTALL)
    if brace_match:
        try:
            obj = json.loads(brace_match.group(0))
            if isinstance(obj, dict) and "move" in obj:
                return str(obj["move"]).strip(), str(obj.get("comment", "")).strip()
        except json.JSONDecodeError:
            pass

    uci_match = UCI_PATTERN.search(text)
    if uci_match:
        return uci_match.group(1).lower(), ""

    san_match = SAN_PATTERN.search(text)
    if san_match:
        return san_match.group(1), ""

    return text.split()[0] if text else "", ""


class OpenRouterConnector(BaseLLMConnector):
    """Connects to 200+ LLMs through a single OpenRouter API key with strict cost & reasoning locks."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://openrouter.ai/api/v1/chat/completions",
        timeout_seconds: int = 60,
        max_output_tokens: int = 2048,
        temperature: float = 0.2,
        site_url: Optional[str] = None,
        site_name: Optional[str] = None,
        overrides_path: Optional[str | Path] = None,
        model_overrides: Optional[dict[str, dict[str, Any]]] = None,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required when running in 'openrouter' mode."
            )
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.max_output_tokens = max_output_tokens
        self.temperature = temperature
        self.site_url = site_url or os.getenv(
            "OPENROUTER_SITE_URL", "https://llmchessbattles.com"
        )
        self.site_name = site_name or os.getenv(
            "OPENROUTER_SITE_NAME", "LLM Chess Battles"
        )
        self.model_overrides: dict[str, dict[str, Any]] = (
            dict(model_overrides)
            if model_overrides is not None
            else load_model_overrides(overrides_path)
        )
        self._cache_lock = threading.Lock()
        # Caches the cheapest working reasoning config index & json_mode flag per model slug
        self._reasoning_idx_cache: dict[str, int] = {}
        self._json_mode_cache: dict[str, bool] = {}

    def _resolve_override(self, model: ModelConfig) -> dict[str, Any]:
        """Look up optional per-model override by internal id or OpenRouter slug."""
        return (
            self.model_overrides.get(model.id)
            or self.model_overrides.get(model.openrouter_id)
            or {}
        )

    def _build_reasoning_cascade(
        self, override: dict[str, Any]
    ) -> list[Optional[dict[str, Any]]]:
        """Build the ordered reasoning cascade for a model, honoring explicit overrides."""
        if "reasoning" not in override:
            return list(REASONING_CASCADE)
        preferred = override["reasoning"]
        if preferred is None:
            # Explicit non-reasoning endpoint: never send a reasoning field
            return [None]
        cascade: list[Optional[dict[str, Any]]] = [preferred]
        for item in REASONING_CASCADE:
            if item != preferred:
                cascade.append(item)
        return cascade

    def _build_user_prompt(
        self,
        fen: str,
        side_to_move: str,
        move_history_san: list[str],
        legal_moves_uci: Optional[list[str]],
        retry_error: Optional[str],
    ) -> str:
        recent = move_history_san[-24:]
        history_str = " ".join(recent) if recent else "(start position)"
        lines = [
            f"Side to move: {side_to_move}",
            f"FEN: {fen}",
            f"Recent moves (SAN): {history_str}",
        ]
        if legal_moves_uci is not None:
            lines.append(
                f"You MUST choose ONE exact move from this shuffled list of legal UCI moves: {' '.join(legal_moves_uci)}"
            )
        if retry_error:
            lines.append(f"ERROR: {retry_error}. Return a valid legal move in UCI JSON.")
        return "\n".join(lines)

    def _urlopen_json_with_hard_timeout(
        self, req: urllib.request.Request, timeout_seconds: float
    ) -> dict[str, Any]:
        """Execute an HTTP request and read the full JSON body under a strict wall-clock deadline.

        Python's urllib `timeout` only guards against idle sockets; OpenRouter drips periodic
        keep-alive whitespace (`\\n         \\n`) while waiting on stalled upstream providers,
        which resets idle timeouts indefinitely. Reading in chunks against a monotonic deadline
        plus a daemon-thread guard guarantees we always abort at `timeout_seconds`.
        """
        deadline = time.monotonic() + float(timeout_seconds)
        box: dict[str, Any] = {}
        resp_holder: list[Any] = []

        def _worker() -> None:
            try:
                resp = urllib.request.urlopen(req, timeout=timeout_seconds)
                resp_holder.append(resp)
                try:
                    chunks: list[bytes] = []
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError(
                                f"Hard wall-clock timeout after {timeout_seconds:g}s"
                            )
                        chunk = resp.read(4096)
                        if not chunk:
                            break
                        chunks.append(chunk)
                    box["result"] = json.loads(b"".join(chunks).decode("utf-8"))
                finally:
                    resp.close()
            except Exception as exc:
                box["error"] = exc

        worker = threading.Thread(target=_worker, daemon=True)
        worker.start()
        worker.join(timeout=float(timeout_seconds))
        if worker.is_alive():
            if resp_holder:
                try:
                    resp_holder[0].close()
                except Exception:
                    pass
            raise TimeoutError(f"Hard wall-clock timeout after {timeout_seconds:g}s")
        if "error" in box:
            raise box["error"]
        return box["result"]

    def _post_chat_with_reasoning_lock(
        self,
        model_id: str,
        base_payload: dict[str, Any],
        reasoning_cascade: Optional[list[Optional[dict[str, Any]]]] = None,
        default_json_mode: bool = True,
        timeout_seconds: Optional[float] = None,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.site_url,
            "X-Title": self.site_name,
        }
        cascade = reasoning_cascade if reasoning_cascade is not None else list(REASONING_CASCADE)
        eff_timeout = float(timeout_seconds if timeout_seconds is not None else self.timeout_seconds)

        with self._cache_lock:
            start_idx = self._reasoning_idx_cache.get(model_id, 0)
            if start_idx >= len(cascade):
                start_idx = 0
            use_json_mode = self._json_mode_cache.get(model_id, default_json_mode)

        json_modes = [True, False] if use_json_mode else [False]
        last_err: Optional[Exception] = None

        for jmode in json_modes:
            for idx in range(start_idx, len(cascade)):
                rcfg = cascade[idx]
                body_dict = dict(base_payload)
                if jmode:
                    body_dict["response_format"] = {"type": "json_object"}
                if rcfg is not None:
                    body_dict["reasoning"] = rcfg

                req = urllib.request.Request(
                    self.base_url,
                    data=json.dumps(body_dict).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                # Retry transient provider errors (429/5xx/timeouts) with exponential backoff
                action = "raise"
                for net_attempt in range(len(TRANSIENT_BACKOFF_SECONDS) + 1):
                    try:
                        result = self._urlopen_json_with_hard_timeout(
                            req, timeout_seconds=eff_timeout
                        )
                        choices = result.get("choices") or []
                        msg = (choices[0].get("message") or {}) if choices else {}
                        raw_content = str(msg.get("content") or msg.get("reasoning") or "").strip()
                        if not raw_content and idx + 1 < len(cascade):
                            # Model exhausted max_tokens in hidden reasoning (e.g. finish_reason=length,
                            # content=null) — step down to a stricter reasoning cap and cache it.
                            action = "next_reasoning"
                            break
                        with self._cache_lock:
                            self._reasoning_idx_cache[model_id] = idx
                            self._json_mode_cache[model_id] = jmode
                        return result
                    except urllib.error.HTTPError as exc:
                        err_body = exc.read().decode("utf-8", errors="replace")
                        last_err = RuntimeError(f"OpenRouter HTTP {exc.code}: {err_body[:300]}")
                        if exc.code in TRANSIENT_HTTP_CODES and net_attempt < len(TRANSIENT_BACKOFF_SECONDS):
                            time.sleep(TRANSIENT_BACKOFF_SECONDS[net_attempt])
                            continue
                        if exc.code in (400, 404):
                            err_lower = err_body.lower()
                            if jmode and (
                                "response_format" in err_lower
                                or "json_object" in err_lower
                                or (exc.code == 404 and ("filter by parameters" in err_lower or "no endpoints found" in err_lower))
                            ):
                                action = "disable_json_mode"
                                break
                            if idx + 1 < len(cascade):
                                next_is_none = cascade[idx + 1] is None
                                if next_is_none and "mandatory" in err_lower:
                                    raise last_err from exc
                                action = "next_reasoning"
                                break
                        raise last_err from exc
                    except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                        last_err = RuntimeError(f"OpenRouter network/timeout error: {exc}")
                        if net_attempt < len(TRANSIENT_BACKOFF_SECONDS):
                            time.sleep(TRANSIENT_BACKOFF_SECONDS[net_attempt])
                            continue
                        raise last_err from exc

                if action == "disable_json_mode":
                    break
                if action == "next_reasoning":
                    continue
                raise last_err or RuntimeError("OpenRouter request failed")

        raise last_err or RuntimeError("OpenRouter request failed")

    def request_move(
        self,
        model: ModelConfig,
        fen: str,
        side_to_move: str,
        move_history_san: list[str],
        legal_moves_uci: Optional[list[str]] = None,
        retry_error: Optional[str] = None,
        request_comment: bool = False,
    ) -> MoveResponse:
        system_prompt = (
            SYSTEM_PROMPT_WITH_COMMENT if request_comment else SYSTEM_PROMPT_CONCISE
        )
        user_prompt = self._build_user_prompt(
            fen=fen,
            side_to_move=side_to_move,
            move_history_san=move_history_san,
            legal_moves_uci=legal_moves_uci,
            retry_error=retry_error,
        )

        override = self._resolve_override(model)
        cascade = self._build_reasoning_cascade(override)
        default_json_mode = bool(override.get("json_mode", True))
        max_tokens = int(override.get("max_output_tokens", self.max_output_tokens))
        timeout_sec = float(override.get("timeout_seconds", self.timeout_seconds))

        base_payload: dict[str, Any] = {
            "model": model.openrouter_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": max_tokens,
        }

        t0 = time.perf_counter()
        raw_json = self._post_chat_with_reasoning_lock(
            model.openrouter_id,
            base_payload,
            reasoning_cascade=cascade,
            default_json_mode=default_json_mode,
            timeout_seconds=timeout_sec,
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)

        choices = raw_json.get("choices", [])
        raw_text = ""
        if choices:
            message = choices[0].get("message", {}) or {}
            raw_text = str(message.get("content") or message.get("reasoning") or "").strip()

        usage = raw_json.get("usage", {}) or {}
        prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
        completion_tokens = int(usage.get("completion_tokens", 0) or 0)

        if "cost" in usage and usage["cost"] is not None:
            cost_usd = float(usage["cost"])
        else:
            cost_usd = (
                (prompt_tokens / 1_000_000.0) * model.est_input_per_1m_usd
                + (completion_tokens / 1_000_000.0) * model.est_output_per_1m_usd
            )

        move_str, comment = extract_move_and_comment(raw_text)
        return MoveResponse(
            raw_text=raw_text,
            move_str=move_str,
            comment=comment,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=round(cost_usd, 6),
        )
