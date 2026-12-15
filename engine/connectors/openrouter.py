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

import chess

from engine.connectors.base import BaseLLMConnector
from engine.models import ModelConfig, MoveResponse

SYSTEM_PROMPT_CONCISE = (
    "You are a strong chess player playing a serious tournament game. "
    "Think carefully about tactics, hanging pieces, checks, and opponent threats before choosing your move, "
    "then output ONLY raw JSON {\"move\":\"<SAN or UCI>\"} (e.g. {\"move\":\"Nf3\"} or {\"move\":\"g1f3\"}). "
    "Do NOT include board, fen, or moves keys. No markdown or extra text outside the JSON."
)

SYSTEM_PROMPT_SCRATCHPAD = (
    "You are a strong chess player playing a serious tournament game. "
    "Output ONLY raw JSON {\"check\":\"<max 15 words checking hanging pieces and opponent threats>\",\"move\":\"<SAN or UCI>\"} "
    "(e.g. {\"check\":\"e4 is defended, Nf3 develops safely\",\"move\":\"Nf3\"}). "
    "No markdown or extra text outside the JSON."
)

SYSTEM_PROMPT_WITH_COMMENT = (
    "You are a strong chess player playing a serious tournament game. "
    "Think carefully about tactics and opponent threats, then output ONLY raw JSON: "
    "{\"move\":\"<SAN or UCI>\",\"comment\":\"<max 10 words>\"}. "
    "Use standard SAN (e.g. Nf3, O-O, exd5) or UCI notation (e.g. g1f3, e1g1, e7e8q)."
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
TRANSIENT_BACKOFF_SECONDS = (2.0, 5.0, 10.0, 18.0)
DEFAULT_OVERRIDES_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "model_overrides.json"


def load_model_overrides(path: Optional[str | Path] = None) -> dict[str, dict[str, Any]]:
    """Load per-model transport & reasoning overrides from config/model_overrides.json."""
    target = Path(path) if path is not None else DEFAULT_OVERRIDES_PATH
    if not target.exists():
        return {}
    raw = json.loads(target.read_text(encoding="utf-8"))
    overrides = raw.get("overrides", raw)
    return dict(overrides) if isinstance(overrides, dict) else {}


def _extract_move_from_json_dict(obj: dict[str, Any]) -> Optional[tuple[str, str, str]]:
    """Extract a move from a parsed JSON object using canonical or from/to keys."""
    comment = str(obj.get("comment", "") or "").strip()
    for key in ("move", "best_move", "next_move", "san", "uci"):
        val = obj.get(key)
        if isinstance(val, str) and val.strip():
            method = "json_exact" if key == "move" else f"json_{key}"
            return val.strip(), comment, method
    if isinstance(obj.get("from"), str) and isinstance(obj.get("to"), str):
        sq_from = obj["from"].strip().lower()
        sq_to = obj["to"].strip().lower()
        promo = str(obj.get("promotion", "") or "").strip().lower()
        if len(sq_from) == 2 and len(sq_to) == 2:
            return f"{sq_from}{sq_to}{promo}", comment, "json_from_to"
    return None


def extract_move_and_comment_with_method(raw_text: str) -> tuple[str, str, str]:
    """Robustly extract a move string, optional comment, and parse method from LLM output."""
    text = raw_text.strip()
    if not text:
        return "", "", "empty"

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()

    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            extracted = _extract_move_from_json_dict(obj)
            if extracted is not None:
                return extracted
            # Valid JSON object without any move key (e.g. echoed {"board":..., "moves_played":[...]}):
            # never regex-scrape echoed history into a bogus move like "e4".
            return "", "", "json_missing_move_key"
    except json.JSONDecodeError:
        pass

    brace_match = re.search(r"\{[^{}]*\"(?:move|best_move|next_move|from)\"[^{}]*\}", text, flags=re.DOTALL)
    if brace_match:
        try:
            obj = json.loads(brace_match.group(0))
            if isinstance(obj, dict):
                extracted = _extract_move_from_json_dict(obj)
                if extracted is not None:
                    return extracted[0], extracted[1], "json_regex"
        except json.JSONDecodeError:
            pass

    # Guard against truncated echoed-board JSON dumps (e.g. MiniMax hitting max_tokens before "move")
    if text.startswith("{") and any(k in text[:200] for k in ('"board"', '"moves_played"', '"moves"', '"fen"')):
        return "", "", "json_truncated_no_move"

    uci_match = UCI_PATTERN.search(text)
    if uci_match:
        return uci_match.group(1).lower(), "", "uci_regex"

    san_match = SAN_PATTERN.search(text)
    if san_match:
        return san_match.group(1), "", "san_regex"

    return (text.split()[0] if text else ""), "", "raw_token"


def extract_move_and_comment(raw_text: str) -> tuple[str, str]:
    """Robustly extract a move string and optional comment from LLM output."""
    move_str, comment, _ = extract_move_and_comment_with_method(raw_text)
    return move_str, comment


def _format_ascii_board(board: chess.Board) -> str:
    """Render a compact 8x8 ASCII chessboard with rank/file coordinates (pure board state, zero hints)."""
    rows = str(board).splitlines()
    lines = [f"{8 - idx} {row}" for idx, row in enumerate(rows)]
    lines.append("  a b c d e f g h")
    return "\n".join(lines)


def _format_piece_list(board: chess.Board) -> str:
    """Compact piece-coordinate summary (pure board state, zero move hints) for non-reasoning models."""
    order = (chess.KING, chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN)
    labels = {
        chess.KING: "K",
        chess.QUEEN: "Q",
        chess.ROOK: "R",
        chess.BISHOP: "B",
        chess.KNIGHT: "N",
        chess.PAWN: "P",
    }

    def _side_str(color: chess.Color) -> str:
        items: list[str] = []
        for ptype in order:
            for sq in sorted(board.pieces(ptype, color)):
                items.append(f"{labels[ptype]}{chess.square_name(sq)}")
        return " ".join(items)

    return f"White pieces: {_side_str(chess.WHITE)} | Black pieces: {_side_str(chess.BLACK)}"


def _format_check_detail(board: chess.Board) -> str:
    """Describe the exact king square and checking piece(s) when in check (pure board state)."""
    king_sq = board.king(board.turn)
    if king_sq is None:
        return "In check: YES (your move must resolve check)"
    king_name = chess.square_name(king_sq)
    attackers: list[str] = []
    for sq in sorted(board.checkers()):
        piece = board.piece_at(sq)
        sym = piece.symbol().upper() if piece else "?"
        attackers.append(f"{sym}{chess.square_name(sq)}")
    atk_str = ", ".join(attackers) if attackers else "an enemy piece"
    return (
        f"In check: YES — your King on {king_name} is attacked by {atk_str} "
        "(your move MUST capture the attacker, block the check, or move the King to a safe square)"
    )


def _find_threefold_trigger_moves(board: chess.Board) -> list[str]:
    """Return SAN of any legal move from `board` that immediately allows claiming threefold repetition."""
    triggers: list[str] = []
    for mv in board.legal_moves:
        san = board.san(mv)
        board.push(mv)
        if board.can_claim_threefold_repetition():
            triggers.append(san)
        board.pop()
    return triggers


def _format_numbered_pgn(move_history_san: list[str]) -> str:
    """Format full SAN move history as standard numbered PGN (1. e4 e5 2. Nf3 Nc6 ...)."""
    if not move_history_san:
        return "(start position)"
    parts: list[str] = []
    for i in range(0, len(move_history_san), 2):
        move_no = (i // 2) + 1
        w = move_history_san[i]
        if i + 1 < len(move_history_san):
            parts.append(f"{move_no}. {w} {move_history_san[i + 1]}")
        else:
            parts.append(f"{move_no}. {w}")
    return " ".join(parts)


GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"


class OpenRouterConnector(BaseLLMConnector):
    """Connects to 200+ LLMs through OpenRouter, with optional direct Gemini API routing for Google models."""

    supports_reasoning_effort = True

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://openrouter.ai/api/v1/chat/completions",
        timeout_seconds: int = 60,
        max_output_tokens: int = 4096,
        temperature: float = 0.0,
        site_url: Optional[str] = None,
        site_name: Optional[str] = None,
        overrides_path: Optional[str | Path] = None,
        model_overrides: Optional[dict[str, dict[str, Any]]] = None,
        gemini_api_key: Optional[str] = None,
        gemini_base_url: str = GEMINI_OPENAI_BASE_URL,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required when running in 'openrouter' mode."
            )
        self.base_url = base_url
        self.gemini_api_key = (
            gemini_api_key.strip()
            if gemini_api_key is not None
            else os.getenv("GEMINI_API_KEY", "").strip()
        )
        self.gemini_base_url = gemini_base_url
        self.timeout_seconds = timeout_seconds
        self.max_output_tokens = max_output_tokens
        self.temperature = temperature
        self.site_url = site_url or os.getenv(
            "OPENROUTER_SITE_URL", "https://aichessbattles.com"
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
        # Tracks CONSECUTIVE empty-content spikes per (model_id, cascade_idx); resets to 0 on any clean move
        self._empty_content_strikes: dict[tuple[str, int], int] = {}
        # Tracks endpoints where OpenRouter reported "Reasoning is mandatory" so we never send effort=none/None
        self._mandatory_reasoning_models: set[str] = set()
        # Tracks Google models that failed unrecoverably on Gemini Direct (401/403/404/billing) -> fall back to OpenRouter
        self._gemini_fallback_models: set[str] = set()

    def _should_use_gemini_direct(self, model: ModelConfig, override: dict[str, Any]) -> bool:
        """Route Google models directly to Google's OpenAI-compatible Gemini API when GEMINI_API_KEY is set."""
        if not self.gemini_api_key:
            return False
        if override.get("use_gemini_direct") is False:
            return False
        if (model.provider or "").strip().lower() != "google":
            return False
        if not model.openrouter_id.startswith("google/"):
            return False
        with self._cache_lock:
            return model.id not in self._gemini_fallback_models

    @staticmethod
    def _resolve_gemini_model_id(model: ModelConfig, override: dict[str, Any]) -> str:
        custom = override.get("gemini_model_id")
        if custom:
            return str(custom).strip()
        return model.openrouter_id.split("/", 1)[1] if "/" in model.openrouter_id else model.openrouter_id

    @staticmethod
    def _apply_gemini_reasoning_cfg(body_dict: dict[str, Any], rcfg: Optional[dict[str, Any]]) -> None:
        """Translate OpenRouter reasoning config into Gemini OpenAI-compatible reasoning parameters."""
        if rcfg is None:
            return
        if "effort" in rcfg and rcfg["effort"] is not None:
            effort = str(rcfg["effort"]).strip().lower()
            if effort in ("minimal", "low", "medium", "high", "xhigh", "none"):
                body_dict["reasoning_effort"] = effort
        elif "max_tokens" in rcfg and rcfg["max_tokens"] is not None:
            body_dict["google"] = {
                "thinking_config": {
                    "thinking_budget": int(rcfg["max_tokens"]),
                }
            }
        elif rcfg.get("enabled") is False:
            body_dict["reasoning_effort"] = "none"

    def _resolve_override(self, model: ModelConfig) -> dict[str, Any]:
        """Look up optional per-model override by internal id or OpenRouter slug."""
        return (
            self.model_overrides.get(model.id)
            or self.model_overrides.get(model.openrouter_id)
            or {}
        )

    def _build_reasoning_cascade(
        self, override: dict[str, Any], reasoning_effort: str = "low"
    ) -> list[Optional[dict[str, Any]]]:
        """Build the ordered reasoning cascade for a model, honoring league tier & explicit overrides."""
        is_medium = str(reasoning_effort or "low").lower() == "medium"

        if is_medium:
            if "l1_reasoning" in override:
                preferred = override["l1_reasoning"]
            elif "reasoning" in override and (
                override["reasoning"] is None
                or (isinstance(override["reasoning"], dict) and override["reasoning"].get("enabled") is False)
            ):
                preferred = override["reasoning"]
            else:
                preferred = {"effort": "medium", "exclude": True}
        elif "reasoning" in override:
            preferred = override["reasoning"]
        else:
            return list(REASONING_CASCADE)

        if preferred is None:
            # Explicit non-reasoning endpoint: never send a reasoning field
            return [None]
        cascade: list[Optional[dict[str, Any]]] = [preferred]
        for item in REASONING_CASCADE:
            if item != preferred:
                cascade.append(item)
        return cascade

    @staticmethod
    def _is_non_reasoning_cascade(cascade: list[Optional[dict[str, Any]]]) -> bool:
        if not cascade:
            return True
        first = cascade[0]
        return first is None or (isinstance(first, dict) and first.get("enabled") is False)

    @staticmethod
    def _is_disable_reasoning_cfg(rcfg: Optional[dict[str, Any]]) -> bool:
        if rcfg is None:
            return True
        return isinstance(rcfg, dict) and (
            rcfg.get("effort") == "none" or rcfg.get("enabled") is False
        )

    def _build_user_prompt(
        self,
        fen: str,
        side_to_move: str,
        move_history_san: list[str],
        legal_moves_uci: Optional[list[str]],
        retry_error: Optional[str],
        include_piece_list: bool = False,
    ) -> str:
        # Reconstruct board from full SAN history when consistent with FEN so we detect threefold triggers
        board = chess.Board(fen)
        is_twofold = False
        threefold_triggers: list[str] = []
        if move_history_san:
            try:
                replay = chess.Board()
                for san in move_history_san:
                    replay.push_san(san)
                if replay.board_fen() == board.board_fen() and replay.turn == board.turn:
                    board = replay
                    is_twofold = replay.is_repetition(2)
                    threefold_triggers = _find_threefold_trigger_moves(replay)
            except ValueError:
                pass

        lines = [
            f"Side to move: {side_to_move}",
            "Board:",
            _format_ascii_board(board),
        ]
        if include_piece_list:
            lines.append(_format_piece_list(board))
        lines.extend(
            [
                f"FEN: {fen}",
                f"Moves (PGN): {_format_numbered_pgn(move_history_san)}",
            ]
        )
        if board.is_check():
            lines.append(_format_check_detail(board))
        if threefold_triggers:
            trig_str = ", ".join(threefold_triggers[:5])
            lines.append(
                f"Repetition alert: Playing {trig_str} will IMMEDIATELY trigger a draw by threefold repetition. "
                "Avoid those moves if you are playing for a win!"
            )
        elif is_twofold:
            lines.append(
                "Repetition alert: This exact position has already occurred twice; "
                "repeating it again will claim a draw by threefold repetition."
            )
        if retry_error:
            lines.append(f"ERROR: {retry_error}. Return a valid legal move in JSON.")
        if legal_moves_uci is not None:
            legal_san: list[str] = []
            for u in legal_moves_uci:
                try:
                    mv = chess.Move.from_uci(u)
                    legal_san.append(board.san(mv) if mv in board.legal_moves else u)
                except ValueError:
                    legal_san.append(u)
            lines.append(
                f"You MUST choose ONE exact legal move verbatim from this shuffled list (SAN): {' '.join(legal_san)}"
            )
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
        diag_out: Optional[dict[str, Any]] = None,
        use_gemini_direct: bool = False,
        gemini_model_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if use_gemini_direct:
            endpoint_url = self.gemini_base_url
            provider_label = "Gemini Direct"
            headers = {
                "Authorization": f"Bearer {self.gemini_api_key}",
                "Content-Type": "application/json",
            }
        else:
            endpoint_url = self.base_url
            provider_label = "OpenRouter"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": self.site_url,
                "X-Title": self.site_name,
            }
        cascade = reasoning_cascade if reasoning_cascade is not None else list(REASONING_CASCADE)
        eff_timeout = float(timeout_seconds if timeout_seconds is not None else self.timeout_seconds)
        cascade_events: list[dict[str, Any]] = []

        with self._cache_lock:
            start_idx = self._reasoning_idx_cache.get(model_id, 0)
            if start_idx >= len(cascade):
                start_idx = 0
            use_json_mode = self._json_mode_cache.get(model_id, default_json_mode)
            is_mandatory_reasoning = model_id in self._mandatory_reasoning_models

        json_modes = [True, False] if use_json_mode else [False]
        last_err: Optional[Exception] = None
        should_cache_reasoning_idx = True
        stepped_from_empty = False

        for jmode in json_modes:
            for idx in range(start_idx, len(cascade)):
                rcfg = cascade[idx]
                if is_mandatory_reasoning and self._is_disable_reasoning_cfg(rcfg):
                    continue
                body_dict = dict(base_payload)
                if use_gemini_direct and gemini_model_id:
                    body_dict["model"] = gemini_model_id
                if jmode:
                    body_dict["response_format"] = {"type": "json_object"}
                if rcfg is not None:
                    if use_gemini_direct:
                        self._apply_gemini_reasoning_cfg(body_dict, rcfg)
                    else:
                        body_dict["reasoning"] = rcfg

                req = urllib.request.Request(
                    endpoint_url,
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
                        has_next_valid = any(
                            not (is_mandatory_reasoning and self._is_disable_reasoning_cfg(cascade[j]))
                            for j in range(idx + 1, len(cascade))
                        )
                        if not raw_content and has_next_valid:
                            # Model exhausted max_tokens in hidden reasoning (finish_reason=length,
                            # content=null) — step down for this move only; only cache after 3 CONSECUTIVE
                            # strikes, and NEVER permanently cache disabling reasoning (effort=none/None).
                            with self._cache_lock:
                                strikes = self._empty_content_strikes.get((model_id, idx), 0) + 1
                                self._empty_content_strikes[(model_id, idx)] = strikes
                            should_cache_reasoning_idx = strikes >= 3
                            stepped_from_empty = True
                            fr = (choices[0].get("finish_reason") if choices else None) or "unknown"
                            u = result.get("usage") or {}
                            next_cfg = next(
                                cascade[j]
                                for j in range(idx + 1, len(cascade))
                                if not (is_mandatory_reasoning and self._is_disable_reasoning_cfg(cascade[j]))
                            )
                            cascade_events.append(
                                {
                                    "event_type": "empty_content_stepdown",
                                    "from_cfg": json.dumps(rcfg, sort_keys=True),
                                    "to_cfg": json.dumps(next_cfg, sort_keys=True),
                                    "detail": (
                                        f"finish_reason={fr}, completion_tokens={u.get('completion_tokens', 0)}, "
                                        f"consecutive_strike={strikes}, provider={result.get('provider', '?')}"
                                    ),
                                }
                            )
                            action = "next_reasoning"
                            break
                        with self._cache_lock:
                            # Clean response resets consecutive-failure counter for this tier
                            self._empty_content_strikes[(model_id, idx)] = 0
                            allow_cache = should_cache_reasoning_idx and not (
                                stepped_from_empty and self._is_disable_reasoning_cfg(rcfg)
                            )
                            if allow_cache:
                                self._reasoning_idx_cache[model_id] = idx
                            self._json_mode_cache[model_id] = jmode
                        if diag_out is not None:
                            diag_out["reasoning_cfg"] = json.dumps(rcfg, sort_keys=True) if rcfg is not None else "none"
                            diag_out["json_mode"] = jmode
                            diag_out["cascade_idx"] = idx
                            diag_out["cascade_events"] = cascade_events
                        return result
                    except urllib.error.HTTPError as exc:
                        err_body = exc.read().decode("utf-8", errors="replace")
                        last_err = RuntimeError(f"{provider_label} HTTP {exc.code}: {err_body[:300]}")
                        if exc.code in TRANSIENT_HTTP_CODES and net_attempt < len(TRANSIENT_BACKOFF_SECONDS):
                            cascade_events.append(
                                {
                                    "event_type": "transient_retry",
                                    "from_cfg": json.dumps(rcfg, sort_keys=True),
                                    "to_cfg": f"retry#{net_attempt + 1}",
                                    "detail": f"HTTP {exc.code}: {err_body[:140]}",
                                }
                            )
                            time.sleep(TRANSIENT_BACKOFF_SECONDS[net_attempt])
                            continue
                        if exc.code in (400, 404):
                            err_lower = err_body.lower()
                            if use_gemini_direct and exc.code == 404:
                                # Model slug not found on Gemini Direct — fail immediately so caller falls back to OpenRouter
                                raise last_err from exc
                            if jmode and (
                                "response_format" in err_lower
                                or "json_object" in err_lower
                                or (exc.code == 404 and ("filter by parameters" in err_lower or "no endpoints found" in err_lower))
                            ):
                                cascade_events.append(
                                    {
                                        "event_type": "disable_json_mode",
                                        "from_cfg": "json_mode=true",
                                        "to_cfg": "json_mode=false",
                                        "detail": f"HTTP {exc.code}: {err_body[:140]}",
                                    }
                                )
                                action = "disable_json_mode"
                                break
                            if "mandatory" in err_lower or "cannot be disabled" in err_lower or "thinking is required" in err_lower:
                                with self._cache_lock:
                                    self._mandatory_reasoning_models.add(model_id)
                                is_mandatory_reasoning = True
                                cascade_events.append(
                                    {
                                        "event_type": "mandatory_reasoning_guard",
                                        "from_cfg": json.dumps(rcfg, sort_keys=True),
                                        "to_cfg": "skip_disable_configs",
                                        "detail": f"HTTP {exc.code}: {err_body[:140]}",
                                    }
                                )
                                if any(
                                    not self._is_disable_reasoning_cfg(cascade[j])
                                    for j in range(idx + 1, len(cascade))
                                ):
                                    action = "next_reasoning"
                                    break
                                raise last_err from exc
                            if idx + 1 < len(cascade):
                                cascade_events.append(
                                    {
                                        "event_type": "http_reasoning_stepdown",
                                        "from_cfg": json.dumps(rcfg, sort_keys=True),
                                        "to_cfg": json.dumps(cascade[idx + 1], sort_keys=True),
                                        "detail": f"HTTP {exc.code}: {err_body[:140]}",
                                    }
                                )
                                action = "next_reasoning"
                                break
                        raise last_err from exc
                    except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                        last_err = RuntimeError(f"{provider_label} network/timeout error: {exc}")
                        if net_attempt < len(TRANSIENT_BACKOFF_SECONDS):
                            cascade_events.append(
                                {
                                    "event_type": "transient_retry",
                                    "from_cfg": json.dumps(rcfg, sort_keys=True),
                                    "to_cfg": f"retry#{net_attempt + 1}",
                                    "detail": f"{type(exc).__name__}: {str(exc)[:140]}",
                                }
                            )
                            time.sleep(TRANSIENT_BACKOFF_SECONDS[net_attempt])
                            continue
                        raise last_err from exc

                if action == "disable_json_mode":
                    break
                if action == "next_reasoning":
                    continue
                raise last_err or RuntimeError(f"{provider_label} request failed")

        raise last_err or RuntimeError(f"{provider_label} request failed")

    def request_move(
        self,
        model: ModelConfig,
        fen: str,
        side_to_move: str,
        move_history_san: list[str],
        legal_moves_uci: Optional[list[str]] = None,
        retry_error: Optional[str] = None,
        request_comment: bool = False,
        reasoning_effort: str = "low",
    ) -> MoveResponse:
        override = self._resolve_override(model)
        cascade = self._build_reasoning_cascade(override, reasoning_effort=reasoning_effort)
        is_non_reasoning = self._is_non_reasoning_cascade(cascade)
        default_json_mode = bool(override.get("json_mode", True))

        user_prompt = self._build_user_prompt(
            fen=fen,
            side_to_move=side_to_move,
            move_history_san=move_history_san,
            legal_moves_uci=legal_moves_uci,
            retry_error=retry_error,
            include_piece_list=is_non_reasoning,
        )

        if request_comment:
            system_prompt = SYSTEM_PROMPT_WITH_COMMENT
        elif is_non_reasoning:
            system_prompt = SYSTEM_PROMPT_SCRATCHPAD
        else:
            system_prompt = SYSTEM_PROMPT_CONCISE

        is_medium = str(reasoning_effort or "low").lower() == "medium" and not is_non_reasoning
        base_max_tokens = int(override.get("max_output_tokens", self.max_output_tokens))
        max_tokens = max(8192, base_max_tokens) if is_medium else base_max_tokens
        base_timeout = float(override.get("timeout_seconds", self.timeout_seconds))
        timeout_sec = max(75.0, base_timeout) if is_medium else base_timeout

        # Greedy temperature=0.0 on normal moves prevents sampling blunders; bump to 0.3 on retries/repetition alerts
        is_twofold = "Repetition alert:" in user_prompt
        eff_temperature = max(self.temperature, 0.3) if (retry_error or is_twofold) else self.temperature

        base_payload: dict[str, Any] = {
            "model": model.openrouter_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": eff_temperature,
            "max_tokens": max_tokens,
        }

        use_gemini = self._should_use_gemini_direct(model, override)
        gemini_mid = self._resolve_gemini_model_id(model, override) if use_gemini else None
        served_via_gemini = False
        diag_out: dict[str, Any] = {}
        fallback_events: list[dict[str, Any]] = []
        t0 = time.perf_counter()

        if use_gemini and gemini_mid:
            try:
                raw_json = self._post_chat_with_reasoning_lock(
                    f"gemini::{gemini_mid}::{reasoning_effort}",
                    base_payload,
                    reasoning_cascade=cascade,
                    default_json_mode=default_json_mode,
                    timeout_seconds=timeout_sec,
                    diag_out=diag_out,
                    use_gemini_direct=True,
                    gemini_model_id=gemini_mid,
                )
                served_via_gemini = True
            except Exception as exc:
                err_str = str(exc)
                err_lower = err_str.lower()
                # Permanently fall back for the rest of this round on auth/billing/missing-model errors
                if any(
                    tok in err_lower
                    for tok in ("http 401", "http 403", "http 404", "api_key_invalid", "quota", "billing")
                ):
                    with self._cache_lock:
                        self._gemini_fallback_models.add(model.id)
                fallback_events.append(
                    {
                        "event_type": "gemini_fallback_to_openrouter",
                        "from_cfg": f"gemini:{gemini_mid}",
                        "to_cfg": f"openrouter:{model.openrouter_id}",
                        "detail": err_str[:180],
                    }
                )
                diag_out = {}

        if not served_via_gemini:
            cache_key = f"{model.openrouter_id}::{reasoning_effort}"
            raw_json = self._post_chat_with_reasoning_lock(
                cache_key,
                base_payload,
                reasoning_cascade=cascade,
                default_json_mode=default_json_mode,
                timeout_seconds=timeout_sec,
                diag_out=diag_out,
            )
            if fallback_events:
                diag_out["cascade_events"] = fallback_events + list(diag_out.get("cascade_events") or [])
        latency_ms = int((time.perf_counter() - t0) * 1000)

        choices = raw_json.get("choices", [])
        raw_text = ""
        finish_reason = ""
        used_reasoning_fallback = False
        if choices:
            finish_reason = str(choices[0].get("finish_reason") or "")
            message = choices[0].get("message", {}) or {}
            content_val = str(message.get("content") or "").strip()
            if content_val:
                raw_text = content_val
            else:
                raw_text = str(message.get("reasoning") or "").strip()
                used_reasoning_fallback = bool(raw_text)

        usage = raw_json.get("usage", {}) or {}
        prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
        completion_tokens = int(usage.get("completion_tokens", 0) or 0)
        total_tokens = int(usage.get("total_tokens", 0) or 0)
        # Gemini's OpenAI-compat layer bills thinking tokens inside total_tokens even if omitted from completion_tokens
        billed_completion_tokens = max(completion_tokens, max(0, total_tokens - prompt_tokens))
        comp_details = usage.get("completion_tokens_details") or {}
        reasoning_tokens = comp_details.get("reasoning_tokens", usage.get("reasoning_tokens"))
        if reasoning_tokens is not None:
            reasoning_tokens = int(reasoning_tokens)
        elif billed_completion_tokens > completion_tokens:
            reasoning_tokens = billed_completion_tokens - completion_tokens

        if "cost" in usage and usage["cost"] is not None:
            cost_usd = float(usage["cost"])
        else:
            cost_usd = (
                (prompt_tokens / 1_000_000.0) * model.est_input_per_1m_usd
                + (billed_completion_tokens / 1_000_000.0) * model.est_output_per_1m_usd
            )

        move_str, comment, parse_method = extract_move_and_comment_with_method(raw_text)
        provider_name = str(raw_json.get("provider") or ("Google Direct (AI Studio)" if served_via_gemini else ""))
        diag_out.update(
            {
                "provider": provider_name,
                "finish_reason": finish_reason,
                "reasoning_tokens": reasoning_tokens,
                "parse_method": parse_method,
                "used_reasoning_fallback": used_reasoning_fallback,
                "max_tokens": max_tokens,
                "temperature": eff_temperature,
            }
        )
        return MoveResponse(
            raw_text=raw_text,
            move_str=move_str,
            comment=comment,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=billed_completion_tokens,
            cost_usd=round(cost_usd, 6),
            diagnostics=diag_out,
        )
