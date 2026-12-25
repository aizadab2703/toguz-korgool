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

## Tier 2 extensions (25 December)

**Search: BFS vs A\* for puzzles.** Puzzles ask for a capture of a given size or a tuz in the fewest own moves, with the opponent replying by the engine's best move. A\* uses an admissible heuristic: 0 if the goal is met, 1 if some move reaches it now, otherwise at least 2. On 40 generated puzzles both find solutions of the same (shortest) length in 40 of 40; A\* expands 637 nodes against 1,554 for BFS (59% fewer). The first version of the heuristic (ceil of korgools needed / 40) was too weak and expanded exactly as many nodes as BFS.

**Games: expectimax against a model of the learner.** The opponent's min nodes become chance nodes: the learner plays a softmax over one-ply gains with temperature T, fitted by maximum likelihood from 300 of their moves. The fit recovers T well (fitted 0.25, 1.19, 3.64, 13.88 for true 0.3, 1, 4, 12). Against such learners, over 120 games per setting, expectimax and minimax at the same depth win almost every game and their mean final margins do not differ significantly (largest difference +3.1 korgools at depth 2 against T = 0.3, standard error about 1.5 for each). Expectimax is therefore kept for estimating a learner's T and as a coaching option, not claimed as a stronger player.

**MDP and reinforcement learning for level choice.** The level-choice MDP (state: level and the last game's form; actions: down, stay, up) is solved by value iteration on the known model, and learned by Q-learning from simulated play only (ε-greedy, step size 1/visits^0.6).

| Learner skill | Value iteration | Q-learning, 500 episodes | 3,000 | 10,000 | Always stay |
| --- | --- | --- | --- | --- | --- |
| 2.0 | 1.61 | 1.60 (95% same actions) | 1.61 (100%) | 1.61 (100%) | −4.66 |
| 3.5 | 0.90 | 0.84 (81%) | 0.87 (90%) | 0.88 (95%) | −3.50 |
| 5.0 | 2.18 | 2.03 (71%) | 2.17 (95%) | 2.18 (100%) | −2.49 |

(values: expected discounted reward per state under the true model). With a constant step size of 0.1, Q-learning did not converge reliably; the decaying step size fixed it.

**CSP: class tournaments.** Variables are pairs of pupils, values are rounds; a pupil plays once per round, at most n/2 boards per round, some pupils absent in some rounds. Four solvers written from scratch, 4 instances per class size (2 with absences), budget 50,000 assignments:

| Pupils | Backtracking | MRV + forward checking | MRV + AC-3 (MAC) | Min-conflicts (local search) |
| --- | --- | --- | --- | --- |
| 8 | 4/4, 412 | 4/4, 28 | 4/4, 28 | 4/4, 4,513 steps |
| 10 | 4/4, 1,532 | 4/4, 45 | 4/4, 45 | 2/4 |
| 12 | 1/4, 39,893 | 4/4, 66 | 4/4, 66 | 2/4 |
| 14 | 0/4 | 4/4, 95 | 4/4, 95 | 2/4 |
| 16 | 4/4, 989 | 4/4, 136 | 4/4, 136 | 2/4 |

(solved, mean assignments tried). MRV with forward checking solves every instance with almost no search. AC-3 adds nothing here: with only "different round" constraints it can prune only once a domain is down to one value, which forward checking already does. Min-conflicts solves the instances with a spare round but not the tight ones with exactly n − 1 rounds, a known hard case for local search.

**HMM: skill tracking learned by EM.** Hidden skill (low, medium, high) changes during a session; observations are move qualities graded against the engine. Data: 300 sessions of 60 moves by simulated learners whose skill rises at random times (softmax over depth-2 scores, T = 12, 3, 0.5). Forward-backward, Baum-Welch and Viterbi written from scratch.

| Model | Held-out log likelihood per move | Viterbi skill accuracy |
| --- | --- | --- |
| Uniform | −1.386 | — |
| Hand-set (the app's starting numbers) | −1.085 | 51.6% |
| EM from random starts (best of 5) | −0.874 | 70.9% |
| EM from the hand-set model | **−0.853** | **82.8%** |

EM converged in 19 iterations and the training likelihood never decreased. The learned move-quality rates match the true rates closely (for example, "best" moves: 33%, 45%, 90% learned vs 34%, 53%, 91% true).

**Language model of moves (n-grams).** Each game is a sentence of moves (holes 1–9). Interpolated add-k n-grams, weights tuned on development games; perplexity on 90 held-out games, normalised over the legal moves at each turn: uniform 6.68, unigram 6.69, bigram 6.64, trigram **6.48**. Move sequences are only slightly predictable from the last two moves; the trigram's gain is small but consistent.

**Play styles by k-means.** 1,200 (player, game) records from four styles (greedy, cautious depth-2 search, "sower" who plays the fullest hole, random), five behavioural features (share of moves that took the largest available gain, that played the fullest hole, that agreed with a depth-2 search; the opponent's best reply; korgools sown). k-means++ from scratch, k = 4: purity 69.5% (chance 25%). Sowers and random players form clean clusters; greedy and cautious players are mixed, because at depth 2 a cautious player also mostly takes the largest capture. A first feature set dominated by a yes/no "made a tuz" feature gave only 52.8%.

## Not done yet

- Pilot with at least three learners (criterion 3).
- Hugging Face Space (FastAPI + web app): Dockerfile is in the repository; the web app is currently served as a static build.
- Win-probability calibration (temperature scaling); an LLM explanation layer in Kyrgyz (optional in the proposal).
