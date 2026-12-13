# Round 19 Diagnostic & Struggle Report (medium_l1)

- **Date:** 2026-12-13 | **Season:** 1 | **Tiers:** `L1=medium/L2=low/L3=low`
- **Caps:** Match cap `$4.00` | Round cap `unlimited`
- **Total Spend:** `$11.3430` across 12 games (1233 LLM moves)
- **Terminations:** `{'threefold_repetition': 2, 'checkmate': 5, 'adjudicated_stockfish': 3, 'stalemate': 2}`

## Executive Struggle Totals
- **Illegal move attempts:** 132 (22 while in check) | **Assisted recoveries:** 126 | **Random fallbacks:** 0
- **Transport/Format issues:** 1 API errors | 26 cascade events (21 empty-content starvations) | 17 non-JSON parses
- **Latency / Cost outliers:** 210 slow moves (>=20s) | 11 expensive moves (>=$0.08) | 0 games hit match cost cap
- **Chess quality:** 96 blunders (>=300cp) | 67 mistakes (150-299cp) | 9 winning-position throws (>=+300cp lost/drawn)

## Per-Model Diagnostic Matrix

| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | Gemini 4 Hydrogen | 0-1 (adjudicated_stockfish) | 28.2 (4/20/35) | 1/1 | 0 (0) | 0 | 0/2/2 | 21.9s/53.4s | 2602/7172 (2594) | $1.5998 |
| L1 | Gemini 4 Carbon | 0-1 (adjudicated_stockfish) | 28.4 (2/10/40) | 1/3 | 0 (0) | 0 | 0/1/0 | 27.7s/115.6s | 1335/4834 (1328) | $2.2916 |
| L1 | Claude Fable 5.2 | 0-1 (checkmate) | 28.6 (4/38/—) | 0/3 | 1 (0) | 0 | 0/4/0 | 30.5s/259.2s | 1475/5561 (1442) | $1.7722 |
| L1 | GPT-6.2 Sol | 1-0 (adjudicated_stockfish) | 42.1 (10/66/38) | 3/5 | 1 (0) | 0 | 0/0/0 | 11.8s/34.8s | 648/1979 (613) | $0.5957 |
| L1 | GPT-6.2 Astra | 0-1 (checkmate) | 42.9 (9/47/47) | 3/2 | 0 (0) | 0 | 0/0/0 | 12.6s/30.5s | 326/850 (310) | $1.3236 |
| L1 | Gemini 4 Argon | 1-0 (adjudicated_stockfish) | 47.8 (7/64/48) | 3/7 | 0 (0) | 0 | 0/0/0 | 6.6s/35.5s | 194/1608 (187) | $0.5118 |
| L1 | Gemini 4 Neon | 0-1 (checkmate) | 65.4 (9/57/78) | 4/3 | 0 (0) | 0 | 0/0/0 | 13.7s/32.7s | 870/2692 (863) | $1.1296 |
| L1 | GPT-6.3 Astra | 0-1 (checkmate) | 81.2 (4/112/—) | 2/3 | 0 (0) | 0 | 0/0/0 | 7.6s/30.8s | 251/1450 (235) | $0.3638 |
| L2 | Gemini 3.8 Flash | 0-1 (checkmate) | 15.1 (3/25/7) | 0/0 | 0 (0) | 0 | 0/0/0 | 4.0s/21.1s | 276/1352 (269) | $0.0552 |
| L2 | Claude Opus 5.5 | 1-0 (checkmate) | 26.6 (6/35/—) | 0/1 | 0 (0) | 0 | 0/0/0 | 5.2s/13.6s | 332/1100 (304) | $0.2424 |
| L2 | Claude Sonnet 5.5 | 0-1 (checkmate) | 58.1 (13/54/93) | 2/0 | 4 (0) | 0 | 0/0/0 | 5.4s/23.1s | 569/2679 (0) | $0.2871 |
| L2 | DeepSeek V4.1 Flash | 1-0 (checkmate) | 75.3 (74/76/—) | 2/2 | 3 (0) | 0 | 0/0/0 | 0.8s/1.7s | 35/82 (0) | $0.0019 |
| L2 | Claude Haiku 5.5 | 1-0 (checkmate) | 90.1 (36/113/—) | 2/1 | 0 (0) | 0 | 0/0/0 | 7.2s/12.5s | 1155/2306 (1142) | $0.0170 |
| L2 | Kimi K3.1 Pro | 1/2-1/2 (stalemate) | 128.8 (5/183/127) | 7/5 | 2 (0) | 0 | 0/1/1 | 4.3s/19.9s | 758/3046 (705) | $0.4985 |
| L2 | Gemma 4 31B | 1/2-1/2 (stalemate) | 139.3 (10/163/154) | 7/5 | 7 (4) | 0 | 0/16/16 | 20.2s/127.9s | 1742/7621 (1506) | $0.0457 |
| L2 | GLM 5.3 | 1-0 (checkmate) | 160.7 (74/210/—) | 5/2 | 2 (0) | 0 | 0/0/0 | 5.1s/19.7s | 439/2177 (426) | $0.0253 |
| L3 | Meta Muse Spark | 1/2-1/2 (threefold_repetition) | 66.7 (13/92/40) | 2/2 | 1 (0) | 0 | 1/2/2 | 15.3s/50.5s | 1816/4130 (1403) | $0.2558 |
| L3 | DeepSeek V4 Pro | 1/2-1/2 (threefold_repetition) | 87.0 (16/127/31) | 3/2 | 7 (2) | 0 | 0/0/0 | 1.7s/3.0s | 35/71 (0) | $0.0100 |
| L3 | GPT-6 Luna | 1/2-1/2 (stalemate) | 88.6 (22/107/93) | 6/0 | 5 (0) | 0 | 0/0/0 | 4.8s/13.2s | 577/1748 (508) | $0.0231 |
| L3 | xAI Grok 4.3 | 1/2-1/2 (stalemate) | 94.6 (9/87/117) | 6/1 | 5 (0) | 0 | 0/0/0 | 16.1s/44.4s | 1156/3004 (1068) | $0.2419 |
| L3 | Llama 4 Maverick | 0-1 (adjudicated_stockfish) | 133.5 (202/223/87) | 11/7 | 20 (0) | 0 | 0/0/0 | 1.1s/3.1s | 32/78 (0) | $0.0214 |
| L3 | Ministral 14B | 0-1 (adjudicated_stockfish) | 143.0 (216/215/102) | 12/6 | 50 (6) | 0 | 0/0/0 | 1.4s/3.3s | 58/115 (0) | $0.0149 |
| L3 | MiniMax M3 | 1/2-1/2 (threefold_repetition) | 252.6 (308/225/—) | 7/2 | 17 (9) | 0 | 0/0/0 | 1.2s/2.4s | 40/72 (0) | $0.0063 |
| L3 | Mistral Large | 1/2-1/2 (threefold_repetition) | 272.0 (255/280/—) | 7/4 | 7 (1) | 0 | 0/0/0 | 1.4s/3.0s | 32/57 (0) | $0.0083 |

## Winning-Position Throws (>= +300cp Lost or Drawn)
- **[L3] Mistral Large** (white vs MiniMax M3): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] MiniMax M3** (black vs Mistral Large): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] DeepSeek V4 Pro** (white vs Meta Muse Spark): peaked at `+699cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Meta Muse Spark** (black vs DeepSeek V4 Pro): peaked at `+871cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] GPT-6 Luna** (white vs xAI Grok 4.3): peaked at `+10000cp`, finished `1/2-1/2` (`stalemate`)
- **[L3] xAI Grok 4.3** (black vs GPT-6 Luna): peaked at `+726cp`, finished `1/2-1/2` (`stalemate`)
- **[L2] Gemma 4 31B** (white vs Kimi K3.1 Pro): peaked at `+456cp`, finished `1/2-1/2` (`stalemate`)
- **[L2] Kimi K3.1 Pro** (black vs Gemma 4 31B): peaked at `+10000cp`, finished `1/2-1/2` (`stalemate`)
- **[L1] Gemini 4 Neon** (white vs GPT-6.2 Astra): peaked at `+619cp`, finished `0-1` (`checkmate`)

## Premature Threefold Repetitions While Ahead (>= 200cp)
- **[L3] Meta Muse Spark** (black): drew by threefold repetition at ply 67 while ahead `-791cp`

## Worst Blunders (Top 12)
- **[L3] Mistral Large** vs MiniMax M3 — Move 10 (white, ply 19): `Qd5+` (`+10000` -> `+816`, **-1000cp**, lat=3.0s, tok=50, retries=1)
- **[L3] Mistral Large** vs MiniMax M3 — Move 16 (white, ply 31): `Kc1` (`-889` -> `-10000`, **-1000cp**, lat=1.1s, tok=26, retries=0)
- **[L3] MiniMax M3** vs Mistral Large — Move 8 (black, ply 16): `Nxe5` (`-514` -> `+727`, **-1000cp**, lat=0.9s, tok=30, retries=0)
- **[L3] MiniMax M3** vs Mistral Large — Move 9 (black, ply 18): `Kd7` (`+665` -> `+10000`, **-1000cp**, lat=1.1s, tok=42, retries=1)
- **[L3] MiniMax M3** vs Mistral Large — Move 16 (black, ply 32): `Qxb2+` (`-10000` -> `-509`, **-1000cp**, lat=1.3s, tok=49, retries=1)
- **[L2] GLM 5.3** vs DeepSeek V4.1 Flash — Move 23 (black, ply 46): `Kg8` (`+880` -> `+10000`, **-1000cp**, lat=4.3s, tok=474, retries=0)
- **[L2] Claude Haiku 5.5** vs Claude Opus 5.5 — Move 26 (black, ply 52): `Qe2` (`+845` -> `+10000`, **-1000cp**, lat=11.7s, tok=1923, retries=0)
- **[L2] Claude Sonnet 5.5** vs Gemini 3.8 Flash — Move 41 (white, ply 81): `Ke2` (`-980` -> `-10000`, **-1000cp**, lat=3.2s, tok=276, retries=0)
- **[L3] DeepSeek V4 Pro** vs Meta Muse Spark — Move 20 (white, ply 39): `Qxh7+` (`+611` -> `-558`, **-1000cp**, lat=2.5s, tok=60, retries=1)
- **[L1] GPT-6.3 Astra** vs Claude Fable 5.2 — Move 29 (white, ply 57): `Qd7` (`-503` -> `-10000`, **-1000cp**, lat=30.8s, tok=1450, retries=0)
- **[L3] GPT-6 Luna** vs xAI Grok 4.3 — Move 22 (white, ply 43): `Rd2` (`+478` -> `-632`, **-1000cp**, lat=6.3s, tok=744, retries=0)
- **[L3] GPT-6 Luna** vs xAI Grok 4.3 — Move 58 (white, ply 115): `Qg7+` (`+10000` -> `+522`, **-1000cp**, lat=8.5s, tok=1193, retries=0)

## Illegal Move & Format Log
- **[L3] MiniMax M3** ply 6 (in_check=False, assisted=False): move=`g8` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Nc3 attacks nothing critical, d4-e4 pawns solid","move":"g8"}`
- **[L3] Ministral 14B** ply 7 (in_check=False, assisted=False): move=`e5` parse=`json_exact` finish=`stop` tok=59 raw=`{"check":"Black's Nf6 attacks e4, White's Nf3 is pinned to e4 by Bb4 (if it existed), but no immediate hanging pieces. Black's pawn on d5 is defended but vulnerable to e5 break.",
`
- **[L3] Ministral 14B** ply 9 (in_check=False, assisted=False): move=`Bxf6` parse=`json_exact` finish=`stop` tok=44 raw=`{"check":"Black's Nf6 pins White's Bf1, but Nf3 is safe. Black's pawn on d5 is undefended and can be captured.",
"move":"Bxf6"}`
- **[L3] MiniMax M3** ply 10 (in_check=False, assisted=False): move=`dxe4` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Nc3 attacks d5 pawn, must defend or trade","move":"dxe4"}`
- **[L3] MiniMax M3** ply 12 (in_check=False, assisted=False): move=`d5` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"d5 pawn attacks Nc3, Bf4 is developed and active","move":"d5"}`
- **[L3] Llama 4 Maverick** ply 14 (in_check=False, assisted=False): move=`e6` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"Qa4 is defended, d4 is safe, no immediate threats","move":"e6"}`
- **[L3] Mistral Large** ply 15 (in_check=False, assisted=False): move=`Nxd4` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"d4 pawn threatens Nc3, Bf4 eyes d6","move":"Nxd4"}`
- **[L3] Llama 4 Maverick** ply 18 (in_check=False, assisted=False): move=`Nbd7` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Qc2 eyes d5, Nc3 is safe, no immediate threats","move":"Nbd7"}`
- **[L3] MiniMax M3** ply 18 (in_check=True, assisted=False): move=`Qxe5` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"Qe5 checks, must capture or block","move":"Qxe5"}`
- **[L3] Ministral 14B** ply 19 (in_check=False, assisted=False): move=`Bd3` parse=`json_exact` finish=`stop` tok=38 raw=`{"check":"Black's e6 pawn is pinned by Qc2, White's Nc3 attacks f6 but is defended by Nf6","move":"Bd3"}`
- **[L3] Mistral Large** ply 19 (in_check=False, assisted=False): move=`O-O` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"Qe5 unprotected, Bf4 and Nc3 defend e4","move":"O-O"}`
- **[L3] Ministral 14B** ply 21 (in_check=False, assisted=False): move=`Bxf5` parse=`json_exact` finish=`stop` tok=34 raw=`{
  "check": "Black's b5 pawn is undefended, White can exploit with tactical play",
  "move": "Bxf5"
}`
- **[L3] MiniMax M3** ply 20 (in_check=True, assisted=False): move=`Kc6` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"Qd5 checks Kd7, must move king or block","move":"Kc6"}`
- **[L3] Mistral Large** ply 21 (in_check=False, assisted=False): move=`Qxa8` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Qd5 threatens Qxa8, Bf4 unopposed, Nc3 safe","move":"Qxa8"}`
- **[L3] Ministral 14B** ply 23 (in_check=False, assisted=False): move=`Qd2` parse=`json_exact` finish=`stop` tok=35 raw=`{"check":"Black's b5 pawn is undefended, White's Qd1 is attacked by Nxd5 recapture",
"move":"Qd2"}`
- **[L3] MiniMax M3** ply 22 (in_check=False, assisted=False): move=`Bd6` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Qb7 attacks Ra8, Bc8 undefended","move":"Bd6"}`
- **[L3] Mistral Large** ply 23 (in_check=False, assisted=False): move=`O-O` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Bf4 unprotected, black Qd8 eyes a5 and f6","move":"O-O"}`
- **[L3] Llama 4 Maverick** ply 26 (in_check=False, assisted=False): move=`Nbd7` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Nf4 is active, Qc3 is somewhat exposed, d4 is defended","move":"Nbd7"}`
- **[L3] MiniMax M3** ply 24 (in_check=True, assisted=False): move=`Kxd5` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"King on e7 in check from Nd5, must capture or move","move":"Kxd5"}`
- **[L3] Ministral 14B** ply 27 (in_check=False, assisted=False): move=`Bxf4` parse=`json_exact` finish=`stop` tok=37 raw=`{"check":"Black's Nh5 attacks g3, Qc3 is undefended, Bxf4 opens file for Rf8",
"move":"Bxf4"}`
- **[L3] MiniMax M3** ply 24 (in_check=True, assisted=True): move=`Kxd5` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"King on e7 in check from Nd5, must capture or move","move":"Kxd5"}`
- **[L3] Llama 4 Maverick** ply 28 (in_check=False, assisted=False): move=`Qd8xc6` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Qc6 is undefended and under attack, Kg8 is somewhat exposed","move":"Qd8xc6"}`
- **[L3] MiniMax M3** ply 26 (in_check=False, assisted=False): move=`Bxe5` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Be5 attacks Bd5 and Rh8, no immediate threats","move":"Bxe5"}`
- **[L3] Ministral 14B** ply 29 (in_check=False, assisted=False): move=`Qd2` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"Black Qc8 pins Nf4 to Qxc6, White Qc3 is undefended, Black Nb8 attacks Pd4",
"move":"Qd2"}`
- **[L3] Mistral Large** ply 27 (in_check=False, assisted=False): move=`Bxd5` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Bd5 undefended, Be5 pins Qd6 to Ke7","move":"Bxd5"}`
- **[L3] Ministral 14B** ply 29 (in_check=False, assisted=True): move=`Nxd5` parse=`json_exact` finish=`stop` tok=37 raw=`{"check":"Black Qc8 defends e4, Nxd5 recaptures safely, Qxc6 is defended by Qc8","move":"Nxd5"}`
- **[L3] MiniMax M3** ply 28 (in_check=True, assisted=False): move=`Bxf6` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"King on e7 in check from Bf6, must capture bishop or move king","move":"Bxf6"}`
- **[L3] Ministral 14B** ply 31 (in_check=False, assisted=False): move=`Bxf7+` parse=`json_exact` finish=`stop` tok=41 raw=`{"check":"Black Qc8 defends e6, but Nf3 is pinned by Qc3; Bxf7+ hangs if not careful",
"move":"Bxf7+"}`
- **[L3] Mistral Large** ply 29 (in_check=False, assisted=False): move=`Bxh8` parse=`json_exact` finish=`stop` tok=31 raw=`{"check":"Bf6+ pins king, Qd6 unprotected, Ra8/Rh8 hanging","move":"Bxh8"}`
- **[L3] Ministral 14B** ply 31 (in_check=False, assisted=True): move=`Bxf7+` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Black's Qc8 pins Nf3; Bd7 hangs after Bxf7+","move":"Bxf7+"}`
- **[L3] MiniMax M3** ply 32 (in_check=False, assisted=False): move=`Bxf2` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Qb4 attacks nothing critical, Bd5 undefended","move":"Bxf2"}`
- **[L3] Mistral Large** ply 33 (in_check=True, assisted=False): move=`Qxb2` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Qb2 checks Kc1, only Kb1 or Qxb2 legal","move":"Qxb2"}`
- **[L3] Ministral 14B** ply 37 (in_check=False, assisted=False): move=`Bd3` parse=`json_exact` finish=`stop` tok=31 raw=`{"check":"Black's Qc8 attacks f5, Nf3 is pinned to Qxc6 recapture","move":"Bd3"}`
- **[L3] Ministral 14B** ply 39 (in_check=False, assisted=False): move=`Qc2` parse=`json_exact` finish=`stop` tok=43 raw=`{"check":"Black's Qc8 attacks f5, Nf3 is pinned to Qc2, Bd2 defends but leaves Kd1 exposed to Ra8","move":"Qc2"}`
- **[L3] Ministral 14B** ply 43 (in_check=False, assisted=False): move=`Qc2` parse=`json_exact` finish=`stop` tok=55 raw=`{
  "check": "Black Qb7 attacks f3, Nf3 is hanging if not defended. Bd2 blocks Qb7's diagonal but leaves Kd1 exposed to Qb7-c8.",
  "move": "Qc2"
}`
- **[L3] MiniMax M3** ply 40 (in_check=False, assisted=False): move=`Rd8` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Rook on d1 attacks nothing, king safe on f6","move":"Rd8"}`
- **[L3] Ministral 14B** ply 45 (in_check=False, assisted=False): move=`Bxb4` parse=`json_exact` finish=`stop` tok=41 raw=`{
  "check": "Black Qc8 pins Nf3, Bxb4 recaptures safely, Qb7 eyes e4",
  "move": "Bxb4"
}`
- **[L3] MiniMax M3** ply 42 (in_check=True, assisted=False): move=`Kxd6` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Rd6 checks Kf6, must capture or move king","move":"Kxd6"}`
- **[L3] Ministral 14B** ply 47 (in_check=True, assisted=False): move=`Kc1` parse=`json_exact` finish=`stop` tok=33 raw=`{"check":"King on d1 is in check by Qc2; must capture, block, or move king immediately",
"move":"Kc1"}`
- **[L3] MiniMax M3** ply 42 (in_check=True, assisted=True): move=`Kxd6` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"Rd6 checks, must capture or move king","move":"Kxd6"}`

## Reasoning Cascade, Starvation & Transport Fallback Log
- **[L2] Gemma 4 31B** ply 29: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L3] Meta Muse Spark** ply 34: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Modal)
- **[L2] Gemma 4 31B** ply 45: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L2] Gemma 4 31B** ply 45: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L1] Claude Fable 5.2** ply 40: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Claude Fable 5.2** ply 40: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#2` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Claude Fable 5.2** ply 40: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#3` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L3] Meta Muse Spark** ply 52: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Fireworks)
- **[L2] Gemma 4 31B** ply 59: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L2] Gemma 4 31B** ply 63: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L2] Gemma 4 31B** ply 63: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L2] Gemma 4 31B** ply 63: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Friendli)
- **[L2] Gemma 4 31B** ply 63: `empty_content_stepdown` `{"effort": "minimal", "exclude": true}` -> `{"effort": "none", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L2] Gemma 4 31B** ply 67: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=PrimeIntellect)
- **[L2] Gemma 4 31B** ply 69: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=CoreWeave)
- **[L1] Claude Fable 5.2** ply 52: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] Gemma 4 31B** ply 85: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4098, consecutive_strike=1, provider=Amazon Bedrock)
- **[L2] Kimi K3.1 Pro** ply 98: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Relace)
- **[L2] Gemma 4 31B** ply 107: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L2] Gemma 4 31B** ply 109: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=PrimeIntellect)
- **[L2] Gemma 4 31B** ply 111: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=3, provider=ModelRun)
- **[L2] Gemma 4 31B** ply 115: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4099, consecutive_strike=1, provider=Amazon Bedrock)
- **[L2] Gemma 4 31B** ply 117: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=Friendli)
- **[L1] Gemini 4 Carbon** ply 84: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Hydrogen** ply 125: `empty_content_stepdown` `{"effort": "medium", "exclude": true}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=8192, consecutive_strike=1, provider=Google AI Studio)
- **[L1] Gemini 4 Hydrogen** ply 139: `empty_content_stepdown` `{"effort": "medium", "exclude": true}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=8192, consecutive_strike=1, provider=Google AI Studio)

## API & Timeout Errors
- **[L3] Meta Muse Spark** ply 48 (attempt 0): `OpenRouter HTTP 400: {"error":{"message":"Reasoning is mandatory for this endpoint and cannot be disabled.","code":400,"metadata":{"provider_name":null}}}`
