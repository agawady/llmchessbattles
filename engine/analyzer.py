"""Optional free Stockfish post-match analyzer (eval_cp per move + ACPL accuracy)."""

from __future__ import annotations

import os
import shutil
from typing import Optional

import chess
import chess.engine

from engine.models import GameRecord


def find_stockfish_binary(explicit_path: Optional[str] = None) -> Optional[str]:
    """Locate a local Stockfish binary if installed (100% free & open-source)."""
    candidates = [
        explicit_path,
        os.getenv("STOCKFISH_PATH"),
        shutil.which("stockfish"),
        "/opt/homebrew/bin/stockfish",
        "/usr/local/bin/stockfish",
        "/usr/games/stockfish",
        "/usr/bin/stockfish",
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def analyze_game_with_stockfish(
    game: GameRecord,
    stockfish_path: Optional[str] = None,
    depth: int = 12,
    time_limit_sec: float = 0.08,
) -> GameRecord:
    """Annotate each move with White-perspective centipawn eval and compute ACPL.

    If Stockfish is not installed, gracefully returns the game unchanged.
    """
    binary = find_stockfish_binary(stockfish_path)
    if not binary or not game.moves:
        return game

    limit = chess.engine.Limit(depth=depth, time=time_limit_sec)
    board = chess.Board()
    white_losses: list[int] = []
    black_losses: list[int] = []

    with chess.engine.SimpleEngine.popen_uci(binary) as engine:
        # Evaluate initial position
        prev_info = engine.analyse(board, limit)
        prev_cp = _score_to_cp(prev_info["score"])

        for mv_rec in game.moves:
            mv = chess.Move.from_uci(mv_rec.uci)
            board.push(mv)
            if board.is_checkmate():
                # Side that just moved delivered checkmate: +10000 for White, -10000 for Black
                curr_cp = 10000 if mv_rec.side == "white" else -10000
            else:
                info = engine.analyse(board, limit)
                curr_cp = _score_to_cp(info["score"])
            mv_rec.eval_cp = curr_cp

            # Exclude curated opening-book plies from LLM ACPL averages while still annotating eval_cp
            if not (mv_rec.comment or "").startswith("book:"):
                if mv_rec.side == "white":
                    loss = max(0, prev_cp - curr_cp)
                    white_losses.append(min(loss, 1000))
                else:
                    loss = max(0, curr_cp - prev_cp)
                    black_losses.append(min(loss, 1000))

            prev_cp = curr_cp

    if white_losses:
        game.white_acpl = round(sum(white_losses) / len(white_losses), 1)
    if black_losses:
        game.black_acpl = round(sum(black_losses) / len(black_losses), 1)
    return game


def evaluate_position_with_stockfish(
    fen: str,
    stockfish_path: Optional[str] = None,
    depth: int = 16,
    time_limit_sec: float = 0.25,
) -> Optional[int]:
    """Evaluate a single FEN position with Stockfish and return White-perspective centipawns."""
    binary = find_stockfish_binary(stockfish_path)
    if not binary:
        return None
    board = chess.Board(fen)
    limit = chess.engine.Limit(depth=depth, time=time_limit_sec)
    with chess.engine.SimpleEngine.popen_uci(binary) as engine:
        info = engine.analyse(board, limit)
        return _score_to_cp(info["score"])


def adjudicate_move_limit_game(
    game: GameRecord,
    threshold_cp: int = 200,
    stockfish_path: Optional[str] = None,
    depth: int = 16,
    time_limit_sec: float = 0.25,
    eval_cp_override: Optional[int] = None,
) -> GameRecord:
    """Adjudicate a move_limit or cost_cap game using Stockfish: >= +2.0 pawns wins, otherwise draw."""
    if game.termination not in ("move_limit", "cost_cap") or not game.moves:
        return game

    final_cp = eval_cp_override
    if final_cp is None:
        final_fen = game.moves[-1].fen_after
        final_cp = evaluate_position_with_stockfish(
            final_fen,
            stockfish_path=stockfish_path,
            depth=depth,
            time_limit_sec=time_limit_sec,
        )
    if final_cp is None:
        final_cp = game.moves[-1].eval_cp
    if final_cp is None:
        return game

    # Keep the last move's eval_cp synced with the adjudication evaluation
    game.moves[-1].eval_cp = int(final_cp)

    if final_cp >= threshold_cp:
        new_result = "1-0"
        new_termination = "adjudicated_stockfish"
    elif final_cp <= -threshold_cp:
        new_result = "0-1"
        new_termination = "adjudicated_stockfish"
    else:
        new_result = "1/2-1/2"
        new_termination = game.termination

    if new_result != game.result or new_termination != game.termination:
        from engine.arbiter import build_pgn

        opening_name = None
        if game.moves and (game.moves[0].comment or "").startswith("book:"):
            opening_name = game.moves[0].comment[len("book:"):]

        game.result = new_result
        game.termination = new_termination
        game.pgn = build_pgn(
            game_id=game.game_id,
            date_str=game.date,
            season=game.season,
            league_name=game.league_name,
            white_name=game.white_name,
            black_name=game.black_name,
            white_elo=game.white_elo_before,
            black_elo=game.black_elo_before,
            result=game.result,
            termination=game.termination,
            moves_uci=[m.uci for m in game.moves],
            opening_name=opening_name,
        )

    return game


def _score_to_cp(score: chess.engine.PovScore) -> int:
    """Convert a python-chess PovScore to clamped White-perspective centipawns."""
    white_score = score.white()
    if white_score.is_mate():
        # In python-chess, Mate(+0) > Cp(0) is True (White delivered mate) and Mate(-0) > Cp(0) is False
        return 10000 if white_score > chess.engine.Cp(0) else -10000
    cp = white_score.score()
    if cp is None:
        return 0
    return max(-10000, min(10000, int(cp)))
