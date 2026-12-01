"""Core data models for LLM Chess Battles."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class ModelConfig:
    id: str
    name: str
    provider: str
    openrouter_id: str
    initial_league: int
    initial_elo: float = 1500.0
    mock_skill: float = 0.7
    est_input_per_1m_usd: float = 0.5
    est_output_per_1m_usd: float = 1.5
    active: bool = True


@dataclass
class LeagueConfig:
    id: int
    name: str
    short_name: str
    badge: str
    promote_count: int = 0
    relegate_count: int = 0


@dataclass
class MoveResponse:
    raw_text: str
    move_str: str
    comment: str = ""
    latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class MoveRecord:
    ply: int
    side: str  # "white" or "black"
    uci: str
    san: str
    fen_after: str
    latency_ms: int = 0
    retries: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    comment: str = ""
    eval_cp: Optional[int] = None  # Centipawns from White's perspective


@dataclass
class GameRecord:
    game_id: str
    date: str
    season: int
    matchday: int
    league_id: int
    league_name: str
    white_id: str
    white_name: str
    black_id: str
    black_name: str
    white_elo_before: float
    black_elo_before: float
    white_elo_after: float
    black_elo_after: float
    result: str  # "1-0", "0-1", "1/2-1/2"
    termination: str  # checkmate, stalemate, insufficient_material, repetition, move_limit, forfeit_illegal_move, forfeit_api_error
    total_plies: int
    white_illegal_attempts: int
    black_illegal_attempts: int
    white_avg_latency_ms: int
    black_avg_latency_ms: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_cost_usd: float
    white_acpl: Optional[float] = None
    black_acpl: Optional[float] = None
    pgn: str = ""
    moves: list[MoveRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ModelStanding:
    id: str
    name: str
    provider: str
    openrouter_id: str
    league_id: int
    elo: float
    season_points: float = 0.0
    total_points: float = 0.0
    games_played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    forfeits: int = 0
    illegal_attempts: int = 0
    total_moves: int = 0
    total_cost_usd: float = 0.0
    total_latency_ms: int = 0
    avg_acpl: Optional[float] = None
    last_color: str = ""  # "white" or "black" for color alternation
    trend: str = "same"  # "up", "down", "same", "promoted", "relegated"
    active: bool = True

    @property
    def illegal_rate_pct(self) -> float:
        if self.total_moves == 0:
            return 0.0
        return round((self.illegal_attempts / self.total_moves) * 100.0, 2)

    @property
    def cost_per_100_moves_usd(self) -> Optional[float]:
        if self.total_moves == 0:
            return None
        return round((self.total_cost_usd / self.total_moves) * 100.0, 4)

    @property
    def avg_time_per_move_sec(self) -> Optional[float]:
        if self.total_moves == 0:
            return None
        return round((self.total_latency_ms / self.total_moves) / 1000.0, 2)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["illegal_rate_pct"] = self.illegal_rate_pct
        d["cost_per_100_moves_usd"] = self.cost_per_100_moves_usd
        d["avg_time_per_move_sec"] = self.avg_time_per_move_sec
        return d


@dataclass
class PromotionEvent:
    date: str
    season: int
    matchday: int
    model_id: str
    model_name: str
    from_league: int
    to_league: int
    direction: str  # "promoted" or "relegated"
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
