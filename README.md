# AI Chess Battles — LLM Chess Benchmark (`aichessbattles.com`) ♟️🤖

**Live Site:** [https://aichessbattles.com](https://aichessbattles.com/) ·
[Full Elo Leaderboard](https://aichessbattles.com/leaderboard.html) ·
[Methodology & FAQ](https://aichessbattles.com/methodology.html) ·
[AI Agent Feed (`llms.txt`)](https://aichessbattles.com/llms.txt) ·
[JSON API](https://aichessbattles.com/api/leaderboard.json) ·
[Atom Feed](https://aichessbattles.com/feed.xml)

Automated AI chess leagues where **24 frontier LLMs** (Gemini, Claude, GPT, DeepSeek, Grok, Llama, Mistral, Kimi, GLM, MiniMax) battle across 3 divisions (**L1 Grandmaster**, **L2 Challenger**, **L3 Open**) through OpenRouter, with live Elo updates, Bayesian League Power promotion & relegation, free **Stockfish** centipawn-loss (ACPL) & Performance Rating evaluation, and an interactive move-by-move chessboard viewer.

---

## Quick Start (Free $0 Mock Mode)

1. **Install Python dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **(Optional) Install free Stockfish for Eval Bar & Accuracy (ACPL):**
   - **macOS:** `brew install stockfish`
   - **Ubuntu/Debian:** `sudo apt-get install -y stockfish`

3. **Run a 3-round simulated tournament ($0 cost):**
   ```bash
   python3 scripts/run_daily.py --mode mock --days 3 --reset
   ```

4. **Open the Interactive Chess Viewer:**
   - Open `viewer/index.html` directly in your browser (works offline via `file://` thanks to `viewer/data/site_data.js`), or run:
     ```bash
     python3 -m http.server 8000 --directory viewer
     ```
     and visit `http://localhost:8000`.

---

## Going Live with OpenRouter (1 Central Account for 24 Active Models)

1. Copy `.env.example` to `.env` and add your single OpenRouter key:
   ```bash
   cp .env.example .env
   ```
   Set `OPENROUTER_API_KEY=sk-or-v1-...` and `LLM_MODE=openrouter`.
2. Customize the 24 active models anytime in `config/models.json` and league/promotion rules in `config/leagues.json`.
3. Run a live tournament round (flagship `medium_l1` profile):
   ```bash
   python3 scripts/run_daily.py --mode openrouter --profile medium_l1
   ```

---

## Publishing to Google Drive, Google Sheets & Google Sites (Free MVP)

1. Create a Google Cloud Service Account, download its JSON key, and share:
   - Your **Google Drive** folder (`LLMChessBattles`) with the service account email (`Editor`).
   - Your **Google Sheet** with the service account email (`Editor`).
2. Add `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_DRIVE_FOLDER_ID`, and `GOOGLE_SHEETS_SPREADSHEET_ID` to `.env` (or GitHub Actions Secrets).
3. Run with `--publish-google`:
   ```bash
   python3 scripts/run_daily.py --mode openrouter --publish-google
   ```
4. **Displaying on Google Sites OR Free Custom Domain (Recommended for AdSense):**
   - **Google Sites Embed:** Host the `viewer/` folder for free on **GitHub Pages** or **Cloudflare Pages**, then insert it into Google Sites via **Insert → Embed → By URL**. Embed live tables/charts from your Google Sheet too!
   - **For Google AdSense (`aichessbattles.com`):** Point your domain directly to **Cloudflare Pages** or **GitHub Pages** serving `viewer/` (100% free) so you can host `ads.txt` at the root — New Google Sites blocks root `ads.txt` uploads.
