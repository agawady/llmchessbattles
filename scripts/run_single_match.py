#!/usr/bin/env python3
"""Run a single 1v1 LLM chess match using any profile from config/profiles/ with live admin streaming."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.analyzer import adjudicate_move_limit_game, analyze_game_with_stockfish
from engine.arbiter import play_match
from engine.config_loader import (
    load_leagues_config,
    load_models_config,
    load_profile,
    merge_model_overrides,
)
from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import OpenRouterConnector, load_model_overrides
from engine.live_broadcaster import LiveTournamentBroadcaster


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def resolve_model(query: str, models_by_id: dict):
    q = query.strip().lower()
    if q in models_by_id:
        return models_by_id[q]
    for m in models_by_id.values():
        if q in m.id.lower() or q in m.name.lower() or q in m.openrouter_id.lower():
            return m
    raise ValueError(f"Unknown model '{query}'. Available IDs: {', '.join(sorted(models_by_id))}")


def main() -> int:
    load_dotenv(ROOT_DIR / ".env")

    parser = argparse.ArgumentParser(description="Run a single 1v1 exhibition chess match.")
    parser.add_argument("--white", required=True, help="White model id or name substring (e.g. gemini-4-neon)")
    parser.add_argument("--black", required=True, help="Black model id or name substring (e.g. gemini-4-hydrogen)")
    parser.add_argument("--mode", choices=["mock", "openrouter"], default=os.getenv("LLM_MODE", "openrouter"))
    parser.add_argument("--profile", default=os.getenv("TOURNAMENT_PROFILE", "smart_l1"))
    parser.add_argument("--league-id", type=int, default=1, help="League tier for reasoning effort (1=L1, 2=L2, 3=L3)")
    parser.add_argument("--opening", default="random", help="ECO code (e.g. D06), 'random', or 'none'")
    parser.add_argument("--max-cost", type=float, default=None, help="Override per-match cost cap USD")
    parser.add_argument("--no-stockfish", action="store_true")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    models_path = ROOT_DIR / "config" / "models.json"
    leagues_path = ROOT_DIR / "config" / "leagues.json"
    openings_path = ROOT_DIR / "config" / "openings.json"

    gateway_cfg, models_list = load_models_config(models_path)
    leagues_cfg, leagues_list = load_leagues_config(leagues_path)
    models_by_id = {m.id: m for m in models_list}
    leagues_by_id = {l.id: l for l in leagues_list}

    white_model = resolve_model(args.white, models_by_id)
    black_model = resolve_model(args.black, models_by_id)
    league = leagues_by_id.get(args.league_id, leagues_list[0])

    # Load current Elo ratings from data/state.json for display
    state_path = ROOT_DIR / "data" / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    standings = state.get("standings", {})
    white_elo = float(standings.get(white_model.id, {}).get("elo", white_model.initial_elo))
    black_elo = float(standings.get(black_model.id, {}).get("elo", black_model.initial_elo))
    season = int(state.get("season", 1))
    matchday = int(state.get("matchday", 0))

    profile_cfg = load_profile(args.profile) if args.profile else {}
    profile_name = str(profile_cfg.get("name") or args.profile or "default")
    gateway = dict(gateway_cfg)
    gateway.update(profile_cfg.get("gateway", {}))

    base_overrides = load_model_overrides(ROOT_DIR / "config" / "model_overrides.json")
    merged_overrides = merge_model_overrides(base_overrides, profile_cfg.get("model_overrides"))

    league_efforts = {int(k): str(v) for k, v in (profile_cfg.get("league_reasoning_effort") or {}).items()}
    reasoning_effort = league_efforts.get(league.id, league.reasoning_effort)

    profile_budget = profile_cfg.get("budget", {})
    match_cap = float(
        args.max_cost
        if args.max_cost is not None
        else profile_budget.get("max_match_cost_usd", leagues_cfg.get("budget", {}).get("max_match_cost_usd", 2.0))
    )

    if args.mode == "mock":
        connector = MockChessConnector(seed=args.seed or 42)
    else:
        connector = OpenRouterConnector(
            base_url=gateway.get("base_url", "https://openrouter.ai/api/v1/chat/completions"),
            timeout_seconds=int(gateway.get("timeout_seconds", 60)),
            max_output_tokens=int(gateway.get("max_output_tokens", 2048)),
            temperature=float(gateway.get("temperature", 0.0)),
            model_overrides=merged_overrides,
        )

    # Pick opening from config/openings.json
    opening_moves_uci = None
    opening_name = None
    if args.opening.lower() != "none" and openings_path.exists():
        openings = json.loads(openings_path.read_text(encoding="utf-8")).get("openings", [])
        if openings:
            chosen = None
            if args.opening.lower() != "random":
                q = args.opening.strip().lower()
                for op in openings:
                    if op["eco"].lower() == q or q in op["name"].lower():
                        chosen = op
                        break
            if chosen is None:
                rng = random.Random(args.seed)
                chosen = rng.choice(openings)
            opening_moves_uci = chosen["moves_uci"]
            opening_name = f"{chosen['eco']} {chosen['name']}"

    today_str = date.today().isoformat()
    ts_tag = datetime.now(timezone.utc).strftime("%H%M%S")
    game_id = f"{today_str}_exh_{ts_tag}_{white_model.id}_vs_{black_model.id}"
    match_rules = leagues_cfg.get("match_rules", {})
    sf_cfg = leagues_cfg.get("stockfish", {})

    broadcaster = LiveTournamentBroadcaster(
        viewer_data_dir=ROOT_DIR / "viewer" / "data",
        date_str=today_str,
        season=season,
        matchday=matchday,
        mode=args.mode,
        daily_budget_usd=match_cap,
        max_match_cost_usd=match_cap,
    )
    broadcaster.register_match(
        game_id=game_id,
        league_id=league.id,
        league_name=f"{league.name} (1v1 · {profile_name})",
        white_id=white_model.id,
        white_name=white_model.name,
        black_id=black_model.id,
        black_name=black_model.name,
        white_elo=white_elo,
        black_elo=black_elo,
    )

    print(
        f"\n⚔️  1v1 Exhibition [{profile_name} | L{league.id} {reasoning_effort}]: "
        f"{white_model.name} ({white_elo:.0f}) vs {black_model.name} ({black_elo:.0f})"
        f"{f' [{opening_name}]' if opening_name else ''} (cap=${match_cap:.2f})",
        flush=True,
    )
    broadcaster.start_background_sync()
    broadcaster.mark_started(game_id)

    try:
        game = play_match(
            game_id=game_id,
            date_str=today_str,
            season=season,
            matchday=matchday,
            league_id=league.id,
            league_name=f"{league.name} (1v1 · {profile_name})",
            white_model=white_model,
            black_model=black_model,
            white_elo=white_elo,
            black_elo=black_elo,
            connector=connector,
            max_plies=int(match_rules.get("max_plies", 160)),
            max_illegal_retries=int(match_rules.get("max_illegal_retries", 0)),
            max_assisted_retries=int(match_rules.get("max_assisted_retries", 2)),
            include_legal_moves_hint=bool(match_rules.get("include_legal_moves_hint", False)),
            request_short_comment=bool(match_rules.get("request_short_comment", False)),
            max_match_cost_usd=match_cap,
            spend_checker=broadcaster.record_spend_and_check,
            on_move=broadcaster.update_move,
            opening_moves_uci=opening_moves_uci,
            opening_name=opening_name,
            reasoning_effort=reasoning_effort,
        )

        if not args.no_stockfish and bool(sf_cfg.get("enabled", True)):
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
            game_id=game_id,
            result=game.result,
            termination=game.termination,
            game_cost_usd=game.total_cost_usd,
            white_acpl=game.white_acpl,
            black_acpl=game.black_acpl,
        )
    finally:
        broadcaster.mark_all_finished()
        broadcaster.stop_background_sync()

    out_dir = ROOT_DIR / "data" / "exhibitions"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{game_id}.pgn").write_text(game.pgn + "\n", encoding="utf-8")
    (out_dir / f"{game_id}.json").write_text(
        json.dumps(game.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(
        f"\n✓ Result: {game.white_name} vs {game.black_name} => {game.result} "
        f"({game.termination}, {game.total_plies} plies, ACPL={game.white_acpl}/{game.black_acpl}, "
        f"illegal={game.white_illegal_attempts}/{game.black_illegal_attempts}, cost=${game.total_cost_usd:.4f})",
        flush=True,
    )
    print(f"Saved: {out_dir / f'{game_id}.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
