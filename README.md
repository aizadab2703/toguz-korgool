# Toguz Korgool for everyone

**A Kyrgyz-first toguz korgool platform whose AI opponent learns, adapts to each player and explains its moves.**

Course project for *AI: Principles and Techniques*, Master of Data Science, Ala-Too International University, Autumn 2026.
**Team:** Aizada Berdibekova, Diana Zhumantaeva. **Supervisor:** Dr. Mukhammad Muso Abduzhabbarov.
Proposal: [docs/proposal.pdf](docs/proposal.pdf) · Results: [docs/results.md](docs/results.md) · Model card: [docs/model_card.md](docs/model_card.md)

## The problem

Pupils and teachers in Kyrgyzstan's new 68-hour grade 8 toguz korgool course, and anyone learning the game alone, need an opponent that plays at their level and explains why a move is good, in Kyrgyz. Existing apps are Russian-, Kazakh- or English-language, and their computer players are either far too strong or far too weak.

## The core: two techniques, one number

```
self-play games ──► positions ──► deep alpha-beta labels (depth 5 / 7)
                                        │
                                        ▼
                          learned evaluation v(s)   ◄── built and evaluated by us
                          (linear → MLP 39-128-64-1, then TD-Leaf / TreeStrap)
                                        │  v(s) at every leaf
                                        ▼
                    alpha-beta search (iterative deepening, TT, move ordering)
                                        │  a score for every legal move
                     ┌──────────────────┼──────────────────────┐
                     ▼                  ▼                      ▼
        level: softmax over       hint: best move →      endgame tables solve
        scores, temperature       concepts → logic        ≤ 8 korgools exactly
        from the learner's        checker (true +
        Glicko rating             decisive) → Kyrgyz
```

## Headline results (details in [docs/results.md](docs/results.md))

| | Target | Result |
| --- | --- | --- |
| MSE vs depth-7 labels | ≥ 30% below hand-written | **59.7% below** |
| Learned vs hand-written, equal depth (400 games) | ≥ 60% | **63.5%** (depth 3), **73.9%** (depth 5) |
| Learned vs hand-written, equal time | ≥ 50% | 16.6–29.9% — not met; explained by search speed |
| Round-robin, 10 agents, 4,500 games | Phase B > Phase A > TD-Leaf | Phase A + TD-Leaf 1124 > Phase A 1091 > TD-Leaf from scratch 1071 > … > hand 1000; TreeStrap did not help |
| Shown hint statements confirmed by the logic checker | 100% | **100%** (300 positions) |
| Simulated learners kept in the 50–70% win band | — | **4 of 4** (fixed level: 0 of 4) |
| Endgame solver vs brute force | 100% agreement | 40 of 40 |

## Course topics in this project

| Syllabus topic | In this project | Code | Evidence |
| --- | --- | --- | --- |
| Search: uninformed, A*, dynamic programming | BFS and A* puzzle solver; exact endgame solver | `puzzles.py`, `endgame.py` | A* 59% fewer nodes than BFS; endgame 40/40 vs brute force |
| Games: minimax, alpha-beta, evaluation functions, expectimax | Core engine; expectimax against a learner model | `search.py`, `csrc/tk.c`, `expectimax.py` | 400-game matches; temperature fit recovers T |
| Machine learning: linear, SGD, neural networks | Learned evaluation (linear, MLP), TD-Leaf, TreeStrap | `net.py`, `experiments/phase_a.py`, `phase_b.py` | MSE −59.7%; 10-agent round-robin |
| MDPs and reinforcement learning | Level choice by value iteration and by Q-learning | `extras.py`, `qlearning.py` | Q-learning reaches the value-iteration policy |
| CSP: backtracking, arc consistency, local search | Class tournament scheduler (4 solvers) | `csp.py` | MRV+FC solves all; local search fails on tight cases |
| Bayesian networks, HMMs, learning parameters | Glicko ratings; skill HMM with forward-backward, Baum-Welch EM, Viterbi | `glicko.py`, `hmm.py` | Log loss 0.25 vs 0.69; Viterbi 52% → 83% after EM |
| Logic: propositional and first-order inference | Rules knowledge base, forward chaining, verified hints | `hints.py` | 100% of shown statements confirmed |
| Language models (n-grams) | n-gram model of move sequences | `ngram.py` | Perplexity 6.48 vs 6.68 uniform |
| Unsupervised learning | k-means play styles | `styles.py` | Purity 69.5% vs 25% chance |
| Societal impact | Model card, child-safe design | `docs/model_card.md` | — |

## Try it

- **Live web app:** https://toguz-korgool-eight.vercel.app
- **Android test build:** [toguz-korgool.apk](https://github.com/aizadab2703/toguz-korgool/releases/download/android-latest/toguz-korgool.apk) (built on every push; see docs/mobile.md)
- **Web build:** the Expo app exports to a static web build (`app/`), deployable with the included `vercel.json`, or with the API in one container via the `Dockerfile` (Hugging Face Spaces, port 7860).
- **On a phone:** `cd app && npm install && npx expo start`, then scan the QR code with Expo Go.
- **In the browser locally:** `cd app && npx expo start --web`.

The app runs its AI on the device (TypeScript port of the engine and the trained network), so it works offline.

## Reproduce the experiments

```bash
cd engine && gcc -O3 -march=native -o csrc/tk csrc/tk.c -lm && python -m pytest -q && cd ..
python experiments/phase_a.py                 # 5,000 games, 200k labelled positions, linear + MLP  (~30 min, 2 cores)
python experiments/match.py --a mlp --b hand --depth 3           # 400 games, equal depth
python experiments/match.py --a mlp --b hand --ms 30             # 400 games, equal time
python experiments/phase_b.py --method tdleaf --games 300        # TD-Leaf fine-tuning
python experiments/phase_b.py --method treestrap --positions 100000
python experiments/round_robin.py            # 10 agents, Bradley-Terry Elo
python experiments/levels_eval.py            # level control + Glicko
python experiments/hint_check.py             # logic checker
python experiments/endgame_eval.py           # endgame tables
cd app && npx tsx --test tests/crosscheck.test.ts   # app engine, network and hints vs Python
```

## Repository

| Path | What it is |
| --- | --- |
| `engine/toguz/rules.py` | Rules (tested): sowing, captures, tuz, end of game |
| `engine/toguz/search.py` | Negamax alpha-beta, iterative deepening, transposition table, root scores |
| `engine/toguz/evaluation.py`, `net.py` | Hand-written evaluation; linear model and MLP (NumPy, Adam), C export |
| `engine/csrc/tk.c` | Fast C search used for labelling and matches (same scores as Python) |
| `engine/toguz/endgame.py` | Exact endgame solver for ≤ 8 korgools on the board |
| `engine/toguz/hints.py` | Concepts, rules knowledge base (forward chaining), decisiveness test, templates |
| `engine/toguz/glicko.py`, `levels.py` | Glicko ratings; softmax levels and the level controller |
| `engine/toguz/extras.py`, `qlearning.py` | Level choice: MDP by value iteration, and Q-learning |
| `engine/toguz/puzzles.py`, `csp.py` | BFS / A* puzzles; CSP tournament scheduler (backtracking, MRV, AC-3, min-conflicts) |
| `engine/toguz/expectimax.py`, `hmm.py`, `ngram.py`, `styles.py` | Expectimax learner model; skill HMM with EM; n-gram move model; k-means play styles |
| `experiments/` | Every experiment in the proposal's evaluation plan; results in `experiments/results/` |
| `api/main.py` | FastAPI server (games, hints, arena, puzzles) |
| `app/` | Expo (React Native + TypeScript) app: Kyrgyz / Russian / English, offline AI |
| `docs/` | Proposal, results, model card |

## Rules

Published 9-hole rules: 162 korgools, even count on the opponent's side is captured, one tuz per player (a 3 on the opponent's side, not hole 9, not the same number as the opponent's tuz), 82 wins, 81–81 is a draw. A possible Kyrgyz difference in captures is being checked with a federation coach; the rules are one tested module and the data can be regenerated in about 30 minutes.

## Status (Week 11)

Core trained and evaluated; Tier 1 (endgame tables, level control, logic checker, Glicko) and Tier 2 (A*, expectimax, Q-learning, CSP, HMM with EM, n-grams, k-means) done with tests and experiments. Next: the pilot with learners, public API link, final report.

## AI-use disclosure

Large parts of this repository were written with Claude (Anthropic), an AI assistant: the engine port and C search, the training and evaluation scripts, the app code, and the drafts of `docs/results.md` and `docs/model_card.md`. Claude also ran the experiments whose outputs are in `experiments/results/`. The team chose the problem, wrote the proposal, directed the work and is responsible for it. **Before submission the team must re-run the key experiments, check each number in `docs/results.md` against `experiments/results/`, be able to explain every module, and replace this paragraph with their own statement of what they used AI for** (syllabus: disclose, be responsible, be able to explain it).
