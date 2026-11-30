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

from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import OpenRouterConnector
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


def build_connector(mode: str, gateway_cfg: dict, seed: int | None):
    if mode == "mock":
        return MockChessConnector(seed=seed)
    if mode == "openrouter":
        return OpenRouterConnector(
            base_url=gateway_cfg.get(
                "base_url", "https://openrouter.ai/api/v1/chat/completions"
            ),
            timeout_seconds=int(gateway_cfg.get("timeout_seconds", 45)),
            max_output_tokens=int(gateway_cfg.get("max_output_tokens", 64)),
            temperature=float(gateway_cfg.get("temperature", 0.2)),
        )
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
        default=float(os.getenv("MAX_DAILY_BUDGET_USD", "3.0")),
        help="Max daily API budget in USD.",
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

    data_dir = ROOT_DIR / "data"
    viewer_data_dir = ROOT_DIR / "viewer" / "data"

    if args.reset and (data_dir / "state.json").exists():
        (data_dir / "state.json").unlink()

    models_path = ROOT_DIR / "config" / "models.json"
    leagues_path = ROOT_DIR / "config" / "leagues.json"

    import json
    gateway_cfg = json.loads(models_path.read_text(encoding="utf-8")).get("gateway", {})
    connector = build_connector(args.mode, gateway_cfg, args.seed)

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
            max_budget_usd=args.budget,
            enable_stockfish=not args.no_stockfish,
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
