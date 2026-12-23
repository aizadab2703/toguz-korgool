# Toguz Korgool for everyone

**A Kyrgyz-first toguz korgool platform whose AI opponent learns, adapts to each player and explains its moves.**

Course project for *AI: Principles and Techniques*, Master of Data Science, Ala-Too International University, Autumn 2026.

**Team:** Aizada Berdibekova, Diana Zhumantaeva. **Supervisor:** Dr. Mukhammad Muso Abduzhabbarov.

Proposal: [docs/proposal.pdf](docs/proposal.pdf)

## Summary

Three goals: spread Kyrgyz culture through toguz korgool and give it the digital reach chess has; give Kyrgyz schools and universities (including the new 68-hour grade 8 toguz korgool course) a logic and arithmetic practice tool; and be a game people want to come back to, without manipulative design.

We build a Kyrgyz-first web platform (mobile-first, with Russian and English) where anyone can learn and play against an AI opponent. Its core joins two course techniques:

1. **Alpha-beta game search** (Week 4).
2. **A learned evaluation function**: a linear model (SGD) and then a small neural network, trained on self-play positions labelled by deeper search (TreeStrap), with TD-Leaf as the learning baseline (Weeks 5-6).

The search's move scores set the opponent's level and feed an explained hint. Every other course topic has one bounded module around this core: A* puzzles, retrograde endgame tables, expectimax player models, k-means play styles, an MDP that picks the next exercise, Glicko ratings and knowledge tracing (HMM + EM), constraint-based puzzle generation, a logic rules base that fact-checks explanations, language-model explanations in Kyrgyz, and an impact audit.

**It works** if the learned evaluation beats the hand-written one in at least 60% of 400 games at equal depth, and at least two of three test players find a better move after an explained hint.

## Repository

| Path | What it is |
| --- | --- |
| `docs/proposal.pdf` | The submitted proposal |
| `docs/data_sample.csv` | Sample of generated, search-labelled positions |
| `engine/rules.py` | Rules, hand-written evaluation (baseline), negamax alpha-beta |
| `engine/sample_data.py` | Generates labelled positions from self-play |
| `engine/bench_vs_random.py` | Sanity check: depth-4 baseline vs random player |
| `engine/test_rules.py` | Rule tests (`python engine/test_rules.py`) |

The rules follow the published toguz korgool rules (9 holes per side, 162 korgools, one tuz per player, not on hole 9, not mirroring the opponent's tuz, 82 to win). A possible Kyrgyz difference is being checked with coaches.

## Status

Week 9: proposal, prototype engine and data generator. Next: 200,000 labelled positions and the first trained network (Week 10 check-in).

## Licence

MIT
