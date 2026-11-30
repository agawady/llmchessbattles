"""Chess match arbiter handling move validation, retries, PGN export, and telemetry."""

from __future__ import annotations

import io
from typing import Optional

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

    # 1. Try UCI
    try:
        mv = chess.Move.from_uci(cleaned.lower())
        if mv in board.legal_moves:
            return mv
    except ValueError:
        pass

    # 2. Try SAN (normalize castling zeros to uppercase O)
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
) -> str:
    """Build a standard PGN string from a list of UCI moves."""
    game = chess.pgn.Game()
    game.headers["Event"] = f"LLM Chess Battles S{season} - {league_name}"
    game.headers["Site"] = "https://llmchessbattles.com"
    game.headers["Date"] = date_str.replace("-", ".")
    game.headers["Round"] = game_id
    game.headers["White"] = white_name
    game.headers["Black"] = black_name
    game.headers["WhiteElo"] = str(round(white_elo))
    game.headers["BlackElo"] = str(round(black_elo))
    game.headers["Result"] = result
    game.headers["Termination"] = termination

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
    max_illegal_retries: int = 3,
    include_legal_moves_hint: bool = False,
    request_short_comment: bool = False,
    remaining_budget_usd: Optional[float] = None,
) -> GameRecord:
    """Run a full chess game between two LLM models and return a structured GameRecord."""
    board = chess.Board()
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

    result = "*"
    termination = "in_progress"

    while not board.is_game_over(claim_draw=True) and len(move_records) < max_plies:
        is_white = board.turn == chess.WHITE
        side = "white" if is_white else "black"
        active_model = white_model if is_white else black_model
        legal_uci = [m.uci() for m in board.legal_moves] if include_legal_moves_hint else None

        chosen_move: Optional[chess.Move] = None
        retry_error: Optional[str] = None
        retries_used = 0
        move_latency = 0
        move_prompt_tokens = 0
        move_completion_tokens = 0
        move_cost = 0.0
        move_comment = ""
        api_failed = False

        for attempt in range(max_illegal_retries + 1):
            if remaining_budget_usd is not None and total_cost >= remaining_budget_usd:
                raise BudgetExceededError(
                    f"Daily budget cap reached (${total_cost:.4f} >= ${remaining_budget_usd:.4f})."
                )

            try:
                resp = connector.request_move(
                    model=active_model,
                    fen=board.fen(),
                    side_to_move=side,
                    move_history_san=san_history,
                    legal_moves_uci=legal_uci,
                    retry_error=retry_error,
                    request_comment=request_short_comment,
                )
            except Exception as exc:
                retry_error = f"API error: {exc}"
                retries_used += 1
                if attempt == max_illegal_retries:
                    api_failed = True
                continue

            move_latency += resp.latency_ms
            move_prompt_tokens += resp.prompt_tokens
            move_completion_tokens += resp.completion_tokens
            move_cost += resp.cost_usd
            total_prompt_tokens += resp.prompt_tokens
            total_completion_tokens += resp.completion_tokens
            total_cost += resp.cost_usd

            parsed = parse_move(board, resp.move_str)
            if parsed is not None:
                chosen_move = parsed
                move_comment = resp.comment
                break

            retries_used += 1
            if is_white:
                white_illegal += 1
            else:
                black_illegal += 1
            retry_error = f"Illegal or unparseable move '{resp.move_str}'"

        if chosen_move is None:
            result = "0-1" if is_white else "1-0"
            termination = "forfeit_api_error" if api_failed else "forfeit_illegal_move"
            break

        san = board.san(chosen_move)
        uci = chosen_move.uci()
        board.push(chosen_move)

        san_history.append(san)
        uci_history.append(uci)
        if is_white:
            white_latencies.append(move_latency)
        else:
            black_latencies.append(move_latency)

        move_records.append(
            MoveRecord(
                ply=len(move_records) + 1,
                side=side,
                uci=uci,
                san=san,
                fen_after=board.fen(),
                latency_ms=move_latency,
                retries=retries_used,
                prompt_tokens=move_prompt_tokens,
                completion_tokens=move_completion_tokens,
                cost_usd=round(move_cost, 6),
                comment=move_comment,
            )
        )

    # Determine standard chess termination if not forfeited
    if result == "*":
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
        white_elo_after=round(white_elo, 1),  # Updated by tournament engine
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
