# Round 16 Diagnostic & Struggle Report (medium_l1)

- **Date:** 2026-12-07 | **Season:** 1 | **Tiers:** `L1=medium/L2=low/L3=low`
- **Caps:** Match cap `$4.00` | Round cap `unlimited`
- **Total Spend:** `$4.6318` across 12 games (1076 LLM moves)
- **Terminations:** `{'threefold_repetition': 5, 'checkmate': 6, 'insufficient_material': 1}`

## Executive Struggle Totals
- **Illegal move attempts:** 208 (21 while in check) | **Assisted recoveries:** 191 | **Random fallbacks:** 4
- **Transport/Format issues:** 12 API errors | 73 cascade events (31 empty-content starvations) | 11 non-JSON parses
- **Latency / Cost outliers:** 102 slow moves (>=20s) | 1 expensive moves (>=$0.08) | 0 games hit match cost cap
- **Chess quality:** 128 blunders (>=300cp) | 69 mistakes (150-299cp) | 11 winning-position throws (>=+300cp lost/drawn)

## Per-Model Diagnostic Matrix

| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | GPT-6.2 Astra | 0-1 (checkmate) | 13.2 (3/21/8) | 0/0 | 0 (0) | 0 | 0/0/0 | 8.9s/23.6s | 171/497 (156) | $0.4259 |
| L1 | Claude Fable 5.2 | 1-0 (checkmate) | 19.9 (7/25/—) | 0/1 | 0 (0) | 0 | 0/1/1 | 10.5s/57.0s | 526/2932 (512) | $0.6975 |
| L1 | GPT-6.2 Sol | 1-0 (checkmate) | 26.8 (15/42/14) | 0/1 | 1 (0) | 0 | 0/0/0 | 14.0s/43.6s | 387/1305 (354) | $0.2138 |
| L1 | Gemini 4 Hydrogen | 0-1 (checkmate) | 33.6 (5/46/32) | 1/1 | 0 (0) | 0 | 1/10/2 | 13.4s/85.9s | 1018/3156 (1011) | $0.3528 |
| L1 | Gemini 4 Argon | 1-0 (checkmate) | 40.8 (6/68/25) | 1/2 | 0 (0) | 0 | 0/1/0 | 7.3s/23.1s | 82/315 (71) | $0.1632 |
| L1 | Gemini 4 Neon | 0-1 (checkmate) | 43.8 (5/28/66) | 1/2 | 0 (0) | 0 | 1/14/0 | 19.1s/85.7s | 748/2244 (741) | $0.7253 |
| L1 | Gemini 4 Carbon | 0-1 (checkmate) | 51.4 (6/11/93) | 3/1 | 0 (0) | 0 | 0/2/2 | 17.0s/74.2s | 442/3508 (431) | $0.6213 |
| L1 | Claude Sonnet 5.5 | 1-0 (checkmate) | 92.9 (7/129/—) | 3/2 | 0 (0) | 0 | 0/0/0 | 5.9s/14.3s | 594/1500 (0) | $0.1868 |
| L2 | Gemini 3.8 Flash | 0-1 (checkmate) | 56.2 (6/78/—) | 1/1 | 0 (0) | 0 | 0/1/0 | 5.6s/23.6s | 332/1437 (326) | $0.0391 |
| L2 | Claude Haiku 5.5 | 1/2-1/2 (threefold_repetition) | 65.9 (16/94/56) | 2/3 | 0 (0) | 0 | 0/0/0 | 5.9s/11.8s | 904/2012 (891) | $0.0224 |
| L2 | Kimi K3.1 Pro | 1/2-1/2 (threefold_repetition) | 80.2 (2/127/60) | 2/4 | 3 (1) | 0 | 0/1/1 | 5.7s/16.1s | 550/1544 (521) | $0.2630 |
| L2 | Claude Opus 5.5 | 0-1 (checkmate) | 118.0 (6/168/—) | 3/0 | 0 (0) | 0 | 0/0/0 | 4.9s/14.6s | 292/1075 (245) | $0.2015 |
| L2 | DeepSeek V4 Pro | 1/2-1/2 (threefold_repetition) | 160.0 (5/244/111) | 7/3 | 8 (4) | 0 | 0/8/8 | 9.5s/98.9s | 203/2629 (194) | $0.0288 |
| L2 | DeepSeek V4.1 Flash | 1/2-1/2 (threefold_repetition) | 165.5 (14/251/111) | 5/4 | 10 (1) | 0 | 0/0/0 | 1.3s/7.7s | 101/2106 (0) | $0.0052 |
| L2 | Gemma 4 31B | 1/2-1/2 (threefold_repetition) | 172.2 (15/208/202) | 9/5 | 5 (1) | 0 | 0/10/10 | 18.6s/83.0s | 836/3294 (710) | $0.0167 |
| L2 | GLM 5.3 | 1/2-1/2 (threefold_repetition) | 189.9 (12/222/233) | 9/6 | 5 (1) | 0 | 1/2/2 | 5.9s/27.1s | 573/1881 (453) | $0.0700 |
| L3 | xAI Grok 4.3 | 0-1 (checkmate) | 118.4 (42/156/107) | 5/2 | 2 (0) | 0 | 0/1/0 | 17.9s/105.3s | 1272/2963 (1227) | $0.1470 |
| L3 | Meta Muse Spark | 1/2-1/2 (insufficient_material) | 119.6 (11/179/113) | 9/5 | 12 (0) | 0 | 9/5/5 | 7.0s/27.9s | 944/3803 (699) | $0.3448 |
| L3 | GPT-6 Luna | 1/2-1/2 (insufficient_material) | 136.3 (22/163/145) | 12/3 | 4 (0) | 0 | 0/0/0 | 6.0s/15.2s | 601/1603 (543) | $0.0262 |
| L3 | Llama 4 Maverick | 1/2-1/2 (threefold_repetition) | 174.5 (177/74/241) | 9/3 | 22 (0) | 0 | 0/15/0 | 2.3s/12.6s | 35/72 (0) | $0.0139 |
| L3 | Ministral 14B | 1/2-1/2 (threefold_repetition) | 190.6 (238/94/240) | 10/7 | 50 (0) | 2 | 0/2/0 | 1.6s/3.2s | 66/114 (0) | $0.0119 |
| L3 | MiniMax M3 | 0-1 (checkmate) | 193.5 (104/193/260) | 9/2 | 39 (1) | 2 | 0/0/0 | 4.9s/19.9s | 670/2072 (0) | $0.0338 |
| L3 | Llama 4 Scout | 1/2-1/2 (threefold_repetition) | 270.9 (275/433/78) | 15/5 | 29 (12) | 0 | 0/0/0 | 1.3s/2.2s | 34/49 (0) | $0.0039 |
| L3 | Mistral Large | 1/2-1/2 (threefold_repetition) | 274.9 (222/400/145) | 12/6 | 18 (0) | 0 | 0/0/0 | 2.3s/5.8s | 36/85 (0) | $0.0169 |

## Winning-Position Throws (>= +300cp Lost or Drawn)
- **[L3] Mistral Large** (black vs Llama 4 Scout): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Llama 4 Maverick** (black vs Ministral 14B): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] DeepSeek V4.1 Flash** (black vs DeepSeek V4 Pro): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Claude Haiku 5.5** (white vs Kimi K3.1 Pro): peaked at `+1008cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Kimi K3.1 Pro** (black vs Claude Haiku 5.5): peaked at `+651cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] MiniMax M3** (white vs xAI Grok 4.3): peaked at `+10000cp`, finished `0-1` (`checkmate`)
- **[L3] GPT-6 Luna** (white vs Meta Muse Spark): peaked at `+10000cp`, finished `1/2-1/2` (`insufficient_material`)
- **[L3] Meta Muse Spark** (black vs GPT-6 Luna): peaked at `+10000cp`, finished `1/2-1/2` (`insufficient_material`)
- **[L2] GLM 5.3** (white vs Gemma 4 31B): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Gemma 4 31B** (black vs GLM 5.3): peaked at `+877cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L1] Gemini 4 Carbon** (white vs Gemini 4 Neon): peaked at `+914cp`, finished `0-1` (`checkmate`)

## Premature Threefold Repetitions While Ahead (>= 200cp)
- **[L3] Mistral Large** (black): drew by threefold repetition at ply 93 while ahead `-1032cp`
- **[L3] Llama 4 Maverick** (black): drew by threefold repetition at ply 121 while ahead `-1151cp`
- **[L2] Claude Haiku 5.5** (white): drew by threefold repetition at ply 92 while ahead `+788cp`

## Worst Blunders (Top 12)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 16 (white, ply 31): `Bd2` (`-1177` -> `-10000`, **-1000cp**, lat=1.2s, tok=38, retries=1)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 18 (white, ply 35): `Bc1` (`-892` -> `-10000`, **-1000cp**, lat=1.9s, tok=39, retries=1)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 21 (white, ply 41): `Ke1` (`-1262` -> `-10000`, **-1000cp**, lat=1.1s, tok=41, retries=1)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 24 (white, ply 47): `Bxd4` (`-1040` -> `-10000`, **-1000cp**, lat=1.5s, tok=37, retries=1)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 25 (white, ply 49): `Ke1` (`-1177` -> `-10000`, **-1000cp**, lat=1.4s, tok=42, retries=1)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 16 (black, ply 32): `Qf3` (`-10000` -> `-860`, **-1000cp**, lat=4.8s, tok=58, retries=1)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 19 (black, ply 38): `Qg2` (`-10000` -> `-1305`, **-1000cp**, lat=1.6s, tok=31, retries=0)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 21 (black, ply 42): `Qg6` (`-10000` -> `-1208`, **-1000cp**, lat=3.3s, tok=49, retries=1)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 24 (black, ply 48): `Qf4+` (`-10000` -> `-1177`, **-1000cp**, lat=1.6s, tok=23, retries=0)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 25 (black, ply 50): `Qc1+` (`-10000` -> `-979`, **-1000cp**, lat=1.4s, tok=28, retries=0)
- **[L3] Ministral 14B** vs Llama 4 Maverick — Move 44 (white, ply 87): `Kh2` (`-1112` -> `-10000`, **-1000cp**, lat=1.6s, tok=69, retries=1)
- **[L3] Ministral 14B** vs Llama 4 Maverick — Move 45 (white, ply 89): `Kg1` (`-1361` -> `-10000`, **-1000cp**, lat=13.7s, tok=99, retries=3)

## Illegal Move & Format Log
- **[L3] Ministral 14B** ply 5 (in_check=False, assisted=False): move=`Nf3` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"Black's e6 blocks d5, Nf3 develops safely, no immediate threats",
"move":"Nf3"}`
- **[L3] Ministral 14B** ply 9 (in_check=False, assisted=False): move=`Bxf6` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Black's knight on f6 is undefended, White's bishop on c1 is safe","move":"Bxf6"}`
- **[L3] MiniMax M3** ply 7 (in_check=False, assisted=False): move=`e4` parse=`san_regex` finish=`stop` tok=118 raw=`{
  "board": "r1bqkbnr/pp1ppppp/2n5/8/3pP3/5N2/PPP2PPP/RNBQKB1R w KQkq - 0 4",
  "side_to_move": "white",
  "moves_played": ["e4", "c5", "Nf3", "Nc6", "d4", "cxd4"],
  "current_pos`
- **[L3] Llama 4 Scout** ply 9 (in_check=False, assisted=False): move=`Nc4` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Nf3 is safe, opponent has no immediate threats","move":"Nc4"}`
- **[L3] Llama 4 Scout** ply 11 (in_check=False, assisted=False): move=`Nc3` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Nc3 and Nf3 threaten, Nxe4 is captured","move":"Nc3"}`
- **[L3] Ministral 14B** ply 15 (in_check=False, assisted=False): move=`e5` parse=`json_exact` finish=`stop` tok=43 raw=`{"check":"Black's e5 pawn is undefended, White's queen on c2 is safe but e4 push may open lines for Black's knight on b6",
"move":"e5"}`
- **[L3] Mistral Large** ply 14 (in_check=False, assisted=False): move=`Nxc3` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Qd7 undefended, Nc3 attacks Ne4, e2-e4 threat","move":"Nxc3"}`
- **[L3] Ministral 14B** ply 17 (in_check=False, assisted=False): move=`Qd2` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"Black's Nb6 attacks Qc3, Qc3 also hangs to Rc8","move":"Qd2"}`
- **[L3] Llama 4 Maverick** ply 20 (in_check=False, assisted=False): move=`Be7` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Qd3 is safe, Bc4 puts pressure on f7 and e6","move":"Be7"}`
- **[L3] Ministral 14B** ply 21 (in_check=False, assisted=False): move=`Nxc4` parse=`json_exact` finish=`stop` tok=41 raw=`{"check":"Black's Qd6 pins White's Bc4; Nxc4 recaptures safely, but Qd3+ is a strong threat if ignored","move":"Nxc4"}`
- **[L3] Llama 4 Scout** ply 19 (in_check=True, assisted=False): move=`Ke2` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Qe2 is under attack, K is in check","move":"Ke2"}`
- **[L3] Ministral 14B** ply 25 (in_check=False, assisted=False): move=`Bxf7+` parse=`json_exact` finish=`stop` tok=34 raw=`{"check":"Black king on f7 is exposed to Bxf7+, Qxd6 opens diagonal for Bxf7+","move":"Bxf7+"}`
- **[L3] Llama 4 Maverick** ply 28 (in_check=False, assisted=False): move=`Rac8` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"d6 is defended, Be6 is safe, Kf7 is relatively safe","move":"Rac8"}`
- **[L3] Mistral Large** ply 24 (in_check=False, assisted=False): move=`Qxc3` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"White's Bd3 and Nc3 hang, Qe4 threat on e7","move":"Qxc3"}`
- **[L3] Ministral 14B** ply 29 (in_check=False, assisted=False): move=`Bd3` parse=`json_exact` finish=`stop` tok=48 raw=`{"check":"Black's e5 pawn is undefended, White's bishop on c4 is attacked by Nc6 (if ...Nb6-b4), Rd8 is a latent threat",
"move":"Bd3"}`
- **[L3] Llama 4 Scout** ply 25 (in_check=True, assisted=False): move=`h3` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Kd1 is in check, Qe4+ already played","move":"h3"}`
- **[L3] Ministral 14B** ply 31 (in_check=False, assisted=False): move=`Bxe6` parse=`json_exact` finish=`stop` tok=39 raw=`{"check":"Black's bishop on e6 is undefended, White's rook on d1 is safe but pawn on d4 is weak",
"move":"Bxe6"}`
- **[L3] Ministral 14B** ply 31 (in_check=False, assisted=True): move=`Bxe6` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"Black's bishop on e6 is undefended and hanging; White can win material immediately","move":"Bxe6"}`
- **[L3] Llama 4 Scout** ply 27 (in_check=True, assisted=False): move=`Kc1` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"K exposed, Rf1 in danger, need to move Kd1","move":"Kc1"}`
- **[L3] Mistral Large** ply 28 (in_check=False, assisted=False): move=`Bxc3+` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"Black's queen eyes f2, bishop pins knight, rook on e8 active","move":"Bxc3+"}`
- **[L3] Llama 4 Scout** ply 29 (in_check=False, assisted=False): move=`Qe4` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Kd1 is in danger, Qd5 attacks","move":"Qe4"}`
- **[L3] Llama 4 Scout** ply 31 (in_check=False, assisted=False): move=`Nc5` parse=`json_exact` finish=`stop` tok=18 raw=`{"check":"Kd1 is safe, no immediate threats","move":"Nc5"}`
- **[L3] Mistral Large** ply 32 (in_check=False, assisted=False): move=`Qxb2` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"White's Bd2 eyes b4, rook on a1 is undefended","move":"Qxb2"}`
- **[L3] Ministral 14B** ply 33 (in_check=False, assisted=False): move=`Rd8` parse=`json_exact` finish=`stop` tok=36 raw=`{"check":"Black's king is exposed on e8, Rd1 attacks e1, Bg5 pins Nf6 to e4","move":"Rd8"}`
- **[L3] Llama 4 Maverick** ply 34 (in_check=False, assisted=False): move=`Nxd4` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Nxd4 is safe, d6 pawn is weak, K is exposed","move":"Nxd4"}`
- **[L3] Ministral 14B** ply 35 (in_check=False, assisted=False): move=`Rxd4+` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Bd7 is pinned to K, Rxd4+ wins material","move":"Rxd4+"}`
- **[L3] Llama 4 Scout** ply 35 (in_check=False, assisted=False): move=`Rf2` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Black's Qh1 undefended, g4 not threatened","move":"Rf2"}`
- **[L3] Mistral Large** ply 36 (in_check=False, assisted=False): move=`Rxe2+` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"White's rook on f1 is hanging, queen on h1 trapped","move":"Rxe2+"}`
- **[L3] Llama 4 Maverick** ply 38 (in_check=False, assisted=False): move=`Bg4` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"Nf5 is attacking d6, Rd2 defends d4","move":"Bg4"}`
- **[L3] Llama 4 Scout** ply 37 (in_check=True, assisted=False): move=`Ke2` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"King is in check, must move out of check","move":"Ke2"}`
- **[L3] MiniMax M3** ply 15 (in_check=False, assisted=False): move=`e4` parse=`san_regex` finish=`stop` tok=302 raw=`{
  "board": [
    ["r", ".", "b", "q", "k", ".", ".", "r"],
    ["p", "p", ".", ".", "b", "p", "p", "p"],
    [".", ".", "n", "p", "p", "n", ".", "."],
    [".", ".", ".", ".", ".`
- **[L3] Llama 4 Scout** ply 39 (in_check=False, assisted=False): move=`Bg5` parse=`json_exact` finish=`stop` tok=19 raw=`{"check":"Black queen is under attack, g4 hangs","move":"Bg5"}`
- **[L3] MiniMax M3** ply 15 (in_check=False, assisted=True): move=`e4` parse=`json_exact` finish=`stop` tok=7 raw=`{"move":"e4"}`
- **[L3] Ministral 14B** ply 43 (in_check=False, assisted=False): move=`Rd1` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"Black's bishop on e7 is pinned to king by Rf1, White's rook on d3 is exposed to Bxf6+","move":"Rd1"}`
- **[L3] Ministral 14B** ply 43 (in_check=False, assisted=True): move=`Rd3` parse=`json_exact` finish=`stop` tok=36 raw=`{"check":"Black's bishop on e7 is undefended, White's rook on d1 is pinned by bishop on f6","move":"Rd3"}`
- **[L3] Llama 4 Scout** ply 41 (in_check=False, assisted=False): move=`Bg5` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Black's Qg2 puts pressure, Kd2 is somewhat exposed","move":"Bg5"}`
- **[L3] Mistral Large** ply 42 (in_check=False, assisted=False): move=`Qxh2` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"White's king is exposed, bishop on c1 is undefended","move":"Qxh2"}`
- **[L3] Ministral 14B** ply 45 (in_check=False, assisted=False): move=`Rd7` parse=`json_exact` finish=`stop` tok=52 raw=`{
  "check": "Black's Bg5 pins White's Rc1, but Rc1 is defended by Rc2. Nxd4 is hanging but defended by Qd3.",
  "move": "Rd7"
}`
- **[L3] Llama 4 Maverick** ply 46 (in_check=False, assisted=False): move=`b5` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"R attacked by b, d3 is defended, no immediate threats","move":"b5"}`
- **[L3] Llama 4 Scout** ply 43 (in_check=False, assisted=False): move=`Rf3` parse=`json_exact` finish=`stop` tok=19 raw=`{"check":"Qg6 under attack, g4 vulnerable","move":"Rf3"}`

## Reasoning Cascade, Starvation & Transport Fallback Log
- **[L2] Gemini 3.8 Flash** ply 14: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)
- **[L3] Llama 4 Maverick** ply 32: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 32: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] DeepSeek V4 Pro** ply 9: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=1, provider=Relace)
- **[L3] Llama 4 Maverick** ply 40: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 48: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 52: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Meta Muse Spark** ply 28: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=2048, strike=1, provider=Modal)
- **[L3] Llama 4 Maverick** ply 68: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L1] Claude Fable 5.2** ply 25: `empty_content_stepdown` `{"exclude": true, "max_tokens": 768}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, strike=1, provider=Azure)
- **[L3] Llama 4 Maverick** ply 82: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] Kimi K3.1 Pro** ply 30: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=2048, strike=1, provider=Parasail)
- **[L2] Gemma 4 31B** ply 16: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=2048, strike=1, provider=Parasail)
- **[L3] Llama 4 Maverick** ply 86: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] DeepSeek V4 Pro** ply 11: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=2, provider=Relace)
- **[L2] DeepSeek V4 Pro** ply 11: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=1, provider=Relace)
- **[L3] Ministral 14B** ply 89: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 89: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Llama 4 Maverick** ply 102: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 104: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] DeepSeek V4 Pro** ply 13: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=3, provider=Relace)
- **[L3] Llama 4 Maverick** ply 114: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 116: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 118: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 118: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L1] Gemini 4 Neon** ply 28: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)
- **[L3] Llama 4 Maverick** ply 120: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] DeepSeek V4 Pro** ply 15: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=2, provider=Relace)
- **[L2] DeepSeek V4 Pro** ply 15: `empty_content_stepdown` `{"effort": "minimal", "exclude": true}` -> `{"effort": "none", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=1, provider=Relace)
- **[L1] Gemini 4 Hydrogen** ply 29: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (HTTP 504: {"error":{"message":"The operation was aborted","code":504,"metadata":{"provider_name":"Google","previous_errors":[{"code":429,"message":"Pr)
- **[L1] Gemini 4 Hydrogen** ply 29: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#2` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)
- **[L2] DeepSeek V4 Pro** ply 17: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=3, provider=Relace)
- **[L2] DeepSeek V4 Pro** ply 17: `empty_content_stepdown` `{"effort": "minimal", "exclude": true}` -> `{"effort": "none", "exclude": true}` (finish_reason=length, completion_tokens=3072, strike=2, provider=Relace)
- **[L2] GLM 5.3** ply 31: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=2048, strike=1, provider=Modal)
- **[L1] Gemini 4 Neon** ply 32: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)
- **[L3] Meta Muse Spark** ply 56: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=2048, strike=2, provider=Modal)
- **[L3] xAI Grok 4.3** ply 38: `transient_retry` `{"effort": "minimal", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 60s)
- **[L1] Gemini 4 Hydrogen** ply 37: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)
- **[L2] Gemma 4 31B** ply 36: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=2048, strike=2, provider=CoreWeave)
- **[L1] Gemini 4 Neon** ply 34: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This m)

## API & Timeout Errors
- **[L1] Gemini 4 Hydrogen** ply 27 (attempt 0): `OpenRouter HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This model is currently experiencing high demand. Spikes in deman`
- **[L3] Meta Muse Spark** ply 98 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 108 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 110 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 110 (attempt 1): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 112 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 114 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 114 (attempt 1): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 130 (attempt 1): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L3] Meta Muse Spark** ply 132 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L2] GLM 5.3** ply 93 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
- **[L1] Gemini 4 Neon** ply 70 (attempt 0): `OpenRouter HTTP 503: {"error":{"message":"Provider returned error","code":503,"metadata":{"raw":"{\n  \"error\": {\n    \"code\": 503,\n    \"message\": \"This model is currently experiencing high demand. Spikes in deman`
