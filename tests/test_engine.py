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

from engine.analyzer import _score_to_cp, adjudicate_move_limit_game
from engine.arbiter import parse_move, play_match
from engine.config_loader import list_profiles, load_profile, merge_model_overrides
from engine.connectors.base import BaseLLMConnector
from engine.connectors.mock import MockChessConnector
from engine.connectors.openrouter import OpenRouterConnector, extract_move_and_comment, load_model_overrides
from engine.models import ModelConfig, ModelStanding, MoveResponse, compute_league_score
from engine.performance import (
    estimate_performance_rating,
    run_incremental_stockfish_performance,
)
from engine.tournament import TournamentManager, calculate_elo, effective_k_factor, sort_standings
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

        # Asymmetric provisional K-factor: win starts at K=200 (+100), loss starts at K=360 (-180), both settle to K=20 after 15 rounds
        k0_win = effective_k_factor(0, k_initial=200.0, k_min=20.0, k_decay_rate=0.28, k_provisional_games=15)
        k0_loss = effective_k_factor(0, k_initial=360.0, k_min=20.0, k_decay_rate=0.28, k_provisional_games=15)
        k15_loss = effective_k_factor(15, k_initial=360.0, k_min=20.0, k_decay_rate=0.28, k_provisional_games=15)
        self.assertEqual(k0_win, 200.0)
        self.assertEqual(k0_loss, 360.0)
        self.assertEqual(k15_loss, 20.0)
        w3, b3 = calculate_elo(1600.0, 1600.0, "1-0", white_k=k0_win, black_k=k0_win, white_k_loss=k0_loss, black_k_loss=k0_loss)
        self.assertEqual((w3, b3), (1700.0, 1420.0))

        # Newcomer (0 games) vs Veteran (20 games) at equal 1600 Elo:
        # Newcomer gets full provisional multiplier (+100 win / -180 loss); veteran gets normal K=20 (±10)
        vet_k = effective_k_factor(20, k_initial=200.0, k_min=20.0, k_decay_rate=0.28, k_provisional_games=15)
        vet_k_loss = effective_k_factor(20, k_initial=360.0, k_min=20.0, k_decay_rate=0.28, k_provisional_games=15)
        self.assertEqual((vet_k, vet_k_loss), (20.0, 20.0))
        # Newcomer beats veteran -> newcomer +100, veteran -10
        nw_win, vet_loss = calculate_elo(1600.0, 1600.0, "1-0", white_k=k0_win, black_k=vet_k, white_k_loss=k0_loss, black_k_loss=vet_k_loss)
        self.assertEqual((nw_win, vet_loss), (1700.0, 1590.0))
        # Newcomer loses to veteran -> newcomer -180, veteran +10
        nw_loss, vet_win = calculate_elo(1600.0, 1600.0, "0-1", white_k=k0_win, black_k=vet_k, white_k_loss=k0_loss, black_k_loss=vet_k_loss)
        self.assertEqual((nw_loss, vet_win), (1420.0, 1610.0))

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

    def test_immediate_legal_moves_list_on_first_invalid_move(self) -> None:
        leagues_cfg = json.loads((ROOT / "config" / "leagues.json").read_text(encoding="utf-8"))
        self.assertEqual(leagues_cfg["match_rules"]["max_illegal_retries"], 0)
        self.assertEqual(leagues_cfg["match_rules"]["max_assisted_retries"], 2)

        conn = FlakyThenRescuedConnector()
        m1 = ModelConfig(id="w", name="White", provider="Test", openrouter_id="test/w", initial_league=1)
        m2 = ModelConfig(id="b", name="Black", provider="Test", openrouter_id="test/b", initial_league=1)
        game = play_match(
            game_id="test_immediate_list",
            date_str="2026-12-01",
            season=1,
            matchday=5,
            league_id=1,
            league_name="Grandmaster League",
            white_model=m1,
            black_model=m2,
            white_elo=1500.0,
            black_elo=1500.0,
            connector=conn,
            max_plies=4,
            max_illegal_retries=0,
            max_assisted_retries=2,
        )
        self.assertTrue(conn.saw_legal_list)
        self.assertEqual(game.total_plies, 4)
        # Only 1 illegal attempt per move before immediate legal-list rescue (2 moves * 1 = 2)
        self.assertEqual(game.white_illegal_attempts, 2)
        self.assertEqual(game.black_illegal_attempts, 2)
        self.assertEqual(conn.calls, 8)  # 4 plies * (1 invalid + 1 immediate list rescue)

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
                self.assertEqual(last["daily_summary"]["matches_played"], 12)
                day_dir = tmp_path / "data" / "games" / d
                self.assertEqual(len(list(day_dir.glob("*.pgn"))), 12)
                self.assertEqual(len(list(day_dir.glob("*_vs_*.json"))), 12)

            assert last is not None
            state = last["state"]
            self.assertEqual(len(state["elo_history"]), 3)
            # Active league sizes must stay 8, 8, 8 after promotions/relegations; retired models never paired
            counts = {1: 0, 2: 0, 3: 0}
            retired_ids = []
            for st in state["standings"].values():
                if st.get("active", True):
                    counts[st["league_id"]] += 1
                else:
                    retired_ids.append(st["id"])
                    self.assertEqual(st["games_played"], 0)
            self.assertEqual(counts, {1: 8, 2: 8, 3: 8})
            self.assertEqual(set(retired_ids), {"grok-4-7", "command-a-plus", "qwen-4-max", "qwen-3-7-flash", "llama-4-scout"})
            self.assertGreaterEqual(len(state["promotion_log"]), 4)

            # Simulate a retired model with prior games/Elo — must stay on global leaderboard with frozen Elo!
            state["standings"]["qwen-4-max"]["games_played"] = 4
            state["standings"]["qwen-4-max"]["elo"] = 1410.7

            exported = export_site_data(
                state=state,
                daily_summary=last["daily_summary"],
                leagues=mgr.leagues,
                viewer_data_dir=tmp_path / "viewer_data",
            )
            payload = json.loads(exported.read_text(encoding="utf-8"))
            self.assertEqual(len(payload["global_leaderboard"]), 25)  # 24 active + 1 retired with games
            self.assertEqual(sum(len(lg["standings"]) for lg in payload["leagues"]), 24)
            self.assertEqual(len(payload["today_games"]), 12)
            self.assertIn("avg_time_per_move_sec", payload["global_leaderboard"][0])
            self.assertTrue((tmp_path / "viewer_data" / "site_data.js").exists())

    def test_incremental_stockfish_performance_matches_full_recompute(self) -> None:
        # Sanity-check rating monotonicity
        self.assertGreater(
            estimate_performance_rating(92.0, 25.0),
            estimate_performance_rating(72.0, 85.0),
        )
        self.assertGreater(
            estimate_performance_rating(72.0, 85.0),
            estimate_performance_rating(45.0, 220.0),
        )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data_dir = tmp_path / "data"
            (data_dir / "games" / "2026-12-01").mkdir(parents=True)
            (data_dir / "games" / "2026-12-02").mkdir(parents=True)

            def make_game(gid: str, md: int, evals: list[int], w_id: str, b_id: str) -> dict:
                moves = []
                for idx, cp in enumerate(evals, start=1):
                    moves.append(
                        {
                            "ply": idx,
                            "side": "white" if idx % 2 == 1 else "black",
                            "uci": "e2e4",
                            "san": "e4",
                            "fen_after": "",
                            "eval_cp": cp,
                        }
                    )
                return {
                    "game_id": gid,
                    "date": f"2026-12-0{md}",
                    "season": 1,
                    "matchday": md,
                    "league_id": 1,
                    "white_id": w_id,
                    "white_name": w_id,
                    "black_id": b_id,
                    "black_name": b_id,
                    "result": "1-0",
                    "termination": "checkmate",
                    "total_plies": len(moves),
                    "moves": moves,
                }

            g1 = make_game(
                "r1_g1",
                1,
                [35, 30, 40, 20, 45, 10, 50, 0],
                "gpt-6-2-astra",
                "claude-fable-5-2",
            )
            g_void = make_game("r1_void", 1, [], "gemini-4-neon", "claude-sonnet-5-5")
            g_void["result"] = "*"
            g_void["termination"] = "void_api_error"

            (data_dir / "games" / "2026-12-01" / "daily_summary.json").write_text(
                json.dumps({"matchday": 1, "games": [g1, g_void]}), encoding="utf-8"
            )
            (data_dir / "state.json").write_text(
                json.dumps({"match_archive": [{"game_id": "r1_g1"}, {"game_id": "r1_void"}]}),
                encoding="utf-8",
            )

            out_inc = data_dir / "perf_inc.json"
            res1 = run_incremental_stockfish_performance(
                data_dir=data_dir,
                models_config_path=ROOT / "config" / "models.json",
                output_path=out_inc,
                allow_cached_evals=True,
                stockfish_path="/nonexistent/sf",
            )
            self.assertEqual(res1["newly_processed"], 2)
            self.assertEqual(res1["already_processed"], 0)
            self.assertEqual(res1["store"]["models"]["gpt-6-2-astra"]["games_analyzed"], 1)
            # Void game must NOT count toward games_analyzed
            self.assertEqual(res1["store"]["models"]["gemini-4-neon"]["games_analyzed"], 0)

            # Now add Round 2 game (including previously 0-game gemini-4-neon!)
            g2 = make_game(
                "r2_g1",
                2,
                [30, 35, 20, 180, -100, 150, -300, 100],
                "gpt-6-2-astra",
                "gemini-4-neon",
            )
            (data_dir / "games" / "2026-12-02" / "daily_summary.json").write_text(
                json.dumps({"matchday": 2, "games": [g2]}), encoding="utf-8"
            )
            (data_dir / "state.json").write_text(
                json.dumps(
                    {
                        "match_archive": [
                            {"game_id": "r1_g1"},
                            {"game_id": "r1_void"},
                            {"game_id": "r2_g1"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            # Incremental run: must skip the 2 Round 1 games and ONLY process r2_g1!
            res2 = run_incremental_stockfish_performance(
                data_dir=data_dir,
                models_config_path=ROOT / "config" / "models.json",
                output_path=out_inc,
                allow_cached_evals=True,
                stockfish_path="/nonexistent/sf",
            )
            self.assertEqual(res2["already_processed"], 2)
            self.assertEqual(res2["newly_processed"], 1)
            self.assertEqual(res2["last_processed_matchday"], 2)
            self.assertEqual(res2["store"]["models"]["gpt-6-2-astra"]["games_analyzed"], 2)
            self.assertEqual(res2["store"]["models"]["gemini-4-neon"]["games_analyzed"], 1)

            # Compare against fresh full recompute from scratch
            out_full = data_dir / "perf_full.json"
            res_full = run_incremental_stockfish_performance(
                data_dir=data_dir,
                models_config_path=ROOT / "config" / "models.json",
                output_path=out_full,
                allow_cached_evals=True,
                stockfish_path="/nonexistent/sf",
                reset=True,
            )
            for mid in ("gpt-6-2-astra", "claude-fable-5-2", "gemini-4-neon"):
                self.assertAlmostEqual(
                    res2["store"]["models"][mid]["avg_performance_rating"],
                    res_full["store"]["models"][mid]["avg_performance_rating"],
                    places=1,
                )
                self.assertEqual(
                    res2["store"]["models"][mid]["games_analyzed"],
                    res_full["store"]["models"][mid]["games_analyzed"],
                )

    def test_move_limit_is_80_moves_and_stockfish_adjudicates_at_200cp(self) -> None:
        leagues_cfg = json.loads((ROOT / "config" / "leagues.json").read_text(encoding="utf-8"))
        self.assertEqual(leagues_cfg["match_rules"]["max_plies"], 160)
        self.assertEqual(leagues_cfg["match_rules"]["move_limit_adjudication_cp"], 200)

        m1 = ModelConfig(id="w", name="White", provider="Test", openrouter_id="test/w", initial_league=1)
        m2 = ModelConfig(id="b", name="Black", provider="Test", openrouter_id="test/b", initial_league=1)
        conn = MockChessConnector(seed=42)

        # Generate a clean move_limit game (short max_plies=6 so it hits move_limit fast)
        base_game = play_match(
            game_id="test_adj_w",
            date_str="2026-12-01",
            season=1,
            matchday=5,
            league_id=1,
            league_name="Grandmaster League",
            white_model=m1,
            black_model=m2,
            white_elo=1600.0,
            black_elo=1600.0,
            connector=conn,
            max_plies=6,
        )
        self.assertEqual(base_game.termination, "move_limit")
        self.assertEqual(base_game.result, "1/2-1/2")

        # +250 cp -> White wins by Stockfish adjudication
        import copy
        g_white = adjudicate_move_limit_game(copy.deepcopy(base_game), threshold_cp=200, eval_cp_override=250)
        self.assertEqual(g_white.result, "1-0")
        self.assertEqual(g_white.termination, "adjudicated_stockfish")
        self.assertIn('[Result "1-0"]', g_white.pgn)
        self.assertIn('[Termination "adjudicated_stockfish"]', g_white.pgn)

        # -200 cp (exact boundary for Black >= +2.0) -> Black wins
        g_black = adjudicate_move_limit_game(copy.deepcopy(base_game), threshold_cp=200, eval_cp_override=-200)
        self.assertEqual(g_black.result, "0-1")
        self.assertEqual(g_black.termination, "adjudicated_stockfish")
        self.assertIn('[Result "0-1"]', g_black.pgn)

        # +199 cp -> stays draw at move_limit
        g_draw = adjudicate_move_limit_game(copy.deepcopy(base_game), threshold_cp=200, eval_cp_override=199)
        self.assertEqual(g_draw.result, "1/2-1/2")
        self.assertEqual(g_draw.termination, "move_limit")

    def test_openrouter_hard_wall_clock_timeout_breaks_keepalive_hang(self) -> None:
        import time
        import urllib.request
        from unittest.mock import patch

        class SlowKeepAliveResponse:
            def __init__(self) -> None:
                self.closed = False

            def read(self, amt: int = -1) -> bytes:
                if self.closed:
                    return b""
                time.sleep(0.06)
                return b"\n         \n"

            def close(self) -> None:
                self.closed = True

        class FastValidResponse:
            def __init__(self) -> None:
                self._sent = False
                self.closed = False

            def read(self, amt: int = -1) -> bytes:
                if self._sent:
                    return b""
                self._sent = True
                return b'{"choices":[{"message":{"content":"{\\"move\\":\\"e2e4\\"}"}}]}'

            def close(self) -> None:
                self.closed = True

        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=0.3)
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", method="POST")

        # 1. Keep-alive whitespace drip must NOT reset the hard wall-clock timeout
        slow_resp = SlowKeepAliveResponse()
        with patch("urllib.request.urlopen", return_value=slow_resp):
            t0 = time.monotonic()
            with self.assertRaises(TimeoutError):
                conn._urlopen_json_with_hard_timeout(req, timeout_seconds=0.3)
            elapsed = time.monotonic() - t0
        self.assertLess(elapsed, 1.0)
        self.assertTrue(slow_resp.closed)

        # 2. Fast valid JSON response succeeds and closes cleanly
        fast_resp = FastValidResponse()
        with patch("urllib.request.urlopen", return_value=fast_resp):
            data = conn._urlopen_json_with_hard_timeout(req, timeout_seconds=2.0)
        self.assertEqual(data["choices"][0]["message"]["content"], '{"move":"e2e4"}')
        self.assertTrue(fast_resp.closed)

    def test_league_power_ranking_fair_to_newcomers(self) -> None:
        # 0-game model starts neutrally at its exact Elo (50% Bayesian prior)
        self.assertEqual(compute_league_score(1600.0, 0.0, 0), 1600.0)

        champion = ModelStanding(
            id="carbon", name="Carbon", provider="Google", openrouter_id="g/c",
            league_id=1, elo=1832.9, season_points=6.0, total_points=6.0,
            games_played=7, wins=5, draws=2, losses=0,
        )
        newcomer_undefeated = ModelStanding(
            id="argon", name="Argon", provider="Google", openrouter_id="g/a",
            league_id=1, elo=1745.8, season_points=2.0, total_points=2.0,
            games_played=2, wins=2, draws=0, losses=0,
        )
        newcomer_one_win = ModelStanding(
            id="lucky", name="Lucky", provider="Test", openrouter_id="t/l",
            league_id=1, elo=1700.0, season_points=1.0, total_points=1.0,
            games_played=1, wins=1, draws=0, losses=0,
        )
        struggling_vet = ModelStanding(
            id="vet", name="Struggling Vet", provider="Test", openrouter_id="t/v",
            league_id=1, elo=1522.9, season_points=2.5, total_points=2.5,
            games_played=7, wins=2, draws=1, losses=4,
        )
        winless_newcomer = ModelStanding(
            id="cold", name="Winless", provider="Test", openrouter_id="t/w",
            league_id=1, elo=1350.0, season_points=0.0, total_points=0.0,
            games_played=2, wins=0, draws=0, losses=2,
        )

        ranked = sort_standings([
            struggling_vet,
            winless_newcomer,
            newcomer_one_win,
            newcomer_undefeated,
            champion,
        ])
        self.assertEqual(
            [s.id for s in ranked],
            ["carbon", "argon", "lucky", "vet", "cold"],
        )

    def test_openrouter_steps_down_reasoning_on_empty_content(self) -> None:
        from unittest.mock import patch

        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=5, model_overrides={})
        seen_reasoning: list[object] = []

        def fake_urlopen(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            rcfg = body.get("reasoning")
            seen_reasoning.append(rcfg)
            if rcfg == {"effort": "low", "exclude": True}:
                # Simulates DeepSeek V4 Pro exhausting max_tokens in hidden reasoning
                return {
                    "choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": None}}],
                    "usage": {"prompt_tokens": 300, "completion_tokens": 2048},
                }
            return {
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"c8g4"}'}}],
                "usage": {"prompt_tokens": 300, "completion_tokens": 404},
            }

        model = ModelConfig(
            id="deepseek-v4-pro",
            name="DeepSeek V4 Pro",
            provider="DeepSeek",
            openrouter_id="deepseek/deepseek-v4-pro",
            initial_league=1,
        )
        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_urlopen):
            r1 = conn.request_move(model, chess.STARTING_FEN, "white", [])
            r2 = conn.request_move(model, chess.STARTING_FEN, "white", ["e4"])
            r3 = conn.request_move(model, chess.STARTING_FEN, "white", ["e4", "e5"])
            r4 = conn.request_move(model, chess.STARTING_FEN, "white", ["e4", "e5", "Nf3"])

        self.assertEqual(r1.move_str, "c8g4")
        self.assertEqual(r2.move_str, "c8g4")
        self.assertEqual(r3.move_str, "c8g4")
        self.assertEqual(r4.move_str, "c8g4")
        # Strikes 1, 2, 3 (r1..r3): steps down per-move only; after 3 consecutive strikes caches max_tokens:512
        # Call 4 (r4): uses cached max_tokens:512 directly in 1 call!
        self.assertEqual(
            seen_reasoning,
            [
                {"effort": "low", "exclude": True},
                {"max_tokens": 512, "exclude": True},
                {"effort": "low", "exclude": True},
                {"max_tokens": 512, "exclude": True},
                {"effort": "low", "exclude": True},
                {"max_tokens": 512, "exclude": True},
                {"max_tokens": 512, "exclude": True},
            ],
        )

    def test_openrouter_loads_and_applies_model_overrides(self) -> None:
        from unittest.mock import patch

        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=5)
        models_by_id = {
            m["id"]: ModelConfig(**{k: v for k, v in m.items() if k in ModelConfig.__dataclass_fields__})
            for m in json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))["models"]
        }
        # Every key in config/model_overrides.json must match a valid model in config/models.json
        for mid in conn.model_overrides:
            self.assertIn(mid, models_by_id, f"Unknown override model id: {mid}")

        captured: dict[str, dict] = {}

        def fake_urlopen(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            captured[body["model"]] = body
            return {
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"Nf3"}'}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 9},
            }

        checks = [
            ("deepseek-v4-pro", {"enabled": False}, True, 4096),
            ("deepseek-v4-1-flash", {"enabled": False}, True, 4096),
            ("claude-fable-5-2", {"max_tokens": 384, "exclude": True}, True, 4096),
            ("gemini-4-neon", {"effort": "minimal", "exclude": True}, True, 4096),
            ("gemma-4-31b", {"max_tokens": 256, "exclude": True}, True, 4096),
            ("meta-muse-spark", {"max_tokens": 384, "exclude": True}, True, 4096),
            ("grok-4-3", {"effort": "minimal", "exclude": True}, True, 4096),
            ("minimax-m3", {"enabled": False}, False, 4096),
            ("mistral-large-4", None, True, 4096),
            ("llama-4-scout", None, False, 4096),
            ("gemini-4-carbon", {"effort": "low", "exclude": True}, True, 4096),
        ]
        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_urlopen):
            for mid, exp_reasoning, exp_jmode, exp_max_tok in checks:
                mc = models_by_id[mid]
                conn.request_move(mc, chess.STARTING_FEN, "white", [])
                body = captured[mc.openrouter_id]
                self.assertEqual(body.get("reasoning"), exp_reasoning, f"Bad reasoning for {mid}")
                self.assertEqual("response_format" in body, exp_jmode, f"Bad json_mode for {mid}")
                self.assertEqual(body.get("max_tokens"), exp_max_tok, f"Bad max_tokens for {mid}")

    def test_prompt_includes_ascii_board_full_pgn_san_list_and_status_flags(self) -> None:
        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=5, model_overrides={})

        # 1. Check position + SAN legal moves list + numbered PGN + ASCII board
        b = chess.Board()
        hist = ["e4", "e5", "Qh5", "g6", "Qxe5+"]
        for san in hist:
            b.push_san(san)
        prompt = conn._build_user_prompt(
            fen=b.fen(),
            side_to_move="black",
            move_history_san=hist,
            legal_moves_uci=["f8e7", "d8e7"],
            retry_error=None,
        )
        self.assertIn("a b c d e f g h", prompt)
        self.assertIn("Moves (PGN): 1. e4 e5 2. Qh5 g6 3. Qxe5+", prompt)
        self.assertIn("In check: YES", prompt)
        self.assertNotIn("Repetition alert:", prompt)
        self.assertIn("Be7 Qe7", prompt)  # Converted UCI -> SAN!

        # 2. Twofold repetition alert triggers accurately
        b2 = chess.Board()
        rep_hist = ["Nf3", "Nf6", "Ng1", "Ng8"]
        for san in rep_hist:
            b2.push_san(san)
        prompt_rep = conn._build_user_prompt(
            fen=b2.fen(),
            side_to_move="white",
            move_history_san=rep_hist,
            legal_moves_uci=None,
            retry_error=None,
        )
        self.assertIn("Repetition alert:", prompt_rep)
        self.assertNotIn("In check: YES", prompt_rep)

    def test_opening_book_is_valid_and_assigns_diverse_openings(self) -> None:
        raw = json.loads((ROOT / "config" / "openings.json").read_text(encoding="utf-8"))
        openings = raw["openings"]
        self.assertGreaterEqual(len(openings), 12)
        for op in openings:
            b = chess.Board()
            self.assertEqual(len(op["moves_uci"]), 4, f"Opening must be 4 plies: {op}")
            for u in op["moves_uci"]:
                mv = chess.Move.from_uci(u)
                self.assertIn(mv, b.legal_moves, f"Illegal book move {u} in {op['name']}")
                b.push(mv)

        # Play a short match starting from Queen's Gambit Declined
        m1 = ModelConfig(id="w", name="White", provider="Test", openrouter_id="test/w", initial_league=1)
        m2 = ModelConfig(id="b", name="Black", provider="Test", openrouter_id="test/b", initial_league=1)
        game = play_match(
            game_id="test_book",
            date_str="2026-12-01",
            season=1,
            matchday=10,
            league_id=1,
            league_name="Grandmaster League",
            white_model=m1,
            black_model=m2,
            white_elo=1600.0,
            black_elo=1600.0,
            connector=MockChessConnector(seed=5),
            max_plies=8,
            opening_moves_uci=["d2d4", "d7d5", "c2c4", "e7e6"],
            opening_name="D06 Queen's Gambit Declined",
        )
        self.assertEqual([m.uci for m in game.moves[:4]], ["d2d4", "d7d5", "c2c4", "e7e6"])
        self.assertTrue(all(m.comment.startswith("book:") for m in game.moves[:4]))
        self.assertTrue(all(not m.comment.startswith("book:") for m in game.moves[4:]))
        self.assertIn('[Opening "D06 Queen\'s Gambit Declined"]', game.pgn)

    def test_l1_medium_reasoning_temp_zero_and_non_reasoning_scratchpad(self) -> None:
        from unittest.mock import patch

        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=5)
        models_by_id = {
            m["id"]: ModelConfig(**{k: v for k, v in m.items() if k in ModelConfig.__dataclass_fields__})
            for m in json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))["models"]
        }
        seen: list[dict] = []

        def fake_urlopen(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            seen.append({"body": body, "timeout": timeout_seconds})
            return {
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"check":"safe","move":"Nf3"}'}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 15},
            }

        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_urlopen):
            # 1. L1 medium for standard frontier model -> effort:medium, max_tokens:8192, temp=0.0, timeout>=75
            conn.request_move(models_by_id["gemini-4-carbon"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            b1 = seen[-1]["body"]
            self.assertEqual(b1["reasoning"], {"effort": "medium", "exclude": True})
            self.assertEqual(b1["max_tokens"], 8192)
            self.assertEqual(b1["temperature"], 0.0)
            self.assertGreaterEqual(seen[-1]["timeout"], 75.0)
            self.assertIn("Think carefully", b1["messages"][0]["content"])
            self.assertNotIn("Zero analysis", b1["messages"][0]["content"])

            # 2. L1 medium for budget-capped models uses l1_reasoning override
            conn.request_move(models_by_id["gemini-4-neon"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            self.assertEqual(seen[-1]["body"]["reasoning"], {"effort": "low", "exclude": True})
            conn.request_move(models_by_id["claude-fable-5-2"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            self.assertEqual(seen[-1]["body"]["reasoning"], {"max_tokens": 768, "exclude": True})

            # 3. Non-reasoning model gets 15-word JSON tactical scratchpad prompt
            r_nr = conn.request_move(models_by_id["mistral-large-4"], chess.STARTING_FEN, "white", [], reasoning_effort="low")
            self.assertEqual(r_nr.move_str, "Nf3")
            self.assertIn('"check"', seen[-1]["body"]["messages"][0]["content"])
            self.assertNotIn("reasoning", seen[-1]["body"])

            # 4. Retry or twofold repetition bumps temperature to 0.3
            conn.request_move(models_by_id["gemini-4-carbon"], chess.STARTING_FEN, "white", [], retry_error="Illegal move", reasoning_effort="low")
            self.assertEqual(seen[-1]["body"]["temperature"], 0.3)
            b_rep = chess.Board()
            rep_hist = ["Nf3", "Nf6", "Ng1", "Ng8"]
            for san in rep_hist:
                b_rep.push_san(san)
            conn.request_move(models_by_id["gemini-4-carbon"], b_rep.fen(), "white", rep_hist, reasoning_effort="low")
            self.assertEqual(seen[-1]["body"]["temperature"], 0.3)

    def test_stockfish_score_to_cp_handles_mate_zero_sign_correctly(self) -> None:
        import chess.engine

        # White delivered checkmate (Black to move, mated = Mate(-0) for Black -> Mate(+0) for White)
        white_wins = chess.engine.PovScore(chess.engine.Mate(-0), chess.BLACK)
        self.assertEqual(_score_to_cp(white_wins), 10000)

        # Black delivered checkmate (White to move, mated = Mate(-0) for White)
        black_wins = chess.engine.PovScore(chess.engine.Mate(-0), chess.WHITE)
        self.assertEqual(_score_to_cp(black_wins), -10000)

    def test_dynamic_tournament_profiles_load_and_merge(self) -> None:
        from unittest.mock import patch

        profs = list_profiles()
        self.assertEqual(profs, ["budget_low", "medium_l1", "smart_l1"])

        models_by_id = {
            m["id"]: ModelConfig(**{k: v for k, v in m.items() if k in ModelConfig.__dataclass_fields__})
            for m in json.loads((ROOT / "config" / "models.json").read_text(encoding="utf-8"))["models"]
        }
        base_overrides = load_model_overrides()

        # Verify every profile's model_overrides keys exist in config/models.json
        for pname in profs:
            cfg = load_profile(pname)
            for mid in (cfg.get("model_overrides") or {}):
                self.assertIn(mid, models_by_id, f"Unknown model '{mid}' in profile '{pname}'")

        # Verify smart_l1 merges on top of base_overrides accurately
        smart_cfg = load_profile("smart_l1")
        merged_smart = merge_model_overrides(base_overrides, smart_cfg.get("model_overrides"))
        conn_smart = OpenRouterConnector(api_key="test-key", timeout_seconds=5, model_overrides=merged_smart)
        captured: dict[str, dict] = {}

        def fake_urlopen(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            captured[body["model"]] = body
            return {
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"Nf3"}'}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 9},
            }

        with patch.object(conn_smart, "_urlopen_json_with_hard_timeout", side_effect=fake_urlopen):
            conn_smart.request_move(models_by_id["gemini-4-carbon"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            conn_smart.request_move(models_by_id["claude-fable-5-2"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            conn_smart.request_move(models_by_id["gpt-6-2-astra"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            conn_smart.request_move(models_by_id["deepseek-v4-pro"], chess.STARTING_FEN, "white", [], reasoning_effort="medium")

        self.assertEqual(captured[models_by_id["gemini-4-carbon"].openrouter_id]["reasoning"], {"effort": "low", "exclude": True})
        self.assertEqual(captured[models_by_id["claude-fable-5-2"].openrouter_id]["reasoning"], {"max_tokens": 384, "exclude": True})
        self.assertEqual(captured[models_by_id["gpt-6-2-astra"].openrouter_id]["reasoning"], {"effort": "low", "exclude": True})
        # DeepSeek V4 Pro inherits base l1_reasoning (enabled: false) cleanly
        self.assertEqual(captured[models_by_id["deepseek-v4-pro"].openrouter_id]["reasoning"], {"enabled": False})

        # Verify budget_low sets all 3 leagues to low
        budget_cfg = load_profile("budget_low")
        self.assertEqual(budget_cfg["league_reasoning_effort"], {"1": "low", "2": "low", "3": "low"})

        # Verify unknown profile fails cleanly
        with self.assertRaises(FileNotFoundError):
            load_profile("nonexistent_profile_xyz")

    def test_seo_and_agent_artifacts_export(self) -> None:
        import xml.etree.ElementTree as ET
        from publishers.seo_export import export_seo_and_agent_artifacts

        site_data = json.loads((ROOT / "viewer" / "data" / "site_data.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "viewer"
            vdir.mkdir()
            # Minimal index.html with SEO marker placeholders
            (vdir / "index.html").write_text(
                "<html><head><!-- SEO_LD_START --><!-- SEO_LD_END --></head>"
                "<body><!-- SEO_NOSCRIPT_START --><!-- SEO_NOSCRIPT_END --></body></html>",
                encoding="utf-8",
            )
            res = export_seo_and_agent_artifacts(
                site_data, vdir, stockfish_perf_path=ROOT / "data" / "stockfish_performance.json"
            )
            self.assertGreaterEqual(res["models_pages"], 24)
            for rel in (
                "llms.txt",
                "llms-full.txt",
                "robots.txt",
                "sitemap.xml",
                "feed.xml",
                "404.html",
                "leaderboard.html",
                "insights.html",
                "analysis.html",
                "methodology.html",
                "about.html",
                "contact.html",
                "privacy.html",
                "terms.html",
                "api/leaderboard.json",
                "api/latest.json",
                "api/openapi.json",
            ):
                self.assertTrue((vdir / rel).exists(), f"Missing generated artifact: {rel}")

            self.assertGreaterEqual(res["vs_pages"], 10)
            ET.parse(vdir / "sitemap.xml")
            ET.parse(vdir / "feed.xml")
            sm_txt = (vdir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertNotIn("llms.txt", sm_txt)
            self.assertNotIn("llms-full.txt", sm_txt)
            self.assertNotIn("feed.xml", sm_txt)
            api_lb = json.loads((vdir / "api" / "leaderboard.json").read_text(encoding="utf-8"))
            self.assertEqual(api_lb["total_models"], res["models_pages"])
            self.assertIn("aichessbattles.com", (vdir / "llms.txt").read_text(encoding="utf-8"))
            self.assertIn("/analysis.html", (vdir / "llms.txt").read_text(encoding="utf-8"))
            index_txt = (vdir / "index.html").read_text(encoding="utf-8")
            self.assertIn("FAQPage", index_txt)
            self.assertIn("<noscript>", index_txt)
            self.assertIn('href="analysis.html"', index_txt)
            # Ensure every generated HTML page stays within Google/Bing title (<=65) and meta description (<=158) limits
            import re
            all_html = [
                vdir / "leaderboard.html",
                vdir / "insights.html",
                vdir / "analysis.html",
                vdir / "methodology.html",
                vdir / "about.html",
                vdir / "contact.html",
                vdir / "privacy.html",
                vdir / "terms.html",
                *sorted((vdir / "models").glob("*.html")),
                *sorted((vdir / "vs").glob("*.html")),
            ]
            self.assertIn("Mediapartners-Google", (vdir / "robots.txt").read_text(encoding="utf-8"))
            self.assertIn("policies.google.com/technologies/partner-sites", (vdir / "privacy.html").read_text(encoding="utf-8"))
            # Verify model profile pages cross-link to head-to-head comparison pages
            gpt63_html = (vdir / "models" / "gpt-6-3-astra.html").read_text(encoding="utf-8")
            self.assertIn("Head-to-Head Comparisons", gpt63_html)
            self.assertIn('../vs/gpt-6-3-astra-vs-claude-fable-5-2.html', gpt63_html)
            self.assertIn('href="/?model=gpt-6-3-astra" rel="nofollow"', gpt63_html)
            for html_path in all_html:
                txt = html_path.read_text(encoding="utf-8")
                t = re.search(r"<title>(.*?)</title>", txt, re.S)
                d = re.search(r'<meta name="description" content="(.*?)"', txt, re.S)
                self.assertIsNotNone(t, f"Missing title in {html_path.name}")
                self.assertIsNotNone(d, f"Missing description in {html_path.name}")
                self.assertLessEqual(len(t.group(1)), 65, f"Title too long in {html_path.name}: {t.group(1)}")
                self.assertTrue(70 <= len(d.group(1)) <= 158, f"Meta description out of bounds ({len(d.group(1))}) in {html_path.name}: {d.group(1)}")
                # Canonical root links: never link back to index.html or ../index.html
                self.assertNotIn('href="index.html', txt, f"Non-canonical index.html link in {html_path.name}")
                self.assertNotIn('href="../index.html', txt, f"Non-canonical ../index.html link in {html_path.name}")
                self.assertNotIn("href='../index.html", txt, f"Non-canonical ../index.html link in {html_path.name}")
                # Singular pluralization sanity check
                self.assertNotIn("(1 games)", txt, f"Pluralization bug in {html_path.name}")

    def test_medium_l1_unlimited_round_cap_and_diagnostics_artifacts(self) -> None:
        from engine.live_broadcaster import LiveTournamentBroadcaster

        med_cfg = load_profile("medium_l1")
        self.assertIsNone(med_cfg["budget"]["max_daily_budget_usd"])
        self.assertEqual(med_cfg["budget"]["max_match_cost_usd"], 4.0)

        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "viewer_data"
            ddir = Path(tmp) / "data"
            b = LiveTournamentBroadcaster(
                viewer_data_dir=vdir,
                date_str="2026-12-07",
                season=1,
                matchday=16,
                mode="mock",
                daily_budget_usd=None,
                max_match_cost_usd=4.0,
            )
            self.assertIsNone(b.daily_budget_usd)
            self.assertTrue(b.record_spend_and_check(100.0))
            self.assertFalse(b.is_budget_halted())

            mgr = TournamentManager(
                models_config_path=ROOT / "config" / "models.json",
                leagues_config_path=ROOT / "config" / "leagues.json",
                data_dir=ddir,
                connector=MockChessConnector(seed=11),
                seed=11,
                viewer_data_dir=vdir,
                mode="mock",
            )
            res = mgr.run_daily(
                run_date="2026-12-07",
                max_budget_usd=0.0,
                max_match_cost_usd=4.0,
                enable_stockfish=False,
                profile_name="medium_l1",
            )
            self.assertFalse(res["daily_summary"]["budget_halted"])
            self.assertEqual(res["diagnostics"]["round_meta"]["daily_cap_label"], "unlimited")
            self.assertEqual(res["diagnostics"]["round_meta"]["max_match_cost_usd"], 4.0)
            round_dir = ddir / "games" / "2026-12-07"
            self.assertTrue((round_dir / "diagnostics.jsonl").exists())
            self.assertTrue((round_dir / "diagnostics_summary.json").exists())
            self.assertTrue((round_dir / "diagnostics_report.md").exists())
            report_md = (round_dir / "diagnostics_report.md").read_text(encoding="utf-8")
            self.assertIn("Round 1 Diagnostic & Struggle Report (medium_l1)", report_md)

    def test_diagnostics_collector_tracks_illegals_cascades_and_blunders(self) -> None:
        from engine.diagnostics import RunDiagnosticsCollector
        from engine.models import GameRecord, MoveRecord

        with tempfile.TemporaryDirectory() as tmp:
            col = RunDiagnosticsCollector(
                output_dir=Path(tmp),
                round_meta={"date": "2026-12-07", "season": 1, "matchday": 16, "profile": "medium_l1", "tiers": "L1=medium", "max_match_cost_usd": 4.0, "daily_cap_label": "unlimited"},
                verbose_console=False,
            )
            col.record_event({
                "kind": "illegal_move",
                "league_id": 1,
                "model_id": "m1",
                "model_name": "Model One",
                "ply": 9,
                "side": "white",
                "in_check": True,
                "assisted": False,
                "raw_move": "Ke2",
                "raw_text_preview": '{"move":"Ke2"}',
                "parse_method": "json_exact",
                "finish_reason": "stop",
                "completion_tokens": 120,
            })
            col.record_event({
                "kind": "cascade_event",
                "league_id": 1,
                "model_id": "m1",
                "model_name": "Model One",
                "ply": 11,
                "event_type": "empty_content_stepdown",
                "from_cfg": '{"effort":"medium"}',
                "to_cfg": '{"effort":"low"}',
                "detail": "finish_reason=length",
            })
            col.record_event({
                "kind": "move_ok",
                "league_id": 1,
                "model_id": "m1",
                "model_name": "Model One",
                "ply": 9,
                "san": "Kf1",
                "latency_ms": 25000,
                "retries": 1,
                "completion_tokens": 900,
                "reasoning_tokens": 850,
                "cost_usd": 0.12,
                "finish_reason": "stop",
                "parse_method": "json_exact",
                "provider": "Google",
                "reasoning_cfg": '{"effort":"medium"}',
            })
            game = GameRecord(
                game_id="g1", date="2026-12-07", season=1, matchday=16, league_id=1, league_name="Grandmaster League",
                white_id="m1", white_name="Model One", black_id="m2", black_name="Model Two",
                white_elo_before=1700, black_elo_before=1700, white_elo_after=1690, black_elo_after=1710,
                result="0-1", termination="checkmate", total_plies=2,
                white_illegal_attempts=1, black_illegal_attempts=0,
                white_avg_latency_ms=25000, black_avg_latency_ms=4000,
                total_prompt_tokens=1000, total_completion_tokens=1100, total_cost_usd=0.15,
                white_acpl=250.0, black_acpl=20.0,
                moves=[
                    MoveRecord(ply=1, side="white", uci="e2e4", san="e4", fen_after="fen1", eval_cp=400, latency_ms=1000, completion_tokens=100, cost_usd=0.01),
                    MoveRecord(ply=2, side="black", uci="e7e5", san="e5", fen_after="fen2", eval_cp=390, latency_ms=1000, completion_tokens=100, cost_usd=0.01),
                    MoveRecord(ply=3, side="white", uci="d1h5", san="Qh5", fen_after="fen3", eval_cp=-200, latency_ms=25000, retries=1, completion_tokens=900, cost_usd=0.12),
                ],
            )
            col.record_game_post_analysis(game)
            summary = col.finalize()
            self.assertEqual(summary["totals"]["total_illegal_attempts"], 1)
            self.assertEqual(summary["totals"]["total_illegal_in_check"], 1)
            self.assertEqual(summary["totals"]["total_empty_content_events"], 1)
            self.assertEqual(summary["totals"]["total_slow_moves"], 1)
            self.assertEqual(summary["totals"]["total_expensive_moves"], 1)
            self.assertEqual(summary["totals"]["total_blunders"], 1)
            self.assertEqual(summary["totals"]["total_throws"], 1)

    def test_round16_diagnostic_fixes_parser_repetition_cascade_and_check_prompt(self) -> None:
        from unittest.mock import patch
        from engine.connectors.openrouter import extract_move_and_comment_with_method

        # 1. MiniMax M3 parser fixes: accept from/to JSON, never scrape echoed moves_played/board JSON
        self.assertEqual(
            extract_move_and_comment_with_method('{"from": "d4", "to": "e5"}'),
            ("d4e5", "", "json_from_to"),
        )
        self.assertEqual(
            extract_move_and_comment_with_method(
                '{"board": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1", "moves_played": ["e4", "c5"]}'
            ),
            ("", "", "json_missing_move_key"),
        )
        self.assertEqual(
            extract_move_and_comment_with_method('{\n  "board": [\n    ["r", ".", "b"], "moves_played": ["e4"'),
            ("", "", "json_truncated_no_move"),
        )

        # 2. Exact threefold-trigger warning even when is_repetition(2) is False BEFORE the move
        conn = OpenRouterConnector(api_key="test-key", timeout_seconds=5, model_overrides={})
        b = chess.Board()
        # Different Black knight (Nc6) makes current pos brand new (is_repetition(2) == False),
        # yet playing Nb8 reaches startpos for the 3rd time!
        hist = ["Nf3", "Nf6", "Ng1", "Ng8", "Nf3", "Nc6", "Ng1"]
        for san in hist:
            b.push_san(san)
        self.assertFalse(b.is_repetition(2))
        prompt_trig = conn._build_user_prompt(b.fen(), "black", hist, None, None)
        self.assertIn("Repetition alert: Playing Nb8 will IMMEDIATELY trigger a draw", prompt_trig)

        # 3. Non-reasoning piece-list + check attacker details
        b_chk = chess.Board()
        chk_hist = ["e4", "e5", "Qh5", "g6", "Qxe5+"]
        for san in chk_hist:
            b_chk.push_san(san)
        prompt_nr = conn._build_user_prompt(b_chk.fen(), "black", chk_hist, None, None, include_piece_list=True)
        self.assertIn("White pieces:", prompt_nr)
        self.assertIn("Black pieces:", prompt_nr)
        self.assertIn("your King on e8 is attacked by Qe5", prompt_nr)

        # 4. Consecutive-strike reset prevents permanent mid-game downgrade (Carbon/Hydrogen bug)
        model = ModelConfig(
            id="gemini-4-carbon",
            name="Gemini 4 Carbon",
            provider="Google",
            openrouter_id="google/gemini-4-carbon",
            initial_league=1,
        )
        seen_cfgs: list[object] = []
        call_no = 0

        def fake_intermittent(req, timeout_seconds):
            nonlocal call_no
            call_no += 1
            body = json.loads(req.data.decode("utf-8"))
            rcfg = body.get("reasoning")
            seen_cfgs.append(rcfg)
            # Fail medium on calls 1 and 4 only; succeed on call 3 -> resets consecutive strike to 0!
            if rcfg == {"effort": "medium", "exclude": True} and call_no in (1, 4):
                return {"choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": None}}], "usage": {"completion_tokens": 8192}}
            return {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"Nf3"}'}}], "usage": {"completion_tokens": 20}}

        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_intermittent):
            conn.request_move(model, chess.STARTING_FEN, "white", [], reasoning_effort="medium")  # strike 1 -> falls back to low
            conn.request_move(model, chess.STARTING_FEN, "white", ["e4"], reasoning_effort="medium")  # succeeds on medium -> resets strike!
            conn.request_move(model, chess.STARTING_FEN, "white", ["e4", "e5"], reasoning_effort="medium")  # strike 1 again -> falls back to low
            conn.request_move(model, chess.STARTING_FEN, "white", ["e4", "e5", "Nf3"], reasoning_effort="medium")  # MUST still try medium!

        self.assertEqual(seen_cfgs[-1], {"effort": "medium", "exclude": True})

        # 5. Mandatory-reasoning guard prevents repeated HTTP 400 crashes on effort=none/None
        import io
        import urllib.error

        spark = ModelConfig(
            id="meta-muse-spark",
            name="Meta Muse Spark",
            provider="Meta",
            openrouter_id="meta/muse-spark",
            initial_league=3,
        )
        conn2 = OpenRouterConnector(api_key="test-key", timeout_seconds=5, model_overrides={})
        tried_spark: list[object] = []

        def fake_mandatory(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            rcfg = body.get("reasoning")
            tried_spark.append(rcfg)
            if rcfg in ({"effort": "none", "exclude": True}, None):
                raise urllib.error.HTTPError(
                    req.full_url,
                    400,
                    "Bad Request",
                    {},
                    io.BytesIO(b'{"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400}}'),
                )
            if rcfg == {"effort": "minimal", "exclude": True}:
                return {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"Nf3"}'}}], "usage": {"completion_tokens": 12}}
            return {"choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": None}}], "usage": {"completion_tokens": 4096}}

        # Force cascade starting at effort=none to confirm mandatory flag is learned & skips disabled tiers
        with patch.object(conn2, "_urlopen_json_with_hard_timeout", side_effect=fake_mandatory):
            with self.assertRaises(RuntimeError):
                conn2._post_chat_with_reasoning_lock(
                    "meta/muse-spark::low",
                    {"model": "meta/muse-spark", "messages": [], "max_tokens": 4096},
                    reasoning_cascade=[{"effort": "none", "exclude": True}, None],
                )
            self.assertIn("meta/muse-spark::low", conn2._mandatory_reasoning_models)
            # Subsequent call with full cascade skips effort=none/None completely
            tried_spark.clear()
            res_ok = conn2.request_move(spark, chess.STARTING_FEN, "white", [], reasoning_effort="low")
            self.assertEqual(res_ok.move_str, "Nf3")
            self.assertNotIn({"effort": "none", "exclude": True}, tried_spark)
            self.assertNotIn(None, tried_spark)

    def test_direct_gemini_routing_and_openrouter_fallback(self) -> None:
        import io
        import urllib.error
        from unittest.mock import patch
        from engine.connectors.openrouter import GEMINI_OPENAI_BASE_URL

        neon = ModelConfig(
            id="gemini-4-neon",
            name="Gemini 4 Neon",
            provider="Google",
            openrouter_id="google/gemini-4-neon",
            initial_league=1,
            est_input_per_1m_usd=3.0,
            est_output_per_1m_usd=15.0,
        )
        gemma = ModelConfig(
            id="gemma-4-31b",
            name="Gemma 4 31B",
            provider="Google",
            openrouter_id="google/gemma-4-31b-it",
            initial_league=3,
            est_input_per_1m_usd=0.14,
            est_output_per_1m_usd=0.35,
        )
        gpt = ModelConfig(
            id="gpt-6-2-astra",
            name="GPT-6.2 Astra",
            provider="OpenAI",
            openrouter_id="openai/gpt-6.2-astra",
            initial_league=1,
            est_input_per_1m_usd=8.0,
            est_output_per_1m_usd=40.0,
        )

        # 1. With GEMINI_API_KEY set: Google models hit Gemini OpenAI-compat endpoint; non-Google models still hit OpenRouter
        conn = OpenRouterConnector(
            api_key="or-key",
            gemini_api_key="gem-key",
            timeout_seconds=5,
            model_overrides={
                "gemini-4-neon": {"l1_reasoning": {"effort": "low", "exclude": True}, "json_mode": True},
            },
        )
        seen_reqs: list[tuple[str, dict, dict]] = []

        def fake_direct(req, timeout_seconds):
            body = json.loads(req.data.decode("utf-8"))
            hdrs = {k.lower(): v for k, v in req.header_items()}
            seen_reqs.append((req.full_url, body, hdrs))
            if req.full_url == GEMINI_OPENAI_BASE_URL:
                # Simulate Gemini OpenAI-compat response where total_tokens includes 400 hidden thinking tokens
                return {
                    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"Nf3"}'}}],
                    "usage": {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1420},
                }
            return {
                "provider": "OpenAI",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"e4"}'}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1020, "cost": 0.012},
            }

        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_direct):
            r_gem = conn.request_move(neon, chess.STARTING_FEN, "white", [], reasoning_effort="medium")
            r_gpt = conn.request_move(gpt, chess.STARTING_FEN, "white", [], reasoning_effort="medium")

        self.assertEqual(r_gem.move_str, "Nf3")
        self.assertEqual(seen_reqs[0][0], GEMINI_OPENAI_BASE_URL)
        self.assertEqual(seen_reqs[0][1]["model"], "gemini-4-neon")
        self.assertEqual(seen_reqs[0][1]["reasoning_effort"], "low")
        self.assertNotIn("reasoning", seen_reqs[0][1])
        self.assertEqual(seen_reqs[0][1]["temperature"], 0.0)
        self.assertEqual(seen_reqs[0][1]["response_format"], {"type": "json_object"})
        self.assertEqual(seen_reqs[0][2]["authorization"], "Bearer gem-key")
        self.assertNotIn("http-referer", seen_reqs[0][2])
        # Billed completion tokens must capture thinking tokens (1420 - 1000 = 420)
        self.assertEqual(r_gem.completion_tokens, 420)
        self.assertEqual(r_gem.diagnostics["reasoning_tokens"], 400)
        self.assertEqual(r_gem.diagnostics["provider"], "Google Direct (AI Studio)")
        expected_cost = round((1000 / 1_000_000) * 3.0 + (420 / 1_000_000) * 15.0, 6)
        self.assertAlmostEqual(r_gem.cost_usd, expected_cost, places=6)

        # Non-Google model still routes to OpenRouter with OpenRouter headers
        self.assertEqual(r_gpt.move_str, "e4")
        self.assertEqual(seen_reqs[1][0], conn.base_url)
        self.assertEqual(seen_reqs[1][1]["model"], "openai/gpt-6.2-astra")
        self.assertEqual(seen_reqs[1][2]["authorization"], "Bearer or-key")

        # 2. HTTP 404 on Gemini Direct falls back seamlessly to OpenRouter & caches fallback for subsequent moves
        fallback_urls: list[str] = []

        def fake_404_fallback(req, timeout_seconds):
            fallback_urls.append(req.full_url)
            if req.full_url == GEMINI_OPENAI_BASE_URL:
                raise urllib.error.HTTPError(
                    req.full_url,
                    404,
                    "Not Found",
                    {},
                    io.BytesIO(b'{"error":{"message":"Model gemma-4-31b-it not found"}}'),
                )
            return {
                "provider": "Google",
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"d4"}'}}],
                "usage": {"prompt_tokens": 500, "completion_tokens": 10, "cost": 0.001},
            }

        with patch.object(conn, "_urlopen_json_with_hard_timeout", side_effect=fake_404_fallback):
            r1 = conn.request_move(gemma, chess.STARTING_FEN, "white", [], reasoning_effort="low")
            r2 = conn.request_move(gemma, chess.STARTING_FEN, "white", ["d4"], reasoning_effort="low")

        self.assertEqual(r1.move_str, "d4")
        self.assertEqual(r2.move_str, "d4")
        self.assertEqual(fallback_urls, [GEMINI_OPENAI_BASE_URL, conn.base_url, conn.base_url])
        self.assertIn("gemma-4-31b", conn._gemini_fallback_models)

        # 3. With empty GEMINI_API_KEY, Google models go straight to OpenRouter
        conn_or_only = OpenRouterConnector(api_key="or-key", gemini_api_key="", timeout_seconds=5, model_overrides={})
        or_only_urls: list[str] = []

        def fake_or_only(req, timeout_seconds):
            or_only_urls.append(req.full_url)
            return {
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": '{"move":"c4"}'}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cost": 0.001},
            }

        with patch.object(conn_or_only, "_urlopen_json_with_hard_timeout", side_effect=fake_or_only):
            r_or = conn_or_only.request_move(neon, chess.STARTING_FEN, "white", [], reasoning_effort="low")
        self.assertEqual(r_or.move_str, "c4")
        self.assertEqual(or_only_urls, [conn_or_only.base_url])


if __name__ == "__main__":
    unittest.main()
