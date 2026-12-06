"""Exports tournament state & daily games into viewer/data/site_data.json for the web UI."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.models import LeagueConfig, bayesian_score_rate, compute_league_score
from publishers.seo_export import export_seo_and_agent_artifacts


def export_site_data(
    state: dict[str, Any],
    daily_summary: dict[str, Any],
    leagues: list[LeagueConfig],
    viewer_data_dir: str | Path,
    mode: str = "mock",
) -> Path:
    """Write a unified JSON payload consumed by viewer/index.html."""
    out_dir = Path(viewer_data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    standings_list = list(state["standings"].values())

    leagues_payload = []
    for league in sorted(leagues, key=lambda l: l.id):
        members = [
            s
            for s in standings_list
            if s.get("active", True) and s["league_id"] == league.id
        ]
        for m in members:
            g = int(m.get("games_played", 0))
            pts = float(m.get("season_points", 0.0))
            m["score_rate_pct"] = round((pts / g) * 100.0, 1) if g > 0 else 50.0
            m["bayesian_score_rate_pct"] = round(bayesian_score_rate(pts, g) * 100.0, 1)
            m["league_score"] = compute_league_score(float(m["elo"]), pts, g)
        members.sort(
            key=lambda s: (
                s["league_score"],
                s["elo"],
                s["bayesian_score_rate_pct"],
                s["wins"],
                -s.get("illegal_rate_pct", 0.0),
            ),
            reverse=True,
        )
        leagues_payload.append(
            {
                "id": league.id,
                "name": league.name,
                "short_name": league.short_name,
                "badge": league.badge,
                "promote_count": league.promote_count,
                "relegate_count": league.relegate_count,
                "standings": members,
            }
        )

    # Keep active models AND any retired models that have played at least 1 game
    visible_leaderboard = [
        s for s in standings_list if s.get("active", True) or int(s.get("games_played", 0)) > 0
    ]
    global_leaderboard = sorted(
        visible_leaderboard,
        key=lambda s: (s["elo"], s["total_points"], s["wins"]),
        reverse=True,
    )

    site_data = {
        "site_name": "LLM Chess Battles",
        "domain": "aichessbattles.com",
        "data_mode": mode,
        "last_updated": state.get("last_run_date"),
        "season": state.get("season", 1),
        "matchday": state.get("matchday", 1),
        "daily_cost_usd": daily_summary.get("total_cost_usd", 0.0),
        "matches_played_today": daily_summary.get("matches_played", 0),
        "leagues": leagues_payload,
        "global_leaderboard": global_leaderboard,
        "today_games": daily_summary.get("games", []),
        "promotions_today": daily_summary.get("promotions", []),
        "promotion_log": state.get("promotion_log", [])[-50:],
        "elo_history": state.get("elo_history", [])[-60:],
        "match_archive": state.get("match_archive", [])[-100:],
    }

    target = out_dir / "site_data.json"
    target.write_text(json.dumps(site_data, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also write a JS wrapper (site_data.js) so viewer/index.html works even via file:// without a server!
    js_target = out_dir / "site_data.js"
    js_content = "window.__LLM_CHESS_DATA__ = " + json.dumps(site_data, ensure_ascii=False) + ";\n"
    js_target.write_text(js_content, encoding="utf-8")

    # Regenerate all SEO & AI-agent static artifacts (llms.txt, sitemap.xml, model pages, public JSON APIs)
    viewer_dir = out_dir.parent if out_dir.name == "data" else out_dir
    export_seo_and_agent_artifacts(site_data, viewer_dir)

    return target
