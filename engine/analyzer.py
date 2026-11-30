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
            info = engine.analyse(board, limit)
            curr_cp = _score_to_cp(info["score"])
            mv_rec.eval_cp = curr_cp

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


def _score_to_cp(score: chess.engine.PovScore) -> int:
    """Convert a python-chess PovScore to clamped White-perspective centipawns."""
    white_score = score.white()
    if white_score.is_mate():
        mate = white_score.mate()
        return 10000 if (mate is not None and mate > 0) else -10000
    cp = white_score.score()
    if cp is None:
        return 0
    return max(-10000, min(10000, int(cp)))
