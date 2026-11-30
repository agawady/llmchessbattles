"""Free local mock connector for zero-cost testing of the full tournament pipeline."""

from __future__ import annotations

import random
from typing import Optional

import chess

from engine.connectors.base import BaseLLMConnector
from engine.models import ModelConfig, MoveResponse

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

CENTER_SQUARES = {chess.D4, chess.E4, chess.D5, chess.E5}


class MockChessConnector(BaseLLMConnector):
    """Simulates LLMs of varying chess skill at $0 cost for local testing."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self.rng = random.Random(seed)

    def _score_move(self, board: chess.Board, move: chess.Move) -> float:
        score = 0.0
        if board.is_capture(move):
            captured = board.piece_at(move.to_square)
            attacker = board.piece_at(move.from_square)
            cap_val = PIECE_VALUES.get(captured.piece_type, 100) if captured else 100
            att_val = PIECE_VALUES.get(attacker.piece_type, 100) if attacker else 100
            score += cap_val * 1.4 - att_val * 0.2

        if move.promotion:
            score += PIECE_VALUES.get(move.promotion, 800)

        if move.to_square in CENTER_SQUARES:
            score += 35.0

        board.push(move)
        if board.is_checkmate():
            score += 100000.0
        elif board.is_check():
            score += 45.0
        elif board.is_stalemate() or board.is_insufficient_material():
            score -= 50.0
        else:
            # Penalize hanging the moved piece to a cheaper attacker
            if board.is_attacked_by(board.turn, move.to_square):
                moved = board.piece_at(move.to_square)
                if moved:
                    score -= PIECE_VALUES.get(moved.piece_type, 100) * 0.75
        board.pop()
        return score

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
        board = chess.Board(fen)
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return MoveResponse(raw_text="", move_str="", latency_ms=10)

        # Occasionally simulate an illegal move attempt on first try for lower-skill models
        # so retry & illegal-move-rate metrics are genuinely tested.
        if retry_error is None:
            illegal_prob = max(0.0, (1.0 - model.mock_skill) * 0.04)
            if self.rng.random() < illegal_prob:
                return MoveResponse(
                    raw_text='{"move":"a1h8"}',
                    move_str="a1h8",
                    latency_ms=self.rng.randint(150, 500),
                    prompt_tokens=260,
                    completion_tokens=12,
                    cost_usd=0.0,
                )

        # Higher mock_skill picks top heuristic moves more consistently
        scored = [(self._score_move(board, mv), mv) for mv in legal_moves]
        scored.sort(key=lambda x: x[0], reverse=True)

        if self.rng.random() < model.mock_skill:
            top_k = max(1, min(3, len(scored)))
            chosen = scored[0][1] if self.rng.random() < 0.75 else self.rng.choice(scored[:top_k])[1]
        else:
            chosen = self.rng.choice(legal_moves)

        uci = chosen.uci()
        prompt_tokens = 220 + min(len(move_history_san), 24) * 5
        completion_tokens = 14 if not request_comment else 28
        comment = f"Developing {uci}" if request_comment else ""
        raw = f'{{"move":"{uci}"}}' if not comment else f'{{"move":"{uci}","comment":"{comment}"}}'

        return MoveResponse(
            raw_text=raw,
            move_str=uci,
            comment=comment,
            latency_ms=self.rng.randint(180, 950),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=0.0,
        )
