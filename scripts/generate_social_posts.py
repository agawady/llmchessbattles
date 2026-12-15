#!/usr/bin/env python3
"""Generate crisp, pure board-only 1080x1080 PNGs + captions with direct replay links for Instagram/X."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional

import chess
import chess.svg

ROOT_DIR = Path(__file__).resolve().parent.parent
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SITE_ORIGIN = "https://aichessbattles.com"


def _render_pure_board_html(fen: str, last_uci: str, flipped: bool = False) -> str:
    board = chess.Board(fen)
    last_move = chess.Move.from_uci(last_uci) if last_uci else None
    check_sq = board.king(board.turn) if board.is_check() else None
    board_svg = chess.svg.board(
        board,
        lastmove=last_move,
        check=check_sq,
        orientation=chess.BLACK if flipped else chess.WHITE,
        size=1080,
        coordinates=False,
        colors={
            "square light": "#eeeed2",
            "square dark": "#769656",
            "square light lastmove": "#f6f669",
            "square dark lastmove": "#baca2b",
        },
    )

    # Inject crisp Chess.com-style in-square coordinates (viewBox is 0 0 360 360, 45 units/sq)
    files = list("hgfedcba" if flipped else "abcdefgh")
    ranks = list("12345678" if flipped else "87654321")
    coord_els: list[str] = []
    for row, rk in enumerate(ranks):
        # Leftmost column (col=0): even row is light square (#eeeed2 -> dark text), odd row is dark square
        is_light = (row % 2 == 0)
        fill = "#769656" if is_light else "#eeeed2"
        coord_els.append(
            f'<text x="3.5" y="{row * 45 + 11.2:.1f}" '
            f'font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" '
            f'font-size="8.6" font-weight="700" fill="{fill}">{rk}</text>'
        )
    for col, fl in enumerate(files):
        # Bottom row (row=7): even col is dark square (#769656 -> light text), odd col is light square
        is_light = (col % 2 == 1)
        fill = "#769656" if is_light else "#eeeed2"
        coord_els.append(
            f'<text x="{col * 45 + 41.5:.1f}" y="355.2" text-anchor="end" '
            f'font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif" '
            f'font-size="8.6" font-weight="700" fill="{fill}">{fl}</text>'
        )
    board_svg = board_svg.replace("</svg>", "".join(coord_els) + "</svg>", 1)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1240px; overflow: hidden;
    background: #ffffff;
  }}
  .wrap {{
    width: 1080px; height: 1080px; margin-top: 80px;
  }}
  .wrap > svg {{ display: block; width: 1080px; height: 1080px; }}
</style>
</head>
<body><div class="wrap">{board_svg}</div></body>
</html>"""


def _screenshot_html(html_str: str, out_png: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_str)
        tmp_html = Path(f.name)
    profile_dir = Path(tempfile.mkdtemp(prefix="acb_chrome_"))
    raw_png = profile_dir / "raw.png"
    try:
        # Render the 1080x1080 board centered vertically (y=80..1160) inside a 1080x1240 Chrome capture
        # so macOS headless Chrome's bottom-edge wrap artifact stays outside the board, then center-crop
        # the exact 1080x1080 region with macOS sips.
        cmd = [
            CHROME_BIN,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            f"--user-data-dir={profile_dir}",
            "--window-size=1080,1240",
            f"--screenshot={raw_png}",
            tmp_html.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(
            ["sips", "-c", "1080", "1080", str(raw_png), "--out", str(out_png)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        tmp_html.unlink(missing_ok=True)
        shutil.rmtree(profile_dir, ignore_errors=True)


def generate_board_post(
    game_path: Path,
    out_dir: Path,
    headline_override: Optional[str] = None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    g = json.loads(game_path.read_text(encoding="utf-8"))
    moves = g["moves"]
    last_mv = moves[-1]
    moves_count = (g["total_plies"] + 1) // 2

    w_won = g["result"] == "1-0"
    b_won = g["result"] == "0-1"
    winner = g["white_name"] if w_won else g["black_name"] if b_won else "Draw"
    loser = g["black_name"] if w_won else g["white_name"] if b_won else ""
    w_delta = round(g["white_elo_after"] - g["white_elo_before"], 1)
    b_delta = round(g["black_elo_after"] - g["black_elo_before"], 1)

    move_prefix = f"{moves_count}..." if b_won else f"{moves_count}."
    if headline_override:
        headline = headline_override
    elif g["termination"] == "checkmate":
        headline = f"{winner} checkmates {loser} ({move_prefix} {last_mv['san']})"
    else:
        headline = f"{winner} defeats {loser} in {moves_count} moves"

    board_png = out_dir / "board.png"
    _screenshot_html(
        _render_pure_board_html(last_mv["fen_after"], last_mv["uci"], flipped=b_won),
        board_png,
    )

    game_url = f"{SITE_ORIGIN}/?game={g['game_id']}"
    caption = (
        f"♟️ {headline}\n\n"
        f"Round {g['matchday']} · {g['league_name']}\n"
        f"⬜ {g['white_name']}: {g['white_elo_after']:.0f} Elo ({w_delta:+.1f}) · {g['white_acpl']} Stockfish ACPL\n"
        f"⬛ {g['black_name']}: {g['black_elo_after']:.0f} Elo ({b_delta:+.1f}) · {g['black_acpl']} Stockfish ACPL\n"
        f"🎯 Result: {g['result']} ({g['termination'].replace('_', ' ')}, move {moves_count})\n\n"
        f"🔗 Replay full game move-by-move:\n"
        f"{game_url}\n\n"
        f"#chess #aichess #artificialintelligence #llm #stockfish #checkmate #aichessbattles"
    )
    (out_dir / "caption.txt").write_text(caption, encoding="utf-8")
    return {
        "game_id": g["game_id"],
        "game_url": game_url,
        "board_png": str(board_png),
        "caption_path": str(out_dir / "caption.txt"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate pure board-only 1080x1080 social post + direct replay caption.")
    parser.add_argument("--game", required=True, help="Path to finished game JSON")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--headline", default=None, help="Optional custom caption headline")
    args = parser.parse_args()

    res = generate_board_post(
        game_path=Path(args.game),
        out_dir=Path(args.out),
        headline_override=args.headline,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
