"""Daily tournament scheduler, Elo rating engine, and promotion/relegation manager."""

from __future__ import annotations

import json
import math
import random
from datetime import date
from pathlib import Path
from typing import Any, Optional

from engine.analyzer import analyze_game_with_stockfish
from engine.arbiter import BudgetExceededError, play_match
from engine.config_loader import load_leagues_config, load_models_config
from engine.connectors.base import BaseLLMConnector
from engine.models import (
    GameRecord,
    LeagueConfig,
    ModelConfig,
    ModelStanding,
    PromotionEvent,
)


def calculate_elo(
    white_elo: float,
    black_elo: float,
    result: str,
    k_factor: float = 32.0,
) -> tuple[float, float]:
    """Compute updated Elo ratings after a chess match."""
    expected_white = 1.0 / (1.0 + math.pow(10.0, (black_elo - white_elo) / 400.0))
    expected_black = 1.0 - expected_white

    if result == "1-0":
        score_w, score_b = 1.0, 0.0
    elif result == "0-1":
        score_w, score_b = 0.0, 1.0
    else:
        score_w, score_b = 0.5, 0.5

    new_w = round(white_elo + k_factor * (score_w - expected_white), 1)
    new_b = round(black_elo + k_factor * (score_b - expected_black), 1)
    return new_w, new_b


def sort_standings(standings: list[ModelStanding]) -> list[ModelStanding]:
    """Rank models by season points, total points, Elo, wins, and lower illegal rate."""
    return sorted(
        standings,
        key=lambda s: (
            s.season_points,
            s.elo,
            s.wins,
            -s.illegal_rate_pct,
            s.total_points,
        ),
        reverse=True,
    )


def pair_league_models(
    league_standings: list[ModelStanding],
    recent_pairs: set[tuple[str, str]],
    rng: random.Random,
) -> list[tuple[ModelStanding, ModelStanding]]:
    """Pair models within a league (1 match each) avoiding yesterday's repeats and balancing colors."""
    ordered = sort_standings(league_standings)
    pool = list(ordered)
    pairs: list[tuple[ModelStanding, ModelStanding]] = []

    while len(pool) >= 2:
        p1 = pool.pop(0)
        # Prefer an opponent not played recently, closest in standings (Swiss-style)
        chosen_idx = 0
        for idx, candidate in enumerate(pool):
            key = tuple(sorted((p1.id, candidate.id)))
            if key not in recent_pairs:
                chosen_idx = idx
                break
        p2 = pool.pop(chosen_idx)

        # Assign colors fairly based on last_color
        if p1.last_color == "white" and p2.last_color != "white":
            white, black = p2, p1
        elif p2.last_color == "white" and p1.last_color != "white":
            white, black = p1, p2
        else:
            if rng.random() < 0.5:
                white, black = p1, p2
            else:
                white, black = p2, p1
        pairs.append((white, black))

    return pairs


class TournamentManager:
    """Orchestrates a daily tournament day, updates standings/Elo, and saves outputs."""

    def __init__(
        self,
        models_config_path: str | Path,
        leagues_config_path: str | Path,
        data_dir: str | Path,
        connector: BaseLLMConnector,
        seed: Optional[int] = None,
    ) -> None:
        self.gateway_cfg, self.model_configs = load_models_config(models_config_path)
        self.leagues_cfg, self.leagues = load_leagues_config(leagues_config_path)
        self.models_by_id: dict[str, ModelConfig] = {m.id: m for m in self.model_configs}
        self.leagues_by_id: dict[int, LeagueConfig] = {l.id: l for l in self.leagues}
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.connector = connector
        self.rng = random.Random(seed)
        self.state_path = self.data_dir / "state.json"

    def load_or_init_state(self) -> dict[str, Any]:
        if self.state_path.exists():
            return json.loads(self.state_path.read_text(encoding="utf-8"))

        standings = {}
        for m in self.model_configs:
            st = ModelStanding(
                id=m.id,
                name=m.name,
                provider=m.provider,
                openrouter_id=m.openrouter_id,
                league_id=m.initial_league,
                elo=m.initial_elo,
            )
            standings[m.id] = st.to_dict()

        return {
            "season": 1,
            "matchday": 0,
            "last_run_date": None,
            "standings": standings,
            "recent_pairs": [],
            "elo_history": [],
            "promotion_log": [],
            "match_archive": [],
        }

    def _standings_from_state(self, state: dict[str, Any]) -> dict[str, ModelStanding]:
        out: dict[str, ModelStanding] = {}
        for mid, raw in state["standings"].items():
            # Ensure any newly added models in config are picked up gracefully
            cleaned = {k: v for k, v in raw.items() if k != "illegal_rate_pct"}
            out[mid] = ModelStanding(**cleaned)
        for m in self.model_configs:
            if m.id not in out:
                out[m.id] = ModelStanding(
                    id=m.id,
                    name=m.name,
                    provider=m.provider,
                    openrouter_id=m.openrouter_id,
                    league_id=m.initial_league,
                    elo=m.initial_elo,
                )
        return out

    def run_daily(
        self,
        run_date: Optional[str] = None,
        max_budget_usd: Optional[float] = None,
        enable_stockfish: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Execute one full daily matchday across all leagues."""
        date_str = run_date or date.today().isoformat()
        state = self.load_or_init_state()
        standings_map = self._standings_from_state(state)

        # Reset trend indicators before today's matches
        prev_ranks = self._compute_global_ranks(list(standings_map.values()))
        for st in standings_map.values():
            st.trend = "same"

        season = int(state["season"])
        matchday = int(state["matchday"]) + 1
        recent_pairs = {tuple(p) for p in state.get("recent_pairs", [])}

        match_rules = self.leagues_cfg.get("match_rules", {})
        scoring = self.leagues_cfg.get("scoring", {"win": 1.0, "draw": 0.5, "loss": 0.0})
        k_factor = float(self.leagues_cfg.get("elo", {}).get("k_factor", 32.0))
        budget_cap = (
            max_budget_usd
            if max_budget_usd is not None
            else float(self.leagues_cfg.get("budget", {}).get("max_daily_budget_usd", 3.0))
        )
        sf_cfg = self.leagues_cfg.get("stockfish", {})
        use_stockfish = (
            enable_stockfish if enable_stockfish is not None else bool(sf_cfg.get("enabled", True))
        )

        day_games_dir = self.data_dir / "games" / date_str
        day_games_dir.mkdir(parents=True, exist_ok=True)

        daily_games: list[GameRecord] = []
        new_recent_pairs: list[list[str]] = []
        spent_today = 0.0
        budget_halted = False

        for league in sorted(self.leagues, key=lambda l: l.id):
            members = [s for s in standings_map.values() if s.league_id == league.id]
            pairings = pair_league_models(members, recent_pairs, self.rng)

            for idx, (white_st, black_st) in enumerate(pairings, start=1):
                remaining = max(0.0, budget_cap - spent_today)
                game_id = f"{date_str}_L{league.id}_{idx:02d}_{white_st.id}_vs_{black_st.id}"

                try:
                    game = play_match(
                        game_id=game_id,
                        date_str=date_str,
                        season=season,
                        matchday=matchday,
                        league_id=league.id,
                        league_name=league.name,
                        white_model=self.models_by_id[white_st.id],
                        black_model=self.models_by_id[black_st.id],
                        white_elo=white_st.elo,
                        black_elo=black_st.elo,
                        connector=self.connector,
                        max_plies=int(match_rules.get("max_plies", 160)),
                        max_illegal_retries=int(match_rules.get("max_illegal_retries", 3)),
                        include_legal_moves_hint=bool(
                            match_rules.get("include_legal_moves_hint", False)
                        ),
                        request_short_comment=bool(
                            match_rules.get("request_short_comment", False)
                        ),
                        remaining_budget_usd=remaining,
                    )
                except BudgetExceededError:
                    budget_halted = True
                    break

                if use_stockfish:
                    game = analyze_game_with_stockfish(
                        game,
                        depth=int(sf_cfg.get("depth", 12)),
                        time_limit_sec=float(sf_cfg.get("time_limit_sec", 0.08)),
                    )

                spent_today += game.total_cost_usd

                # Update Elo
                new_w_elo, new_b_elo = calculate_elo(
                    white_st.elo, black_st.elo, game.result, k_factor=k_factor
                )
                game.white_elo_after = new_w_elo
                game.black_elo_after = new_b_elo
                white_st.elo = new_w_elo
                black_st.elo = new_b_elo

                # Update match stats
                self._apply_game_to_standings(white_st, black_st, game, scoring)
                new_recent_pairs.append(sorted([white_st.id, black_st.id]))
                daily_games.append(game)

                # Persist individual PGN and JSON files
                (day_games_dir / f"{game_id}.pgn").write_text(game.pgn + "\n", encoding="utf-8")
                (day_games_dir / f"{game_id}.json").write_text(
                    json.dumps(game.to_dict(), indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )

            if budget_halted:
                break

        # Update rank movement trends
        new_ranks = self._compute_global_ranks(list(standings_map.values()))
        for mid, st in standings_map.items():
            if new_ranks[mid] < prev_ranks[mid]:
                st.trend = "up"
            elif new_ranks[mid] > prev_ranks[mid]:
                st.trend = "down"

        # Promotion & Relegation check
        promo_cfg = self.leagues_cfg.get("promotion_rules", {})
        promo_mode = promo_cfg.get("mode", "daily")
        cycle_days = int(promo_cfg.get("cycle_days", 5))
        promotions_today: list[PromotionEvent] = []

        should_promote = (promo_mode == "daily") or (
            promo_mode == "cycle" and matchday % cycle_days == 0
        )
        if should_promote and not budget_halted:
            promotions_today = self._apply_promotions(
                standings_map=standings_map,
                date_str=date_str,
                season=season,
                matchday=matchday,
            )
            if promo_mode == "cycle":
                season += 1
                for st in standings_map.values():
                    st.season_points = 0.0

        # Record Elo history snapshot for today
        elo_snapshot = {
            "date": date_str,
            "season": season,
            "matchday": matchday,
            "ratings": {mid: st.elo for mid, st in standings_map.items()},
        }
        elo_history = state.get("elo_history", [])
        elo_history = [row for row in elo_history if row["date"] != date_str]
        elo_history.append(elo_snapshot)

        promotion_log = state.get("promotion_log", [])
        promotion_log.extend([p.to_dict() for p in promotions_today])

        # Keep rolling archive of match summaries (latest 100 games)
        archive = state.get("match_archive", [])
        for g in daily_games:
            archive.append(
                {
                    "game_id": g.game_id,
                    "date": g.date,
                    "league_id": g.league_id,
                    "league_name": g.league_name,
                    "white_id": g.white_id,
                    "white_name": g.white_name,
                    "black_id": g.black_id,
                    "black_name": g.black_name,
                    "result": g.result,
                    "termination": g.termination,
                    "total_plies": g.total_plies,
                    "total_cost_usd": g.total_cost_usd,
                }
            )
        archive = archive[-200:]

        # Save updated persistent state
        new_state = {
            "season": season,
            "matchday": matchday,
            "last_run_date": date_str,
            "standings": {mid: st.to_dict() for mid, st in standings_map.items()},
            "recent_pairs": new_recent_pairs,
            "elo_history": elo_history,
            "promotion_log": promotion_log,
            "match_archive": archive,
        }
        self.state_path.write_text(
            json.dumps(new_state, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Save daily summary JSON
        daily_summary = {
            "date": date_str,
            "season": season,
            "matchday": matchday,
            "matches_played": len(daily_games),
            "total_cost_usd": round(spent_today, 6),
            "budget_halted": budget_halted,
            "promotions": [p.to_dict() for p in promotions_today],
            "games": [g.to_dict() for g in daily_games],
        }
        (day_games_dir / "daily_summary.json").write_text(
            json.dumps(daily_summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        return {
            "state": new_state,
            "daily_summary": daily_summary,
            "games": daily_games,
            "promotions": promotions_today,
        }

    def _compute_global_ranks(self, standings: list[ModelStanding]) -> dict[str, int]:
        ranked = sorted(
            standings,
            key=lambda s: (s.elo, s.total_points, s.wins),
            reverse=True,
        )
        return {s.id: idx + 1 for idx, s in enumerate(ranked)}

    def _apply_game_to_standings(
        self,
        white_st: ModelStanding,
        black_st: ModelStanding,
        game: GameRecord,
        scoring: dict[str, float],
    ) -> None:
        white_st.games_played += 1
        black_st.games_played += 1
        white_st.last_color = "white"
        black_st.last_color = "black"

        white_moves = sum(1 for m in game.moves if m.side == "white")
        black_moves = sum(1 for m in game.moves if m.side == "black")
        white_st.total_moves += white_moves
        black_st.total_moves += black_moves
        white_st.illegal_attempts += game.white_illegal_attempts
        black_st.illegal_attempts += game.black_illegal_attempts

        if game.white_acpl is not None:
            white_st.avg_acpl = (
                game.white_acpl
                if white_st.avg_acpl is None
                else round((white_st.avg_acpl * (white_st.games_played - 1) + game.white_acpl) / white_st.games_played, 1)
            )
        if game.black_acpl is not None:
            black_st.avg_acpl = (
                game.black_acpl
                if black_st.avg_acpl is None
                else round((black_st.avg_acpl * (black_st.games_played - 1) + game.black_acpl) / black_st.games_played, 1)
            )

        if game.result == "1-0":
            white_st.wins += 1
            black_st.losses += 1
            white_st.season_points += scoring["win"]
            white_st.total_points += scoring["win"]
            black_st.season_points += scoring["loss"]
            black_st.total_points += scoring["loss"]
            if game.termination.startswith("forfeit"):
                black_st.forfeits += 1
        elif game.result == "0-1":
            black_st.wins += 1
            white_st.losses += 1
            black_st.season_points += scoring["win"]
            black_st.total_points += scoring["win"]
            white_st.season_points += scoring["loss"]
            white_st.total_points += scoring["loss"]
            if game.termination.startswith("forfeit"):
                white_st.forfeits += 1
        else:
            white_st.draws += 1
            black_st.draws += 1
            white_st.season_points += scoring["draw"]
            white_st.total_points += scoring["draw"]
            black_st.season_points += scoring["draw"]
            black_st.total_points += scoring["draw"]

    def _apply_promotions(
        self,
        standings_map: dict[str, ModelStanding],
        date_str: str,
        season: int,
        matchday: int,
    ) -> list[PromotionEvent]:
        events: list[PromotionEvent] = []
        sorted_leagues = sorted(self.leagues, key=lambda l: l.id)

        # Pair adjacent leagues: (L1, L2), (L2, L3), ...
        swaps: list[tuple[ModelStanding, int, ModelStanding, int]] = []
        for idx in range(len(sorted_leagues) - 1):
            upper = sorted_leagues[idx]
            lower = sorted_leagues[idx + 1]
            swap_count = min(upper.relegate_count, lower.promote_count)
            if swap_count <= 0:
                continue

            upper_ranked = sort_standings(
                [s for s in standings_map.values() if s.league_id == upper.id]
            )
            lower_ranked = sort_standings(
                [s for s in standings_map.values() if s.league_id == lower.id]
            )
            if len(upper_ranked) < swap_count or len(lower_ranked) < swap_count:
                continue

            relegated = upper_ranked[-swap_count:]
            promoted = lower_ranked[:swap_count]
            for rel, pro in zip(relegated, promoted):
                swaps.append((rel, lower.id, pro, upper.id))

        for rel, new_lower_id, pro, new_upper_id in swaps:
            old_upper_id = rel.league_id
            old_lower_id = pro.league_id
            rel.league_id = new_lower_id
            rel.trend = "relegated"
            pro.league_id = new_upper_id
            pro.trend = "promoted"

            events.append(
                PromotionEvent(
                    date=date_str,
                    season=season,
                    matchday=matchday,
                    model_id=pro.id,
                    model_name=pro.name,
                    from_league=old_lower_id,
                    to_league=new_upper_id,
                    direction="promoted",
                    reason=f"Top finisher in L{old_lower_id} (Pts: {pro.season_points}, Elo: {pro.elo})",
                )
            )
            events.append(
                PromotionEvent(
                    date=date_str,
                    season=season,
                    matchday=matchday,
                    model_id=rel.id,
                    model_name=rel.name,
                    from_league=old_upper_id,
                    to_league=new_lower_id,
                    direction="relegated",
                    reason=f"Bottom finisher in L{old_upper_id} (Pts: {rel.season_points}, Elo: {rel.elo})",
                )
            )

        return events
