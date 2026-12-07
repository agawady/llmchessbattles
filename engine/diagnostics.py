"""Extensive per-move, transport, and Stockfish struggle diagnostics for tournament runs."""

from __future__ import annotations

import json
import statistics
import threading
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from engine.models import GameRecord

SLOW_MOVE_MS = 20_000
EXPENSIVE_MOVE_USD = 0.08
BLUNDER_CP = 300
MISTAKE_CP = 150
INACCURACY_CP = 75


def _pct(num: float, den: float) -> float:
    return round((num / den) * 100.0, 1) if den > 0 else 0.0


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * (p / 100.0)
    lo = int(idx)
    hi = min(len(ordered) - 1, lo + 1)
    frac = idx - lo
    return round(ordered[lo] * (1.0 - frac) + ordered[hi] * frac, 1)


def _phase_for_ply(ply: int) -> str:
    if ply <= 20:
        return "opening"
    if ply <= 60:
        return "middlegame"
    return "endgame"


class RunDiagnosticsCollector:
    """Thread-safe collector for live JSONL event logging and post-round struggle analysis."""

    def __init__(
        self,
        output_dir: Path,
        round_meta: dict[str, Any],
        verbose_console: bool = True,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.jsonl_path = self.output_dir / "diagnostics.jsonl"
        self.summary_path = self.output_dir / "diagnostics_summary.json"
        self.report_path = self.output_dir / "diagnostics_report.md"
        self.round_meta = dict(round_meta)
        self.verbose_console = verbose_console

        self._lock = threading.Lock()
        self._events: list[dict[str, Any]] = []
        self._game_analyses: list[dict[str, Any]] = []
        # Truncate any stale file for this round dir
        self.jsonl_path.write_text("", encoding="utf-8")

    def record_event(self, event: dict[str, Any]) -> None:
        """Append one structured telemetry event to diagnostics.jsonl and optionally echo alerts."""
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            **event,
        }
        line = json.dumps(entry, ensure_ascii=False)
        console_msg = self._format_console_alert(entry) if self.verbose_console else None
        with self._lock:
            self._events.append(entry)
            with self.jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        if console_msg:
            print(console_msg, flush=True)

    @staticmethod
    def _format_console_alert(ev: dict[str, Any]) -> Optional[str]:
        kind = ev.get("kind", "")
        lid = ev.get("league_id", "?")
        model = ev.get("model_name") or ev.get("model_id") or "?"
        ply = ev.get("ply", "?")

        if kind == "illegal_move":
            chk = " IN-CHECK" if ev.get("in_check") else ""
            asst = " assisted" if ev.get("assisted") else ""
            raw_mv = str(ev.get("raw_move", ""))[:40]
            raw_prev = str(ev.get("raw_text_preview", "")).replace("\n", " ")[:120]
            fr = ev.get("finish_reason") or "?"
            pm = ev.get("parse_method") or "?"
            return (
                f"  ⚠️ [DIAG L{lid}] {model} ply={ply}{chk}{asst} ILLEGAL move={raw_mv!r} "
                f"(parse={pm}, finish={fr}, tok={ev.get('completion_tokens', 0)}, raw={raw_prev!r})"
            )
        if kind == "api_error":
            return (
                f"  ⚠️ [DIAG L{lid}] {model} ply={ply} attempt={ev.get('attempt', '?')} "
                f"API_ERROR: {str(ev.get('error', ''))[:160]}"
            )
        if kind == "random_fallback":
            return (
                f"  🚨 [DIAG L{lid}] {model} ply={ply} RANDOM_FALLBACK -> {ev.get('san', '?')} "
                f"(exhausted all retries; in_check={ev.get('in_check', False)})"
            )
        if kind == "void_api_error":
            return (
                f"  🚨 [DIAG L{lid}] {model} ply={ply} VOID_API_ERROR: game voided after consecutive API failures"
            )
        if kind == "cost_cap_hit":
            return (
                f"  💸 [DIAG L{lid}] {ev.get('white_name')} vs {ev.get('black_name')} "
                f"COST_CAP_HIT at ply={ply} (${ev.get('game_cost_usd', 0):.4f} / ${ev.get('max_match_cost_usd', 0):.2f})"
            )
        if kind == "cascade_event":
            return (
                f"  🔧 [DIAG L{lid}] {model} ply={ply} CASCADE:{ev.get('event_type')} "
                f"cfg={ev.get('from_cfg')} -> {ev.get('to_cfg')} ({str(ev.get('detail', ''))[:120]})"
            )
        if kind == "move_ok":
            lat = int(ev.get("latency_ms", 0) or 0)
            cost = float(ev.get("cost_usd", 0.0) or 0.0)
            retries = int(ev.get("retries", 0) or 0)
            pm = str(ev.get("parse_method") or "json_exact")
            fr = str(ev.get("finish_reason") or "")
            flags: list[str] = []
            if lat >= SLOW_MOVE_MS:
                flags.append(f"SLOW={lat/1000:.1f}s")
            if cost >= EXPENSIVE_MOVE_USD:
                flags.append(f"COST=${cost:.4f}")
            if retries > 0:
                flags.append(f"RECOVERED(retries={retries})")
            if pm not in ("json_exact", "mock", ""):
                flags.append(f"PARSE={pm}")
            if fr and fr not in ("stop", "end_turn", "mock"):
                flags.append(f"FINISH={fr}")
            if ev.get("is_twofold") and ev.get("claimed_threefold"):
                flags.append("THREEFOLD_AFTER_ALERT")
            if flags:
                return (
                    f"  🔎 [DIAG L{lid}] {model} ply={ply} {ev.get('san', '?')} "
                    f"[{' | '.join(flags)}] tok={ev.get('completion_tokens', 0)} "
                    f"(reason={ev.get('reasoning_tokens', '?')}) prov={ev.get('provider', '?')}"
                )
        return None

    def record_game_post_analysis(self, game: GameRecord) -> dict[str, Any]:
        """Compute Stockfish centipawn-loss, phase accuracy, blunders, and throw diagnostics for one game."""
        side_stats: dict[str, dict[str, Any]] = {
            "white": self._empty_side_chess_stats(game.white_id, game.white_name, game.league_id),
            "black": self._empty_side_chess_stats(game.black_id, game.black_name, game.league_id),
        }

        prev_cp: Optional[int] = None
        max_white_adv = 0
        max_black_adv = 0

        for mv in game.moves:
            is_book = (mv.comment or "").startswith("book:")
            curr_cp = mv.eval_cp
            if curr_cp is not None:
                if curr_cp > max_white_adv:
                    max_white_adv = curr_cp
                if -curr_cp > max_black_adv:
                    max_black_adv = -curr_cp

            if not is_book:
                st = side_stats[mv.side]
                st["moves"] += 1
                st["cost_usd"] += float(mv.cost_usd or 0.0)
                st["latencies_ms"].append(int(mv.latency_ms or 0))
                st["prompt_tokens"] += int(mv.prompt_tokens or 0)
                st["completion_tokens"].append(int(mv.completion_tokens or 0))
                if mv.retries > 0:
                    st["retried_moves"] += 1
                if mv.comment == "fallback_random_legal_move":
                    st["random_fallbacks"] += 1

                if prev_cp is not None and curr_cp is not None:
                    raw_loss = (prev_cp - curr_cp) if mv.side == "white" else (curr_cp - prev_cp)
                    loss = max(0, min(1000, int(raw_loss)))
                    phase = _phase_for_ply(mv.ply)
                    st["cp_losses"].append(loss)
                    st["phase_losses"][phase].append(loss)
                    if loss >= BLUNDER_CP:
                        st["blunders"] += 1
                        st["worst_blunders"].append(
                            {
                                "game_id": game.game_id,
                                "league_id": game.league_id,
                                "model_id": st["model_id"],
                                "model_name": st["model_name"],
                                "opponent": game.black_name if mv.side == "white" else game.white_name,
                                "side": mv.side,
                                "ply": mv.ply,
                                "move_no": (mv.ply + 1) // 2,
                                "san": mv.san,
                                "eval_before_cp": prev_cp,
                                "eval_after_cp": curr_cp,
                                "cp_loss": loss,
                                "latency_ms": mv.latency_ms,
                                "retries": mv.retries,
                                "completion_tokens": mv.completion_tokens,
                                "cost_usd": mv.cost_usd,
                                "comment": mv.comment,
                            }
                        )
                    elif loss >= MISTAKE_CP:
                        st["mistakes"] += 1
                    elif loss >= INACCURACY_CP:
                        st["inaccuracies"] += 1

            if curr_cp is not None:
                prev_cp = curr_cp

        # Winning-position throws & premature repetitions
        throws: list[dict[str, Any]] = []
        if game.result in ("0-1", "1/2-1/2") and max_white_adv >= 300:
            throws.append(
                {
                    "game_id": game.game_id,
                    "league_id": game.league_id,
                    "model_id": game.white_id,
                    "model_name": game.white_name,
                    "opponent": game.black_name,
                    "side": "white",
                    "peak_advantage_cp": max_white_adv,
                    "final_result": game.result,
                    "termination": game.termination,
                }
            )
        if game.result in ("1-0", "1/2-1/2") and max_black_adv >= 300:
            throws.append(
                {
                    "game_id": game.game_id,
                    "league_id": game.league_id,
                    "model_id": game.black_id,
                    "model_name": game.black_name,
                    "opponent": game.white_name,
                    "side": "black",
                    "peak_advantage_cp": max_black_adv,
                    "final_result": game.result,
                    "termination": game.termination,
                }
            )

        final_cp = game.moves[-1].eval_cp if game.moves else None
        premature_rep = None
        if game.termination == "threefold_repetition" and final_cp is not None and abs(final_cp) >= 200:
            ahead_side = "white" if final_cp > 0 else "black"
            premature_rep = {
                "game_id": game.game_id,
                "league_id": game.league_id,
                "ahead_model": game.white_name if ahead_side == "white" else game.black_name,
                "ahead_side": ahead_side,
                "final_eval_cp": final_cp,
                "total_plies": game.total_plies,
            }

        game_summary = {
            "game_id": game.game_id,
            "league_id": game.league_id,
            "white_id": game.white_id,
            "white_name": game.white_name,
            "black_id": game.black_id,
            "black_name": game.black_name,
            "result": game.result,
            "termination": game.termination,
            "total_plies": game.total_plies,
            "total_cost_usd": game.total_cost_usd,
            "white_acpl": game.white_acpl,
            "black_acpl": game.black_acpl,
            "white_illegal": game.white_illegal_attempts,
            "black_illegal": game.black_illegal_attempts,
            "final_eval_cp": final_cp,
            "max_white_adv_cp": max_white_adv,
            "max_black_adv_cp": max_black_adv,
            "throws": throws,
            "premature_repetition": premature_rep,
            "sides": {
                side: self._finalize_side_stats(st) for side, st in side_stats.items()
            },
        }
        with self._lock:
            self._game_analyses.append(game_summary)
        return game_summary

    @staticmethod
    def _empty_side_chess_stats(model_id: str, model_name: str, league_id: int) -> dict[str, Any]:
        return {
            "model_id": model_id,
            "model_name": model_name,
            "league_id": league_id,
            "moves": 0,
            "cost_usd": 0.0,
            "latencies_ms": [],
            "prompt_tokens": 0,
            "completion_tokens": [],
            "retried_moves": 0,
            "random_fallbacks": 0,
            "cp_losses": [],
            "phase_losses": {"opening": [], "middlegame": [], "endgame": []},
            "blunders": 0,
            "mistakes": 0,
            "inaccuracies": 0,
            "worst_blunders": [],
        }

    @staticmethod
    def _finalize_side_stats(st: dict[str, Any]) -> dict[str, Any]:
        phase_acpl = {
            p: (round(sum(vals) / len(vals), 1) if vals else None)
            for p, vals in st["phase_losses"].items()
        }
        lats = st["latencies_ms"]
        toks = st["completion_tokens"]
        cp_losses = st["cp_losses"]
        return {
            "model_id": st["model_id"],
            "model_name": st["model_name"],
            "league_id": st["league_id"],
            "moves": st["moves"],
            "cost_usd": round(st["cost_usd"], 6),
            "acpl": round(sum(cp_losses) / len(cp_losses), 1) if cp_losses else None,
            "phase_acpl": phase_acpl,
            "blunders": st["blunders"],
            "mistakes": st["mistakes"],
            "inaccuracies": st["inaccuracies"],
            "retried_moves": st["retried_moves"],
            "random_fallbacks": st["random_fallbacks"],
            "avg_latency_ms": int(sum(lats) / len(lats)) if lats else 0,
            "p95_latency_ms": int(_percentile([float(x) for x in lats], 95)) if lats else 0,
            "max_latency_ms": max(lats) if lats else 0,
            "avg_completion_tokens": round(sum(toks) / len(toks), 1) if toks else 0.0,
            "max_completion_tokens": max(toks) if toks else 0,
            "prompt_tokens": st["prompt_tokens"],
            "worst_blunders": sorted(st["worst_blunders"], key=lambda b: -b["cp_loss"])[:5],
        }

    def finalize(self) -> dict[str, Any]:
        """Aggregate all move/transport/Stockfish telemetry and write JSON + Markdown reports."""
        with self._lock:
            events = list(self._events)
            games = list(self._game_analyses)

        per_model: dict[str, dict[str, Any]] = {}

        def _ensure_model(mid: str, name: str, lid: int) -> dict[str, Any]:
            if mid not in per_model:
                per_model[mid] = {
                    "model_id": mid,
                    "model_name": name,
                    "league_id": lid,
                    "moves": 0,
                    "cost_usd": 0.0,
                    "acpl": None,
                    "phase_acpl": {"opening": None, "middlegame": None, "endgame": None},
                    "blunders": 0,
                    "mistakes": 0,
                    "inaccuracies": 0,
                    "illegal_attempts": 0,
                    "illegal_in_check": 0,
                    "illegal_after_assist": 0,
                    "assisted_recoveries": 0,
                    "random_fallbacks": 0,
                    "api_errors": 0,
                    "cascade_events": 0,
                    "empty_content_events": 0,
                    "json_mode_disabled": 0,
                    "transient_retries": 0,
                    "non_json_parses": 0,
                    "finish_reasons": Counter(),
                    "providers": Counter(),
                    "reasoning_cfgs": Counter(),
                    "latencies_ms": [],
                    "completion_tokens": [],
                    "reasoning_tokens": [],
                    "slow_moves": 0,
                    "expensive_moves": 0,
                    "throws": 0,
                    "result": "*",
                    "termination": "",
                    "opponent": "",
                }
            return per_model[mid]

        # 1. Merge post-game Stockfish & match summaries
        all_blunders: list[dict[str, Any]] = []
        all_throws: list[dict[str, Any]] = []
        premature_reps: list[dict[str, Any]] = []

        for g in games:
            lid = g["league_id"]
            for side in ("white", "black"):
                s = g["sides"][side]
                m = _ensure_model(s["model_id"], s["model_name"], lid)
                m["moves"] += s["moves"]
                m["cost_usd"] = round(m["cost_usd"] + s["cost_usd"], 6)
                m["acpl"] = s["acpl"]
                m["phase_acpl"] = s["phase_acpl"]
                m["blunders"] += s["blunders"]
                m["mistakes"] += s["mistakes"]
                m["inaccuracies"] += s["inaccuracies"]
                m["random_fallbacks"] += s["random_fallbacks"]
                m["result"] = g["result"]
                m["termination"] = g["termination"]
                m["opponent"] = g["black_name"] if side == "white" else g["white_name"]
                all_blunders.extend(s["worst_blunders"])
            for t in g["throws"]:
                all_throws.append(t)
                if t["model_id"] in per_model:
                    per_model[t["model_id"]]["throws"] += 1
            if g.get("premature_repetition"):
                premature_reps.append(g["premature_repetition"])

        # 2. Merge granular telemetry events
        illegal_log: list[dict[str, Any]] = []
        api_error_log: list[dict[str, Any]] = []
        cascade_log: list[dict[str, Any]] = []
        cost_cap_log: list[dict[str, Any]] = []

        for ev in events:
            kind = ev.get("kind", "")
            mid = ev.get("model_id")
            if mid:
                m = _ensure_model(mid, ev.get("model_name", mid), int(ev.get("league_id", 0) or 0))
            else:
                m = None

            if kind == "move_ok" and m is not None:
                lat = int(ev.get("latency_ms", 0) or 0)
                cost = float(ev.get("cost_usd", 0.0) or 0.0)
                ctok = int(ev.get("completion_tokens", 0) or 0)
                rtok = ev.get("reasoning_tokens")
                m["latencies_ms"].append(lat)
                m["completion_tokens"].append(ctok)
                if rtok is not None:
                    m["reasoning_tokens"].append(int(rtok))
                if lat >= SLOW_MOVE_MS:
                    m["slow_moves"] += 1
                if cost >= EXPENSIVE_MOVE_USD:
                    m["expensive_moves"] += 1
                if int(ev.get("retries", 0) or 0) > 0:
                    m["assisted_recoveries"] += 1
                pm = str(ev.get("parse_method") or "json_exact")
                if pm not in ("json_exact", "mock", ""):
                    m["non_json_parses"] += 1
                fr = str(ev.get("finish_reason") or "")
                if fr:
                    m["finish_reasons"][fr] += 1
                prov = str(ev.get("provider") or "")
                if prov:
                    m["providers"][prov] += 1
                rcfg = str(ev.get("reasoning_cfg") or "")
                if rcfg:
                    m["reasoning_cfgs"][rcfg] += 1

            elif kind == "illegal_move" and m is not None:
                m["illegal_attempts"] += 1
                if ev.get("in_check"):
                    m["illegal_in_check"] += 1
                if ev.get("assisted"):
                    m["illegal_after_assist"] += 1
                illegal_log.append(
                    {
                        "league_id": ev.get("league_id"),
                        "model_name": ev.get("model_name"),
                        "ply": ev.get("ply"),
                        "side": ev.get("side"),
                        "in_check": ev.get("in_check", False),
                        "assisted": ev.get("assisted", False),
                        "raw_move": ev.get("raw_move", ""),
                        "parse_method": ev.get("parse_method", ""),
                        "finish_reason": ev.get("finish_reason", ""),
                        "completion_tokens": ev.get("completion_tokens", 0),
                        "raw_text_preview": str(ev.get("raw_text_preview", ""))[:180],
                    }
                )

            elif kind == "api_error" and m is not None:
                m["api_errors"] += 1
                api_error_log.append(
                    {
                        "league_id": ev.get("league_id"),
                        "model_name": ev.get("model_name"),
                        "ply": ev.get("ply"),
                        "attempt": ev.get("attempt"),
                        "error": str(ev.get("error", ""))[:220],
                    }
                )

            elif kind == "cascade_event" and m is not None:
                m["cascade_events"] += 1
                et = ev.get("event_type", "")
                if et == "empty_content_stepdown":
                    m["empty_content_events"] += 1
                elif et == "disable_json_mode":
                    m["json_mode_disabled"] += 1
                elif et == "transient_retry":
                    m["transient_retries"] += 1
                cascade_log.append(
                    {
                        "league_id": ev.get("league_id"),
                        "model_name": ev.get("model_name"),
                        "ply": ev.get("ply"),
                        "event_type": et,
                        "from_cfg": ev.get("from_cfg"),
                        "to_cfg": ev.get("to_cfg"),
                        "detail": str(ev.get("detail", ""))[:180],
                    }
                )

            elif kind == "cost_cap_hit":
                cost_cap_log.append(ev)

        # 3. Serialize per-model stats cleanly
        model_rows: list[dict[str, Any]] = []
        for m in per_model.values():
            lats = m.pop("latencies_ms")
            ctoks = m.pop("completion_tokens")
            rtoks = m.pop("reasoning_tokens")
            m["avg_latency_sec"] = round((sum(lats) / len(lats)) / 1000.0, 2) if lats else 0.0
            m["p95_latency_sec"] = round(_percentile([float(x) for x in lats], 95) / 1000.0, 2) if lats else 0.0
            m["max_latency_sec"] = round(max(lats) / 1000.0, 2) if lats else 0.0
            m["avg_completion_tokens"] = round(sum(ctoks) / len(ctoks), 1) if ctoks else 0.0
            m["max_completion_tokens"] = max(ctoks) if ctoks else 0
            m["avg_reasoning_tokens"] = round(sum(rtoks) / len(rtoks), 1) if rtoks else None
            m["max_reasoning_tokens"] = max(rtoks) if rtoks else None
            m["illegal_rate_pct"] = _pct(m["illegal_attempts"], m["moves"])
            m["finish_reasons"] = dict(m["finish_reasons"])
            m["providers"] = dict(m["providers"])
            m["reasoning_cfgs"] = dict(m["reasoning_cfgs"])
            model_rows.append(m)

        model_rows.sort(key=lambda r: (r["league_id"], r["acpl"] if r["acpl"] is not None else 9999.0))
        all_blunders.sort(key=lambda b: -b["cp_loss"])

        totals = {
            "games": len(games),
            "total_cost_usd": round(sum(g["total_cost_usd"] for g in games), 4),
            "total_moves": sum(r["moves"] for r in model_rows),
            "total_illegal_attempts": sum(r["illegal_attempts"] for r in model_rows),
            "total_illegal_in_check": sum(r["illegal_in_check"] for r in model_rows),
            "total_assisted_recoveries": sum(r["assisted_recoveries"] for r in model_rows),
            "total_random_fallbacks": sum(r["random_fallbacks"] for r in model_rows),
            "total_api_errors": sum(r["api_errors"] for r in model_rows),
            "total_cascade_events": sum(r["cascade_events"] for r in model_rows),
            "total_empty_content_events": sum(r["empty_content_events"] for r in model_rows),
            "total_non_json_parses": sum(r["non_json_parses"] for r in model_rows),
            "total_slow_moves": sum(r["slow_moves"] for r in model_rows),
            "total_expensive_moves": sum(r["expensive_moves"] for r in model_rows),
            "total_blunders": sum(r["blunders"] for r in model_rows),
            "total_mistakes": sum(r["mistakes"] for r in model_rows),
            "total_throws": len(all_throws),
            "cost_cap_games": len(cost_cap_log),
            "terminations": dict(Counter(g["termination"] for g in games)),
        }

        summary = {
            "round_meta": self.round_meta,
            "totals": totals,
            "games": games,
            "models": model_rows,
            "worst_blunders": all_blunders[:20],
            "winning_throws": all_throws,
            "premature_repetitions": premature_reps,
            "illegal_log": illegal_log,
            "api_error_log": api_error_log,
            "cascade_log": cascade_log,
            "cost_cap_log": cost_cap_log,
        }

        self.summary_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        self.report_path.write_text(self._render_markdown(summary), encoding="utf-8")
        return summary

    def _render_markdown(self, summary: dict[str, Any]) -> str:
        meta = summary["round_meta"]
        tot = summary["totals"]
        lines: list[str] = [
            f"# Round {meta.get('matchday', '?')} Diagnostic & Struggle Report ({meta.get('profile', 'default')})",
            "",
            f"- **Date:** {meta.get('date', '?')} | **Season:** {meta.get('season', '?')} | **Tiers:** `{meta.get('tiers', '?')}`",
            f"- **Caps:** Match cap `${meta.get('max_match_cost_usd', 0):.2f}` | Round cap `{meta.get('daily_cap_label', 'unlimited')}`",
            f"- **Total Spend:** `${tot['total_cost_usd']:.4f}` across {tot['games']} games ({tot['total_moves']} LLM moves)",
            f"- **Terminations:** `{tot['terminations']}`",
            "",
            "## Executive Struggle Totals",
            f"- **Illegal move attempts:** {tot['total_illegal_attempts']} ({tot['total_illegal_in_check']} while in check) | **Assisted recoveries:** {tot['total_assisted_recoveries']} | **Random fallbacks:** {tot['total_random_fallbacks']}",
            f"- **Transport/Format issues:** {tot['total_api_errors']} API errors | {tot['total_cascade_events']} cascade events ({tot['total_empty_content_events']} empty-content starvations) | {tot['total_non_json_parses']} non-JSON parses",
            f"- **Latency / Cost outliers:** {tot['total_slow_moves']} slow moves (>=20s) | {tot['total_expensive_moves']} expensive moves (>=$0.08) | {tot['cost_cap_games']} games hit match cost cap",
            f"- **Chess quality:** {tot['total_blunders']} blunders (>=300cp) | {tot['total_mistakes']} mistakes (150-299cp) | {tot['total_throws']} winning-position throws (>=+300cp lost/drawn)",
            "",
            "## Per-Model Diagnostic Matrix",
            "",
            "| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]

        for r in summary["models"]:
            pa = r["phase_acpl"]
            phase_str = "/".join(
                str(round(pa[k])) if pa.get(k) is not None else "—"
                for k in ("opening", "middlegame", "endgame")
            )
            acpl_str = f"{r['acpl']:.1f}" if r["acpl"] is not None else "—"
            reas_str = f" ({r['avg_reasoning_tokens']:.0f})" if r["avg_reasoning_tokens"] is not None else ""
            lines.append(
                f"| L{r['league_id']} | {r['model_name']} | {r['result']} ({r['termination']}) | "
                f"{acpl_str} ({phase_str}) | {r['blunders']}/{r['mistakes']} | "
                f"{r['illegal_attempts']} ({r['illegal_in_check']}) | {r['random_fallbacks']} | "
                f"{r['api_errors']}/{r['cascade_events']}/{r['empty_content_events']} | "
                f"{r['avg_latency_sec']:.1f}s/{r['max_latency_sec']:.1f}s | "
                f"{r['avg_completion_tokens']:.0f}/{r['max_completion_tokens']}{reas_str} | "
                f"${r['cost_usd']:.4f} |"
            )

        if summary["winning_throws"]:
            lines.extend(["", "## Winning-Position Throws (>= +300cp Lost or Drawn)"])
            for t in summary["winning_throws"]:
                lines.append(
                    f"- **[L{t['league_id']}] {t['model_name']}** ({t['side']} vs {t['opponent']}): "
                    f"peaked at `+{t['peak_advantage_cp']}cp`, finished `{t['final_result']}` (`{t['termination']}`)"
                )

        if summary["premature_repetitions"]:
            lines.extend(["", "## Premature Threefold Repetitions While Ahead (>= 200cp)"])
            for p in summary["premature_repetitions"]:
                lines.append(
                    f"- **[L{p['league_id']}] {p['ahead_model']}** ({p['ahead_side']}): "
                    f"drew by threefold repetition at ply {p['total_plies']} while ahead `{p['final_eval_cp']:+d}cp`"
                )

        if summary["worst_blunders"]:
            lines.extend(["", "## Worst Blunders (Top 12)"])
            for b in summary["worst_blunders"][:12]:
                lines.append(
                    f"- **[L{b['league_id']}] {b['model_name']}** vs {b['opponent']} — "
                    f"Move {b['move_no']} ({b['side']}, ply {b['ply']}): `{b['san']}` "
                    f"(`{b['eval_before_cp']:+d}` -> `{b['eval_after_cp']:+d}`, **-{b['cp_loss']}cp**, "
                    f"lat={b['latency_ms']/1000:.1f}s, tok={b['completion_tokens']}, retries={b['retries']})"
                )

        if summary["illegal_log"]:
            lines.extend(["", "## Illegal Move & Format Log"])
            for il in summary["illegal_log"][:40]:
                lines.append(
                    f"- **[L{il['league_id']}] {il['model_name']}** ply {il['ply']} "
                    f"(in_check={il['in_check']}, assisted={il['assisted']}): "
                    f"move=`{il['raw_move']}` parse=`{il['parse_method']}` finish=`{il['finish_reason']}` "
                    f"tok={il['completion_tokens']} raw=`{il['raw_text_preview']}`"
                )

        if summary["cascade_log"]:
            lines.extend(["", "## Reasoning Cascade, Starvation & Transport Fallback Log"])
            for c in summary["cascade_log"][:40]:
                lines.append(
                    f"- **[L{c['league_id']}] {c['model_name']}** ply {c['ply']}: "
                    f"`{c['event_type']}` `{c['from_cfg']}` -> `{c['to_cfg']}` ({c['detail']})"
                )

        if summary["api_error_log"]:
            lines.extend(["", "## API & Timeout Errors"])
            for e in summary["api_error_log"][:30]:
                lines.append(
                    f"- **[L{e['league_id']}] {e['model_name']}** ply {e['ply']} (attempt {e['attempt']}): `{e['error']}`"
                )

        return "\n".join(lines) + "\n"
