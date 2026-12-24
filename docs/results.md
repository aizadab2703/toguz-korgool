# Results so far (24 December 2026, Week 11)

*Drafted with Claude (Anthropic), which also ran the experiments; the team must re-check each number against `experiments/results/` before submission.*

All numbers come from the scripts in `experiments/` and the JSON files in `experiments/results/`. Matches use the C search (`engine/csrc/tk.c`), which gives the same scores as the Python search (`engine/tests/test_c_engine.py`). "Both colours" means every opening is played twice with the sides swapped.

## Success criteria from the proposal

| # | Criterion | Target | Result | Status |
| --- | --- | --- | --- | --- |
| 1a | Learned evaluation vs hand-written, equal depth | ≥ 60% of 400 games | 63.5% at depth 3 (CI 58.8–68.2), 73.9% at depth 5 (CI 69.6–78.2) | Met |
| 1b | Not worse at equal time per move | ≥ 50% | 16.6% (MLP, 30 ms); 29.9% (small MLP, 30 ms) | **Not met** |
| 2 | MSE vs depth-7 labels | ≥ 30% lower than hand-written | 59.7% lower (0.0186 vs 0.0461) | Met |
| 3 | Pilot: move after a hint better than the intended one | ≥ 60% of hint moments | Not run yet (needs learners) | Pending |
| 4 | Explanation sentences that pass the logic checker | 100% | 100% of 206 shown statements on 300 positions | Met |

## Core: the learned evaluation (Phase A)

5,000 self-play games with 30% random moves; positions split by game, 80/10/10. Train and validation labels from depth-5 search with the hand-written evaluation; test labels from depth-7 search.

| Evaluation | Test MSE vs depth 7 | Sign accuracy |
| --- | --- | --- |
| Hand-written (kazan difference + 6 per tuz) | 0.0461 | 0.871 |
| Linear (SGD) | 0.0429 | 0.889 |
| MLP 39-128-64-1 | **0.0186** | **0.935** |
| Small MLP 39-32-16-1 | 0.0236 | — |

## Core: playing strength

Same alpha-beta search, 400 games from 200 four-ply openings, both colours.

| Match | Score | 95% interval | W / D / L |
| --- | --- | --- | --- |
| MLP vs hand-written, depth 3 | 63.5% | 58.8–68.2% | 247 / 14 / 139 |
| MLP vs hand-written, depth 5 | 73.9% | 69.6–78.2% | 293 / 5 / 102 |
| MLP + TD-Leaf vs hand-written, depth 3 | 68.8% | — | 272 / 6 / 122 |
| MLP + TD-Leaf vs MLP, depth 3 | 55.0% | — | 216 / 8 / 176 |
| MLP + TreeStrap vs MLP, depth 3 | 37.5% | — | 146 / 8 / 246 |
| MLP + TreeStrap (lower learning rate, depth 3 trees) vs MLP | 32.8% | — | 127 / 8 / 265 |
| Linear vs hand-written, depth 3 | 48.1% | — | 187 / 11 / 202 |

## Round-robin (rating and ablation rows of Section 8.1)

10 agents, every pair 100 games (50 openings, both colours), 4,500 games. Bradley-Terry ratings in Elo units, hand-written evaluation fixed at 1000, 95% bootstrap intervals. All search agents use depth 3.

| Agent | Elo | 95% interval |
| --- | --- | --- |
| MLP, Phase A + TD-Leaf fine-tuning (used in the app) | **1124** | 1088–1165 |
| MLP, Phase A | 1091 | 1049–1122 |
| Small MLP, Phase A | 1082 | 1048–1108 |
| MLP, TD-Leaf from random weights (learning baseline) | 1071 | 1033–1102 |
| Linear, Phase A | 1055 | 1016–1094 |
| MLP, Phase A + TreeStrap | 1004 | 968–1040 |
| Hand-written | 1000 | fixed |
| MLP, TreeStrap from random weights | 891 | 851–929 |
| Greedy (replica of Nurbekova et al., 2023) | 553 | 495–608 |
| Random mover | −320 | −560 to −104 |

**Reading.** Search distillation (Phase A) gives most of the gain. Fine-tuning by TD-Leaf adds about 33 Elo. TreeStrap, in our implementation, *lowers* strength both from Phase A weights and from random weights. The proposal's target order was "Phase B above Phase A above TD-Leaf"; with TreeStrap as Phase B this did not hold. The failure line "TD-Leaf highest" is met only by the version of TD-Leaf that starts from Phase A, not by the from-scratch baseline, which is below Phase A (intervals overlap). Likely reasons for TreeStrap: we update towards the values of every node of a shallow (depth 2–3) tree with a plain squared loss, and the minimax values of a small tree with a weak evaluation are noisy targets; Veness et al. (2009) used deeper trees, more games and a linear evaluation. We report this as a negative result.

## Equal time per move

| Match (400 games unless stated) | Time per move | Score | Elo |
| --- | --- | --- | --- |
| MLP vs hand-written | 30 ms | 16.6% (CI 13.0–20.3) | −280 |
| Linear vs hand-written | 30 ms | 28.0% | −164 |
| Small MLP vs hand-written | 30 ms | 29.9% | −148 |

Search speed on one core (`experiments/results/speed_profile.json`): hand-written 3.48 M nodes/s, linear 3.39 M, small MLP 1.87 M, MLP 0.31 M (after moving the C network to float weights and summing the first layer over non-zero inputs only). At equal time the hand-written engine searches one to three plies deeper, and at these depths that matters more than a better evaluation. This criterion is not met; the proposal's fallback (profile, vectorise, report honestly) was carried out.

## Tier 1 extensions

**Endgame tables (retrograde-style exact solving).** Every position with 8 or fewer korgools on the board is solved exactly (net korgools still to be collected by each side, independent of the kazans, so one table serves all scores). Agreement with brute-force full search on the winner: 40 of 40 sampled positions (`engine/tests/test_endgame.py`). In 80 endgame games (9–12 korgools on board), the same engine with the tables scored 55.6% against itself without them.

**Level control and Glicko ratings.** Twelve AI levels (depth-2 search, softmax over root scores with temperatures 0 to 40), rated from 2,640 games between levels. Simulated learners, modelled as noisy softmax players of four strengths, each played 100 games against the level the controller chose from their Glicko rating (target 60%). Win rate over games 21–100:

| Learner | Adaptive level | Fixed middle level |
| --- | --- | --- |
| Beginner | 59% | 7% |
| Casual | 56% | 30% |
| Club | 56% | 84% |
| Strong | 69% | 100% |
| In the 50–70% band | **4 of 4** | 0 of 4 |

Glicko predictive log loss on 793 held-out games: 0.255, against 0.693 for a constant 0.5 prediction.

**Logic checker for explanations.** The rules are written a second time as Horn clauses over board facts, closed by forward chaining. A concept (capture, tuz, blocking a capture) is shown only if the knowledge base proves it (true) and taking its value away from the move's score would change the search's preferred move (decisive). On 300 positions, with the TD-Leaf network at depth 3: 270 concepts proposed for the best move, 270 proved, 206 shown, 64 true but not decisive and therefore not shown; **100%** of shown statements confirmed. Over all legal moves, the knowledge base agreed with the engine on 848 of 848 concepts. The app's TypeScript version produces the same sentence, word for word, as Python on 200 test positions in Kyrgyz and Russian.

## Not done yet

- Pilot with at least three learners (criterion 3).
- Hugging Face Space (FastAPI + web app): Dockerfile is in the repository; the web app is currently served as a static build.
- Win-probability calibration (temperature scaling), Tier 2 modules (A* puzzles, CSP generator, knowledge tracing, MDP sequencing, k-means styles).
