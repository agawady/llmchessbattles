# Round 20 Diagnostic & Struggle Report (medium_l1)

- **Date:** 2027-01-01 | **Season:** 1 | **Tiers:** `L1=medium/L2=low/L3=low`
- **Caps:** Match cap `$4.00` | Round cap `unlimited`
- **Total Spend:** `$7.3747` across 12 games (1128 LLM moves)
- **Terminations:** `{'checkmate': 8, 'threefold_repetition': 2, 'adjudicated_stockfish': 2}`

## Executive Struggle Totals
- **Illegal move attempts:** 150 (25 while in check) | **Assisted recoveries:** 136 | **Random fallbacks:** 3
- **Transport/Format issues:** 1 API errors | 19 cascade events (15 empty-content starvations) | 17 non-JSON parses
- **Latency / Cost outliers:** 94 slow moves (>=20s) | 3 expensive moves (>=$0.08) | 0 games hit match cost cap
- **Chess quality:** 114 blunders (>=300cp) | 61 mistakes (150-299cp) | 9 winning-position throws (>=+300cp lost/drawn)

## Per-Model Diagnostic Matrix

| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | Gemini 4 Hydrogen | 0-1 (checkmate) | 10.3 (6/13/7) | 0/0 | 0 (0) | 0 | 0/0/0 | 11.7s/36.4s | 1981/6391 (1973) | $0.5621 |
| L1 | Claude Fable 5.2 | 1-0 (checkmate) | 24.9 (10/34/—) | 0/1 | 0 (0) | 0 | 0/0/0 | 11.2s/41.2s | 838/3654 (825) | $0.7820 |
| L1 | Gemini 3.8 Flash | 0-1 (checkmate) | 28.7 (11/17/37) | 1/1 | 0 (0) | 0 | 0/0/0 | 13.3s/40.8s | 1025/3720 (1018) | $0.6121 |
| L1 | Gemini 4 Carbon | 1-0 (adjudicated_stockfish) | 39.7 (6/61/36) | 2/2 | 0 (0) | 0 | 1/2/0 | 16.9s/107.2s | 651/2679 (643) | $1.2228 |
| L1 | Gemini 4 Neon | 1-0 (adjudicated_stockfish) | 45.8 (5/80/38) | 2/0 | 1 (0) | 0 | 0/0/0 | 8.7s/30.0s | 652/2802 (625) | $0.9218 |
| L1 | Gemini 4 Argon | 0-1 (checkmate) | 46.9 (9/31/61) | 3/3 | 1 (0) | 0 | 0/0/0 | 6.1s/20.8s | 166/910 (155) | $0.4269 |
| L1 | GPT-6.2 Astra | 0-1 (checkmate) | 59.0 (7/34/174) | 1/1 | 0 (0) | 0 | 0/0/0 | 7.7s/17.9s | 278/747 (263) | $0.5159 |
| L1 | GPT-6.2 Sol | 1-0 (checkmate) | 108.7 (13/172/—) | 1/4 | 0 (0) | 0 | 0/0/0 | 9.9s/27.7s | 598/1832 (582) | $0.1335 |
| L2 | GPT-6.3 Astra | 0-1 (checkmate) | 55.8 (13/74/—) | 1/0 | 0 (0) | 0 | 0/0/0 | 2.1s/3.4s | 41/75 (26) | $0.1242 |
| L2 | Claude Opus 5.5 | 1-0 (checkmate) | 62.7 (8/100/53) | 4/2 | 1 (0) | 0 | 0/0/0 | 5.6s/13.8s | 343/996 (244) | $0.5685 |
| L2 | Claude Haiku 5.5 | 0-1 (adjudicated_stockfish) | 78.8 (22/102/79) | 5/5 | 0 (0) | 0 | 0/1/1 | 7.0s/39.9s | 1037/3295 (1024) | $0.0468 |
| L2 | Kimi K3.1 Pro | 0-1 (adjudicated_stockfish) | 89.0 (8/130/86) | 5/6 | 7 (1) | 0 | 0/5/5 | 6.9s/37.0s | 834/4069 (786) | $0.5764 |
| L2 | Claude Sonnet 5.5 | 1-0 (checkmate) | 96.6 (14/120/103) | 5/4 | 2 (1) | 0 | 0/0/0 | 5.9s/11.5s | 622/1214 (0) | $0.4452 |
| L2 | Gemma 4 31B | 0-1 (checkmate) | 105.9 (46/143/83) | 5/2 | 6 (0) | 0 | 0/6/6 | 11.3s/55.6s | 1438/5042 (1022) | $0.0201 |
| L2 | Meta Muse Spark | 0-1 (checkmate) | 120.1 (17/164/—) | 3/1 | 0 (0) | 0 | 0/0/0 | 5.7s/11.6s | 1492/3454 (1114) | $0.1844 |
| L2 | DeepSeek V4.1 Flash | 0-1 (checkmate) | 155.2 (35/247/83) | 7/2 | 14 (6) | 1 | 0/0/0 | 0.9s/3.5s | 43/87 (0) | $0.0039 |
| L3 | xAI Grok 4.3 | 1-0 (checkmate) | 22.9 (10/29/—) | 1/0 | 0 (0) | 0 | 0/0/0 | 24.6s/47.4s | 1347/2063 (1340) | $0.1020 |
| L3 | GPT-6 Luna | 0-1 (checkmate) | 75.6 (21/100/—) | 1/4 | 1 (0) | 0 | 0/0/0 | 5.8s/12.1s | 638/1327 (603) | $0.0093 |
| L3 | Mistral Large | 1-0 (checkmate) | 102.5 (101/103/—) | 3/3 | 8 (4) | 1 | 0/0/0 | 1.3s/2.5s | 30/49 (0) | $0.0088 |
| L3 | Llama 4 Maverick | 0-1 (checkmate) | 149.7 (34/201/—) | 3/5 | 11 (1) | 0 | 0/2/0 | 1.2s/3.6s | 37/63 (0) | $0.0057 |
| L3 | GLM 5.3 | 1/2-1/2 (threefold_repetition) | 161.5 (141/170/—) | 7/1 | 5 (0) | 0 | 0/3/3 | 9.3s/40.7s | 776/3082 (515) | $0.0504 |
| L3 | DeepSeek V4 Pro | 1/2-1/2 (threefold_repetition) | 185.7 (86/228/—) | 5/3 | 5 (0) | 0 | 0/0/0 | 1.2s/4.5s | 37/91 (0) | $0.0175 |
| L3 | MiniMax M3 | 1/2-1/2 (threefold_repetition) | 247.9 (243/384/192) | 25/5 | 20 (1) | 0 | 0/0/0 | 0.7s/2.0s | 31/55 (0) | $0.0182 |
| L3 | Ministral 14B | 1/2-1/2 (threefold_repetition) | 264.2 (280/446/184) | 24/6 | 68 (11) | 1 | 0/0/0 | 1.7s/3.8s | 64/113 (0) | $0.0163 |

## Winning-Position Throws (>= +300cp Lost or Drawn)
- **[L3] Llama 4 Maverick** (white vs GPT-6 Luna): peaked at `+536cp`, finished `0-1` (`checkmate`)
- **[L3] MiniMax M3** (white vs Ministral 14B): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Ministral 14B** (black vs MiniMax M3): peaked at `+653cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] GLM 5.3** (white vs DeepSeek V4 Pro): peaked at `+870cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] DeepSeek V4 Pro** (black vs GLM 5.3): peaked at `+606cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] DeepSeek V4.1 Flash** (white vs Gemma 4 31B): peaked at `+879cp`, finished `0-1` (`checkmate`)
- **[L2] Kimi K3.1 Pro** (white vs Claude Haiku 5.5): peaked at `+527cp`, finished `0-1` (`adjudicated_stockfish`)
- **[L1] Gemini 4 Argon** (white vs Gemini 3.8 Flash): peaked at `+591cp`, finished `0-1` (`checkmate`)
- **[L1] Gemini 4 Neon** (black vs Gemini 4 Carbon): peaked at `+529cp`, finished `1-0` (`adjudicated_stockfish`)

## Premature Threefold Repetitions While Ahead (>= 200cp)
- **[L3] GLM 5.3** (white): drew by threefold repetition at ply 58 while ahead `+865cp`

## Worst Blunders (Top 12)
- **[L3] Llama 4 Maverick** vs GPT-6 Luna — Move 26 (white, ply 51): `Rd1` (`-986` -> `-10000`, **-1000cp**, lat=0.7s, tok=27, retries=0)
- **[L3] MiniMax M3** vs Ministral 14B — Move 18 (white, ply 35): `Qxc7+` (`+10000` -> `+183`, **-1000cp**, lat=0.6s, tok=26, retries=0)
- **[L3] MiniMax M3** vs Ministral 14B — Move 23 (white, ply 45): `Bxa7+` (`+10000` -> `+595`, **-1000cp**, lat=1.0s, tok=54, retries=1)
- **[L3] MiniMax M3** vs Ministral 14B — Move 24 (white, ply 47): `Rd8+` (`+10000` -> `+548`, **-1000cp**, lat=0.6s, tok=25, retries=0)
- **[L3] MiniMax M3** vs Ministral 14B — Move 27 (white, ply 53): `Rd8+` (`+10000` -> `-156`, **-1000cp**, lat=1.0s, tok=47, retries=1)
- **[L3] MiniMax M3** vs Ministral 14B — Move 66 (white, ply 131): `Kc8` (`+10000` -> `+667`, **-1000cp**, lat=0.6s, tok=28, retries=0)
- **[L3] Ministral 14B** vs MiniMax M3 — Move 17 (black, ply 34): `Qd7` (`+523` -> `+10000`, **-1000cp**, lat=1.5s, tok=61, retries=1)
- **[L3] Ministral 14B** vs MiniMax M3 — Move 19 (black, ply 38): `Qxh2+` (`-387` -> `+662`, **-1000cp**, lat=1.7s, tok=70, retries=1)
- **[L3] Ministral 14B** vs MiniMax M3 — Move 22 (black, ply 44): `Kb8` (`+749` -> `+10000`, **-1000cp**, lat=1.5s, tok=54, retries=1)
- **[L3] Ministral 14B** vs MiniMax M3 — Move 23 (black, ply 46): `Kc8` (`+595` -> `+10000`, **-1000cp**, lat=0.7s, tok=31, retries=0)
- **[L3] Ministral 14B** vs MiniMax M3 — Move 24 (black, ply 48): `Kxd8` (`+548` -> `+10000`, **-1000cp**, lat=1.5s, tok=57, retries=1)
- **[L2] Meta Muse Spark** vs GPT-6.3 Astra — Move 24 (white, ply 47): `Re3` (`-715` -> `-10000`, **-1000cp**, lat=9.9s, tok=2921, retries=0)

## Illegal Move & Format Log
- **[L3] Ministral 14B** ply 6 (in_check=False, assisted=False): move=`Bxf6` parse=`json_exact` finish=`stop` tok=34 raw=`{"check":"Black's Nf6 is pinned to the king by Bxf6, White's Nf3 eyes f7","move":"Bxf6"}`
- **[L3] Ministral 14B** ply 10 (in_check=False, assisted=False): move=`...Nd7` parse=`json_exact` finish=`stop` tok=39 raw=`{"check":"Black's Nc5 is pinned to the king by Bd3, White's Nf3 and e4 are defended but under pressure","move":"...Nd7"}`
- **[L3] Ministral 14B** ply 12 (in_check=False, assisted=False): move=`Nxe4` parse=`json_exact` finish=`stop` tok=49 raw=`{"check":"Black's Nc5 attacks d7, White's Nf3 pins Nc5 to Qd1, Black's Ne4 hangs on e4 (undefended by Black)","move":"Nxe4"}`
- **[L3] MiniMax M3** ply 15 (in_check=False, assisted=False): move=`Bxc5` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Nxe4 attacks Qd1, Bd2 hangs to Nc5","move":"Bxc5"}`
- **[L3] Ministral 14B** ply 18 (in_check=False, assisted=False): move=`Bd7` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Black's Ne6 is undefended, White's Nf5 pins Black's Bd7","move":"Bd7"}`
- **[L3] Ministral 14B** ply 20 (in_check=False, assisted=False): move=`...Nxf5` parse=`json_exact` finish=`stop` tok=49 raw=`{"check":"Black's Ne6 attacks f5, White's Nf5 is undefended and hanging; Qc8 eyes d5 but is pinned to Kd1 by Bxd2","move":"...Nxf5"}`
- **[L3] MiniMax M3** ply 21 (in_check=False, assisted=False): move=`Nf5` parse=`san_regex` finish=`stop` tok=30 raw=`{"check":"Nf5 attacks Bd7 and Ne6, Bd7 defended by Bf8 and Ne6","move":"Nxd6+"`
- **[L3] Llama 4 Maverick** ply 17 (in_check=False, assisted=False): move=`Nf3` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"d5 is attacked, Bb3 is defended, no immediate threats","move":"Nf3"}`
- **[L3] Ministral 14B** ply 22 (in_check=False, assisted=False): move=`Bxf5+` parse=`json_exact` finish=`stop` tok=56 raw=`{"check":"Black's Ne6 attacks f4, White's Nf5 is undefended and hangs (Bd7 or Qd8 can take), White's Qd1 is en prise to Bxf5+",
"move":"Bxf5+"}`
- **[L3] Ministral 14B** ply 24 (in_check=False, assisted=False): move=`...Bd6` parse=`json_exact` finish=`stop` tok=38 raw=`{"check":"Black's Qc8 is pinned to Ke8 by Be3, Nf3 eyes e5 and f5 weakly defended",
"move":"...Bd6"}`
- **[L3] Ministral 14B** ply 26 (in_check=False, assisted=False): move=`Qxe6` parse=`json_exact` finish=`stop` tok=35 raw=`{"check":"White's e6 pawn is undefended, Black's Qb8 attacks e6 and f4 is weak",
"move":"Qxe6"}`
- **[L3] Ministral 14B** ply 26 (in_check=False, assisted=True): move=`Qxe6` parse=`json_exact` finish=`stop` tok=37 raw=`{"check":"White's e6 pawn is undefended, Black's queen and bishop attack it; Black's king is exposed to potential checks","move":"Qxe6"}`
- **[L3] MiniMax M3** ply 27 (in_check=False, assisted=False): move=`Nxe6` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Nf3 attacks Be6, Be3 defends c5 square","move":"Nxe6"}`
- **[L3] Ministral 14B** ply 28 (in_check=True, assisted=False): move=`Kd7` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Bb5 pins and attacks Ke8; must capture, block, or move king immediately",
"move":"Kd7"}`
- **[L3] MiniMax M3** ply 33 (in_check=False, assisted=False): move=`O-O-O` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Be6 attacks f7 and d7, Nf3 defends e5","move":"O-O-O"}`
- **[L3] Ministral 14B** ply 34 (in_check=True, assisted=False): move=`Kc7` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"King d8 is in check by Qd6; must capture, block, or move","move":"Kc7"}`
- **[L3] MiniMax M3** ply 37 (in_check=False, assisted=False): move=`Bxc7+` parse=`json_exact` finish=`stop` tok=33 raw=`{"check":"Be6 attacks Rc8? No, c8 empty. Black queen on c7, Be6 strong","move":"Bxc7+"}`
- **[L3] Ministral 14B** ply 38 (in_check=False, assisted=False): move=`Qxc7` parse=`json_exact` finish=`stop` tok=34 raw=`{"check":"Black's queen on c7 is en prise, white's bishop on e6 pins black's knight on e6","move":"Qxc7"}`
- **[L3] MiniMax M3** ply 39 (in_check=True, assisted=False): move=`Kf1` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"King g1 in check from Qh2, must address","move":"Kf1"}`
- **[L3] Ministral 14B** ply 40 (in_check=False, assisted=False): move=`...Qe7` parse=`json_exact` finish=`stop` tok=35 raw=`{"check":"Black's h7 pawn is undefended, white's e6 bishop pins black's e6 knight to queen","move":"...Qe7"}`
- **[L3] Ministral 14B** ply 40 (in_check=False, assisted=True): move=`Rh8` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"White's Be6 pins Black's Kd8; Rh8 is undefended","move":"Rh8"}`
- **[L3] Ministral 14B** ply 42 (in_check=True, assisted=False): move=`Kc8` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"King d8 is in check by Rd1; must capture, block, or move King immediately","move":"Kc8"}`
- **[L3] MiniMax M3** ply 43 (in_check=False, assisted=False): move=`Bxg8` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Be6 attacks Rg8, Nf3 is defended by Be3","move":"Bxg8"}`
- **[L3] Ministral 14B** ply 44 (in_check=True, assisted=False): move=`Kb6` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"King c7 in check by Rd7; must capture, block, or move King immediately",
"move":"Kb6"}`
- **[L3] MiniMax M3** ply 45 (in_check=False, assisted=False): move=`Rxf7` parse=`json_exact` finish=`stop` tok=25 raw=`{"check":"Rd7 attacks Bf8, Bf8 hangs on f8","move":"Rxf7"}`
- **[L3] Ministral 14B** ply 48 (in_check=True, assisted=False): move=`Kb7` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"King c8 in double check by Be6 and Rd8, must move or capture","move":"Kb7"}`
- **[L3] MiniMax M3** ply 49 (in_check=False, assisted=False): move=`Rd8#` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Black king on d8, my Rd8 checkmates","move":"Rd8#"}`
- **[L3] GLM 5.3** ply 27 (in_check=False, assisted=False): move=`Qa4` parse=`json_exact` finish=`stop` tok=2353 raw=`{"move":"Qa4"}`
- **[L3] Llama 4 Maverick** ply 27 (in_check=False, assisted=False): move=`Rd1` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Qf3 protects Rd3, Bf4 is safe, Kc1 is relatively safe","move":"Rd1"}`
- **[L3] Ministral 14B** ply 50 (in_check=True, assisted=False): move=`Kc8` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"King d8 is in check by Rd1; must capture, block, or move King immediately","move":"Kc8"}`
- **[L3] Ministral 14B** ply 52 (in_check=True, assisted=False): move=`Kb8` parse=`json_exact` finish=`stop` tok=29 raw=`{"check":"King c7 in check by Rd7; must capture, block, or move king immediately","move":"Kb8"}`
- **[L3] MiniMax M3** ply 53 (in_check=False, assisted=False): move=`Rd7` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Rd7 attacks Rc8 area, need to maintain pressure","move":"Rd7"}`
- **[L3] Ministral 14B** ply 54 (in_check=True, assisted=False): move=`Kb7` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"King c8 in double check by Be6 and Rd8, must move or capture","move":"Kb7"}`
- **[L3] DeepSeek V4 Pro** ply 28 (in_check=False, assisted=False): move=`Nxd6` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Qd6 is hanging, Nc6 is attacked, Ke8 is safe","move":"Nxd6"}`
- **[L3] Llama 4 Maverick** ply 29 (in_check=False, assisted=False): move=`Rd1` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Qf3 is safe, Bf4 is defended, Rd3 is somewhat exposed","move":"Rd1"}`
- **[L3] Ministral 14B** ply 56 (in_check=False, assisted=False): move=`Rd1` parse=`json_exact` finish=`stop` tok=41 raw=`{"check":"Black's king on d8 is exposed to Rd8+; Rd8 is defended by Kxd8, but Rd1 is undefended",
"move":"Rd1"}`
- **[L3] MiniMax M3** ply 57 (in_check=False, assisted=False): move=`Rd1` parse=`json_exact` finish=`stop` tok=19 raw=`{"check":"Be6 attacks nothing critical, need to activate","move":"Rd1"}`
- **[L3] MiniMax M3** ply 59 (in_check=False, assisted=False): move=`Bxf5` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Bg8 hangs on g8, Bf8 attacks it, Ra8 undefended","move":"Bxf5"}`
- **[L3] Ministral 14B** ply 60 (in_check=False, assisted=False): move=`Rg8` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"White's Nd4 attacks f5, but Black's Bf8 defends; Kd8 is exposed to Rd8+ if not careful",
"move":"Rg8"}`
- **[L3] Ministral 14B** ply 62 (in_check=False, assisted=False): move=`Bf8` parse=`json_exact` finish=`stop` tok=47 raw=`{"check":"Bf8 is pinned to Kc7 by Bg8, Rd8+ is defended by Kxd8, Nf3 attacks e5 but defended by f6",
"move":"Bf8"}`

## Reasoning Cascade, Starvation & Transport Fallback Log
- **[L3] Llama 4 Maverick** ply 33: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L3] Llama 4 Maverick** ply 43: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] Gemma 4 31B** ply 42: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=8192, consecutive_strike=1, provider=NextBit)
- **[L3] GLM 5.3** ply 53: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cohere)
- **[L2] Gemma 4 31B** ply 44: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Inworld)
- **[L2] Kimi K3.1 Pro** ply 45: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=InferenceNet)
- **[L3] GLM 5.3** ply 55: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=CoreWeave)
- **[L2] Gemma 4 31B** ply 54: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L3] GLM 5.3** ply 57: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=3, provider=CoreWeave)
- **[L2] Kimi K3.1 Pro** ply 51: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Morph)
- **[L2] Gemma 4 31B** ply 54: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=ModelRun)
- **[L2] Kimi K3.1 Pro** ply 55: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Together)
- **[L2] Gemma 4 31B** ply 60: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=PrimeIntellect)
- **[L2] Gemma 4 31B** ply 74: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L2] Claude Haiku 5.5** ply 68: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Claude Platform on AWS)
- **[L2] Kimi K3.1 Pro** ply 85: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Together)
- **[L2] Kimi K3.1 Pro** ply 127: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Morph)
- **[L1] Gemini 4 Carbon** ply 55: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 65: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)

## API & Timeout Errors
- **[L1] Gemini 4 Carbon** ply 27 (attempt 0): `OpenRouter network/timeout error: Hard wall-clock timeout after 75s`
