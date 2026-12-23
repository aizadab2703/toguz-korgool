# Toguz Korgool for everyone: a Kyrgyz-first platform whose AI opponent learns, adapts to each player and explains its moves

Aizada Berdibekova and Diana Zhumantaeva · Supervisor: Dr. Mukhammad Muso Abduzhabbarov · 11 December 2026

## 1 · Title, team and summary

**Project:** Toguz Korgool for everyone. **Team:** Aizada Berdibekova and Diana Zhumantaeva. **Supervisor:** Dr. Mukhammad Muso Abduzhabbarov. **Course:** AI: Principles and Techniques, MDS, Ala-Too International University, Autumn 2026.

**Problem statement.** Kyrgyz teachers and pupils in the new 68-hour toguz korgool school course, and anyone who wants to learn the game, need an opponent that plays at their level and explains good moves in Kyrgyz; today they depend on a coach's time, wooden boards and a few Kazakh- or Russian-language apps whose computer players jump from unbeatable to trivial.

**Summary.** The project serves three goals: spread Kyrgyz culture through toguz korgool and give it the digital reach chess has; give Kyrgyz schools and universities a logic and arithmetic practice tool; and be a game people want to come back to without manipulative design. We build a web platform (mobile-first) where anyone can learn and play against an AI opponent. Its core, and our graded contract, joins two course techniques: **alpha-beta game search** and a **learned evaluation function** trained by self-play, so the search's leaf values come from the model. The search's move scores then set the opponent's level and feed an explained hint. Every other course topic gets one bounded module around this core (Table 1): A\* puzzles, retrograde endgame tables, expectimax player models, k-means play styles, an MDP that picks the next exercise, Bayesian skill and knowledge tracing, constraint-based puzzle generation, a logic rules base, language-model explanations and an impact audit. **It works** if the learned evaluation beats the hand-written one in at least 60% of 400 games at equal depth, and if at least two of three test players find a better move after an explained hint.

## 2 · The problem and the person who has it

**Who.** First, pupils and teachers in Kyrgyz schools. Toguz korgool has had only six hours in the national programme since 2008 (24.kg, 2020), but from September 2026 a 68-hour toguz korgool course is one of 15 pre-profile courses for grade 8, taught two hours a week (Kaktus.media, 2026). Teachers of that course have no digital practice material in Kyrgyz. Second, players and learners in Central Asia and the diaspora: the game is on UNESCO's Representative List as a joint Kazakh, Kyrgyz and Turkish element, and UNESCO's file names mobile apps as a way to pass it on (UNESCO, 2020). Internet use in Kyrgyzstan is 88.5% (DataReportal, 2026).

**How they practise today, and what it costs.** A pupil plays a classmate or waits for a coach who can watch one game at a time. The digital options are Kazakh or Russian products (Toguz Arena, Toguzkumalak Arena, TogyzQumalaq Pro, Toguz Kumalak Master Pro, a Russian-only RuStore app with hints, and a 2026 Android app with about 560 installs); none we found has a Kyrgyz interface, lessons for teachers or explanations. The only published evaluation of such an app shows the problem: its depth-4 bots beat 82–92% of beginners but only 1–12% of amateurs and professionals (Nurbekova et al., 2023), so most players meet an opponent that is either far too strong or far too weak.

**What "better" looks like.** An opponent that wins about half the time at the player's level, a hint that says in one Kyrgyz sentence why a move is good ("your last korgool lands in hole 9 and makes 16: you capture 16"), puzzles that match the course, and a class view for the teacher.

**Who we talked to.** \[Fill before submitting: name or role, school or club, date, and one quote. For example: a teacher of the new grade 8 course, a club coach, two pupils. Both team members also play and have the same problem when practising alone.\] *We will not submit this section without at least one real conversation.*

## 3 · Literature review

Five themes, each ending in a design decision. The source table is Appendix B.

### 3.1 Toguz korgool AI today: shallow search, few numbers, nothing Kyrgyz

Published AI work on the game is recent, small and from Kazakh university journals. Nurbekova et al. (2023) built a mobile game whose greedy, particle-swarm and depth-4 alpha-beta opponents beat beginners in 82–92% of games but professionals in only 1–8%; the authors judged greedy capture the most effective. Nurtay et al. (2025) report that tabular Q-learning ran out of memory after 700 episodes without reaching the 81-stone win, and their DQN did best only against depth-2 minimax. Zhussupova (2026) trained a Double DQN and an AlphaZero-style agent for 172 hours; it beat three of four levels of a commercial app. All three trained on self-generated games because no public game records exist. Smaller mancala games have been solved: Awari is a draw, shown by parallel retrograde analysis (Romein & Bal, 2003). No study combines a learned evaluation with alpha-beta (Knuth & Moore, 1975), builds endgame tables, or reports ratings from many games, and none comes from Kyrgyzstan.

*Decision 1.* We build a tested rules engine with iterative-deepening alpha-beta and a transposition table, add retrograde endgame tables for few-stone positions, and rate every agent, including a replica of the greedy baseline, in a round-robin tournament.

### 3.2 Learned evaluation inside search works without expert games

KnightCap rose from 1650 to 2150 in 308 online games by combining TD(λ) with search (Baxter et al., 2000). TreeStrap, which trains the evaluation towards the value of every node of the alpha-beta tree, reached 2157 Elo against 1068 for TD-Leaf over about 16,000 games, from random weights and with no expert data (Veness et al., 2009). For Awari, a better representation in the evaluation beat deeper search (Daoud et al., 2004). Pure model-free RL has so far failed on this game (Nurtay et al., 2025).

*Decision 2 (core).* A two-stage evaluator: a linear model over hand-built features trained by stochastic gradient descent, then a small neural network trained by back-propagation (Rumelhart et al., 1986) with TreeStrap targets. TD-Leaf is the learning baseline, and every gain is reported in Elo.

### 3.3 "Your level" needs a model of the player, not random blunders

Maia predicted 52.9% of human chess moves at its own rating band, against at most 41% for depth-limited Stockfish (McIlroy-Young et al., 2020); Maia-2 covers all levels in one skill-conditioned model at 53.3% (Tang et al., 2024). Both need millions of human games, which this game lacks. Opponent-model search instead replaces the perfect opponent with a model of the actual one (Carmel & Markovitch, 1996). Skill with uncertainty can be tracked by Glicko (Glickman, 1999), and Elo works in adaptive learning systems for both learners and items (Pelánek, 2016). Knowledge tracing models a learner's mastery of each skill as a hidden Markov model (Corbett & Anderson, 1994). For sequencing practice, RL beat baselines in just over half of published comparisons, and worked best when constrained by learning theory (Doroudi et al., 2019).

*Decision 3.* Levels come from a rating-dependent softmax over searched move scores, and the human is modelled as a noisy softmax player at expectimax chance nodes. Glicko ratings keep learners in a 50–70% win band; Maia-style move-matching per rating band is measured once we collect consented games. The exercise-choosing MDP is always compared against a non-RL sequence.

### 3.4 Explanations must come from the engine and be checked by logic

Chess commentary has moved from neural models trained on 298,000 forum comments (Jhamtani et al., 2018) to hybrids where the engine chooses and a language model only words the reasons, because LLMs alone invent commentary when they choose moves badly (Kim et al., 2025). Linear probes found human concepts inside a self-trained network (McGrath et al., 2022). Retrieval grounds generation (Lewis et al., 2020), and temperature scaling corrects overconfident networks (Guo et al., 2017). Kyrgyz adds risk: GPT-4o answered only 5 of 8 native Kyrgyz morphology items correctly (Barpygulov, 2026).

*Decision 4.* The rules are a first-order knowledge base in the style of the Game Description Language (Love et al., 2008). The engine's best line is turned into concepts (capture, tuz threat, starvation), rendered through Kyrgyz templates written by native speakers, and any LLM paraphrase is checked fact by fact against the knowledge base.

### 3.5 Schools, culture and healthy engagement: promise, not proof

Chess instruction showed g = 0.38 on mathematics in a meta-analysis of mostly weak designs (Sala & Gobet, 2016), but the effect vanished with an active control group (Sala & Gobet, 2017) and in a randomised trial with over 4,000 English pupils (Jerrim et al., 2018). No controlled study of toguz korgool or Mangala exists. Stronger levers are known: games with enhanced scaffolding outperform standard ones (g = 0.41; Clark et al., 2016), and in rigorous gamification studies only the cognitive effect survives (Sailer & Homner, 2020). Players return to games that satisfy competence, autonomy and relatedness (Ryan et al., 2006), while 80% of apps used by young children contain manipulative design (Radesky et al., 2022). Heritage games still lack formal evidence of learning (Mortara et al., 2014).

*Decision 5.* We claim engagement, cultural learning and arithmetic practice, not higher test scores, and build engagement on fair matches, explanations and choice, with no loot boxes, pay-to-win or streak pressure.

**The gap.** No published system for this game learns its evaluation inside search, adapts to the player, explains moves, or works in Kyrgyz; and no study measures whether such a system helps learners. Our project addresses the first four and starts the fifth.

## 4 · Data

**The data is generated by us and is already in hand.** No public archive of toguz korgool games exists; both prior papers say so (Nurtay et al., 2025; Zhussupova, 2026), and PlayStrategy, the open-source site that hosts the game, offers no game export on its variant page. We therefore generate positions with our own rules engine.

- **Source.** Self-play games between our engines, with 30% random moves so positions are varied. A row is one position: the 18 hole counts, both kazans, both tuz positions and the side to move.
- **Label.** The value of that position from a deeper alpha-beta search (depth 5 now, depth 7 for the final set), plus the best move. The network learns to predict, at depth 0, what search finds at depth 5–7.
- **How much.** Our first Python prototype labels about 2,500 positions in 20 seconds at depth 5 on one laptop core. Target by Week 10: 200,000 labelled positions from about 5,000 games. Real rows are in Appendix A.
- **Splits.** Split by game, not by position, so positions from one game never sit in both train and test: 80% train, 10% validation, 10% test.
- **Licence and personal data.** The data is ours (MIT licence in the repository). It contains no personal data. The user test in Section 7 records only anonymous move choices and a yes/no answer, with consent.
- **Rules check.** The engine follows the published rules (9 holes, 162 korgools, one tuz per player, not on hole 9, not mirroring the opponent's tuz, win at 82). Wikipedia notes a Kyrgyz difference in captures that we could not confirm; we will confirm the rules with a coach before Week 10 and regenerate the data if they differ.
- **Fallback.** If human games become available (federation score sheets or PlayStrategy), they become an extra test set, not a dependency.

## 5 · Method

&#91;embedded content: Figure 1 · pipeline: learned evaluation → alpha-beta search → level and hint\]

Offline, self-play positions are labelled by deep search and train the network; online, the network's value is what alpha-beta uses at every leaf, and the search's move scores drive the level and the hint the learner sees.

**Technique 1 (core, built and evaluated by us): learned evaluation (Weeks 5–6).** Stage 1 is a linear model over hand-built features (kazan difference, tuz owned and threatened, even-count holes the opponent can capture, mobility), trained by SGD. Stage 2 is a multilayer perceptron (39 inputs: 18 hole counts, 2 kazans, a 9-way tuz encoding per player, side to move; hidden layers 128 and 64) trained by back-propagation. Both are trained on self-play positions towards deeper search values (TreeStrap), with TD-Leaf as the learning baseline. Output: predicted final kazan margin from the side to move, scaled to \[−1, 1\].

**Technique 2 (core, built by us): alpha-beta search (Week 4).** Negamax alpha-beta with iterative deepening, move ordering and a transposition table, calling the evaluation at depth 0.

**The connection.** Technique 1 outputs a scalar v(s) for any position; technique 2 maximises over exactly those leaf values and returns a score for every legal move. Those scores drive the level (softmax with a rating-dependent temperature) and the hint (the best line, turned into concepts and a sentence).

**Baseline.** The same search at the same depth with the hand-written evaluation (kazan difference plus 6 per tuz). Our prototype with it at depth 4 already beats a random player in 20 of 20 games, so the baseline is not a straw man. We also replicate the greedy agent of Nurbekova et al. (2023).

**Every course topic has one job (Table 1).** The core is finished first; each extension is small, has its own test, and nothing in the core depends on it.

| Week | Topic | Job in the platform | Tier |
| --- | --- | --- | --- |
| 2–3 | Search, A\*, DP | A\* solves single-player puzzles ("make a tuz in N moves"); retrograde DP builds endgame tables for few stones | Extension |
| 4 | Minimax, alpha-beta, expectimax | Main engine; expectimax with a softmax model of the human sets the level | **Core** + extension |
| 5–6 | Linear models, SGD, neural nets, TD, k-means | Learned evaluation (stage 1 and 2, TD-Leaf baseline); k-means groups players by play style | **Core** + extension |
| 7 | MDPs, value iteration, Q-learning | MDP picks the next puzzle or opponent level to keep the player in the 50–70% win band | Extension |
| 8 | Constraint satisfaction | Puzzle generator: hole counts as variables, 162-korgool and tuz rules as constraints, unique solution checked | Extension |
| 9–10 | Bayesian networks, HMMs, EM, calibration | Glicko skill ratings; knowledge tracing per concept as an HMM fitted by EM; calibrated win probability | Extension |
| 11 | Logic | Rules as a first-order knowledge base: legal moves, "why is this a capture", fact-checks every explanation | Extension |
| 12 | Language models | Kyrgyz, Russian and English explanations from templates; optional LLM paraphrase checked by logic | Extension |
| 13 | AI and society | Impact section, model card, dark-pattern audit, data rules for children (UNICEF, 2025) | Required |

## 6 · Interface and deployment

The user opens a link on a phone or laptop. They meet the game through a short Kyrgyz-first onboarding that uses its own words (korgool, kazan, tuz) and credits its shared Kazakh and Turkish heritage. Then they play the AI at a level that follows their rating, press **Hint** for the best move and one sentence of explanation, solve puzzles, and see their progress per concept. A teacher can open a class view for the grade 8 course. Kyrgyz first, with Russian and English. Wireframe: Appendix A.

**Deployment.** A Python FastAPI backend (rules, search, model as NumPy weights) with an HTML and JavaScript front end, as a Docker Space on Hugging Face Spaces (free CPU tier). The network has about 13,000 parameters, so it needs no GPU; training runs on a laptop or Colab.

## 7 · Evaluation plan

**Core component: the learned evaluation.**

| Test | Metric | Baseline | Test data | Target | Failure |
| --- | --- | --- | --- | --- | --- |
| Offline accuracy | MSE and sign accuracy against depth-7 labels | Hand-written evaluation, rescaled | 10% held-out games, split by game | MSE at least 30% lower | Not lower |
| Playing strength | Win rate with 95% interval; Elo in a round-robin with TD-Leaf, greedy and hand-written agents | Same alpha-beta, same depth (3 and 5), hand-written evaluation | 400 games per depth from 200 openings, both colours | At least 60% (TreeStrap gained about 1,000 Elo over TD-Leaf; Veness et al., 2009) | Interval includes 50% |

**Extensions**, each with its own number: endgame tables (largest stone count solved), level calibration (learners' win rate in the 50–70% band), knowledge tracing (AUC on held-out answers), calibration (expected calibration error before and after temperature scaling), explanations (share of sentences the logic checker confirms; target 100%).

**Does it help the person?** At least three pupils or club players each play one game on their level with hints. At five fixed moments we record whether the move after a hint is better, by deep search, than the move they said they would play. **It helps** if the move improves in at least 60% of hint moments and two of three players say the explanation helped. **It failed** if fewer than half improve.

## 8 · Risks and fallbacks

| Risk | Likelihood | Impact | Fallback we would take |
| --- | --- | --- | --- |
| Covering every topic spreads us thin | High | High | Core first and frozen at Week 10; extensions in priority order (endgames, levels, logic, ratings); any unfinished one is reported as a design with tests |
| The network does not beat the hand-written evaluation | Medium | High | Add features (Daoud et al., 2004); else report the negative result and ship the linear model |
| Kyrgyz rules differ from our engine | Medium | Medium | Rules are one tested module; confirm with a coach and regenerate data (about 30 minutes) |
| Pure-Python search too slow online | Medium | Medium | Cap online depth at 4; Numba; deep labelling offline |
| Too few pupils for the user test | Low | Medium | Test with beginner classmates and say so |

## 9 · Plan, Weeks 8–14

| Week (ends) | Work | Who |
| --- | --- | --- |
| 8 (5 Dec) | Rules engine with tests; hand-written evaluation; alpha-beta prototype (done) | Aizada |
| 9 (12 Dec) | Proposal; public repository; data generator; coach interview on rules | Aizada, Diana |
| 10 (19 Dec) | **Check-in 1.** 200,000 labelled positions; linear and neural evaluation trained once; first match. Glicko ratings; app skeleton | Aizada: core. Diana: app, ratings |
| 11 (26 Dec) | 400-game matches; TD-Leaf baseline; expectimax levels; endgame tables; rules knowledge base | Aizada: core, endgames. Diana: levels, logic |
| 12 (2 Jan) | **Check-in 2.** Both core components deployed; Kyrgyz interface and explained hints; puzzle generator (A\*, CSP) | Diana: deployment, hints. Aizada: puzzles |
| 13 (9 Jan) | Knowledge tracing and MDP sequencing; k-means styles; user test; impact section and model card | Diana: user test, impact. Aizada: tracing, MDP |
| 14 (16 Jan) | Final report, presentation and live demo | Aizada, Diana |

## 10 · AI-use disclosure

We used Claude (Anthropic) to search for and summarise sources, to draft and edit this proposal, and to write the first prototype of the rules engine used for the data sample. We opened every cited source, we checked each number against it, and we are responsible for every claim in this proposal.

## References

Peer-reviewed (P), review or meta-analysis (R), 2021 or later (N). Context sources are not counted towards the minimum.

1. Barpygulov. (2026). *What LLMs know about Kyrgyz and what they cannot do: A native-authored benchmark separating knowledge from grammar* \[Workshop poster\]. NeurIPS 2026 Workshop on Linguistic Principles for Foundation Models. <https://neurips.cc/virtual/2026/164707> (N)
2. Baxter, J., Tridgell, A., & Weaver, L. (2000). Learning to play chess using temporal differences. *Machine Learning, 40*(3), 243–263. <https://doi.org/10.1023/A:1007634325138> (P)
3. Carmel, D., & Markovitch, S. (1996). Incorporating opponent models into adversary search. In *Proceedings of the Thirteenth National Conference on Artificial Intelligence (AAAI-96)*. AAAI Press. <https://mlanthology.org/aaai/1996/carmel1996aaai-incorporating> (P)
4. Clark, D. B., Tanner-Smith, E. E., & Killingsworth, S. S. (2016). Digital games, design, and learning: A systematic review and meta-analysis. *Review of Educational Research, 86*(1), 79–122. <https://doi.org/10.3102/0034654315582065> (P, R)
5. Corbett, A. T., & Anderson, J. R. (1994). Knowledge tracing: Modeling the acquisition of procedural knowledge. *User Modeling and User-Adapted Interaction, 4*(4), 253–278. <https://doi.org/10.1007/BF01099821> (P)
6. Daoud, M., Kharma, N., Haidar, A., & Popoola, J. (2004). Ayo, the Awari player, or how better representation trumps deeper search. In *Proceedings of the 2004 Congress on Evolutionary Computation* (pp. 1001–1006). IEEE. <https://doi.org/10.1109/CEC.2004.1330971> (P)
7. Doroudi, S., Aleven, V., & Brunskill, E. (2019). Where's the reward? A review of reinforcement learning for instructional sequencing. *International Journal of Artificial Intelligence in Education, 29*(4), 568–620. <https://doi.org/10.1007/s40593-019-00187-x> (P, R)
8. Glickman, M. E. (1999). Parameter estimation in large dynamic paired comparison experiments. *Journal of the Royal Statistical Society: Series C, 48*(3), 377–394. <https://doi.org/10.1111/1467-9876.00159> (P)
9. Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. *Proceedings of Machine Learning Research, 70*, 1321–1330. <https://proceedings.mlr.press/v70/guo17a.html> (P)
10. Jerrim, J., Macmillan, L., Micklewright, J., Sawtell, M., & Wiggins, M. (2018). Does teaching children how to play cognitively demanding games improve their educational attainment? Evidence from a randomized controlled trial of chess instruction in England. *Journal of Human Resources, 53*(4), 993–1021. <https://doi.org/10.3368/jhr.53.4.0516-7952R> (P)
11. Jhamtani, H., Gangal, V., Hovy, E., Neubig, G., & Berg-Kirkpatrick, T. (2018). Learning to generate move-by-move commentary for chess games from large-scale social forum data. In *Proceedings of the 56th Annual Meeting of the ACL* (pp. 1661–1671). <https://doi.org/10.18653/v1/P18-1154> (P)
12. Kim, J., Goh, J., Hwang, I., Cho, J., & Ok, J. (2025). Bridging the gap between expert and language models: Concept-guided chess commentary generation and evaluation. In *Proceedings of NAACL 2025* (pp. 9497–9516). <https://doi.org/10.18653/v1/2025.naacl-long.481> (P, N)
13. Knuth, D. E., & Moore, R. W. (1975). An analysis of alpha-beta pruning. *Artificial Intelligence, 6*(4), 293–326. <https://doi.org/10.1016/0004-3702(75)90019-3> (P)
14. Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. In *Advances in Neural Information Processing Systems 33* (pp. 9459–9474). <https://papers.nips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html> (P)
15. Love, N., Hinrichs, T., Haley, D., Schkufza, E., & Genesereth, M. (2008). *General game playing: Game description language specification* (Technical Report LG-2006-01). Stanford Logic Group. <https://web.archive.org/web/20210224191339/http://logic.stanford.edu/reports/LG-2006-01.pdf>
16. McGrath, T., Kapishnikov, A., Tomašev, N., Pearce, A., Wattenberg, M., Hassabis, D., Kim, B., Paquet, U., & Kramnik, V. (2022). Acquisition of chess knowledge in AlphaZero. *Proceedings of the National Academy of Sciences, 119*(47), e2206625119. <https://doi.org/10.1073/pnas.2206625119> (P, N)
17. McIlroy-Young, R., Sen, S., Kleinberg, J., & Anderson, A. (2020). Aligning superhuman AI with human behavior: Chess as a model system. In *Proceedings of the 26th ACM SIGKDD Conference on Knowledge Discovery and Data Mining* (pp. 1677–1687). <https://doi.org/10.1145/3394486.3403219> (P)
18. Mortara, M., Catalano, C. E., Bellotti, F., Fiucci, G., Houry-Panchetti, M., & Petridis, P. (2014). Learning cultural heritage by serious games. *Journal of Cultural Heritage, 15*(3), 318–325. <https://doi.org/10.1016/j.culher.2013.04.004> (P, R)
19. Nurbekova, Zh., Aimicheva, G., Tolganbaiuly, T., & Galy, M. M. (2023). Implementation of artificial intelligence in "ToqyzQumalaq" mobile logic game. *Bilim, 4*(107), 37–47. <https://doi.org/10.59941/2960-0642-2023-4-37-47> (P, N)
20. Nurtay, M., Akhmetov, A., Tau, A., Alina, G., & Mutovina, N. (2025). Application of reinforcement learning to develop an AI model for game "Togyz Qumalaq". *Bulletin of D. Serikbayev East Kazakhstan Technical University*, (1), 187–199. <https://doi.org/10.51885/1561-4212_2025_1_187> (P, N)
21. Pelánek, R. (2016). Applications of the Elo rating system in adaptive educational systems. *Computers & Education, 98*, 169–179. <https://doi.org/10.1016/j.compedu.2016.03.017> (P)
22. Radesky, J., Hiniker, A., McLaren, C., Akgun, E., Schaller, A., Weeks, H. M., Campbell, S., & Gearhardt, A. N. (2022). Prevalence and characteristics of manipulative design in mobile applications used by children. *JAMA Network Open, 5*(6), e2217641. <https://doi.org/10.1001/jamanetworkopen.2022.17641> (P, N)
23. Romein, J. W., & Bal, H. E. (2003). Solving Awari with parallel retrograde analysis. *Computer, 36*(10), 26–33. <https://research.vu.nl/en/publications/solving-the-game-of-awari-using-parallel-retrograde-analysis/> (P)
24. Rumelhart, D. E., Hinton, G. E., & Williams, R. J. (1986). Learning representations by back-propagating errors. *Nature, 323*, 533–536. <https://doi.org/10.1038/323533a0> (P)
25. Ryan, R. M., Rigby, C. S., & Przybylski, A. (2006). The motivational pull of video games: A self-determination theory approach. *Motivation and Emotion, 30*(4), 347–363. <https://doi.org/10.1007/s11031-006-9051-8> (P)
26. Sailer, M., & Homner, L. (2020). The gamification of learning: A meta-analysis. *Educational Psychology Review, 32*(1), 77–112. <https://doi.org/10.1007/s10648-019-09498-w> (P, R)
27. Sala, G., & Gobet, F. (2016). Do the benefits of chess instruction transfer to academic and cognitive skills? A meta-analysis. *Educational Research Review, 18*, 46–57. <https://doi.org/10.1016/j.edurev.2016.02.002> (P, R)
28. Sala, G., & Gobet, F. (2017). Does chess instruction improve mathematical problem-solving ability? Two experimental studies with an active control group. *Learning & Behavior, 45*(4), 414–421. <https://doi.org/10.3758/s13420-017-0280-3> (P)
29. Tang, Z., Jiao, D., McIlroy-Young, R., Kleinberg, J., Sen, S., & Anderson, A. (2024). Maia-2: A unified model for human-AI alignment in chess. In *Advances in Neural Information Processing Systems 37*. <https://proceedings.neurips.cc/paper_files/paper/2024/hash/250190819ff1dda47cd23cecc0c5a69b-Abstract.html> (P, N)
30. Veness, J., Silver, D., Uther, W., & Blair, A. (2009). Bootstrapping from game tree search. In *Advances in Neural Information Processing Systems 22*. <https://papers.nips.cc/paper/3722-bootstrapping-from-game-tree-search> (P)
31. Zhussupova, D. (2026). Applying self-play reinforcement learning to Kazakh national board games: A case study on Togyzkumalak. *Journal of Problems in Computer Science and Information Technologies, 4*(2), 3–13. <https://doi.org/10.26577/jpcsit4220261> (P, N)

Context sources:

- 24.kg. (2020, December 25). *Toguz korgool included in program of Ministry of Education since 2008.* <https://24.kg/english/178030_Toguz_korgool_included_in_program_of_Ministry_of_Education_since_2008>
- DataReportal. (2026). *Digital 2026: Kyrgyzstan.* <https://datareportal.com/reports/digital-2026-kyrgyzstan>
- Kaktus.media. (2026, August 11). *В школах появятся 15 профильных курсов* \[Schools will have 15 pre-profile courses\]. <https://kaktus.media/doc/551264_v_shkolah_poiaviatsia_15_profilnyh_kyrsov._chto_smogyt_vybrat_ycheniki.html>
- UNESCO. (2020). *Traditional intelligence and strategy game: Togyzqumalaq, Toguz Korgool, Mangala/Göçürme* (Decision 15.COM 8.B.37). <https://ich.unesco.org/en/RL/traditional-intelligence-and-strategy-game-togyzqumalaq-toguz-korgool-mangala-gocurme-01597>
- UNICEF Innocenti. (2025). *Guidance on AI and children* (Version 3.0). <https://www.unicef.org/innocenti/reports/policy-guidance-ai-children>

## Appendix A · Data sample and wireframe

**Data sample.** Six positions produced by our prototype engine on 11 December 2026 (seed 7). Holes are listed 1–9 from each player's left; "tuz" names the opponent hole a player owns. Values are from Player 1's point of view, in korgools: the hand-written evaluation (our baseline) and the depth-5 alpha-beta value (our training label). The two disagree by up to 8 korgools, which is the gap the network should learn to close.

```csv
game,ply,to_move,P1 holes 1-9,P2 holes 1-9,kazan P1,kazan P2,tuz P1,tuz P2,hand_eval,label_depth5,best_move
0,10,P1,4 2 6 5 17 0 1 14 1,0 3 12 11 1 12 2 2 4,13,52,P2 hole 1,none,-33,-38,5
0,40,P1,2 1 4 4 2 1 5 5 2,0 3 3 1 1 2 2 1 15,40,68,P2 hole 1,none,-22,-15,7
1,10,P1,5 5 14 3 5 2 4 15 6,6 7 5 3 16 1 1 15 3,24,22,none,none,2,8,2
1,24,P1,0 7 0 6 1 4 2 18 2,2 0 9 0 22 5 1 21 6,32,24,none,none,8,10,4
2,10,P1,4 0 1 16 1 14 4 0 1,2 3 1 1 12 12 2 12 1,22,53,none,P1 hole 2,-37,-29,9
2,24,P1,0 0 1 1 3 17 2 3 2,0 0 1 4 2 15 2 16 2,29,62,P2 hole 1,P1 hole 2,-33,-31,7
```

Every row sums to 162 korgools (holes plus kazans), a check the generator runs on each position.

**Wireframe.**

&#91;embedded content: Wireframe · game screen with level picker, Hint button and explanation\]

The position and hint are real output of our prototype: from this position the depth-5 search picks hole 4, which captures 16 korgools.

## Appendix B · Source table

| # | Reference | Problem and data | Method | Result (with numbers) | What we take |
| --- | --- | --- | --- | --- | --- |
| 19 | Nurbekova et al. (2023) | Togyz kumalak mobile game; play vs humans | Greedy, PSO, depth-4 alpha-beta | Beat beginners 82–92%, professionals 1–8% | Fixed bots miss most players; greedy replica as a baseline |
| 20 | Nurtay et al. (2025) | Togyz qumalaq; self-generated games | Q-learning, DQN vs own minimax | Q-learning stopped at 700 episodes, never reached 81 | Pure RL is weak here; data must be generated |
| 31 | Zhussupova (2026) | Togyzkumalak; self-play | Double DQN; AlphaZero-style MCTS | MCTS beat app levels 1–3 of 4 after 172 h | Deep MCTS too costly for us |
| 23 | Romein & Bal (2003) | Awari; full position database | Parallel retrograde analysis | Perfect play is a draw | Endgame tables by DP |
| 13 | Knuth & Moore (1975) | Game trees | Analysis of alpha-beta | Best case examines about the square root of minimax's leaves | Canonical search; move ordering |
| 30 | Veness et al. (2009) | Chess; self-play | TreeStrap: evaluation trained towards search values | 2157 vs 1068 Elo for TD-Leaf, \~16,000 games | Our training method; TD-Leaf baseline |
| 2 | Baxter et al. (2000) | Chess; online play | TDLeaf(λ) with search | 1650 to 2150 rating in 308 games | Learning inside search works fast |
| 6 | Daoud et al. (2004) | Awari | Evolved evaluation | Better representation beat deeper search | Feature fallback |
| 24 | Rumelhart et al. (1986) | Neural networks | Back-propagation | Hidden units learn features | Canonical training method |
| 17 | McIlroy-Young et al. (2020) | Chess; \~12M games per band | Networks predicting human moves | 52.9% match vs at most 41% for Stockfish | Move-matching as the human-likeness metric |
| 29 | Tang et al. (2024) | Chess; Lichess games | One skill-conditioned model | 53.25% vs 51.39%; coherent in 27% vs 1% of positions | Target once we have games |
| 3 | Carmel & Markovitch (1996) | Adversary search | Opponent models in search | Search against a model of the real opponent | Expectimax player model |
| 8 | Glickman (1999) | Paired comparisons | Glicko rating with uncertainty | Rating plus rating deviation | Player ratings |
| 21 | Pelánek (2016) | Adaptive learning systems | Elo for learners and items | Close to IRT estimates under adaptive choice | One scale for players and puzzles |
| 5 | Corbett & Anderson (1994) | Programming tutor | Knowledge tracing (two-state HMM) | Mastery estimated per skill | Per-concept tracing, fitted by EM |
| 7 | Doroudi et al. (2019) | RL in instructional sequencing | Review | RL beat baselines in just over half of comparisons | Bound the MDP; always a non-RL baseline |
| 11 | Jhamtani et al. (2018) | Chess; 298K move–comment pairs | Neural commentary | Close to human ratings on move descriptions | Commentary is learnable but needs grounding |
| 12 | Kim et al. (2025) | Chess commentary | Engine concepts + LLM wording | LLMs alone hallucinate | Engine decides, language layer explains |
| 16 | McGrath et al. (2022) | AlphaZero | Linear concept probes | Human concepts found inside the network | Probe our network for concepts |
| 14 | Lewis et al. (2020) | Knowledge-intensive NLP | Retrieval-augmented generation | Grounded generation beats closed-book | Ground explanations in game state |
| 9 | Guo et al. (2017) | Neural networks | Temperature scaling | Fixes overconfidence | Calibrated win probability |
| 15 | Love et al. (2008) | General game playing | Game Description Language (logic) | Games as logical rules | Rules knowledge base |
| 1 | Barpygulov (2026) | Kyrgyz LLM benchmark | Native-authored items | GPT-4o 5/8 on morphology | Templates by native speakers, LLM optional |
| 27 | Sala & Gobet (2016) | 24 school chess studies | Meta-analysis | g = 0.38 maths, mostly weak designs | Promise, not proof |
| 28 | Sala & Gobet (2017) | Two school experiments, N = 233 and 52 | Active control groups | No maths advantage | Use active controls |
| 10 | Jerrim et al. (2018) | 4,000+ English pupils | Randomised trial | No attainment gain | Do not claim score gains |
| 4 | Clark et al. (2016) | Game-based learning | Meta-analysis | Games g = 0.33; enhanced scaffolding g = 0.41 | Scaffolding: hints and explanations |
| 26 | Sailer & Homner (2020) | Gamified learning | Meta-analysis | Cognitive g = 0.49, motivational 0.36; only cognitive robust | Points and badges are not enough |
| 25 | Ryan et al. (2006) | Video game players; 4 studies | Self-determination theory | Competence, autonomy, relatedness predict enjoyment | Engagement through fair matches and choice |
| 22 | Radesky et al. (2022) | 133 apps used by young children | Content audit | 80% had manipulative design | No dark patterns for children |
| 18 | Mortara et al. (2014) | Cultural heritage games | Review | Little formal evidence of learning | Measure cultural learning |
