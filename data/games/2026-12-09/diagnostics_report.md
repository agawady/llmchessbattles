# Round 18 Diagnostic & Struggle Report (medium_l1)

- **Date:** 2026-12-09 | **Season:** 1 | **Tiers:** `L1=medium/L2=low/L3=low`
- **Caps:** Match cap `$4.00` | Round cap `unlimited`
- **Total Spend:** `$9.5689` across 12 games (1280 LLM moves)
- **Terminations:** `{'threefold_repetition': 2, 'adjudicated_stockfish': 1, 'stalemate': 1, 'checkmate': 6, 'insufficient_material': 2}`

## Executive Struggle Totals
- **Illegal move attempts:** 224 (47 while in check) | **Assisted recoveries:** 208 | **Random fallbacks:** 4
- **Transport/Format issues:** 3 API errors | 31 cascade events (11 empty-content starvations) | 20 non-JSON parses
- **Latency / Cost outliers:** 141 slow moves (>=20s) | 12 expensive moves (>=$0.08) | 0 games hit match cost cap
- **Chess quality:** 122 blunders (>=300cp) | 63 mistakes (150-299cp) | 12 winning-position throws (>=+300cp lost/drawn)

## Per-Model Diagnostic Matrix

| L | Model | Res (Term) | ACPL (O/M/E) | Blun/Mist | Illegal (Chk) | Fallb | API/Casc/Empt | Avg/Max Lat | Avg/Max Tok (Reas) | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | GPT-6.2 Astra | 1-0 (checkmate) | 14.9 (7/16/18) | 0/0 | 0 (0) | 0 | 0/0/0 | 11.1s/23.5s | 227/520 (212) | $0.4686 |
| L1 | Gemini 4 Argon | 1/2-1/2 (insufficient_material) | 19.2 (14/26/17) | 0/1 | 0 (0) | 0 | 0/0/0 | 7.0s/21.0s | 145/396 (135) | $0.3996 |
| L1 | Claude Fable 5.2 | 1/2-1/2 (insufficient_material) | 19.7 (7/29/18) | 1/0 | 0 (0) | 0 | 1/3/0 | 18.0s/181.1s | 1058/4813 (1046) | $3.5466 |
| L1 | Gemini 4 Neon | 0-1 (checkmate) | 28.8 (3/40/28) | 2/0 | 0 (0) | 0 | 0/0/0 | 12.5s/25.8s | 716/1721 (709) | $0.5815 |
| L1 | GPT-6.2 Sol | 1-0 (checkmate) | 57.0 (4/30/108) | 2/2 | 1 (0) | 0 | 0/0/0 | 8.8s/24.8s | 388/1251 (361) | $0.2251 |
| L1 | Gemini 4 Hydrogen | 1-0 (checkmate) | 57.6 (6/43/136) | 2/1 | 0 (0) | 0 | 0/0/0 | 18.6s/40.9s | 2244/6830 (2237) | $0.6510 |
| L1 | Gemini 4 Carbon | 0-1 (checkmate) | 69.6 (5/47/121) | 4/0 | 0 (0) | 0 | 2/12/0 | 47.6s/392.8s | 1314/4544 (1306) | $1.3376 |
| L1 | Claude Sonnet 5.5 | 1-0 (checkmate) | 96.8 (3/46/194) | 4/1 | 4 (3) | 0 | 0/0/0 | 5.7s/17.1s | 614/1973 (0) | $0.3453 |
| L2 | Gemini 3.8 Flash | 0-1 (checkmate) | 51.0 (6/35/79) | 2/1 | 0 (0) | 0 | 0/0/0 | 4.9s/25.2s | 375/1493 (368) | $0.0910 |
| L2 | Claude Opus 5.5 | 0-1 (checkmate) | 67.4 (6/66/89) | 2/6 | 4 (1) | 0 | 0/0/0 | 5.2s/18.4s | 322/1237 (187) | $0.4830 |
| L2 | Claude Haiku 5.5 | 1-0 (checkmate) | 72.0 (92/61/—) | 2/1 | 1 (0) | 0 | 0/0/0 | 7.6s/15.5s | 1249/2760 (1208) | $0.0155 |
| L2 | DeepSeek V4.1 Flash | 1/2-1/2 (stalemate) | 99.6 (61/141/77) | 3/3 | 18 (1) | 1 | 0/0/0 | 1.8s/20.7s | 206/4134 (0) | $0.0113 |
| L2 | Meta Muse Spark | 1/2-1/2 (stalemate) | 101.1 (20/196/49) | 6/1 | 8 (1) | 0 | 0/0/0 | 7.8s/19.9s | 1435/3847 (1314) | $0.3485 |
| L2 | Kimi K3.1 Pro | 0-1 (checkmate) | 117.0 (189/128/98) | 11/2 | 2 (0) | 0 | 0/3/0 | 16.7s/91.0s | 688/3548 (650) | $0.5140 |
| L2 | Gemma 4 31B | 1-0 (checkmate) | 121.6 (67/153/—) | 3/4 | 4 (2) | 0 | 0/2/2 | 16.8s/50.9s | 1860/5928 (1514) | $0.0158 |
| L2 | GLM 5.3 | 0-1 (checkmate) | 140.6 (222/97/146) | 11/2 | 14 (0) | 0 | 0/9/9 | 11.6s/65.3s | 750/3592 (599) | $0.1587 |
| L3 | GPT-6 Luna | 1/2-1/2 (threefold_repetition) | 63.3 (35/132/21) | 3/1 | 3 (0) | 0 | 0/0/0 | 5.5s/12.6s | 540/1287 (488) | $0.0177 |
| L3 | Llama 4 Maverick | 1/2-1/2 (threefold_repetition) | 97.4 (120/79/104) | 4/2 | 15 (7) | 0 | 0/1/0 | 1.1s/2.9s | 30/56 (0) | $0.0134 |
| L3 | xAI Grok 4.3 | 1/2-1/2 (insufficient_material) | 106.7 (79/159/83) | 6/5 | 3 (0) | 0 | 0/0/0 | 16.3s/44.9s | 1204/3422 (1130) | $0.2370 |
| L3 | DeepSeek V4 Pro | 1/2-1/2 (insufficient_material) | 109.3 (68/137/103) | 6/5 | 10 (7) | 0 | 0/0/0 | 1.0s/4.1s | 33/68 (0) | $0.0393 |
| L3 | MiniMax M3 | 1/2-1/2 (threefold_repetition) | 125.3 (236/98/104) | 3/6 | 26 (0) | 0 | 0/0/0 | 1.3s/3.4s | 41/69 (0) | $0.0112 |
| L3 | Llama 4 Scout | 1/2-1/2 (threefold_repetition) | 141.0 (194/149/105) | 6/3 | 28 (7) | 0 | 0/0/0 | 1.4s/2.8s | 34/50 (0) | $0.0042 |
| L3 | Mistral Large | 1-0 (adjudicated_stockfish) | 208.0 (244/394/128) | 19/8 | 19 (0) | 1 | 0/1/0 | 1.7s/4.2s | 29/80 (0) | $0.0332 |
| L3 | Ministral 14B | 1-0 (adjudicated_stockfish) | 216.7 (314/405/126) | 20/8 | 64 (18) | 2 | 0/0/0 | 2.4s/52.0s | 112/4169 (0) | $0.0198 |

## Winning-Position Throws (>= +300cp Lost or Drawn)
- **[L3] MiniMax M3** (white vs Llama 4 Scout): peaked at `+1090cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Llama 4 Scout** (black vs MiniMax M3): peaked at `+312cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] Ministral 14B** (black vs Mistral Large): peaked at `+455cp`, finished `1-0` (`adjudicated_stockfish`)
- **[L3] Llama 4 Maverick** (white vs GPT-6 Luna): peaked at `+325cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L3] GPT-6 Luna** (black vs Llama 4 Maverick): peaked at `+10000cp`, finished `1/2-1/2` (`threefold_repetition`)
- **[L2] Meta Muse Spark** (white vs DeepSeek V4.1 Flash): peaked at `+874cp`, finished `1/2-1/2` (`stalemate`)
- **[L2] DeepSeek V4.1 Flash** (black vs Meta Muse Spark): peaked at `+10000cp`, finished `1/2-1/2` (`stalemate`)
- **[L2] Gemma 4 31B** (black vs Claude Haiku 5.5): peaked at `+614cp`, finished `1-0` (`checkmate`)
- **[L3] xAI Grok 4.3** (white vs DeepSeek V4 Pro): peaked at `+728cp`, finished `1/2-1/2` (`insufficient_material`)
- **[L3] DeepSeek V4 Pro** (black vs xAI Grok 4.3): peaked at `+846cp`, finished `1/2-1/2` (`insufficient_material`)
- **[L2] GLM 5.3** (white vs Kimi K3.1 Pro): peaked at `+891cp`, finished `0-1` (`checkmate`)
- **[L1] Claude Fable 5.2** (black vs Gemini 4 Argon): peaked at `+358cp`, finished `1/2-1/2` (`insufficient_material`)

## Premature Threefold Repetitions While Ahead (>= 200cp)
- **[L3] MiniMax M3** (white): drew by threefold repetition at ply 92 while ahead `+761cp`
- **[L3] GPT-6 Luna** (black): drew by threefold repetition at ply 115 while ahead `-10000cp`

## Worst Blunders (Top 12)
- **[L3] Mistral Large** vs Ministral 14B — Move 17 (white, ply 33): `Rfd1` (`+876` -> `-283`, **-1000cp**, lat=2.1s, tok=26, retries=0)
- **[L3] Mistral Large** vs Ministral 14B — Move 18 (white, ply 35): `Rd2` (`+881` -> `-199`, **-1000cp**, lat=1.3s, tok=29, retries=0)
- **[L3] Mistral Large** vs Ministral 14B — Move 23 (white, ply 45): `Qxh7` (`+10000` -> `+695`, **-1000cp**, lat=1.9s, tok=30, retries=0)
- **[L3] Mistral Large** vs Ministral 14B — Move 24 (white, ply 47): `Qxg7+` (`+10000` -> `+722`, **-1000cp**, lat=1.2s, tok=25, retries=0)
- **[L3] Mistral Large** vs Ministral 14B — Move 59 (white, ply 117): `Qf6+` (`+10000` -> `+550`, **-1000cp**, lat=1.3s, tok=29, retries=0)
- **[L3] Ministral 14B** vs Mistral Large — Move 17 (black, ply 34): `Qd6` (`-283` -> `+881`, **-1000cp**, lat=2.1s, tok=81, retries=1)
- **[L3] Ministral 14B** vs Mistral Large — Move 21 (black, ply 42): `Rae8` (`+556` -> `+10000`, **-1000cp**, lat=2.0s, tok=73, retries=1)
- **[L3] Ministral 14B** vs Mistral Large — Move 23 (black, ply 46): `Kf7` (`+695` -> `+10000`, **-1000cp**, lat=2.6s, tok=102, retries=3)
- **[L3] Ministral 14B** vs Mistral Large — Move 58 (black, ply 116): `Kg6` (`+730` -> `+10000`, **-1000cp**, lat=1.8s, tok=48, retries=1)
- **[L3] Ministral 14B** vs Mistral Large — Move 80 (black, ply 160): `Kg6` (`+0` -> `+10000`, **-1000cp**, lat=2.5s, tok=51, retries=1)
- **[L3] Llama 4 Maverick** vs GPT-6 Luna — Move 58 (white, ply 115): `Kc8` (`-1254` -> `-10000`, **-1000cp**, lat=0.8s, tok=22, retries=0)
- **[L2] Meta Muse Spark** vs DeepSeek V4.1 Flash — Move 27 (white, ply 53): `Kg3` (`-1033` -> `-10000`, **-1000cp**, lat=7.3s, tok=1237, retries=1)

## Illegal Move & Format Log
- **[L3] Mistral Large** ply 7 (in_check=False, assisted=False): move=`exd5` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"d5 defended, Nf3 eyes e5, c4 recaptured","move":"exd5"}`
- **[L3] Llama 4 Scout** ply 10 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Nf6 under attack, e4 and d4 are defended","move":"Na5"}`
- **[L3] Ministral 14B** ply 10 (in_check=False, assisted=False): move=`Qd5` parse=`json_exact` finish=`stop` tok=35 raw=`{"check":"Black's Nf6 pins White's e4 pawn, Qd8 attacks e4, Rh8 eyes f3","move":"Qd5"}`
- **[L3] Llama 4 Scout** ply 12 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Kg1 is safe, Qd1 and f2 are guarded","move":"Na5"}`
- **[L3] Llama 4 Scout** ply 14 (in_check=False, assisted=False): move=`Na5` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Bg5 attacks f7, Nf3 protects g5","move":"Na5"}`
- **[L3] Ministral 14B** ply 14 (in_check=False, assisted=False): move=`...Bxe2` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"Black's Ne4 is pinned to the king by Be2, but white's Qd1 and Nc3 are undefended",
"move":"...Bxe2"}`
- **[L3] Mistral Large** ply 17 (in_check=False, assisted=False): move=`Nxc5` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Black's Ne4 is hanging, Bc5 eyes f2, Qd8 threatens e6","move":"Nxc5"}`
- **[L3] Mistral Large** ply 17 (in_check=False, assisted=True): move=`Nxc5` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Black's Ne4 is hanging, Bc5 unprotected","move":"Nxc5"}`
- **[L3] MiniMax M3** ply 19 (in_check=False, assisted=False): move=`Bxd7+` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Bf6 attacks Nd7 and Rh8, but Bg7 can capture","move":"Bxd7+"}`
- **[L2] DeepSeek V4.1 Flash** ply 14 (in_check=False, assisted=False): move=`e5` parse=`san_regex` finish=`length` tok=4096 raw=`{"check":"Black's e5 pawn attacked by f3? No, f3 pawn attacks e4/g4. White threatens dxe5, Nxe5. Black's d6 pawn defended by c7? No, c7 pawn defends d6. Black's f7 pawn defended by`
- **[L3] Llama 4 Scout** ply 20 (in_check=False, assisted=False): move=`Qe7` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Bg7 is under attack, Nd7 is threatened","move":"Qe7"}`
- **[L3] Ministral 14B** ply 18 (in_check=False, assisted=False): move=`Qd1+` parse=`json_exact` finish=`stop` tok=51 raw=`{"check":"Black's Ne4 is hanging (Qd1+), White's Bc1 is undefended (Bc5+), White's Rf1 is en prise (Rh8+)",
"move":"Qd1+"}`
- **[L3] Llama 4 Scout** ply 22 (in_check=False, assisted=False): move=`Qc7` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"Qd1 under attack, Kg1 vulnerable","move":"Qc7"}`
- **[L3] Ministral 14B** ply 20 (in_check=False, assisted=False): move=`Qd2` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"Black's Qf6 pins Nxe4, White's Qd1 is undefended, Black's Bc5 attacks White's Ra1","move":"Qd2"}`
- **[L3] Llama 4 Scout** ply 24 (in_check=False, assisted=False): move=`Rf6` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Kg1 under attack, Qd1 and Rf1 defended","move":"Rf6"}`
- **[L3] MiniMax M3** ply 25 (in_check=False, assisted=False): move=`Nxa6` parse=`json_exact` finish=`stop` tok=24 raw=`{"check":"Nc8 is attacked by Ra8 and Nb8, must move","move":"Nxa6"}`
- **[L3] Llama 4 Maverick** ply 17 (in_check=False, assisted=False): move=`Nf3` parse=`json_exact` finish=`stop` tok=32 raw=`{"check":"d5 is attacked, Bb3 is defended, e4 was played earlier and is not a current threat","move":"Nf3"}`
- **[L3] Ministral 14B** ply 22 (in_check=False, assisted=False): move=`Bxf7+` parse=`json_exact` finish=`stop` tok=42 raw=`{"check":"Black's Nxe4 recapture left e4 undefended; White's Bxf7+ is a strong threat if Black doesn't react carefully","move":"Bxf7+"}`
- **[L3] Llama 4 Scout** ply 26 (in_check=True, assisted=False): move=`Nxd6` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Nd6 attacks King, Qd7 is blocked, Ng8 can move","move":"Nxd6"}`
- **[L2] Claude Haiku 5.5** ply 11 (in_check=False, assisted=False): move=`Bd3` parse=`json_exact` finish=`stop` tok=639 raw=`{"move":"Bd3"}`
- **[L3] Llama 4 Maverick** ply 19 (in_check=False, assisted=False): move=`Qxd5` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Qd5 is undefended, Ke1 is exposed but not in check","move":"Qxd5"}`
- **[L3] MiniMax M3** ply 29 (in_check=False, assisted=False): move=`Nxa6` parse=`json_exact` finish=`stop` tok=32 raw=`{"check":"Nb5 attacks a6 and c7, Nf3 defends, queen on e6 eyes d3","move":"Nxa6"}`
- **[L3] Ministral 14B** ply 24 (in_check=True, assisted=False): move=`Kd8` parse=`json_exact` finish=`stop` tok=31 raw=`{"check":"King e8 is in check by f7 pawn; must capture, block, or move king immediately","move":"Kd8"}`
- **[L3] Llama 4 Scout** ply 30 (in_check=False, assisted=False): move=`Qg4` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Qe6 under attack, Kg1 not safe","move":"Qg4"}`
- **[L3] MiniMax M3** ply 31 (in_check=False, assisted=False): move=`Nxe7` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"Nc7 is attacked by Qe7 and Nb8, must move or trade","move":"Nxe7"}`
- **[L3] MiniMax M3** ply 33 (in_check=False, assisted=False): move=`Bxg5` parse=`json_exact` finish=`stop` tok=26 raw=`{"check":"Qd1 eyes g5, Nf3 defends, no immediate threats","move":"Bxg5"}`
- **[L3] Llama 4 Scout** ply 34 (in_check=False, assisted=False): move=`Rh6` parse=`json_exact` finish=`stop` tok=19 raw=`{"check":"Kg1 is safe, h7 is threatened","move":"Rh6"}`
- **[L3] Llama 4 Scout** ply 36 (in_check=True, assisted=False): move=`Nxh7` parse=`json_exact` finish=`stop` tok=27 raw=`{"check":"King on f8 under attack by Nh7, must capture, block or move","move":"Nxh7"}`
- **[L3] Ministral 14B** ply 30 (in_check=False, assisted=False): move=`Nd7` parse=`json_exact` finish=`stop` tok=40 raw=`{"check":"White's Bxc5 pins Black's Bc5 to Kf7; Nf3 is undefended and under attack by Bc5",
"move":"Nd7"}`
- **[L3] Llama 4 Scout** ply 38 (in_check=False, assisted=False): move=`Nh6` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Kg1 under attack, Nh6 can be moved safely","move":"Nh6"}`
- **[L3] Ministral 14B** ply 32 (in_check=False, assisted=False): move=`Nxc3` parse=`json_exact` finish=`stop` tok=43 raw=`{"check":"Black's Nc5 is pinned to the king by Qc2, but white's Qc2 is undefended and hanging after Nxc3",
"move":"Nxc3"}`
- **[L3] Llama 4 Scout** ply 40 (in_check=True, assisted=False): move=`exd5` parse=`json_exact` finish=`stop` tok=20 raw=`{"check":"King on e7 under attack by Nd5","move":"exd5"}`
- **[L3] MiniMax M3** ply 41 (in_check=False, assisted=False): move=`Nc7+` parse=`json_exact` finish=`stop` tok=22 raw=`{"check":"Na8 trapped on a8, Rh8 attacks it","move":"Nc7+"}`
- **[L3] Ministral 14B** ply 34 (in_check=False, assisted=False): move=`Bxd4` parse=`json_exact` finish=`stop` tok=42 raw=`{"check":"Qd8 is pinned to Kf7 by Rd1, Nc5 attacks Bxd4 but Bxd4 is met by Qc2+","move":"Bxd4"}`
- **[L3] Llama 4 Scout** ply 42 (in_check=True, assisted=False): move=`exf6` parse=`json_exact` finish=`stop` tok=23 raw=`{"check":"Ke8 under attack by Nf6, must capture or block","move":"exf6"}`
- **[L3] MiniMax M3** ply 43 (in_check=False, assisted=False): move=`Bd2` parse=`json_exact` finish=`stop` tok=28 raw=`{"check":"Na8 trapped on rim, Bg7 pins nothing, Nf6 attacks Bd3","move":"Bd2"}`
- **[L3] Ministral 14B** ply 36 (in_check=False, assisted=False): move=`...Bxf3` parse=`json_exact` finish=`stop` tok=37 raw=`{"check":"White's Rd2 pins Bc5 to Kf7; Qc2 eyes f5, Nf3 attacks g5","move":"...Bxf3"}`
- **[L2] Meta Muse Spark** ply 25 (in_check=False, assisted=False): move=`Rxh7` parse=`json_exact` finish=`stop` tok=16 raw=`{"move":"Rxh7"}`
- **[L3] Llama 4 Maverick** ply 27 (in_check=True, assisted=False): move=`Kxc3` parse=`json_exact` finish=`stop` tok=21 raw=`{"check":"Bc3 checks Ke1, must capture or move","move":"Kxc3"}`
- **[L3] MiniMax M3** ply 47 (in_check=False, assisted=False): move=`Nxa6` parse=`json_exact` finish=`stop` tok=30 raw=`{"check":"Nb6 attacked by Nf6 and Nh6, Rf7 pins Bg7","move":"Nxa6"}`

## Reasoning Cascade, Starvation & Transport Fallback Log
- **[L3] Mistral Large** ply 37: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"mistralai/mistral-large-2512 is temporarily rate-limited upstrea)
- **[L2] Kimi K3.1 Pro** ply 18: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 60s)
- **[L3] Llama 4 Maverick** ply 67: `transient_retry` `null` -> `retry#1` (HTTP 429: {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"meta-llama/llama-4-maverick is temporarily rate-limited upstream)
- **[L2] GLM 5.3** ply 23: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=ModelRun)
- **[L1] Gemini 4 Carbon** ply 25: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] GLM 5.3** ply 27: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cohere)
- **[L2] Gemma 4 31B** ply 36: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=PrimeIntellect)
- **[L2] Gemma 4 31B** ply 38: `empty_content_stepdown` `{"exclude": true, "max_tokens": 256}` -> `{"effort": "low", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=2, provider=ModelRun)
- **[L2] GLM 5.3** ply 31: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cohere)
- **[L2] GLM 5.3** ply 31: `empty_content_stepdown` `{"exclude": true, "max_tokens": 512}` -> `{"effort": "minimal", "exclude": true}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Modal)
- **[L2] Kimi K3.1 Pro** ply 32: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 60s)
- **[L2] GLM 5.3** ply 41: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cohere)
- **[L1] Gemini 4 Carbon** ply 27: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 27: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#2` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 27: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#3` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 27: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#4` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] GLM 5.3** ply 43: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=CoreWeave)
- **[L2] GLM 5.3** ply 53: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cloudflare)
- **[L1] Gemini 4 Carbon** ply 33: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 33: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#2` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] GLM 5.3** ply 79: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Cloudflare)
- **[L1] Claude Fable 5.2** ply 106: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Claude Fable 5.2** ply 106: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#2` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] Kimi K3.1 Pro** ply 100: `transient_retry` `{"effort": "low", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 60s)
- **[L1] Claude Fable 5.2** ply 114: `transient_retry` `{"exclude": true, "max_tokens": 768}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L2] GLM 5.3** ply 131: `empty_content_stepdown` `{"effort": "low", "exclude": true}` -> `{"exclude": true, "max_tokens": 512}` (finish_reason=length, completion_tokens=4096, consecutive_strike=1, provider=Relace)
- **[L1] Gemini 4 Carbon** ply 43: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 75: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#1` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 75: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#2` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 75: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#3` (TimeoutError: Hard wall-clock timeout after 75s)
- **[L1] Gemini 4 Carbon** ply 75: `transient_retry` `{"effort": "medium", "exclude": true}` -> `retry#4` (TimeoutError: Hard wall-clock timeout after 75s)

## API & Timeout Errors
- **[L1] Gemini 4 Carbon** ply 37 (attempt 0): `OpenRouter network/timeout error: Hard wall-clock timeout after 75s`
- **[L1] Claude Fable 5.2** ply 112 (attempt 0): `OpenRouter network/timeout error: Hard wall-clock timeout after 75s`
- **[L1] Gemini 4 Carbon** ply 43 (attempt 0): `OpenRouter network/timeout error: Hard wall-clock timeout after 75s`
