"""Google Sheets publisher for auto-updating live standings, matches, and Elo charts."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional


def _load_service_account_info(service_account_env: str) -> dict:
    raw = service_account_env.strip()
    if raw.startswith("{"):
        return json.loads(raw)
    return json.loads(Path(raw).read_text(encoding="utf-8"))


class GoogleSheetsPublisher:
    """Publishes daily standings, match results, Elo history, and promotions to Google Sheets."""

    def __init__(
        self,
        spreadsheet_id: Optional[str] = None,
        service_account_json: Optional[str] = None,
    ) -> None:
        self.spreadsheet_id = spreadsheet_id or os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID", "")
        self.service_account_json = service_account_json or os.getenv(
            "GOOGLE_SERVICE_ACCOUNT_JSON", ""
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.spreadsheet_id and self.service_account_json)

    def _open_spreadsheet(self):
        import gspread
        from google.oauth2 import service_account

        info = _load_service_account_info(self.service_account_json)
        creds = service_account.Credentials.from_service_account_info(
            info,
            scopes=[
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive",
            ],
        )
        client = gspread.authorize(creds)
        return client.open_by_key(self.spreadsheet_id)

    def _upsert_sheet(self, spreadsheet, title: str, rows: list[list[Any]]) -> None:
        try:
            ws = spreadsheet.worksheet(title)
            ws.clear()
        except Exception:
            ws = spreadsheet.add_worksheet(title=title, rows=max(100, len(rows) + 10), cols=15)
        if rows:
            ws.update(range_name="A1", values=rows)

    def publish(self, state: dict[str, Any], daily_summary: dict[str, Any]) -> dict[str, Any]:
        """Sync standings, daily matches, Elo history, and promotions to Google Sheets."""
        if not self.is_configured:
            return {"status": "skipped", "reason": "Google Sheets env vars not set"}

        sheet = self._open_spreadsheet()

        # 1. Global Leaderboard tab
        standings = sorted(
            state["standings"].values(),
            key=lambda s: (s["elo"], s["total_points"], s["wins"]),
            reverse=True,
        )
        lb_rows = [
            [
                "Rank",
                "Model",
                "Provider",
                "League",
                "Elo",
                "Season Pts",
                "Played",
                "W",
                "D",
                "L",
                "Illegal %",
                "Avg ACPL",
                "Trend",
            ]
        ]
        for idx, st in enumerate(standings, start=1):
            lb_rows.append(
                [
                    idx,
                    st["name"],
                    st["provider"],
                    f"L{st['league_id']}",
                    st["elo"],
                    st["season_points"],
                    st["games_played"],
                    st["wins"],
                    st["draws"],
                    st["losses"],
                    st.get("illegal_rate_pct", 0.0),
                    st.get("avg_acpl") if st.get("avg_acpl") is not None else "-",
                    st.get("trend", "same"),
                ]
            )
        self._upsert_sheet(sheet, "Leaderboard", lb_rows)

        # 2. Daily Matches tab
        match_rows = [
            [
                "Date",
                "League",
                "White",
                "Black",
                "Result",
                "Termination",
                "Plies",
                "White ACPL",
                "Black ACPL",
                "Cost (USD)",
                "Game ID",
            ]
        ]
        for g in daily_summary.get("games", []):
            match_rows.append(
                [
                    g["date"],
                    g["league_name"],
                    g["white_name"],
                    g["black_name"],
                    g["result"],
                    g["termination"],
                    g["total_plies"],
                    g.get("white_acpl") if g.get("white_acpl") is not None else "-",
                    g.get("black_acpl") if g.get("black_acpl") is not None else "-",
                    g["total_cost_usd"],
                    g["game_id"],
                ]
            )
        self._upsert_sheet(sheet, "Daily_Matches", match_rows)

        # 3. Elo History tab (perfect for Google Sheets Line Chart -> Google Sites embed)
        elo_history = state.get("elo_history", [])
        model_ids = [s["id"] for s in standings]
        model_names = [s["name"] for s in standings]
        elo_rows = [["Date"] + model_names]
        for entry in elo_history:
            ratings = entry.get("ratings", {})
            elo_rows.append([entry["date"]] + [ratings.get(mid, "") for mid in model_ids])
        self._upsert_sheet(sheet, "Elo_History", elo_rows)

        # 4. Promotion Log tab
        promo_rows = [["Date", "Season", "Matchday", "Model", "Direction", "From", "To", "Reason"]]
        for p in state.get("promotion_log", []):
            promo_rows.append(
                [
                    p["date"],
                    p["season"],
                    p["matchday"],
                    p["model_name"],
                    p["direction"],
                    f"L{p['from_league']}",
                    f"L{p['to_league']}",
                    p["reason"],
                ]
            )
        self._upsert_sheet(sheet, "Promotion_Log", promo_rows)

        return {"status": "updated", "tabs": ["Leaderboard", "Daily_Matches", "Elo_History", "Promotion_Log"]}
