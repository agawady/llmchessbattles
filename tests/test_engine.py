"""Unit and integration tests for LLM Chess Battles."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import chess

from engine.arbiter import parse_move
from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import extract_move_and_comment
from engine.tournament import TournamentManager, calculate_elo
from publishers.static_export import export_site_data


class TestLLMChessBattles(unittest.TestCase):
    def test_extract_move_and_comment(self) -> None:
        self.assertEqual(extract_move_and_comment('{"move":"e2e4"}'), ("e2e4", ""))
        self.assertEqual(
            extract_move_and_comment('```json\n{"move": "g1f3", "comment": "Develop knight"}\n```'),
            ("g1f3", "Develop knight"),
        )
        self.assertEqual(extract_move_and_comment("I think e2e4 is strongest."), ("e2e4", ""))
        self.assertEqual(extract_move_and_comment("Best move: Nf3"), ("Nf3", ""))

    def test_parse_move_uci_and_san(self) -> None:
        board = chess.Board()
        self.assertEqual(parse_move(board, "e2e4"), chess.Move.from_uci("e2e4"))
        self.assertEqual(parse_move(board, "Nf3"), chess.Move.from_uci("g1f3"))
        self.assertIsNone(parse_move(board, "a1h8"))

    def test_calculate_elo(self) -> None:
        w, b = calculate_elo(1500.0, 1500.0, "1-0", k_factor=32.0)
        self.assertEqual((w, b), (1516.0, 1484.0))
        w2, b2 = calculate_elo(1500.0, 1500.0, "1/2-1/2", k_factor=32.0)
        self.assertEqual((w2, b2), (1500.0, 1500.0))

    def test_full_three_day_tournament_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            connector = MockChessConnector(seed=7)
            mgr = TournamentManager(
                models_config_path=ROOT / "config" / "models.json",
                leagues_config_path=ROOT / "config" / "leagues.json",
                data_dir=tmp_path / "data",
                connector=connector,
                seed=7,
            )

            dates = ["2026-12-01", "2026-12-02", "2026-12-03"]
            last = None
            for d in dates:
                last = mgr.run_daily(run_date=d, enable_stockfish=False)
                self.assertEqual(last["daily_summary"]["matches_played"], 10)
                day_dir = tmp_path / "data" / "games" / d
                self.assertEqual(len(list(day_dir.glob("*.pgn"))), 10)
                self.assertEqual(len(list(day_dir.glob("*_vs_*.json"))), 10)

            assert last is not None
            state = last["state"]
            self.assertEqual(len(state["elo_history"]), 3)
            # League sizes must stay 6, 6, 8 after promotions/relegations
            counts = {1: 0, 2: 0, 3: 0}
            for st in state["standings"].values():
                counts[st["league_id"]] += 1
            self.assertEqual(counts, {1: 6, 2: 6, 3: 8})
            self.assertGreaterEqual(len(state["promotion_log"]), 4)

            exported = export_site_data(
                state=state,
                daily_summary=last["daily_summary"],
                leagues=mgr.leagues,
                viewer_data_dir=tmp_path / "viewer_data",
            )
            payload = json.loads(exported.read_text(encoding="utf-8"))
            self.assertEqual(len(payload["global_leaderboard"]), 20)
            self.assertEqual(len(payload["today_games"]), 10)
            self.assertTrue((tmp_path / "viewer_data" / "site_data.js").exists())


if __name__ == "__main__":
    unittest.main()
