"""Chess match arbiter handling move validation, retries, cost caps, live hooks, and PGN export."""

from __future__ import annotations

import random
from typing import Any, Callable, Optional

import chess
import chess.pgn

from engine.connectors.base import BaseLLMConnector
from engine.models import GameRecord, ModelConfig, MoveRecord


class BudgetExceededError(RuntimeError):
    """Raised when the daily API budget cap is reached."""


def parse_move(board: chess.Board, move_str: str) -> Optional[chess.Move]:
    """Parse a move string as UCI first, then SAN, returning a legal chess.Move or None."""
    cleaned = move_str.strip().replace("`", "").strip(".,;!?")
    if not cleaned:
        return None

    try:
        mv = chess.Move.from_uci(cleaned.lower())
        if mv in board.legal_moves:
            return mv
    except ValueError:
        pass

    san_candidate = cleaned.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
    try:
        mv = board.parse_san(san_candidate)
        if mv in board.legal_moves:
            return mv
    except ValueError:
        pass

    return None


def build_pgn(
    game_id: str,
    date_str: str,
    season: int,
    league_name: str,
    white_name: str,
    black_name: str,
    white_elo: float,
    black_elo: float,
    result: str,
    termination: str,
    moves_uci: list[str],
    opening_name: Optional[str] = None,
) -> str:
    """Build a standard PGN string from a list of UCI moves."""
    game = chess.pgn.Game()
    game.headers["Event"] = f"LLM Chess Battles S{season} - {league_name}"
    game.headers["Site"] = "https://aichessbattles.com"
    game.headers["Date"] = date_str.replace("-", ".")
    game.headers["Round"] = game_id
    game.headers["White"] = white_name
    game.headers["Black"] = black_name
    game.headers["WhiteElo"] = str(round(white_elo))
    game.headers["BlackElo"] = str(round(black_elo))
    game.headers["Result"] = result
    game.headers["Termination"] = termination
    if opening_name:
        game.headers["Opening"] = opening_name

    board = chess.Board()
    node = game
    for uci in moves_uci:
        mv = chess.Move.from_uci(uci)
        node = node.add_variation(mv)
        board.push(mv)

    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    return game.accept(exporter).strip()


def play_match(
    game_id: str,
    date_str: str,
    season: int,
    matchday: int,
    league_id: int,
    league_name: str,
    white_model: ModelConfig,
    black_model: ModelConfig,
    white_elo: float,
    black_elo: float,
    connector: BaseLLMConnector,
    max_plies: int = 160,
    max_illegal_retries: int = 0,
    max_assisted_retries: int = 2,
    include_legal_moves_hint: bool = False,
    request_short_comment: bool = False,
    remaining_budget_usd: Optional[float] = None,
    max_match_cost_usd: Optional[float] = 0.80,
    spend_checker: Optional[Callable[[float], bool]] = None,
    on_move: Optional[Callable[..., None]] = None,
    on_diagnostic: Optional[Callable[[dict[str, Any]], None]] = None,
    opening_moves_uci: Optional[list[str]] = None,
    opening_name: Optional[str] = None,
    reasoning_effort: str = "low",
) -> GameRecord:
    """Run a full chess game between two LLM models and return a structured GameRecord.

    Illegal move handling:
    - Attempt 0 (and up to max_illegal_retries if > 0): Pure chess mode (no legal-move list).
    - Immediately on retry (next max_assisted_retries attempts): Sends a randomly shuffled list of
      ALL legal moves so the model recovers quickly without wasting unassisted retries, while
      still counting every illegal attempt.
    - Final safety net: If all assisted retries still fail (and not a hard API outage), picks a
      random legal move so games never die prematurely on move 4.
    """
    board = chess.Board()
    rng = random.Random(game_id)
    move_records: list[MoveRecord] = []
    san_history: list[str] = []
    uci_history: list[str] = []

    white_illegal = 0
    black_illegal = 0
    white_latencies: list[int] = []
    black_latencies: list[int] = []
    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_cost = 0.0

    # Optional TCEC-style balanced book opening moves (zero API cost, marked with comment="book:...")
    if opening_moves_uci:
        book_tag = f"book:{opening_name or 'opening'}"
        for book_uci in opening_moves_uci:
            mv = chess.Move.from_uci(book_uci)
            if mv not in board.legal_moves:
                break
            side = "white" if board.turn == chess.WHITE else "black"
            san = board.san(mv)
            board.push(mv)
            san_history.append(san)
            uci_history.append(mv.uci())
            ply_num = len(move_records) + 1
            fen_after = board.fen()
            move_records.append(
                MoveRecord(
                    ply=ply_num,
                    side=side,
                    uci=mv.uci(),
                    san=san,
                    fen_after=fen_after,
                    latency_ms=0,
                    retries=0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    cost_usd=0.0,
                    comment=book_tag,
                )
            )
            if on_move is not None:
                on_move(
                    game_id=game_id,
                    ply=ply_num,
                    side=side,
                    uci=mv.uci(),
                    san=san,
                    fen_after=fen_after,
                    latency_ms=0,
                    game_cost_usd=0.0,
                    white_illegal=0,
                    black_illegal=0,
                )

    result = "*"
    termination = "in_progress"
    total_attempts = 1 + max(0, max_illegal_retries) + max(0, max_assisted_retries)

    while not board.is_game_over(claim_draw=True) and len(move_records) < max_plies:
        # Per-match cost cap protects the daily budget from any single expensive game
        if max_match_cost_usd is not None and total_cost >= max_match_cost_usd:
            result = "1/2-1/2"
            termination = "cost_cap"
            if on_diagnostic is not None:
                on_diagnostic(
                    {
                        "kind": "cost_cap_hit",
                        "game_id": game_id,
                        "league_id": league_id,
                        "ply": len(move_records) + 1,
                        "white_name": white_model.name,
                        "black_name": black_model.name,
                        "game_cost_usd": round(total_cost, 6),
                        "max_match_cost_usd": max_match_cost_usd,
                    }
                )
            break

        if remaining_budget_usd is not None and total_cost >= remaining_budget_usd:
            raise BudgetExceededError(
                f"Daily budget cap reached (${total_cost:.4f} >= ${remaining_budget_usd:.4f})."
            )

        is_white = board.turn == chess.WHITE
        side = "white" if is_white else "black"
        active_model = white_model if is_white else black_model
        ply_next = len(move_records) + 1
        in_check_before = board.is_check()
        is_twofold_before = board.is_repetition(2)

        chosen_move: Optional[chess.Move] = None
        retry_error: Optional[str] = None
        retries_used = 0
        move_latency = 0
        move_prompt_tokens = 0
        move_completion_tokens = 0
        move_cost = 0.0
        move_comment = ""
        api_failures = 0
        last_diag: dict[str, Any] = {}
        used_assisted_on_success = False

        for attempt in range(total_attempts):
            if spend_checker is not None and not spend_checker(0.0):
                raise BudgetExceededError("Shared daily budget cap reached.")

            # Provide shuffled legal moves after pure retries are exhausted (or if always enabled)
            use_legal_list = include_legal_moves_hint or (attempt > max_illegal_retries)
            legal_uci: Optional[list[str]] = None
            if use_legal_list:
                legal_uci = [m.uci() for m in board.legal_moves]
                rng.shuffle(legal_uci)

            try:
                req_kwargs: dict = dict(
                    model=active_model,
                    fen=board.fen(),
                    side_to_move=side,
                    move_history_san=san_history,
                    legal_moves_uci=legal_uci,
                    retry_error=retry_error,
                    request_comment=request_short_comment,
                )
                if getattr(connector, "supports_reasoning_effort", False):
                    req_kwargs["reasoning_effort"] = reasoning_effort
                resp = connector.request_move(**req_kwargs)
            except Exception as exc:
                retry_error = f"API error: {exc}"
                retries_used += 1
                api_failures += 1
                if on_diagnostic is not None:
                    on_diagnostic(
                        {
                            "kind": "api_error",
                            "game_id": game_id,
                            "league_id": league_id,
                            "ply": ply_next,
                            "side": side,
                            "model_id": active_model.id,
                            "model_name": active_model.name,
                            "attempt": attempt,
                            "assisted": use_legal_list,
                            "error": str(exc)[:300],
                        }
                    )
                continue

            resp_diag = getattr(resp, "diagnostics", None) or {}
            last_diag = resp_diag
            if on_diagnostic is not None and resp_diag.get("cascade_events"):
                for cev in resp_diag["cascade_events"]:
                    on_diagnostic(
                        {
                            "kind": "cascade_event",
                            "game_id": game_id,
                            "league_id": league_id,
                            "ply": ply_next,
                            "side": side,
                            "model_id": active_model.id,
                            "model_name": active_model.name,
                            "attempt": attempt,
                            **cev,
                        }
                    )

            move_latency += resp.latency_ms
            move_prompt_tokens += resp.prompt_tokens
            move_completion_tokens += resp.completion_tokens
            move_cost += resp.cost_usd
            total_prompt_tokens += resp.prompt_tokens
            total_completion_tokens += resp.completion_tokens
            total_cost += resp.cost_usd

            if spend_checker is not None and not spend_checker(resp.cost_usd):
                raise BudgetExceededError("Shared daily budget cap reached.")

            parsed = parse_move(board, resp.move_str)
            if parsed is not None:
                chosen_move = parsed
                move_comment = resp.comment
                used_assisted_on_success = use_legal_list
                break

            retries_used += 1
            if is_white:
                white_illegal += 1
            else:
                black_illegal += 1
            if on_diagnostic is not None:
                on_diagnostic(
                    {
                        "kind": "illegal_move",
                        "game_id": game_id,
                        "league_id": league_id,
                        "ply": ply_next,
                        "side": side,
                        "model_id": active_model.id,
                        "model_name": active_model.name,
                        "attempt": attempt,
                        "assisted": use_legal_list,
                        "in_check": in_check_before,
                        "is_twofold": is_twofold_before,
                        "raw_move": resp.move_str[:60],
                        "raw_text_preview": resp.raw_text[:220],
                        "latency_ms": resp.latency_ms,
                        "completion_tokens": resp.completion_tokens,
                        "reasoning_tokens": resp_diag.get("reasoning_tokens"),
                        "finish_reason": resp_diag.get("finish_reason", ""),
                        "parse_method": resp_diag.get("parse_method", ""),
                        "provider": resp_diag.get("provider", ""),
                        "reasoning_cfg": resp_diag.get("reasoning_cfg", ""),
                    }
                )
            parse_method = resp_diag.get("parse_method", "")
            if parse_method in ("json_missing_move_key", "json_truncated_no_move"):
                retry_error = (
                    'Your JSON omitted the required "move" key (do NOT include "board", "fen", or "moves" keys). '
                    'Output ONLY {"move":"<exact SAN from the legal list>"}.'
                )
            elif attempt >= max_illegal_retries:
                retry_error = (
                    f"Illegal or unparseable move '{resp.move_str}'. "
                    "Pick ONE exact move verbatim from the shuffled legal moves list."
                )
            else:
                retry_error = f"Illegal move '{resp.move_str}' for {side}. Try a different legal UCI move."

        if chosen_move is None:
            if api_failures >= total_attempts:
                result = "*"
                termination = "void_api_error"
                if on_diagnostic is not None:
                    on_diagnostic(
                        {
                            "kind": "void_api_error",
                            "game_id": game_id,
                            "league_id": league_id,
                            "ply": ply_next,
                            "side": side,
                            "model_id": active_model.id,
                            "model_name": active_model.name,
                        }
                    )
                break
            # Emergency fallback: keep the game alive with a random legal move while illegal count stays recorded
            legal_pool = list(board.legal_moves)
            if not legal_pool:
                break
            chosen_move = rng.choice(legal_pool)
            move_comment = "fallback_random_legal_move"
            if on_diagnostic is not None:
                on_diagnostic(
                    {
                        "kind": "random_fallback",
                        "game_id": game_id,
                        "league_id": league_id,
                        "ply": ply_next,
                        "side": side,
                        "model_id": active_model.id,
                        "model_name": active_model.name,
                        "in_check": in_check_before,
                        "san": board.san(chosen_move),
                        "uci": chosen_move.uci(),
                    }
                )

        san = board.san(chosen_move)
        uci = chosen_move.uci()
        board.push(chosen_move)
        claimed_threefold = board.can_claim_threefold_repetition()

        if on_diagnostic is not None and move_comment != "fallback_random_legal_move":
            on_diagnostic(
                {
                    "kind": "move_ok",
                    "game_id": game_id,
                    "league_id": league_id,
                    "ply": ply_next,
                    "side": side,
                    "model_id": active_model.id,
                    "model_name": active_model.name,
                    "san": san,
                    "uci": uci,
                    "latency_ms": move_latency,
                    "retries": retries_used,
                    "assisted": used_assisted_on_success,
                    "in_check": in_check_before,
                    "is_twofold": is_twofold_before,
                    "claimed_threefold": claimed_threefold,
                    "prompt_tokens": move_prompt_tokens,
                    "completion_tokens": move_completion_tokens,
                    "reasoning_tokens": last_diag.get("reasoning_tokens"),
                    "cost_usd": round(move_cost, 6),
                    "finish_reason": last_diag.get("finish_reason", ""),
                    "parse_method": last_diag.get("parse_method", ""),
                    "provider": last_diag.get("provider", ""),
                    "reasoning_cfg": last_diag.get("reasoning_cfg", ""),
                    "json_mode": last_diag.get("json_mode"),
                }
            )

        san_history.append(san)
        uci_history.append(uci)
        if is_white:
            white_latencies.append(move_latency)
        else:
            black_latencies.append(move_latency)

        ply_num = len(move_records) + 1
        fen_after = board.fen()
        move_records.append(
            MoveRecord(
                ply=ply_num,
                side=side,
                uci=uci,
                san=san,
                fen_after=fen_after,
                latency_ms=move_latency,
                retries=retries_used,
                prompt_tokens=move_prompt_tokens,
                completion_tokens=move_completion_tokens,
                cost_usd=round(move_cost, 6),
                comment=move_comment,
            )
        )

        if on_move is not None:
            on_move(
                game_id=game_id,
                ply=ply_num,
                side=side,
                uci=uci,
                san=san,
                fen_after=fen_after,
                latency_ms=move_latency,
                game_cost_usd=total_cost,
                white_illegal=white_illegal,
                black_illegal=black_illegal,
            )

    if result == "*" and termination == "in_progress":
        outcome = board.outcome(claim_draw=True)
        if outcome is not None:
            result = outcome.result()
            termination = outcome.termination.name.lower()
        else:
            result = "1/2-1/2"
            termination = "move_limit"

    pgn = build_pgn(
        game_id=game_id,
        date_str=date_str,
        season=season,
        league_name=league_name,
        white_name=white_model.name,
        black_name=black_model.name,
        white_elo=white_elo,
        black_elo=black_elo,
        result=result,
        termination=termination,
        moves_uci=uci_history,
        opening_name=opening_name,
    )

    white_avg_ms = int(sum(white_latencies) / len(white_latencies)) if white_latencies else 0
    black_avg_ms = int(sum(black_latencies) / len(black_latencies)) if black_latencies else 0

    return GameRecord(
        game_id=game_id,
        date=date_str,
        season=season,
        matchday=matchday,
        league_id=league_id,
        league_name=league_name,
        white_id=white_model.id,
        white_name=white_model.name,
        black_id=black_model.id,
        black_name=black_model.name,
        white_elo_before=round(white_elo, 1),
        black_elo_before=round(black_elo, 1),
        white_elo_after=round(white_elo, 1),
        black_elo_after=round(black_elo, 1),
        result=result,
        termination=termination,
        total_plies=len(move_records),
        white_illegal_attempts=white_illegal,
        black_illegal_attempts=black_illegal,
        white_avg_latency_ms=white_avg_ms,
        black_avg_latency_ms=black_avg_ms,
        total_prompt_tokens=total_prompt_tokens,
        total_completion_tokens=total_completion_tokens,
        total_cost_usd=round(total_cost, 6),
        pgn=pgn,
        moves=move_records,
    )
