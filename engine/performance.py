"""Incremental free Stockfish performance-rating analyzer across historical tournament games.

Evaluates each unprocessed tournament game with Stockfish (100% free, zero API cost),
estimates a chess performance rating per game per model from move accuracy (Lichess Win%)
and centipawn loss (ACPL), and maintains incremental rolling averages in
`data/stockfish_performance.json` without touching live tournament Elo ratings.
"""

from __future__ import annotations

import json
import math
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import chess
import chess.engine

from engine.analyzer import _score_to_cp, find_stockfish_binary
from engine.config_loader import load_models_config

SCHEMA_VERSION = 1
FORMULA_VERSION = "sf_perf_v1_acc70_acpl30"


def cp_to_win_pct(cp: int | float) -> float:
    """Convert mover-perspective centipawns into Lichess-calibrated Win% (0..100)."""
    clamped = max(-2000.0, min(2000.0, float(cp)))
    return 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * clamped)) - 1.0)


def move_accuracy_from_cp(pov_before: int | float, pov_after: int | float) -> float:
    """Compute single-move accuracy (0..100) from mover-perspective pre/post centipawns."""
    win_before = cp_to_win_pct(pov_before)
    win_after = cp_to_win_pct(pov_after)
    win_loss = max(0.0, win_before - win_after)
    acc = 103.1668 * math.exp(-0.04354 * win_loss) - 3.1669
    return max(0.0, min(100.0, acc))


def estimate_performance_rating(accuracy_pct: float, acpl: float) -> float:
    """Estimate chess Elo performance rating (400..2900) from game Accuracy% and ACPL.

    Uses a 70/30 blend of Lichess Win%-accuracy Elo and classic ACPL-to-Elo decay so
    positions that are already completely decided don't distort ratings as severely as
    raw ACPL alone, while still rewarding precise low-CPL play.
    """
    acc_norm = max(0.0, min(100.0, accuracy_pct)) / 100.0
    elo_from_acc = 400.0 + 2450.0 * (acc_norm ** 2.15)
    elo_from_acpl = max(400.0, min(2900.0, 3000.0 * math.exp(-0.0085 * max(0.0, acpl))))
    blended = 0.70 * elo_from_acc + 0.30 * elo_from_acpl
    return round(max(400.0, min(2900.0, blended)), 1)


def _compute_side_metrics(
    cp_sequence: list[int],
    moves: list[dict[str, Any]],
    side: str,
    model_id: str,
    min_moves_per_side: int,
) -> dict[str, Any]:
    """Compute Stockfish accuracy, ACPL, error counts, and performance rating for one side.

    `cp_sequence` has length `len(moves) + 1`, where `cp_sequence[0]` is the White-perspective
    eval of the initial position and `cp_sequence[i + 1]` is the eval after `moves[i]`.
    """
    cpls: list[int] = []
    accs: list[float] = []
    blunders = 0
    mistakes = 0
    inaccuracies = 0
    best_moves = 0

    for idx, mv in enumerate(moves):
        if mv.get("side") != side:
            continue
        prev_cp = cp_sequence[idx]
        curr_cp = cp_sequence[idx + 1]
        if side == "white":
            pov_before, pov_after = prev_cp, curr_cp
        else:
            pov_before, pov_after = -prev_cp, -curr_cp

        cpl = min(1000, max(0, int(pov_before - pov_after)))
        cpls.append(cpl)
        accs.append(move_accuracy_from_cp(pov_before, pov_after))

        if cpl >= 200:
            blunders += 1
        elif cpl >= 100:
            mistakes += 1
        elif cpl >= 50:
            inaccuracies += 1
        elif cpl <= 10:
            best_moves += 1

    move_count = len(cpls)
    if move_count < min_moves_per_side:
        return {
            "model_id": model_id,
            "moves": move_count,
            "rated": False,
            "skipped_reason": f"fewer_than_{min_moves_per_side}_moves",
            "performance_rating": None,
            "accuracy_pct": None,
            "acpl": None,
            "blunders": blunders,
            "mistakes": mistakes,
            "inaccuracies": inaccuracies,
            "best_moves": best_moves,
        }

    acpl = round(sum(cpls) / move_count, 1)
    accuracy_pct = round(sum(accs) / move_count, 1)
    perf_rating = estimate_performance_rating(accuracy_pct, acpl)

    return {
        "model_id": model_id,
        "moves": move_count,
        "rated": True,
        "skipped_reason": None,
        "performance_rating": perf_rating,
        "accuracy_pct": accuracy_pct,
        "acpl": acpl,
        "blunders": blunders,
        "mistakes": mistakes,
        "inaccuracies": inaccuracies,
        "best_moves": best_moves,
    }


def evaluate_game_dict_with_stockfish(
    game_dict: dict[str, Any],
    stockfish_binary: Optional[str],
    depth: int = 14,
    time_limit_sec: float = 0.10,
    min_moves_per_side: int = 4,
    allow_cached_evals: bool = False,
) -> dict[str, Any]:
    """Analyze a single serialized game dict with Stockfish and return per-side ratings."""
    moves = game_dict.get("moves", []) or []
    white_id = game_dict["white_id"]
    black_id = game_dict["black_id"]
    termination = game_dict.get("termination", "")
    result = game_dict.get("result", "*")

    # Skip empty/void games immediately without launching Stockfish
    if not moves or termination == "void_api_error" or result == "*":
        empty_white = _compute_side_metrics([30], [], "white", white_id, min_moves_per_side)
        empty_black = _compute_side_metrics([30], [], "black", black_id, min_moves_per_side)
        if termination == "void_api_error" or result == "*":
            empty_white["skipped_reason"] = "void_game"
            empty_black["skipped_reason"] = "void_game"
        return {
            "game_id": game_dict["game_id"],
            "date": game_dict.get("date"),
            "season": int(game_dict.get("season", 1)),
            "matchday": int(game_dict.get("matchday", 0)),
            "league_id": int(game_dict.get("league_id", 0)),
            "result": result,
            "termination": termination,
            "total_plies": len(moves),
            "eval_source": "skipped",
            "white": empty_white,
            "black": empty_black,
        }

    # Skip launching Stockfish if neither side has enough moves to be rated
    white_move_cnt = sum(1 for m in moves if m.get("side") == "white")
    black_move_cnt = sum(1 for m in moves if m.get("side") == "black")
    if white_move_cnt < min_moves_per_side and black_move_cnt < min_moves_per_side:
        stub_seq = [30] * (len(moves) + 1)
        return {
            "game_id": game_dict["game_id"],
            "date": game_dict.get("date"),
            "season": int(game_dict.get("season", 1)),
            "matchday": int(game_dict.get("matchday", 0)),
            "league_id": int(game_dict.get("league_id", 0)),
            "result": result,
            "termination": termination,
            "total_plies": len(moves),
            "eval_source": "skipped_short",
            "white": _compute_side_metrics(stub_seq, moves, "white", white_id, min_moves_per_side),
            "black": _compute_side_metrics(stub_seq, moves, "black", black_id, min_moves_per_side),
        }

    cp_sequence: list[int] = []
    eval_source = "stockfish"

    if stockfish_binary:
        limit = chess.engine.Limit(depth=depth, time=time_limit_sec)
        board = chess.Board()
        with chess.engine.SimpleEngine.popen_uci(stockfish_binary) as engine:
            init_info = engine.analyse(board, limit)
            cp_sequence.append(_score_to_cp(init_info["score"]))
            for mv in moves:
                board.push(chess.Move.from_uci(mv["uci"]))
                info = engine.analyse(board, limit)
                cp_sequence.append(_score_to_cp(info["score"]))
    elif allow_cached_evals and all(m.get("eval_cp") is not None for m in moves):
        eval_source = "cached_eval_cp"
        cp_sequence = [30] + [int(m["eval_cp"]) for m in moves]
    else:
        raise RuntimeError(
            "Stockfish binary not found. Install stockfish (e.g. `apt-get install stockfish` "
            "or `brew install stockfish`), pass --stockfish-path, or pass --allow-cached-evals."
        )

    white_metrics = _compute_side_metrics(
        cp_sequence, moves, "white", white_id, min_moves_per_side
    )
    black_metrics = _compute_side_metrics(
        cp_sequence, moves, "black", black_id, min_moves_per_side
    )

    return {
        "game_id": game_dict["game_id"],
        "date": game_dict.get("date"),
        "season": int(game_dict.get("season", 1)),
        "matchday": int(game_dict.get("matchday", 0)),
        "league_id": int(game_dict.get("league_id", 0)),
        "result": result,
        "termination": termination,
        "total_plies": len(moves),
        "eval_source": eval_source,
        "white": white_metrics,
        "black": black_metrics,
    }


def discover_official_games(
    data_dir: str | Path,
    valid_model_ids: Optional[set[str]] = None,
) -> list[dict[str, Any]]:
    """Discover all official tournament game records in chronological matchday order.

    Reads `data/games/*/daily_summary.json` and, when `data/state.json` exists with a
    `match_archive`, strictly matches official `game_id`s from the active tournament so
    leftover mock seed files are never mixed into real Stockfish performance ratings.
    """
    base = Path(data_dir)
    games_dir = base / "games"
    if not games_dir.exists():
        return []

    archive_ids: Optional[set[str]] = None
    state_path = base / "state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        archive = state.get("match_archive") or []
        if archive:
            archive_ids = {row["game_id"] for row in archive if "game_id" in row}

    discovered_by_id: dict[str, dict[str, Any]] = {}
    for summary_path in sorted(games_dir.glob("*/daily_summary.json")):
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for g in summary.get("games", []):
            gid = g.get("game_id")
            if not gid:
                continue
            if archive_ids is not None and gid not in archive_ids:
                continue
            if valid_model_ids is not None:
                if g.get("white_id") not in valid_model_ids or g.get("black_id") not in valid_model_ids:
                    continue
            discovered_by_id[gid] = g

    # Sort deterministically by (season, matchday, date, league_id, game_id)
    return sorted(
        discovered_by_id.values(),
        key=lambda g: (
            int(g.get("season", 1)),
            int(g.get("matchday", 0)),
            str(g.get("date", "")),
            int(g.get("league_id", 0)),
            str(g.get("game_id", "")),
        ),
    )


def _init_empty_store(
    depth: int, time_limit_sec: float, min_moves_per_side: int
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "formula_version": FORMULA_VERSION,
        "stockfish_depth": depth,
        "stockfish_time_limit_sec": time_limit_sec,
        "min_moves_per_side": min_moves_per_side,
        "updated_at": None,
        "last_processed_matchday": 0,
        "total_games_processed": 0,
        "total_games_rated": 0,
        "models": {},
        "processed_games": {},
    }


def _apply_side_rating_incremental(
    models_map: dict[str, dict[str, Any]],
    side_metrics: dict[str, Any],
    game_meta: dict[str, Any],
    roster_lookup: dict[str, dict[str, str]],
) -> None:
    """Incrementally update a model's rolling average using previous (avg, N) + new game."""
    if not side_metrics.get("rated"):
        return

    mid = side_metrics["model_id"]
    info = roster_lookup.get(mid, {"name": mid, "provider": "Unknown"})
    entry = models_map.get(mid)
    if entry is None:
        entry = {
            "id": mid,
            "name": info["name"],
            "provider": info["provider"],
            "games_analyzed": 0,
            "avg_performance_rating": 0.0,
            "avg_accuracy_pct": 0.0,
            "avg_acpl": 0.0,
            "total_moves_analyzed": 0,
            "min_game_rating": None,
            "max_game_rating": None,
            "last_matchday_included": 0,
            "game_ids": [],
        }
        models_map[mid] = entry
    else:
        entry["name"] = info["name"]
        entry["provider"] = info["provider"]

    prev_n = int(entry["games_analyzed"])
    new_n = prev_n + 1

    rating = float(side_metrics["performance_rating"])
    acc = float(side_metrics["accuracy_pct"])
    acpl = float(side_metrics["acpl"])

    # Exact weighted incremental mean update: (old_avg * old_n + new_val) / (old_n + 1)
    prev_rating = float(entry["avg_performance_rating"] or 0.0)
    prev_acc = float(entry["avg_accuracy_pct"] or 0.0)
    prev_acpl = float(entry["avg_acpl"] or 0.0)

    entry["avg_performance_rating"] = round(
        (prev_rating * prev_n + rating) / new_n, 2
    )
    entry["avg_accuracy_pct"] = round(
        (prev_acc * prev_n + acc) / new_n, 2
    )
    entry["avg_acpl"] = round(
        (prev_acpl * prev_n + acpl) / new_n, 2
    )
    entry["games_analyzed"] = new_n
    entry["total_moves_analyzed"] = int(entry["total_moves_analyzed"]) + int(side_metrics["moves"])
    entry["min_game_rating"] = (
        rating if entry["min_game_rating"] is None else min(float(entry["min_game_rating"]), rating)
    )
    entry["max_game_rating"] = (
        rating if entry["max_game_rating"] is None else max(float(entry["max_game_rating"]), rating)
    )
    entry["last_matchday_included"] = max(
        int(entry["last_matchday_included"]), int(game_meta.get("matchday", 0))
    )
    entry["game_ids"].append(game_meta["game_id"])


def run_incremental_stockfish_performance(
    data_dir: str | Path,
    models_config_path: str | Path,
    output_path: Optional[str | Path] = None,
    stockfish_path: Optional[str] = None,
    depth: int = 14,
    time_limit_sec: float = 0.10,
    min_moves_per_side: int = 4,
    workers: int = 2,
    reset: bool = False,
    allow_cached_evals: bool = False,
) -> dict[str, Any]:
    """Run incremental Stockfish performance analysis across all unprocessed tournament games.

    Returns a summary dict containing the updated store plus run counts (`newly_processed`,
    `already_processed`, `total_official_games`). Never modifies `data/state.json`.
    """
    data_path = Path(data_dir)
    out_file = Path(output_path) if output_path else (data_path / "stockfish_performance.json")

    _, model_configs = load_models_config(models_config_path)
    roster_lookup = {
        m.id: {"name": m.name, "provider": m.provider} for m in model_configs
    }
    valid_ids = set(roster_lookup.keys())

    if out_file.exists() and not reset:
        store = json.loads(out_file.read_text(encoding="utf-8"))
    else:
        store = _init_empty_store(depth, time_limit_sec, min_moves_per_side)

    processed_games: dict[str, dict[str, Any]] = store.setdefault("processed_games", {})
    models_map: dict[str, dict[str, Any]] = store.setdefault("models", {})

    official_games = discover_official_games(data_path, valid_model_ids=valid_ids)
    pending_games = [g for g in official_games if g["game_id"] not in processed_games]

    sf_binary = find_stockfish_binary(stockfish_path)
    if pending_games and not sf_binary and not allow_cached_evals:
        raise RuntimeError(
            "Stockfish binary not found and --allow-cached-evals is not set."
        )

    newly_evaluated: list[dict[str, Any]] = []
    if pending_games:
        print(
            f"♟️  Analyzing {len(pending_games)} new game(s) with Stockfish "
            f"(skipping {len(official_games) - len(pending_games)} already processed; "
            f"depth={depth}, time={time_limit_sec}s, workers={workers})...",
            flush=True,
        )

        def _analyze_one(idx_and_game: tuple[int, dict[str, Any]]) -> tuple[int, dict[str, Any]]:
            idx, g = idx_and_game
            res = evaluate_game_dict_with_stockfish(
                game_dict=g,
                stockfish_binary=sf_binary,
                depth=depth,
                time_limit_sec=time_limit_sec,
                min_moves_per_side=min_moves_per_side,
                allow_cached_evals=allow_cached_evals,
            )
            w_r = res["white"]["performance_rating"]
            b_r = res["black"]["performance_rating"]
            print(
                f"  ✓ [R{res['matchday']} L{res['league_id']}] {g['white_name']} ({w_r or 'skip'}) "
                f"vs {g['black_name']} ({b_r or 'skip'}) [{res['total_plies']} ply, {res['eval_source']}]",
                flush=True,
            )
            return idx, res

        indexed_results: list[tuple[int, dict[str, Any]]] = []
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(_analyze_one, (i, g)) for i, g in enumerate(pending_games)]
            for fut in as_completed(futures):
                indexed_results.append(fut.result())

        # Apply in deterministic chronological order
        indexed_results.sort(key=lambda x: x[0])
        newly_evaluated = [r for _, r in indexed_results]

        for game_eval in newly_evaluated:
            gid = game_eval["game_id"]
            processed_games[gid] = game_eval
            _apply_side_rating_incremental(models_map, game_eval["white"], game_eval, roster_lookup)
            _apply_side_rating_incremental(models_map, game_eval["black"], game_eval, roster_lookup)

    # Ensure every roster model appears in `models` even if 0 rated games so far
    for m in model_configs:
        if m.id not in models_map:
            models_map[m.id] = {
                "id": m.id,
                "name": m.name,
                "provider": m.provider,
                "games_analyzed": 0,
                "avg_performance_rating": None,
                "avg_accuracy_pct": None,
                "avg_acpl": None,
                "total_moves_analyzed": 0,
                "min_game_rating": None,
                "max_game_rating": None,
                "last_matchday_included": 0,
                "game_ids": [],
            }
        else:
            models_map[m.id]["name"] = m.name
            models_map[m.id]["provider"] = m.provider

    rated_game_count = sum(
        1
        for g in processed_games.values()
        if g["white"].get("rated") or g["black"].get("rated")
    )
    max_md = max((int(g.get("matchday", 0)) for g in processed_games.values()), default=0)

    store["schema_version"] = SCHEMA_VERSION
    store["formula_version"] = FORMULA_VERSION
    store["stockfish_depth"] = depth
    store["stockfish_time_limit_sec"] = time_limit_sec
    store["min_moves_per_side"] = min_moves_per_side
    store["updated_at"] = datetime.now(timezone.utc).isoformat()
    store["last_processed_matchday"] = max_md
    store["total_games_processed"] = len(processed_games)
    store["total_games_rated"] = rated_game_count

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        json.dumps(store, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    return {
        "output_path": str(out_file),
        "total_official_games": len(official_games),
        "already_processed": len(official_games) - len(pending_games),
        "newly_processed": len(newly_evaluated),
        "last_processed_matchday": max_md,
        "store": store,
    }


def format_performance_table_markdown(store: dict[str, Any]) -> str:
    """Format a clean Markdown leaderboard table of model average performance ratings."""
    models = list(store.get("models", {}).values())
    models.sort(
        key=lambda m: (
            m["games_analyzed"] > 0,
            m["avg_performance_rating"] if m["avg_performance_rating"] is not None else -1.0,
        ),
        reverse=True,
    )

    lines = [
        f"### Stockfish Performance Ratings (through Round {store.get('last_processed_matchday', 0)})",
        f"- **Formula:** `{store.get('formula_version')}` | **Depth:** `{store.get('stockfish_depth')}` | **Processed:** `{store.get('total_games_processed')}` games (`{store.get('total_games_rated')}` rated) | **API Cost:** `$0.00`",
        "",
        "| Rank | Model | Provider | Games | Avg Perf Rating | Avg Accuracy | Avg ACPL | Range (Min–Max) |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ]

    for idx, m in enumerate(models, start=1):
        if m["games_analyzed"] and m["avg_performance_rating"] is not None:
            rating_str = f"**{m['avg_performance_rating']:.1f}**"
            acc_str = f"{m['avg_accuracy_pct']:.1f}%"
            acpl_str = f"{m['avg_acpl']:.1f}"
            rng_str = f"{m['min_game_rating']:.0f}–{m['max_game_rating']:.0f}"
        else:
            rating_str = "—"
            acc_str = "—"
            acpl_str = "—"
            rng_str = "—"
        lines.append(
            f"| {idx} | {m['name']} | {m['provider']} | {m['games_analyzed']} | "
            f"{rating_str} | {acc_str} | {acpl_str} | {rng_str} |"
        )

    return "\n".join(lines)
