# Round 17 Diagnostic & Struggle Report (medium_l1)

- **Date:** 2026-12-07 | **Season:** 1 | **Tiers:** `L1=medium/L2=low/L3=low`
- **Caps:** Match cap `$4.00` | Round cap `unlimited`
- **Total Spend:** `$10.0047` across 12 games (1376 LLM moves)
- **Terminations:** `{'checkmate': 6, 'threefold_repetition': 3, 'adjudicated_stockfish': 3}`

## Executive Struggle Totals
- **Illegal move attempts:** 276 (36 while in check) | **Assisted recoveries:** 221 | **Random fallbacks:** 13
- **Transport/Format issues:** 5 API errors | 304 cascade events (185 empty-content starvations) | 26 non-JSON parses
- **Latency / Cost outliers:** 296 slow moves (>=20s) | 6 expensive moves (>=$0.08) | 0 games hit match cost cap
- **Chess quality:** 106 blunders (>=300cp) | 70 mistakes (150-299cp) | 9 winning-position throws (>=+300cp lost/drawn)

## Per-Model Diagnostic Matrix

| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | Gemini 4 Argon | 0-1 (checkmate) | 10.8 (4/16/9) | 0/0 | 0 (0) | 0 | 0/0/0 | 7.7s/19.2s | 135/415 (125) | $0.2340 |
| L1 | Claude Fable 5.2 | 1-0 (checkmate) | 15.4 (20/18/11) | 0/0 | 0 (0) | 0 | 0/1/0 | 12.0s/136.5s | 683/5050 (670) | $1.6218 |
| L1 | Gemini 4 Hydrogen | 1-0 (adjudicated_stockfish) | 21.7 (5/24/23) | 0/2 | 0 (0) | 0 | 0/3/0 | 16.9s/47.4s | 2021/6866 (2014) | $1.2603 |
| L1 | GPT-6.2 Astra | 1-0 (checkmate) | 30.3 (1/39/32) | 1/1 | 0 (0) | 0 | 0/0/0 | 9.5s/23.3s | 204/531 (188) | $0.8746 |
| L1 | Gemini 4 Neon | 1-0 (checkmate) | 31.9 (2/43/32) | 2/1 | 0 (0) | 0 | 0/1/0 | 15.3s/58.5s | 783/2729 (776) | $0.9560 |
| L1 | Gemini 4 Carbon | 1-0 (adjudicated_stockfish) | 40.9 (4/23/54) | 2/1 | 0 (0) | 0 | 1/17/0 | 40.6s/295.7s | 1084/5213 (1074) | $1.9013 |
| L1 | Gemini 3.8 Flash | 0-1 (checkmate) | 44.1 (5/23/80) | 1/0 | 0 (0) | 0 | 0/0/0 | 12.8s/36.5s | 869/2246 (863) | $0.1722 |
| L1 | GPT-6.2 Sol | 1-0 (checkmate) | 50.5 (26/42/68) | 1/2 | 1 (0) | 0 | 0/0/0 | 18.0s/101.8s | 397/1943 (368) | $0.2409 |
| L2 | Claude Opus 5.5 | 0-1 (checkmate) | 56.2 (7/69/60) | 2/2 | 0 (0) | 0 | 0/0/0 | 4.2s/9.3s | 239/653 (150) | $0.5156 |
| L2 | GLM 5.3 | 0-1 (checkmate) | 68.5 (52/78/—) | 2/1 | 0 (0) | 0 | 0/0/0 | 3.6s/30.2s | 412/3380 (332) | $0.0219 |
| L2 | Claude Sonnet 5.5 | 1-0 (adjudicated_stockfish) | 70.9 (12/94/71) | 6/2 | 3 (0) | 0 | 0/0/0 | 5.3s/14.5s | 524/1390 (0) | $0.5398 |
| L2 | Claude Haiku 5.5 | 1-0 (adjudicated_stockfish) | 73.7 (3/70/87) | 5/5 | 2 (0) | 0 | 0/0/0 | 6.8s/15.3s | 1037/2771 (998) | $0.0469 |
| L2 | Kimi K3.1 Pro | 0-1 (checkmate) | 89.9 (4/92/106) | 4/4 | 11 (1) | 0 | 0/4/3 | 13.4s/80.4s | 893/6159 (705) | $0.6544 |
| L2 | DeepSeek V4.1 Flash | 1/2-1/2 (threefold_repetition) | 98.9 (12/141/69) | 2/3 | 2 (0) | 0 | 0/0/0 | 1.0s/3.9s | 32/59 (0) | $0.0027 |
| L2 | Gemma 4 31B | 1/2-1/2 (threefold_repetition) | 120.3 (14/178/58) | 4/1 | 3 (0) | 0 | 0/4/4 | 27.0s/104.0s | 1621/6868 (1347) | $0.0232 |
| L2 | xAI Grok 4.3 | 0-1 (checkmate) | 149.2 (6/225/—) | 5/0 | 0 (0) | 0 | 0/1/0 | 20.3s/92.3s | 1270/2775 (1263) | $0.0846 |
| L3 | GPT-6 Luna | 1/2-1/2 (threefold_repetition) | 50.8 (12/24/72) | 2/1 | 4 (1) | 0 | 0/0/0 | 5.0s/10.0s | 538/1204 (489) | $0.0222 |
| L3 | DeepSeek V4 Pro | 1/2-1/2 (threefold_repetition) | 75.2 (45/52/93) | 4/3 | 5 (4) | 0 | 0/178/166 | 99.2s/312.5s | 312/2899 (304) | $0.0699 |
| L3 | Mistral Large | 1/2-1/2 (threefold_repetition) | 143.6 (196/190/48) | 5/6 | 18 (0) | 2 | 4/32/0 | 9.5s/65.0s | 33/71 (0) | $0.0170 |
| L3 | Llama 4 Scout | 1/2-1/2 (threefold_repetition) | 171.3 (244/221/58) | 7/5 | 33 (6) | 1 | 0/6/0 | 2.9s/20.2s | 36/64 (0) | $0.0043 |
| L3 | Meta Muse Spark | 1-0 (checkmate) | 171.7 (22/109/266) | 9/2 | 7 (0) | 0 | 0/12/12 | 19.7s/74.4s | 2216/5249 (1592) | $0.5423 |
| L3 | Ministral 14B | 1-0 (adjudicated_stockfish) | 178.2 (167/178/180) | 16/12 | 62 (7) | 0 | 0/38/0 | 5.7s/45.1s | 119/4256 (0) | $0.0203 |
| L3 | MiniMax M3 | 1-0 (adjudicated_stockfish) | 191.9 (206/207/183) | 15/15 | 97 (4) | 8 | 0/4/0 | 13.8s/95.8s | 1718/8204 (0) | $0.1635 |
| L3 | Llama 4 Maverick | 1-0 (checkmate) | 207.0 (55/131/316) | 11/1 | 28 (13) | 2 | 0/3/0 | 1.5s/3.6s | 34/53 (0) | $0.0149 |

## Winning-Position Throws (>= +300cp Lost or Drawn)
- **[L2] xAI Grok 4.3** (white vs GLM 5.3): peaked at `+677cp`, finished `0-1` (`checkmate`)
- **[L3] Mistral Large** (white vs Llama 4 Scout): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Llama 4 Scout** (black vs Mistral Large): peaked at `+637cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] DeepSeek V4.1 Flash** (white vs Gemma 4 31B): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Gemma 4 31B** (black vs DeepSeek V4.1 Flash): peaked at `+463cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Claude Haiku 5.5** (black vs Claude Sonnet 5.5): peaked at `+795cp`, finished `1-0` (`adjudicated_stockfish`)
- **[L3] Llama 4 Maverick** (black vs Meta Muse Spark): peaked at `+665cp`, finished `1-0` (`checkmate`)
- **[L3] MiniMax M3** (black vs Ministral 14B): peaked at `+841cp`, finished `1-0` (`adjudicated_stockfish`)
- **[L3] GPT-6 Luna** (black vs DeepSeek V4 Pro): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)

## Premature Threefold Repetitions While Ahead (>= 200cp)
- **[L3] Mistral Large** (white): drew by threefold repetition at ply 88 while ahead `+1072cp`
- **[L3] GPT-6 Luna** (black): drew by threefold repetition at ply 141 while ahead `-10000cp`

## Worst Blunders (Top 12)
- **[L2] xAI Grok 4.3** vs GLM 5.3 — Move 25 (white, ply 49): `Rc1` (`-827` -> `-10000`, **-1000cp**, lat=92.3s, tok=1827, retries=0)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 11 (white, ply 21): `f3` (`+542` -> `-637`, **-1000cp**, lat=9.9s, tok=26, retries=0)
- **[L3] Mistral Large** vs Llama 4 Scout — Move 21 (white, ply 41): `Qxb7+` (`+10000` -> `+755`, **-1000cp**, lat=4.7s, tok=29, retries=1)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 10 (black, ply 20): `Qg5` (`-580` -> `+542`, **-1000cp**, lat=4.4s, tok=64, retries=2)
- **[L3] Llama 4 Scout** vs Mistral Large — Move 20 (black, ply 40): `Kc8` (`+959` -> `+10000`, **-1000cp**, lat=4.8s, tok=45, retries=1)
- **[L2] DeepSeek V4.1 Flash** vs Gemma 4 31B — Move 22 (white, ply 43): `Qd8+` (`+10000` -> `-206`, **-1000cp**, lat=0.6s, tok=29, retries=0)
- **[L2] Gemma 4 31B** vs DeepSeek V4.1 Flash — Move 21 (black, ply 42): `Rxe3` (`+512` -> `+10000`, **-1000cp**, lat=54.8s, tok=2881, retries=1)
- **[L2] Claude Sonnet 5.5** vs Claude Haiku 5.5 — Move 37 (white, ply 73): `Rd4` (`+652` -> `-364`, **-1000cp**, lat=4.2s, tok=435, retries=0)
- **[L2] Claude Haiku 5.5** vs Claude Sonnet 5.5 — Move 36 (black, ply 72): `Rf7` (`-435` -> `+652`, **-1000cp**, lat=5.7s, tok=890, retries=0)
- **[L1] Gemini 3.8 Flash** vs Gemini 4 Argon — Move 48 (white, ply 95): `Kc1` (`-1016` -> `-10000`, **-1000cp**, lat=6.0s, tok=526, retries=0)
- **[L3] Meta Muse Spark** vs Llama 4 Maverick — Move 36 (white, ply 71): `Kd6` (`+10000` -> `+846`, **-1000cp**, lat=28.8s, tok=3909, retries=0)
- **[L3] Meta Muse Spark** vs Llama 4 Maverick — Move 37 (white, ply 73): `b4` (`+10000` -> `+839`, **-1000cp**, lat=25.2s, tok=3679, retries=1)

## Illegal Move & Format Log
- **[L3] Ministral 14B** ply 5 (in_check=False, assisted=False): move=`Bc4` parse=`json_exact` finish=`stop` tok=38 raw=`{"check":"Black's e6 pawn blocks d5, but White's c4 pawn is exposed to Nc6 or ...Bb4+","move":"Bc4"}`
- **[L3] Ministral 14B** ply 7 (in_check=False, assisted=False): move=`Qd3` parse=`json_exact` finish=`stop` tok=31 raw=`{"check":"Black's Nf6 attacks e4, White's Nc3 is undefended and hangs","move":"Qd3"}`
- **[L3] Ministral 14B** ply 9 (in_check=False, assisted=False): move=`Bc1-c4` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Black's Nf6 attacks e4, White's Bc1 is undefended","move":"Bc1-c4"}`
- **[L3] MiniMax M3** ply 14 (in_check=False, assisted=False): move=`Nb4` parse=`json_exact` finish=`stop` tok=7 raw=`{"move":"Nb4"}`
- **[L3] Ministral 14B** ply 15 (in_check=False, assisted=False): move=`Bxf6` parse=`json_exact` finish=`stop` tok=51 raw=`{"check":"Black's Nxd4 hangs after Qd1+ and Bxf6+; White's Nf3 is defended by Qd1, but Bd2 is under attack by Bb4",
"move":"Bxf6"}`
- **[L3] Ministral 14B** ply 15 (in_check=False, assisted=True): move=`Qxd4` parse=`json_exact` finish=`stop` tok=45 raw=`{"check":"Black's Nxd4 is hanging, White can recapture with Qxd4 or Nxd4; also Qd1 is defended but Qb3 opens f2","move":"Qxd4"}`
- **[L3] Llama 4 Scout** ply 6 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Nf6 is under attack, e7 is vulnerable","move":"Na5"}`
- **[L3] Llama 4 Scout** ply 8 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=17 raw=`{"check":"Nc3 protected, Nf6 hanging","move":"Na5"}`
- **[L3] Llama 4 Scout** ply 12 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Nf6 is under attack, e7 is vulnerable","move":"Na5"}`
- **[L3] Mistral Large** ply 13 (in_check=False, assisted=False): move=`O-O` parse=`json_exact` finish=`stop` tok=36 raw=`{
"check": "Bf4 targets d6, Qd2 eyes a5, Nc3 defends e4",
"move": "O-O"
}`
- **[L3] Llama 4 Scout** ply 14 (in_check=False, assisted=False): move=`Nfd7` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"Nf6 under attack, e5 threatens","move":"Nfd7"}`
- **[L3] Mistral Large** ply 15 (in_check=False, assisted=False): move=`O-O` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Bf4 targets d6, Qd2 eyes c3, e5 threatens Nf6","move":"O-O"}`
- **[L3] Ministral 14B** ply 17 (in_check=False, assisted=False): move=`Qd1+` parse=`json_exact` finish=`stop` tok=44 raw=`{"check":"Black's Nxd4 hangs after Qd1+!; White's Nf3 is defended but Nc3 is exposed to Bb4 pin",
"move":"Qd1+"}`
- **[L3] Llama 4 Scout** ply 18 (in_check=False, assisted=False): move=`Qe7` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Qd2 is defended, threats on kingside","move":"Qe7"}`
- **[L3] Ministral 14B** ply 19 (in_check=False, assisted=False): move=`Bd3` parse=`json_exact` finish=`stop` tok=64 raw=`{"check":"Black's Nxd4 was met by Nxd5, opening e-file for rook. White's Qd1 is safe but Bd2 is pinned to Kd1 by Bc8. Black's Bc8 attacks Bd2 and e5 is weakly defended.",
"move":"B`
- **[L3] Llama 4 Maverick** ply 18 (in_check=False, assisted=False): move=`Qd7` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Qd5 forks Ke8 and Ra8, Qd8 is unprotected","move":"Qd7"}`
- **[L3] Llama 4 Maverick** ply 22 (in_check=False, assisted=False): move=`Qxd6` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Qe4 is defended, d6 is hanging","move":"Qxd6"}`
- **[L3] Mistral Large** ply 19 (in_check=False, assisted=False): move=`Bxc7` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Black's Nd5 and Nc5 are hanging, Bf4 eyes Qd8","move":"Bxc7"}`
- **[L3] Mistral Large** ply 19 (in_check=False, assisted=True): move=`Bxc7` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Black's Nc5 and Nd5 hang, Bb7 unprotected","move":"Bxc7"}`
- **[L2] Claude Haiku 5.5** ply 34 (in_check=False, assisted=False): move=`Rxe8` parse=`json_exact` finish=`stop` tok=799 raw=`{"move":"Rxe8"}`
- **[L2] Kimi K3.1 Pro** ply 33 (in_check=False, assisted=False): move=`f3d5` parse=`json_exact` finish=`stop` tok=980 raw=`{"move":"f3d5"}`
- **[L3] MiniMax M3** ply 20 (in_check=False, assisted=False): move=`` parse=`json_truncated_no_move` finish=`length` tok=4096 raw=`{
  "board": "r1bq1rk1/ppp2ppp/8/3p4/1B1n4/5N2/PP2PPPP/R2QKB1R b KQ - 0 10",
  "side_to_move": "black",
  "moves": "1. Nf3 d5 2. c4 e6 3. Nc3 Nf6 4. d4 Bb4 5. Qd2 O-O 6. Qd1 Nc6 7.`
- **[L3] MiniMax M3** ply 20 (in_check=False, assisted=True): move=`` parse=`json_missing_move_key` finish=`stop` tok=143 raw=`{
  "FEN": "r1bq1rk1/ppp2ppp/8/3p4/1B1n4/5N2/PP2PPPP/R2QKB1R b KQ - 0 10",
  "moves": "1. Nf3 d5 2. c4 e6 3. Nc3 Nf6 4. d4 Bb4 5. Qd2 O-O 6. Qd1 Nc6 7. Bd2 Nxd4 8. cxd5 Nxd5 9. Nxd`
- **[L3] Llama 4 Maverick** ply 30 (in_check=False, assisted=False): move=`Rxh2` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Rh8 is hanging, Ke8 is somewhat exposed, Ra1 is defended","move":"Rxh2"}`
- **[L3] Ministral 14B** ply 21 (in_check=True, assisted=False): move=`Kf1` parse=`json_exact` finish=`stop` tok=32 raw=`{"check":"King on e1 is in check by Nf3; must capture, block, or move King immediately","move":"Kf1"}`
- **[L3] Meta Muse Spark** ply 31 (in_check=False, assisted=False): move=`Kc2` parse=`json_exact` finish=`stop` tok=1273 raw=`{"move":"Kc2"}`
- **[L3] Llama 4 Scout** ply 20 (in_check=False, assisted=False): move=`Qc7` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Qd2 eyes d6, Be3 protects d4","move":"Qc7"}`
- **[L3] Llama 4 Maverick** ply 34 (in_check=True, assisted=False): move=`Bxg5` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Bg5 checks Kd8, must capture or move","move":"Bxg5"}`
- **[L3] Llama 4 Scout** ply 20 (in_check=False, assisted=True): move=`Nc6` parse=`json_exact` finish=`stop` tok=19 raw=`{"check":"Nc5 is under attack, need to defend","move":"Nc6"}`
- **[L3] Llama 4 Maverick** ply 38 (in_check=False, assisted=False): move=`Rxh2` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Kc2 is safe, Bf6 pins nothing, Rh2 is undefended","move":"Rxh2"}`
- **[L2] DeepSeek V4.1 Flash** ply 25 (in_check=False, assisted=False): move=`Rc1` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"No hanging pieces; Black threatens nothing immediate, Nc6 attacks d4 but it's defended","move":"Rc1"}`
- **[L3] Mistral Large** ply 23 (in_check=False, assisted=False): move=`Bxb3` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"Black threatens Nxa1, Qxg2, Nxc1","move":"Bxb3"}`
- **[L2] Kimi K3.1 Pro** ply 37 (in_check=False, assisted=False): move=`Nxb5` parse=`json_exact` finish=`stop` tok=174 raw=`{"move":"Nxb5"}`
- **[L3] Llama 4 Scout** ply 24 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Qd2 attacks g5, Be3 is under attack","move":"Na5"}`
- **[L3] MiniMax M3** ply 22 (in_check=False, assisted=False): move=`a8` parse=`san_regex` finish=`length` tok=4096 raw=`{
  "thinking": "Let me analyze the position carefully.\n\nFEN: r1bq1rk1/ppp2ppp/8/3p4/1B6/5P2/PP3PPP/R2QKB1R b KQ - 0 11\n\nBlack to move. Let me parse the board:\n\nRank 8: r . b`
- **[L3] MiniMax M3** ply 22 (in_check=False, assisted=True): move=`` parse=`json_missing_move_key` finish=`stop` tok=272 raw=`{
  "board": "r1bq1rk1/ppp2ppp/8/3p4/1B6/5P2/PP3PPP/R2QKB1R b KQ - 0 11",
  "side": "black",
  "moves_played": "1. Nf3 d5 2. c4 e6 3. Nc3 Nf6 4. d4 Bb4 5. Qd2 O-O 6. Qd1 Nc6 7. Bd2`
- **[L3] Llama 4 Maverick** ply 40 (in_check=True, assisted=False): move=`Bxb5` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Bb5 checks Kd7, must capture or move","move":"Bxb5"}`
- **[L3] Llama 4 Scout** ply 26 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Bg5 attacks Ne3, Qc3 attacks Ne3","move":"Na5"}`
- **[L3] Meta Muse Spark** ply 41 (in_check=False, assisted=False): move=`Bxa8` parse=`json_exact` finish=`stop` tok=16 raw=`{"move":"Bxa8"}`
- **[L3] Llama 4 Maverick** ply 42 (in_check=False, assisted=False): move=`Rxg7` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"Kc8 is somewhat exposed, Rh8 is hanging, Bg7 pins Rh8","move":"Rxg7"}`

## Reasoning Cascade, Starvation & Transport Fallback Log
- **[L3] Llama 4 Maverick** ply 8: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Mistral Large** ply 5: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 5: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 5: `transient_retry` `null` -> `retry#3` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 5: `transient_retry` `null` -> `retry#4` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Llama 4 Maverick** ply 26: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Mistral Large** ply 19: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 19: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 19: `transient_retry` `null` -> `retry#3` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 19: `transient_retry` `null` -> `retry#4` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] DeepSeek V4 Pro** ply 13: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Relace)
- **[L3] DeepSeek V4 Pro** ply 13: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Relace)
- **[L3] DeepSeek V4 Pro** ply 13: `empty_content_stepdown` `{"effort": "minimal", "exclude": true}` -> `{"effort": "none", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Relace)
- **[L3] Mistral Large** ply 21: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 21: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 31: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 31: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 31: `transient_retry` `null` -> `retry#3` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 31: `transient_retry` `null` -> `retry#4` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Meta Muse Spark** ply 43: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Modal)
- **[L3] Meta Muse Spark** ply 43: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Modal)
- **[L3] MiniMax M3** ply 24: `transient_retry` `{"effort": "minimal", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 60s)
- **[L3] DeepSeek V4 Pro** ply 15: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=Relace)
- **[L3] DeepSeek V4 Pro** ply 15: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=Relace)
- **[L3] DeepSeek V4 Pro** ply 15: `empty_content_stepdown` `{"effort": "minimal", "exclude": true}` -> `{"effort": "none", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=Relace)
- **[L3] Mistral Large** ply 35: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 35: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Mistral Large** ply 35: `transient_retry` `null` -> `retry#3` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 29: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 29: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 29: `transient_retry` `null` -> `retry#3` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 29: `transient_retry` `null` -> `retry#4` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Meta Muse Spark** ply 49: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Modal)
- **[L3] Mistral Large** ply 41: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L3] Llama 4 Scout** ply 42: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-scout is temporarily rate-limited upstream. P)
- **[L3] Llama 4 Scout** ply 48: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-scout is temporarily rate-limited upstream. P)
- **[L2] Gemma 4 31B** ply 38: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=DeepInfra)
- **[L3] Meta Muse Spark** ply 51: `empty_content_stepdown` `{"exclude": true, "max_tokens": 384}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=Modal)
- **[L3] Ministral 14B** ply 35: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)
- **[L3] Ministral 14B** ply 35: `transient_retry` `null` -> `retry#2` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/ministral-14b-2512 is temporarily rate-limited upstrea)

## API & Timeout Errors
- **[L3] Mistral Large** ply 19 (attempt 2): `OpenRouter HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstream. Please retry shortly, or add your own provider key to us`
- **[L3] Mistral Large** ply 35 (attempt 0): `OpenRouter HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstream. Please retry shortly, or add your own provider key to us`
- **[L3] Mistral Large** ply 41 (attempt 0): `OpenRouter HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstream. Please retry shortly, or add your own provider key to us`
- **[L3] Mistral Large** ply 51 (attempt 0): `OpenRouter HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstream. Please retry shortly, or add your own provider key to us`
- **[L1] Gemini 4 Carbon** ply 68 (attempt 0): `OpenRouter network/timeout error: Hard wall-clock timeout after 75s`
