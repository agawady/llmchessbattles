"""Thread-safe live tournament broadcaster for real-time Admin Mission Control viewing."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class LiveTournamentBroadcaster:
    """Maintains real-time state for all parallel matches and syncs live_status.json."""

    def __init__(
        self,
        viewer_data_dir: str | Path,
        date_str: str,
        season: int,
        matchday: int,
        mode: str,
        daily_budget_usd: Optional[float],
        max_match_cost_usd: float,
        sync_branch: Optional[str] = None,
        sync_interval_sec: float = 10.0,
    ) -> None:
        self.viewer_data_dir = Path(viewer_data_dir)
        self.viewer_data_dir.mkdir(parents=True, exist_ok=True)
        self.json_path = self.viewer_data_dir / "live_status.json"
        self.js_path = self.viewer_data_dir / "live_status.js"

        self.date_str = date_str
        self.season = season
        self.matchday = matchday
        self.mode = mode
        self.daily_budget_usd: Optional[float] = (
            float(daily_budget_usd)
            if daily_budget_usd is not None and float(daily_budget_usd) > 0
            else None
        )
        self.max_match_cost_usd = float(max_match_cost_usd)
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.run_url = self._detect_run_url()
        self.run_id = os.getenv("GITHUB_RUN_ID", "")

        self._lock = threading.Lock()
        self._status = "running"
        self._total_cost_usd = 0.0
        self._budget_halted = False
        self._games: dict[str, dict[str, Any]] = {}
        self._game_order: list[str] = []
        self._events: list[dict[str, Any]] = []
        self._dirty = False

        self.sync_branch = sync_branch or os.getenv("LIVE_SYNC_BRANCH", "").strip()
        self.sync_interval_sec = sync_interval_sec
        self._stop_event = threading.Event()
        self._sync_thread: Optional[threading.Thread] = None
        self._sync_tmp_dir: Optional[Path] = None

    def _detect_run_url(self) -> str:
        server = os.getenv("GITHUB_SERVER_URL", "")
        repo = os.getenv("GITHUB_REPOSITORY", "")
        run_id = os.getenv("GITHUB_RUN_ID", "")
        if server and repo and run_id:
            return f"{server}/{repo}/actions/runs/{run_id}"
        return ""

    def register_match(
        self,
        game_id: str,
        league_id: int,
        league_name: str,
        white_id: str,
        white_name: str,
        black_id: str,
        black_name: str,
        white_elo: float,
        black_elo: float,
    ) -> None:
        with self._lock:
            self._game_order.append(game_id)
            self._games[game_id] = {
                "game_id": game_id,
                "league_id": league_id,
                "league_name": league_name,
                "white_id": white_id,
                "white_name": white_name,
                "black_id": black_id,
                "black_name": black_name,
                "white_elo": round(white_elo, 1),
                "black_elo": round(black_elo, 1),
                "status": "queued",
                "fen": START_FEN,
                "ply": 0,
                "last_move_uci": "",
                "last_move_san": "",
                "result": "*",
                "termination": "queued",
                "cost_usd": 0.0,
                "white_illegal": 0,
                "black_illegal": 0,
                "last_latency_ms": 0,
                "moves": [],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            self._dirty = True

    def mark_started(self, game_id: str) -> None:
        with self._lock:
            g = self._games.get(game_id)
            if not g:
                return
            g["status"] = "playing"
            g["termination"] = "playing"
            g["updated_at"] = datetime.now(timezone.utc).isoformat()
            self._push_event(
                f"[L{g['league_id']}] Started: {g['white_name']} vs {g['black_name']}"
            )
            self._dirty = True
            self._write_local_locked()

    def record_spend_and_check(self, cost_delta: float) -> bool:
        """Add cost atomically; returns True if still within daily budget (or unlimited), False if cap exceeded."""
        with self._lock:
            self._total_cost_usd = round(self._total_cost_usd + max(0.0, cost_delta), 6)
            if self.daily_budget_usd is not None and self._total_cost_usd >= self.daily_budget_usd:
                if not self._budget_halted:
                    self._budget_halted = True
                    self._push_event(
                        f"BUDGET CAP REACHED: ${self._total_cost_usd:.4f} / ${self.daily_budget_usd:.2f}"
                    )
                self._dirty = True
                return False
            self._dirty = True
            return True

    def is_budget_halted(self) -> bool:
        with self._lock:
            return self._budget_halted

    def total_cost_usd(self) -> float:
        with self._lock:
            return self._total_cost_usd

    def update_move(
        self,
        game_id: str,
        ply: int,
        side: str,
        uci: str,
        san: str,
        fen_after: str,
        latency_ms: int,
        game_cost_usd: float,
        white_illegal: int,
        black_illegal: int,
    ) -> None:
        with self._lock:
            g = self._games.get(game_id)
            if not g:
                return
            g["status"] = "playing"
            g["fen"] = fen_after
            g["ply"] = ply
            g["last_move_uci"] = uci
            g["last_move_san"] = san
            g["cost_usd"] = round(game_cost_usd, 6)
            g["white_illegal"] = white_illegal
            g["black_illegal"] = black_illegal
            g["last_latency_ms"] = latency_ms
            g["moves"].append({"ply": ply, "side": side, "uci": uci, "san": san, "fen_after": fen_after})
            g["updated_at"] = datetime.now(timezone.utc).isoformat()
            if ply == 1 or ply % 10 == 0:
                move_no = (ply + 1) // 2
                sep = "." if side == "white" else "..."
                self._push_event(
                    f"[L{g['league_id']}] {g['white_name']} vs {g['black_name']} • {move_no}{sep}{san} (ply {ply}, ${game_cost_usd:.4f})"
                )
            self._dirty = True
            self._write_local_locked()

    def mark_finished(
        self,
        game_id: str,
        result: str,
        termination: str,
        game_cost_usd: float,
        white_acpl: Optional[float] = None,
        black_acpl: Optional[float] = None,
    ) -> None:
        with self._lock:
            g = self._games.get(game_id)
            if not g:
                return
            g["status"] = "done"
            g["result"] = result
            g["termination"] = termination
            g["cost_usd"] = round(game_cost_usd, 6)
            g["white_acpl"] = white_acpl
            g["black_acpl"] = black_acpl
            g["updated_at"] = datetime.now(timezone.utc).isoformat()
            self._push_event(
                f"✓ [L{g['league_id']}] {g['white_name']} vs {g['black_name']} => {result} ({termination}, {g['ply']} ply, ${game_cost_usd:.4f})"
            )
            self._dirty = True
            self._write_local_locked()

    def mark_all_finished(self) -> None:
        with self._lock:
            self._status = "budget_halted" if self._budget_halted else "completed"
            self._push_event(
                f"Tournament finished ({self._status}) • Total spend: ${self._total_cost_usd:.4f}"
            )
            self._dirty = True
            self._write_local_locked()

    def _push_event(self, message: str) -> None:
        self._events.append(
            {
                "ts": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
                "msg": message,
            }
        )
        self._events = self._events[-60:]

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return self._snapshot_locked()

    def _snapshot_locked(self) -> dict[str, Any]:
        games = [self._games[gid] for gid in self._game_order]
        playing = sum(1 for g in games if g["status"] == "playing")
        done = sum(1 for g in games if g["status"] == "done")
        queued = sum(1 for g in games if g["status"] == "queued")
        total_plies = sum(g["ply"] for g in games)
        return {
            "status": self._status,
            "mode": self.mode,
            "date": self.date_str,
            "season": self.season,
            "matchday": self.matchday,
            "started_at": self.started_at,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "run_url": self.run_url,
            "run_id": self.run_id,
            "daily_budget_usd": self.daily_budget_usd,
            "max_match_cost_usd": self.max_match_cost_usd,
            "total_cost_usd": round(self._total_cost_usd, 6),
            "budget_halted": self._budget_halted,
            "counts": {
                "total": len(games),
                "playing": playing,
                "done": done,
                "queued": queued,
                "total_plies": total_plies,
            },
            "games": games,
            "events": list(reversed(self._events)),
        }

    def _write_local_locked(self) -> None:
        payload = self._snapshot_locked()
        encoded = json.dumps(payload, ensure_ascii=False)
        self.json_path.write_text(encoded, encoding="utf-8")
        self.js_path.write_text(f"window.__LLM_LIVE_STATUS__ = {encoded};\n", encoding="utf-8")

    # ---- Background live-state git branch sync (for real-time viewing on GitHub Pages) ----

    def start_background_sync(self) -> None:
        with self._lock:
            self._write_local_locked()
        if not self.sync_branch:
            return
        self._stop_event.clear()
        self._sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self._sync_thread.start()

    def stop_background_sync(self) -> None:
        self._stop_event.set()
        if self._sync_thread is not None:
            self._sync_thread.join(timeout=15)
        if self.sync_branch:
            self._push_live_branch_once()

    def _sync_loop(self) -> None:
        while not self._stop_event.is_set():
            self._push_live_branch_once()
            self._stop_event.wait(self.sync_interval_sec)

    def _push_live_branch_once(self) -> None:
        with self._lock:
            if not self._dirty:
                return
            payload_str = json.dumps(self._snapshot_locked(), ensure_ascii=False)
            self._dirty = False

        try:
            gh_token = os.getenv("GITHUB_TOKEN", "").strip()
            gh_repo = os.getenv("GITHUB_REPOSITORY", "").strip()
            if gh_token and gh_repo:
                remote_url = f"https://x-access-token:{gh_token}@github.com/{gh_repo}.git"
            else:
                remote_url = subprocess.check_output(
                    ["git", "config", "--get", "remote.origin.url"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
            if not remote_url:
                return

            if self._sync_tmp_dir is None:
                self._sync_tmp_dir = Path(tempfile.mkdtemp(prefix="llmchess_live_"))
                subprocess.run(
                    ["git", "init", "-b", self.sync_branch],
                    cwd=self._sync_tmp_dir,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                subprocess.run(
                    ["git", "config", "user.name", "LLM Chess Live Bot"],
                    cwd=self._sync_tmp_dir,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                subprocess.run(
                    ["git", "config", "user.email", "bot@llmchessbattles.com"],
                    cwd=self._sync_tmp_dir,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                subprocess.run(
                    ["git", "remote", "add", "origin", remote_url],
                    cwd=self._sync_tmp_dir,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

            (self._sync_tmp_dir / "live_status.json").write_text(payload_str, encoding="utf-8")
            subprocess.run(
                ["git", "add", "live_status.json"],
                cwd=self._sync_tmp_dir,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["git", "commit", "--amend", "--allow-empty", "-m", "Live tournament snapshot"]
                if (self._sync_tmp_dir / ".git" / "refs" / "heads" / self.sync_branch).exists()
                else ["git", "commit", "-m", "Live tournament snapshot"],
                cwd=self._sync_tmp_dir,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["git", "push", "--force", "origin", self.sync_branch],
                cwd=self._sync_tmp_dir,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
            )
        except Exception:
            # Never fail a chess match because of a live-status push hiccup
            pass
