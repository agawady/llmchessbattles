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

from engine.arbiter import parse_move, play_match
from engine.connectors.base import BaseLLMConnector
from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import extract_move_and_comment
from engine.models import ModelConfig, MoveResponse
from engine.tournament import TournamentManager, calculate_elo
from publishers.static_export import export_site_data


class FlakyThenRescuedConnector(BaseLLMConnector):
    """Fails twice with illegal moves, then picks from the shuffled legal moves list."""

    def __init__(self) -> None:
        self.calls = 0
        self.saw_legal_list = False

    def request_move(
        self,
        model,
        fen,
        side_to_move,
        move_history_san,
        legal_moves_uci=None,
        retry_error=None,
        request_comment=False,
    ) -> MoveResponse:
        self.calls += 1
        if legal_moves_uci is None:
            return MoveResponse(raw_text='{"move":"a1h8"}', move_str="a1h8")
        self.saw_legal_list = True
        return MoveResponse(raw_text=f'{{"move":"{legal_moves_uci[0]}"}}', move_str=legal_moves_uci[0])


class AlwaysApiErrorConnector(BaseLLMConnector):
    """Simulates a persistent upstream provider outage."""

    def request_move(
        self,
        model,
        fen,
        side_to_move,
        move_history_san,
        legal_moves_uci=None,
        retry_error=None,
        request_comment=False,
    ) -> MoveResponse:
        raise RuntimeError("OpenRouter HTTP 503: upstream unavailable")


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

    def test_shuffled_legal_moves_rescue_prevents_early_forfeit(self) -> None:
        conn = FlakyThenRescuedConnector()
        m1 = ModelConfig(id="w", name="White", provider="Test", openrouter_id="test/w", initial_league=1)
        m2 = ModelConfig(id="b", name="Black", provider="Test", openrouter_id="test/b", initial_league=1)
        game = play_match(
            game_id="test_rescue",
            date_str="2026-11-30",
            season=1,
            matchday=2,
            league_id=1,
            league_name="Grandmaster League",
            white_model=m1,
            black_model=m2,
            white_elo=1500.0,
            black_elo=1500.0,
            connector=conn,
            max_plies=4,
            max_illegal_retries=2,
            max_assisted_retries=2,
        )
        self.assertTrue(conn.saw_legal_list)
        self.assertEqual(game.total_plies, 4)
        self.assertNotEqual(game.termination, "forfeit_illegal_move")
        # White made 2 moves * 3 pure attempts failed before rescue = 6 illegal attempts counted
        self.assertEqual(game.white_illegal_attempts, 6)
        self.assertEqual(game.black_illegal_attempts, 6)

    def test_persistent_api_error_is_void_no_elo_penalty(self) -> None:
        conn = AlwaysApiErrorConnector()
        m1 = ModelConfig(id="w", name="White", provider="Test", openrouter_id="test/w", initial_league=1)
        m2 = ModelConfig(id="b", name="Black", provider="Test", openrouter_id="test/b", initial_league=1)
        game = play_match(
            game_id="test_void",
            date_str="2026-11-30",
            season=1,
            matchday=4,
            league_id=1,
            league_name="Grandmaster League",
            white_model=m1,
            black_model=m2,
            white_elo=1600.0,
            black_elo=1580.0,
            connector=conn,
            max_plies=10,
            max_illegal_retries=1,
            max_assisted_retries=1,
        )
        self.assertEqual(game.result, "*")
        self.assertEqual(game.termination, "void_api_error")
        self.assertEqual(game.total_plies, 0)

        # TournamentManager must skip Elo and W/D/L changes for voided games
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mgr = TournamentManager(
                models_config_path=ROOT / "config" / "models.json",
                leagues_config_path=ROOT / "config" / "leagues.json",
                data_dir=tmp_path / "data",
                connector=conn,
                seed=11,
            )
            initial_elos = {m.id: m.initial_elo for m in mgr.model_configs}
            res = mgr.run_daily(run_date="2026-12-01", enable_stockfish=False, parallel_workers=2)
            for g in res["games"]:
                self.assertEqual(g.result, "*")
                self.assertEqual(g.termination, "void_api_error")
                self.assertEqual(g.white_elo_after, g.white_elo_before)
                self.assertEqual(g.black_elo_after, g.black_elo_before)
            for mid, st in res["state"]["standings"].items():
                self.assertEqual(st["elo"], initial_elos[mid])
                self.assertEqual(st["games_played"], 0)
                self.assertEqual(st["forfeits"], 0)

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
