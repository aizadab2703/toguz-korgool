# Model card: toguz korgool evaluation network

Format after Mitchell et al. (2019), *Model cards for model reporting*.

## Model details

- **What it is.** A small neural network that scores a toguz korgool position for the side to move. The alpha-beta search calls it at every leaf; the search's move scores then choose the AI's move (level control) and drive the explained hint.
- **Architecture.** MLP, 39 inputs → 128 → 64 → 1, ReLU, tanh output; 13,441 parameters. A small version (39 → 32 → 16 → 1, 1,825 parameters) is kept for speed comparisons.
- **Inputs (39).** My 9 holes and the opponent's 9 holes (÷20), both kazans (÷82), a 9-way one-hot for my tuz and for the opponent's tuz, side to move.
- **Output.** Predicted final kazan margin for the side to move, scaled to [−1, 1]; the search uses it ×40 (korgools).
- **Training.** Phase A: 160,258 positions from 5,000 self-play games (30% random moves), labelled by depth-5 alpha-beta with the hand-written evaluation; Adam, best epoch on validation. Phase B: fine-tuned by TD-Leaf(λ = 0.7) in 300 self-play games at depth 2 (the weights the app uses). TreeStrap was also tried (see results).
- **Version.** `engine/weights/mlp_tdleaf.json`, copied to `app/src/engine/mlp.json` (rounded to 5 decimals; the app's copy is checked against Python on 50 positions).
- **Team.** Aizada Berdibekova, Diana Zhumantaeva. Licence: MIT. Code and this card were drafted with Claude (Anthropic); see the AI-use disclosure in the README.

## Intended use

- An opponent and hint engine for learners: pupils of the grade 8 toguz korgool course, their teachers, club players and self-learners.
- Not intended for: rating or ranking real players, tournament adjudication, or any decision about a child.

## Rules version

Published 9-hole rules: 162 korgools, captures on an even count on the opponent's side, one tuz per player (made by a 3 on the opponent's side, not in hole 9, not the same number as the opponent's tuz), win at 82, 81–81 draw, a player with no move ends the game and the opponent takes their own korgools. A possible Kyrgyz difference in captures is still to be confirmed with a federation coach.

## Metrics and results (held-out data, split by game)

| Metric | Hand-written | Linear | MLP (Phase A) | Small MLP |
| --- | --- | --- | --- | --- |
| MSE vs depth-7 labels (19,944 test positions) | 0.0461 | 0.0429 | **0.0186** (−59.7%) | 0.0236 (−48.8%) |
| Sign accuracy vs depth-7 labels | 0.871 | 0.889 | **0.935** | — |

Playing strength, same alpha-beta, 400 games from 200 openings, both colours:

| Comparison | Score | 95% interval |
| --- | --- | --- |
| MLP vs hand-written, depth 3 | 63.5% | 58.8–68.2% |
| MLP vs hand-written, depth 5 | 73.9% | 69.6–78.2% |
| MLP + TD-Leaf vs hand-written, depth 3 | 68.8% | — |
| MLP vs hand-written, equal time (30 ms per move) | **16.6%** | 13.0–20.3% |

Full numbers: `docs/results.md` and `experiments/results/`.

## Known limitations and failure cases

- **Slower than the formula.** Per leaf the network costs about 13,000 multiply-adds against 2 for the hand-written evaluation, so at equal time per move the hand-written engine searches deeper and wins. A smaller network and a faster C implementation did not close the gap at 30 ms. Strength claims hold at equal depth only.
- **Trained only on engine games.** No human games exist for this game. Positions typical of beginners may be under-represented.
- **Labels inherit the teacher's errors.** Phase A labels come from depth-5 search with the hand-written evaluation.
- **Win probability is not calibrated yet.** The bar in the app maps the network output through a logistic curve; temperature scaling (Guo et al., 2017) is planned.
- **Levels are calibrated on simulated players**, not on real learners. The rating of each level must be re-fitted once consented human games are collected.

## Explanations

The network is never asked to explain itself. A hint states only concepts (capture, tuz, blocking a capture) that a separate rules knowledge base proves, and only when the concept changes the search's preferred move. Otherwise the hint says only that the search rates the move best. On 300 test positions, 100% of shown statements were confirmed by the checker.

## Ethical considerations

- Users include children. Play needs no account; no personal data is collected; any study uses anonymous move choices with parental consent (UNICEF, 2025).
- No ads, loot boxes, pay-to-win or streak pressure; a break reminder after 40 minutes.
- Fairness across levels: the level follows the learner's rating so beginners and strong players both meet a fair opponent; win rates are reported per simulated skill band.
