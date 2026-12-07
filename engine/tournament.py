"""Daily tournament scheduler with parallel match execution, live broadcasting, Elo, and promotions."""

from __future__ import annotations

import dataclasses
import json
import math
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any, Optional

from engine.analyzer import adjudicate_move_limit_game, analyze_game_with_stockfish
from engine.arbiter import BudgetExceededError, play_match
from engine.config_loader import load_leagues_config, load_models_config
from engine.connectors.base import BaseLLMConnector
from engine.diagnostics import RunDiagnosticsCollector
from engine.live_broadcaster import LiveTournamentBroadcaster
from engine.models import (
    GameRecord,
    LeagueConfig,
    ModelConfig,
    ModelStanding,
    PromotionEvent,
)


def effective_k_factor(
    games_played: int,
    k_initial: float = 200.0,
    k_min: float = 20.0,
    k_decay_rate: float = 0.28,
    k_provisional_games: int = 15,
) -> float:
    """Provisional K-factor starting at K=200 (±100) and reaching steady-state K=20 after 15 rounds."""
    n = max(0, int(games_played))
    if k_provisional_games > 0 and n >= k_provisional_games:
        return round(k_min, 2)
    k = k_min + (k_initial - k_min) * math.exp(-k_decay_rate * n)
    return round(max(k_min, k), 2)


def calculate_elo(
    white_elo: float,
    black_elo: float,
    result: str,
    k_factor: float = 32.0,
    white_k: Optional[float] = None,
    black_k: Optional[float] = None,
    white_k_loss: Optional[float] = None,
    black_k_loss: Optional[float] = None,
    min_elo: float = 400.0,
) -> tuple[float, float]:
    """Compute updated Elo ratings after a chess match (supporting provisional asymmetric win/loss K)."""
    expected_white = 1.0 / (1.0 + math.pow(10.0, (black_elo - white_elo) / 400.0))
    expected_black = 1.0 - expected_white

    if result == "1-0":
        score_w, score_b = 1.0, 0.0
    elif result == "0-1":
        score_w, score_b = 0.0, 1.0
    else:
        score_w, score_b = 0.5, 0.5

    kw_win = k_factor if white_k is None else white_k
    kb_win = k_factor if black_k is None else black_k
    kw_loss = kw_win if white_k_loss is None else white_k_loss
    kb_loss = kb_win if black_k_loss is None else black_k_loss

    diff_w = score_w - expected_white
    diff_b = score_b - expected_black
    kw = kw_win if diff_w >= 0 else kw_loss
    kb = kb_win if diff_b >= 0 else kb_loss

    new_w = round(max(min_elo, white_elo + kw * diff_w), 1)
    new_b = round(max(min_elo, black_elo + kb * diff_b), 1)
    return new_w, new_b


def sort_standings(standings: list[ModelStanding]) -> list[ModelStanding]:
    """Rank models within a league by League Power Index (Elo + Bayesian score rate).

    Using `league_score = Elo + 200 * ((season_points + 1) / (games_played + 2) - 0.5)`
    keeps Elo as the strength-of-schedule anchor while rewarding high win/score rates
    without penalizing mid-season newcomers for having fewer cumulative games.
    """
    return sorted(
        standings,
        key=lambda s: (
            s.league_score,
            s.elo,
            s.bayesian_score_rate_pct,
            s.wins,
            -s.illegal_rate_pct,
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
        chosen_idx = 0
        for idx, candidate in enumerate(pool):
            key = tuple(sorted((p1.id, candidate.id)))
            if key not in recent_pairs:
                chosen_idx = idx
                break
        p2 = pool.pop(chosen_idx)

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
    """Orchestrates a parallel daily matchday, live broadcasts moves, updates standings/Elo, and saves outputs."""

    def __init__(
        self,
        models_config_path: str | Path,
        leagues_config_path: str | Path,
        data_dir: str | Path,
        connector: BaseLLMConnector,
        seed: Optional[int] = None,
        viewer_data_dir: Optional[str | Path] = None,
        mode: str = "mock",
    ) -> None:
        self.gateway_cfg, self.model_configs = load_models_config(models_config_path)
        self.leagues_cfg, self.leagues = load_leagues_config(leagues_config_path)
        self.openings: list[dict[str, Any]] = []
        openings_path = Path(leagues_config_path).resolve().parent / "openings.json"
        if openings_path.exists():
            raw_openings = json.loads(openings_path.read_text(encoding="utf-8"))
            self.openings = list(raw_openings.get("openings", []))
        self.models_by_id: dict[str, ModelConfig] = {m.id: m for m in self.model_configs}
        self.leagues_by_id: dict[int, LeagueConfig] = {l.id: l for l in self.leagues}
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.viewer_data_dir = Path(viewer_data_dir) if viewer_data_dir else (self.data_dir / "live")
        self.connector = connector
        self.rng = random.Random(seed)
        self.mode = mode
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
                active=m.active,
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
        valid_fields = {f.name for f in dataclasses.fields(ModelStanding)}
        for mid, raw in state["standings"].items():
            cleaned = {k: v for k, v in raw.items() if k in valid_fields}
            st = ModelStanding(**cleaned)
            cfg = self.models_by_id.get(mid)
            if cfg is not None:
                st.name = cfg.name
                st.provider = cfg.provider
                st.openrouter_id = cfg.openrouter_id
                st.active = cfg.active
            else:
                # Preserve retired historical models in standings with frozen ratings
                st.active = False
            out[mid] = st
        for m in self.model_configs:
            if m.id not in out:
                out[m.id] = ModelStanding(
                    id=m.id,
                    name=m.name,
                    provider=m.provider,
                    openrouter_id=m.openrouter_id,
                    league_id=m.initial_league,
                    elo=m.initial_elo,
                    active=m.active,
                )
        self._rebalance_leagues_to_config_targets(out)
        return out

    def _rebalance_leagues_to_config_targets(
        self, standings_map: dict[str, ModelStanding]
    ) -> None:
        """Ensure active league headcounts match config targets (e.g. 8/8/8) after roster changes."""
        sorted_leagues = sorted(self.leagues, key=lambda l: l.id)
        targets = {
            l.id: sum(1 for m in self.model_configs if m.active and m.initial_league == l.id)
            for l in sorted_leagues
        }
        # Re-slot iteratively if any active league is over/under target
        for _ in range(len(standings_map)):
            counts = {
                l.id: sum(1 for s in standings_map.values() if s.active and s.league_id == l.id)
                for l in sorted_leagues
            }
            if counts == targets:
                return
            changed = False
            for idx in range(len(sorted_leagues) - 1):
                up_id = sorted_leagues[idx].id
                dn_id = sorted_leagues[idx + 1].id
                if counts[up_id] > targets[up_id]:
                    up_members = sort_standings(
                        [s for s in standings_map.values() if s.active and s.league_id == up_id]
                    )
                    up_members[-1].league_id = dn_id
                    counts[up_id] -= 1
                    counts[dn_id] += 1
                    changed = True
                elif counts[up_id] < targets[up_id] and counts[dn_id] > 0:
                    dn_members = sort_standings(
                        [s for s in standings_map.values() if s.active and s.league_id == dn_id]
                    )
                    dn_members[0].league_id = up_id
                    counts[dn_id] -= 1
                    counts[up_id] += 1
                    changed = True
            if not changed:
                break

    def run_daily(
        self,
        run_date: Optional[str] = None,
        max_budget_usd: Optional[float] = None,
        enable_stockfish: Optional[bool] = None,
        parallel_workers: Optional[int] = None,
        max_match_cost_usd: Optional[float] = None,
        league_reasoning_overrides: Optional[dict[int, str]] = None,
        profile_name: Optional[str] = None,
    ) -> dict[str, Any]:
        """Execute one full daily matchday in parallel across all leagues."""
        date_str = run_date or date.today().isoformat()
        state = self.load_or_init_state()
        standings_map = self._standings_from_state(state)

        prev_ranks = self._compute_global_ranks(list(standings_map.values()))
        for st in standings_map.values():
            st.trend = "same"

        season = int(state["season"])
        matchday = int(state["matchday"]) + 1
        recent_pairs = {tuple(p) for p in state.get("recent_pairs", [])}

        match_rules = self.leagues_cfg.get("match_rules", {})
        scoring = self.leagues_cfg.get("scoring", {"win": 1.0, "draw": 0.5, "loss": 0.0})
        elo_cfg = self.leagues_cfg.get("elo", {})
        k_initial = float(elo_cfg.get("k_initial", 200.0))
        k_loss_initial = float(elo_cfg.get("k_loss_initial", 360.0))
        k_min = float(elo_cfg.get("k_min", elo_cfg.get("k_factor", 20.0)))
        k_decay_rate = float(elo_cfg.get("k_decay_rate", 0.28))
        k_provisional_games = int(elo_cfg.get("k_provisional_games", 15))
        budget_cfg = self.leagues_cfg.get("budget", {})
        raw_budget_cap = (
            max_budget_usd
            if max_budget_usd is not None
            else budget_cfg.get("max_daily_budget_usd", 3.0)
        )
        budget_cap: Optional[float] = (
            float(raw_budget_cap)
            if raw_budget_cap is not None and float(raw_budget_cap) > 0
            else None
        )
        max_match_cost = (
            float(max_match_cost_usd)
            if max_match_cost_usd is not None
            else float(budget_cfg.get("max_match_cost_usd", 0.40))
        )
        eff_reasoning_by_league: dict[int, str] = {
            l.id: l.reasoning_effort for l in self.leagues
        }
        if league_reasoning_overrides:
            for lid, eff in league_reasoning_overrides.items():
                eff_reasoning_by_league[int(lid)] = str(eff)
        workers = (
            parallel_workers
            if parallel_workers is not None
            else int(match_rules.get("parallel_workers", 5))
        )
        sf_cfg = self.leagues_cfg.get("stockfish", {})
        use_stockfish = (
            enable_stockfish if enable_stockfish is not None else bool(sf_cfg.get("enabled", True))
        )

        day_games_dir = self.data_dir / "games" / date_str
        round_tag = date_str
        if (day_games_dir / "daily_summary.json").exists():
            round_tag = f"{date_str}_r{matchday}"
            day_games_dir = self.data_dir / "games" / round_tag
        day_games_dir.mkdir(parents=True, exist_ok=True)

        # Build scheduled match list across all leagues first (active models only)
        use_opening_book = bool(match_rules.get("opening_book_enabled", False)) and bool(self.openings)
        shuffled_openings = list(self.openings)
        if use_opening_book:
            self.rng.shuffle(shuffled_openings)

        scheduled: list[dict[str, Any]] = []
        for league in sorted(self.leagues, key=lambda l: l.id):
            members = [s for s in standings_map.values() if s.active and s.league_id == league.id]
            pairings = pair_league_models(members, recent_pairs, self.rng)
            for idx, (white_st, black_st) in enumerate(pairings, start=1):
                game_id = f"{round_tag}_L{league.id}_{idx:02d}_{white_st.id}_vs_{black_st.id}"
                opening_entry = (
                    shuffled_openings[len(scheduled) % len(shuffled_openings)]
                    if use_opening_book
                    else None
                )
                scheduled.append(
                    {
                        "order": len(scheduled),
                        "game_id": game_id,
                        "league": league,
                        "white_st": white_st,
                        "black_st": black_st,
                        "opening_moves_uci": opening_entry["moves_uci"] if opening_entry else None,
                        "opening_name": (
                            f"{opening_entry['eco']} {opening_entry['name']}" if opening_entry else None
                        ),
                    }
                )

        broadcaster = LiveTournamentBroadcaster(
            viewer_data_dir=self.viewer_data_dir,
            date_str=date_str,
            season=season,
            matchday=matchday,
            mode=self.mode,
            daily_budget_usd=budget_cap,
            max_match_cost_usd=max_match_cost,
        )
        for item in scheduled:
            broadcaster.register_match(
                game_id=item["game_id"],
                league_id=item["league"].id,
                league_name=item["league"].name,
                white_id=item["white_st"].id,
                white_name=item["white_st"].name,
                black_id=item["black_st"].id,
                black_name=item["black_st"].name,
                white_elo=item["white_st"].elo,
                black_elo=item["black_st"].elo,
            )

        profile_tag = f", profile={profile_name}" if profile_name else ""
        tiers_tag = "/".join(f"L{lid}={eff_reasoning_by_league[lid]}" for lid in sorted(eff_reasoning_by_league))
        daily_cap_lbl = f"${budget_cap:.2f}" if budget_cap is not None else "unlimited"
        diagnostics = RunDiagnosticsCollector(
            output_dir=day_games_dir,
            round_meta={
                "date": date_str,
                "season": season,
                "matchday": matchday,
                "profile": profile_name or "default",
                "mode": self.mode,
                "tiers": tiers_tag,
                "daily_budget_usd": budget_cap,
                "daily_cap_label": daily_cap_lbl,
                "max_match_cost_usd": max_match_cost,
            },
            verbose_console=(self.mode != "mock"),
        )
        print(
            f"\n🚀 Launching {len(scheduled)} matches in parallel (workers={workers}{profile_tag}, "
            f"tiers={tiers_tag}, daily_cap={daily_cap_lbl}, match_cap=${max_match_cost:.2f})...",
            flush=True,
        )
        broadcaster.start_background_sync()

        def _run_one(item: dict[str, Any]) -> tuple[int, Optional[GameRecord]]:
            gid = item["game_id"]
            league = item["league"]
            white_st = item["white_st"]
            black_st = item["black_st"]

            if broadcaster.is_budget_halted():
                return item["order"], None

            broadcaster.mark_started(gid)
            opening_lbl = f" [{item['opening_name']}]" if item.get("opening_name") else ""
            print(
                f"  ▶ [L{league.id}] Starting: {white_st.name} vs {black_st.name}{opening_lbl}",
                flush=True,
            )

            try:
                game = play_match(
                    game_id=gid,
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
                    max_illegal_retries=int(match_rules.get("max_illegal_retries", 0)),
                    max_assisted_retries=int(match_rules.get("max_assisted_retries", 2)),
                    include_legal_moves_hint=bool(
                        match_rules.get("include_legal_moves_hint", False)
                    ),
                    request_short_comment=bool(
                        match_rules.get("request_short_comment", False)
                    ),
                    max_match_cost_usd=max_match_cost,
                    spend_checker=broadcaster.record_spend_and_check,
                    on_move=broadcaster.update_move,
                    on_diagnostic=diagnostics.record_event,
                    opening_moves_uci=item.get("opening_moves_uci"),
                    opening_name=item.get("opening_name"),
                    reasoning_effort=eff_reasoning_by_league.get(league.id, league.reasoning_effort),
                )
            except BudgetExceededError:
                print(
                    f"  ⛔ [L{league.id}] Budget cap reached during {white_st.name} vs {black_st.name}",
                    flush=True,
                )
                return item["order"], None

            if use_stockfish:
                game = analyze_game_with_stockfish(
                    game,
                    depth=int(sf_cfg.get("depth", 12)),
                    time_limit_sec=float(sf_cfg.get("time_limit_sec", 0.08)),
                )
                if game.termination in ("move_limit", "cost_cap"):
                    game = adjudicate_move_limit_game(
                        game,
                        threshold_cp=int(match_rules.get("move_limit_adjudication_cp", 200)),
                        depth=max(16, int(sf_cfg.get("depth", 12))),
                        time_limit_sec=0.25,
                    )

            broadcaster.mark_finished(
                game_id=gid,
                result=game.result,
                termination=game.termination,
                game_cost_usd=game.total_cost_usd,
                white_acpl=game.white_acpl,
                black_acpl=game.black_acpl,
            )
            diagnostics.record_game_post_analysis(game)
            acpl_tag = (
                f", ACPL={game.white_acpl}/{game.black_acpl}"
                if (game.white_acpl is not None or game.black_acpl is not None)
                else ""
            )
            ill_tag = (
                f", illegal={game.white_illegal_attempts}/{game.black_illegal_attempts}"
                if (game.white_illegal_attempts or game.black_illegal_attempts)
                else ""
            )
            print(
                f"  ✓ [L{league.id}] {game.white_name} vs {game.black_name} => "
                f"{game.result} ({game.termination}, {game.total_plies} ply{acpl_tag}{ill_tag}, "
                f"cost=${game.total_cost_usd:.4f} | total=${broadcaster.total_cost_usd():.4f})",
                flush=True,
            )
            return item["order"], game

        completed_pairs: list[tuple[int, GameRecord]] = []
        try:
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                futures = [pool.submit(_run_one, item) for item in scheduled]
                for fut in as_completed(futures):
                    order_idx, game = fut.result()
                    if game is not None:
                        completed_pairs.append((order_idx, game))
        finally:
            broadcaster.mark_all_finished()
            broadcaster.stop_background_sync()

        completed_pairs.sort(key=lambda x: x[0])
        daily_games: list[GameRecord] = [g for _, g in completed_pairs]
        budget_halted = broadcaster.is_budget_halted()
        spent_today = broadcaster.total_cost_usd()
        new_recent_pairs: list[list[str]] = []

        # Apply all completed games deterministically to standings & persist files
        for game in daily_games:
            white_st = standings_map[game.white_id]
            black_st = standings_map[game.black_id]

            if game.termination == "void_api_error" or game.result == "*":
                # Upstream API outage: mark as No-Contest with zero Elo/W-D-L penalty
                game.white_elo_after = white_st.elo
                game.black_elo_after = black_st.elo
            else:
                w_k = effective_k_factor(white_st.games_played, k_initial, k_min, k_decay_rate, k_provisional_games)
                b_k = effective_k_factor(black_st.games_played, k_initial, k_min, k_decay_rate, k_provisional_games)
                w_k_loss = effective_k_factor(white_st.games_played, k_loss_initial, k_min, k_decay_rate, k_provisional_games)
                b_k_loss = effective_k_factor(black_st.games_played, k_loss_initial, k_min, k_decay_rate, k_provisional_games)
                new_w_elo, new_b_elo = calculate_elo(
                    white_st.elo,
                    black_st.elo,
                    game.result,
                    white_k=w_k,
                    black_k=b_k,
                    white_k_loss=w_k_loss,
                    black_k_loss=b_k_loss,
                )
                game.white_elo_after = new_w_elo
                game.black_elo_after = new_b_elo
                white_st.elo = new_w_elo
                black_st.elo = new_b_elo

                self._apply_game_to_standings(white_st, black_st, game, scoring)
                new_recent_pairs.append(sorted([white_st.id, black_st.id]))

            (day_games_dir / f"{game.game_id}.pgn").write_text(game.pgn + "\n", encoding="utf-8")
            (day_games_dir / f"{game.game_id}.json").write_text(
                json.dumps(game.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        new_ranks = self._compute_global_ranks(list(standings_map.values()))
        for mid, st in standings_map.items():
            if new_ranks[mid] < prev_ranks[mid]:
                st.trend = "up"
            elif new_ranks[mid] > prev_ranks[mid]:
                st.trend = "down"

        promo_cfg = self.leagues_cfg.get("promotion_rules", {})
        promo_mode = promo_cfg.get("mode", "daily")
        cycle_days = int(promo_cfg.get("cycle_days", 5))
        promotions_today: list[PromotionEvent] = []

        should_promote = (promo_mode == "daily") or (
            promo_mode == "cycle" and matchday % cycle_days == 0
        )
        completed_non_void = sum(1 for g in daily_games if g.result != "*" and g.termination != "void_api_error")
        if should_promote and not budget_halted and len(daily_games) == len(scheduled) and completed_non_void > 0:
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

        elo_snapshot = {
            "date": date_str,
            "season": season,
            "matchday": matchday,
            "ratings": {mid: st.elo for mid, st in standings_map.items()},
        }
        elo_history = state.get("elo_history", [])
        elo_history = [
            row
            for row in elo_history
            if not (row["date"] == date_str and int(row.get("matchday", 0)) == matchday)
        ]
        elo_history.append(elo_snapshot)

        promotion_log = state.get("promotion_log", [])
        promotion_log.extend([p.to_dict() for p in promotions_today])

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

        daily_summary = {
            "date": date_str,
            "season": season,
            "matchday": matchday,
            "profile": profile_name or "default",
            "matches_played": len(daily_games),
            "total_cost_usd": round(spent_today, 6),
            "budget_halted": budget_halted,
            "promotions": [p.to_dict() for p in promotions_today],
            "games": [g.to_dict() for g in daily_games],
        }
        (day_games_dir / "daily_summary.json").write_text(
            json.dumps(daily_summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        diagnostics_summary = diagnostics.finalize()

        return {
            "state": new_state,
            "daily_summary": daily_summary,
            "games": daily_games,
            "promotions": promotions_today,
            "diagnostics": diagnostics_summary,
            "diagnostics_report_path": str(diagnostics.report_path),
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

        white_moves = sum(
            1 for m in game.moves if m.side == "white" and not (m.comment or "").startswith("book:")
        )
        black_moves = sum(
            1 for m in game.moves if m.side == "black" and not (m.comment or "").startswith("book:")
        )
        white_cost = sum(m.cost_usd for m in game.moves if m.side == "white")
        black_cost = sum(m.cost_usd for m in game.moves if m.side == "black")
        white_latency = sum(m.latency_ms for m in game.moves if m.side == "white")
        black_latency = sum(m.latency_ms for m in game.moves if m.side == "black")
        white_st.total_moves += white_moves
        black_st.total_moves += black_moves
        white_st.total_cost_usd = round(white_st.total_cost_usd + white_cost, 6)
        black_st.total_cost_usd = round(black_st.total_cost_usd + black_cost, 6)
        white_st.total_latency_ms += white_latency
        black_st.total_latency_ms += black_latency
        white_st.illegal_attempts += game.white_illegal_attempts
        black_st.illegal_attempts += game.black_illegal_attempts

        if game.white_acpl is not None:
            white_st.avg_acpl = (
                game.white_acpl
                if white_st.avg_acpl is None
                else round(
                    (white_st.avg_acpl * (white_st.games_played - 1) + game.white_acpl)
                    / white_st.games_played,
                    1,
                )
            )
        if game.black_acpl is not None:
            black_st.avg_acpl = (
                game.black_acpl
                if black_st.avg_acpl is None
                else round(
                    (black_st.avg_acpl * (black_st.games_played - 1) + game.black_acpl)
                    / black_st.games_played,
                    1,
                )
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

        swaps: list[tuple[ModelStanding, int, ModelStanding, int]] = []
        for idx in range(len(sorted_leagues) - 1):
            upper = sorted_leagues[idx]
            lower = sorted_leagues[idx + 1]
            swap_count = min(upper.relegate_count, lower.promote_count)
            if swap_count <= 0:
                continue

            upper_ranked = sort_standings(
                [s for s in standings_map.values() if s.active and s.league_id == upper.id]
            )
            lower_ranked = sort_standings(
                [s for s in standings_map.values() if s.active and s.league_id == lower.id]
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
                    reason=(
                        f"Top finisher in L{old_lower_id} "
                        f"(Power: {pro.league_score:.1f}, Elo: {pro.elo}, Score: {pro.score_rate_pct:.0f}%)"
                    ),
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
                    reason=(
                        f"Bottom finisher in L{old_upper_id} "
                        f"(Power: {rel.league_score:.1f}, Elo: {rel.elo}, Score: {rel.score_rate_pct:.0f}%)"
                    ),
                )
            )

        return events
