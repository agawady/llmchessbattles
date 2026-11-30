#!/usr/bin/env python3
"""Run incremental free Stockfish performance-rating analysis over tournament history.

Examples:
    python scripts/run_stockfish_performance.py
    python scripts/run_stockfish_performance.py --depth 14 --workers 2
    python scripts/run_stockfish_performance.py --reset
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from engine.performance import (
    format_performance_table_markdown,
    run_incremental_stockfish_performance,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compute incremental free Stockfish performance ratings per model."
    )
    parser.add_argument(
        "--data-dir",
        default=str(ROOT_DIR / "data"),
        help="Path to tournament data directory (default: data/).",
    )
    parser.add_argument(
        "--models-config",
        default=str(ROOT_DIR / "config" / "models.json"),
        help="Path to models.json config.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output JSON path (default: data/stockfish_performance.json).",
    )
    parser.add_argument(
        "--stockfish-path",
        default=None,
        help="Optional explicit path to the Stockfish binary.",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=14,
        help="Stockfish search depth per ply (default: 14).",
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=0.10,
        help="Stockfish max seconds per ply (default: 0.10).",
    )
    parser.add_argument(
        "--min-moves",
        type=int,
        default=4,
        help="Minimum own moves played by a side to rate that game (default: 4).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        help="Parallel Stockfish engine processes (default: 2).",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Recompute all games from scratch instead of incremental update.",
    )
    parser.add_argument(
        "--allow-cached-evals",
        action="store_true",
        help="Fallback to existing per-move eval_cp if Stockfish binary is unavailable.",
    )
    parser.add_argument(
        "--summary-file",
        default=os.getenv("GITHUB_STEP_SUMMARY", ""),
        help="Optional Markdown file to append the ranked summary table (e.g. GITHUB_STEP_SUMMARY).",
    )
    args = parser.parse_args()

    res = run_incremental_stockfish_performance(
        data_dir=args.data_dir,
        models_config_path=args.models_config,
        output_path=args.output,
        stockfish_path=args.stockfish_path,
        depth=args.depth,
        time_limit_sec=args.time_limit,
        min_moves_per_side=args.min_moves,
        workers=args.workers,
        reset=args.reset,
        allow_cached_evals=args.allow_cached_evals,
    )

    store = res["store"]
    md = format_performance_table_markdown(store)

    print(
        f"\n✅ Stockfish Performance Job Complete ($0.00 API cost)\n"
        f"   Official games found : {res['total_official_games']}\n"
        f"   Already processed    : {res['already_processed']} (skipped)\n"
        f"   Newly analyzed       : {res['newly_processed']}\n"
        f"   Processed through    : Round {res['last_processed_matchday']}\n"
        f"   Saved to             : {res['output_path']}\n"
    )
    print(md)

    if args.summary_file:
        summary_path = Path(args.summary_file)
        with summary_path.open("a", encoding="utf-8") as fh:
            fh.write(md + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
