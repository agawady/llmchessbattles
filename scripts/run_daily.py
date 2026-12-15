#!/usr/bin/env python3
"""Main entry point to run a daily LLM Chess Battles tournament."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.config_loader import list_profiles, load_profile, merge_model_overrides
from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import OpenRouterConnector, load_model_overrides
from engine.tournament import TournamentManager
from publishers.gdrive_publisher import GoogleDrivePublisher
from publishers.gsheets_publisher import GoogleSheetsPublisher
from publishers.static_export import export_site_data


def load_dotenv(env_path: Path) -> None:
    """Minimal .env loader (no external dependency required)."""
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def build_connector(
    mode: str,
    gateway_cfg: dict,
    seed: int | None,
    model_overrides: dict | None = None,
):
    if mode == "mock":
        return MockChessConnector(seed=seed)
    if mode == "openrouter":
        conn = OpenRouterConnector(
            base_url=gateway_cfg.get(
                "base_url", "https://openrouter.ai/api/v1/chat/completions"
            ),
            timeout_seconds=int(gateway_cfg.get("timeout_seconds", 60)),
            max_output_tokens=int(gateway_cfg.get("max_output_tokens", 4096)),
            temperature=float(gateway_cfg.get("temperature", 0.0)),
            model_overrides=model_overrides,
        )
        if conn.gemini_api_key:
            print("⚡ Direct Gemini API routing enabled for Google models (auto-fallback: OpenRouter)", flush=True)
        return conn
    raise ValueError(f"Unknown mode '{mode}'. Use 'mock' or 'openrouter'.")


def print_summary(result: dict) -> None:
    daily = result["daily_summary"]
    state = result["state"]
    print(f"\n=== LLM Chess Battles | Date: {daily['date']} | Season {daily['season']} | Day {daily['matchday']} ===")
    print(f"Matches played: {daily['matches_played']} | Total API Cost: ${daily['total_cost_usd']:.4f}")
    print("-" * 88)
    for g in daily["games"]:
        print(
            f"[L{g['league_id']}] {g['white_name']:20s} vs {g['black_name']:20s} "
            f"=> {g['result']:7s} ({g['termination']}, {g['total_plies']} plies)"
        )
    if daily["promotions"]:
        print("\nPromotions / Relegations:")
        for p in daily["promotions"]:
            arrow = "⬆️" if p["direction"] == "promoted" else "⬇️"
            print(f"  {arrow} {p['model_name']}: L{p['from_league']} -> L{p['to_league']} ({p['reason']})")

    top5 = sorted(
        state["standings"].values(),
        key=lambda s: (s["elo"], s["total_points"]),
        reverse=True,
    )[:5]
    print("\nTop 5 Global Elo:")
    for idx, st in enumerate(top5, start=1):
        print(
            f"  #{idx} {st['name']:20s} | L{st['league_id']} | Elo {st['elo']:6.1f} | "
            f"{st['wins']}W-{st['draws']}D-{st['losses']}L | Illegal: {st['illegal_rate_pct']}%"
        )

    diag = result.get("diagnostics")
    if diag and isinstance(diag, dict):
        tot = diag.get("totals", {})
        print("\n=== Round Struggle Diagnostics ===")
        print(
            f"Moves: {tot.get('total_moves', 0)} | Illegals: {tot.get('total_illegal_attempts', 0)} "
            f"(in-check: {tot.get('total_illegal_in_check', 0)}) | Assisted recoveries: {tot.get('total_assisted_recoveries', 0)} "
            f"| Fallbacks: {tot.get('total_random_fallbacks', 0)}"
        )
        print(
            f"API errs: {tot.get('total_api_errors', 0)} | Cascade events: {tot.get('total_cascade_events', 0)} "
            f"(empty-content: {tot.get('total_empty_content_events', 0)}) | Non-JSON: {tot.get('total_non_json_parses', 0)}"
        )
        print(
            f"Slow (>=20s): {tot.get('total_slow_moves', 0)} | Expensive (>=$0.08): {tot.get('total_expensive_moves', 0)} "
            f"| Blunders (>=300cp): {tot.get('total_blunders', 0)} | Throws: {tot.get('total_throws', 0)}"
        )
        if result.get("diagnostics_report_path"):
            print(f"Full report: {result['diagnostics_report_path']}")


def main() -> int:
    load_dotenv(ROOT_DIR / ".env")

    parser = argparse.ArgumentParser(description="Run LLM Chess Battles daily tournament.")
    parser.add_argument(
        "--mode",
        choices=["mock", "openrouter"],
        default=os.getenv("LLM_MODE", "mock"),
        help="LLM backend mode: 'mock' ($0 local test) or 'openrouter' (live API).",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Override match date (YYYY-MM-DD). Defaults to today.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=1,
        help="Number of consecutive matchdays to simulate (useful in mock mode).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible pairing / mock runs.",
    )
    parser.add_argument(
        "--budget",
        type=float,
        default=None,
        help="Max daily API budget in USD (<= 0 disables total round cap; overrides profile / env budget).",
    )
    parser.add_argument(
        "--match-cap",
        type=float,
        default=None,
        help="Max per-game API cost cap in USD (overrides profile budget).",
    )
    parser.add_argument(
        "--profile",
        default=os.getenv("TOURNAMENT_PROFILE", "smart_l1"),
        help=(
            "Tournament reasoning/cost profile name from config/profiles/ "
            "(e.g. smart_l1, medium_l1, budget_low) or path to a custom JSON profile."
        ),
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="List all available profiles discovered in config/profiles/ and exit.",
    )
    parser.add_argument(
        "--no-stockfish",
        action="store_true",
        help="Skip optional local Stockfish post-match evaluation.",
    )
    parser.add_argument(
        "--publish-google",
        action="store_true",
        help="Upload results to Google Drive and Google Sheets if credentials are configured.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset tournament state before running (fresh Season 1).",
    )
    args = parser.parse_args()

    if args.list_profiles:
        print("Available tournament profiles (config/profiles/):")
        for name in list_profiles():
            prof = load_profile(name)
            est = prof.get("estimated_cost_per_round_usd", "?")
            print(f"  - {name:14s} | ~${est}/round | {prof.get('label', name)}")
        return 0

    data_dir = ROOT_DIR / "data"
    viewer_data_dir = ROOT_DIR / "viewer" / "data"

    if args.reset and (data_dir / "state.json").exists():
        (data_dir / "state.json").unlink()

    models_path = ROOT_DIR / "config" / "models.json"
    leagues_path = ROOT_DIR / "config" / "leagues.json"

    import json
    gateway_cfg = dict(json.loads(models_path.read_text(encoding="utf-8")).get("gateway", {}))

    profile_cfg = load_profile(args.profile) if args.profile else {}
    profile_name = str(profile_cfg.get("name") or args.profile or "default")
    if profile_cfg:
        gateway_cfg.update(profile_cfg.get("gateway", {}))
        print(
            f"🎛️  Profile: {profile_name} — {profile_cfg.get('label', profile_name)} "
            f"(est ~${profile_cfg.get('estimated_cost_per_round_usd', '?')}/round)",
            flush=True,
        )

    base_overrides = load_model_overrides(ROOT_DIR / "config" / "model_overrides.json")
    merged_overrides = merge_model_overrides(base_overrides, profile_cfg.get("model_overrides"))

    profile_budget = profile_cfg.get("budget", {})
    if args.budget is not None:
        eff_daily_budget = float(args.budget) if float(args.budget) > 0 else 0.0
    elif "max_daily_budget_usd" in profile_budget:
        raw_daily = profile_budget["max_daily_budget_usd"]
        eff_daily_budget = 0.0 if raw_daily is None or float(raw_daily) <= 0 else float(raw_daily)
    else:
        env_daily = os.getenv("MAX_DAILY_BUDGET_USD", "10.0").strip().lower()
        eff_daily_budget = 0.0 if env_daily in ("", "0", "none", "null", "unlimited") else float(env_daily)

    if args.match_cap is not None:
        eff_match_cap = float(args.match_cap)
    elif "max_match_cost_usd" in profile_budget:
        eff_match_cap = float(profile_budget["max_match_cost_usd"])
    else:
        eff_match_cap = None
    league_effort_overrides = {
        int(k): str(v) for k, v in (profile_cfg.get("league_reasoning_effort") or {}).items()
    }

    connector = build_connector(args.mode, gateway_cfg, args.seed, model_overrides=merged_overrides)

    manager = TournamentManager(
        models_config_path=models_path,
        leagues_config_path=leagues_path,
        data_dir=data_dir,
        connector=connector,
        seed=args.seed,
        viewer_data_dir=viewer_data_dir,
        mode=args.mode,
    )

    start_date = (
        date.fromisoformat(args.date)
        if args.date
        else date.today() - timedelta(days=max(0, args.days - 1))
    )

    last_result = None
    for offset in range(args.days):
        current_date = (start_date + timedelta(days=offset)).isoformat()
        last_result = manager.run_daily(
            run_date=current_date,
            max_budget_usd=eff_daily_budget,
            enable_stockfish=not args.no_stockfish,
            max_match_cost_usd=eff_match_cap,
            league_reasoning_overrides=league_effort_overrides or None,
            profile_name=profile_name,
        )
        print_summary(last_result)

        site_data_path = export_site_data(
            state=last_result["state"],
            daily_summary=last_result["daily_summary"],
            leagues=manager.leagues,
            viewer_data_dir=viewer_data_dir,
            mode=args.mode,
        )

        if args.publish_google:
            drive_res = GoogleDrivePublisher().publish_day(
                date_str=current_date,
                day_games_dir=data_dir / "games" / current_date,
                site_data_path=site_data_path,
            )
            sheets_res = GoogleSheetsPublisher().publish(
                state=last_result["state"],
                daily_summary=last_result["daily_summary"],
            )
            print(f"Google Drive: {drive_res['status']} | Google Sheets: {sheets_res['status']}")

    print(f"\nViewer data exported to: {viewer_data_dir / 'site_data.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
