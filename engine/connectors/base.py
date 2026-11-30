"""Abstract base class for LLM chess connectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from engine.models import ModelConfig, MoveResponse


class BaseLLMConnector(ABC):
    """Unified interface for requesting the next chess move from any LLM."""

    @abstractmethod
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
        """Ask the model for its next move given the current board state."""
        raise NotImplementedError
