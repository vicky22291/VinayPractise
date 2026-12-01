# 47. MDPs and value iteration in a slippery cliff world

> Goal: after this I can write value iteration for a 48-state Markov decision process (MDP) in about 10 lines, predict its sweep count from the discount and the length of an episode, and check its answer two ways: an exact linear solve and 10,000 simulated episodes. (No result values anywhere in this file.)

**Level:** W (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#mdps-and-value-iteration`](../README.md#mdps-and-value-iteration) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 18, reinforcement learning (RL) basics ([video](https://www.youtube.com/watch?v=xveNBYVTrqw)): the robot on a 1D tape from 7:59, slippery moves from 13:51, the discount from 26:32, the Bellman equation for a fixed policy from 46:11. The CS229 notes (Ma and Ng), chapter 19, §19.1 "Markov decision processes" and §19.2 "Value iteration and policy iteration" ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). The cliff layout is Example 6.6 in Sutton and Barto, *Reinforcement Learning: An Introduction*, 2nd ed., 2018 ([book](http://incompleteideas.net/book/the-book-2nd.html)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Synthetic: a 4 x 12 cliff world built at run time from the constants at the top of the script, 48 cells, 4 actions. Nothing to download, no licence.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x under 10 s, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): read `scripts/47_mdps_and_value_iteration.py` (about 10 minutes) and answer its three `# Q:` prompts in section 1; then `--download` (it only says there is nothing to fetch) and `--smoke`.
**Interview question:** Your ranking model's choices change what users do next week: when do you treat it as an MDP instead of a one-shot prediction, and what does the discount factor decide?
**Repo link:** [`hld/news-aggregator/deep-dives/ranking-and-cold-start.md`](../../../hld/news-aggregator/deep-dives/ranking-and-cold-start.md#8-feedback-loops-and-popularity-bias), §8 "Feedback loops and popularity bias" (the loop bullet and the clickbait bullet)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level W only: before the session, read `scripts/47_mdps_and_value_iteration.py` (about 10 minutes) and answer its three `# Q:` prompts here. At 0:05 you only predict. Start at `mdp()`: `tables()` and `cell()` are plumbing.

- Q1, the slip line in `mdp()`: with `SLIP = 0.1`, what is the chance that one move to the right along row 2, the row just above the cliff, ends in the cliff?
- Q2, the `q = ...` line in `value_iteration()`: in words, what does `q[s, a]` hold? And what is V at the start cell after the first sweep from V = 0?
- Q3, the stop rule in `value_iteration()`: when no value moved by more than `TOL` in a sweep, how far can V still be from the optimal values V*, at γ 0.9? Use the fact that one Bellman sweep shrinks the largest gap to V* by at least a factor γ. After `--baseline`, compare your bound with `baseline.exact_gap`.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same synthetic world. A grid of 4 rows and 12 columns. You start in the bottom-left cell; the goal is the bottom-right cell; the 10 cells between them are the cliff. Four actions: up, right, down, left. With probability 0.1 the move you chose is replaced by one of the four moves, drawn uniformly (it can be the one you chose). A wall keeps you where you are. Every move pays -1. A move into the cliff pays -100 and puts you back on the start. The goal is absorbing: once there, nothing more is paid. Value iteration starts from V = 0 and updates all 48 cells at once in each sweep: V(s) := max over a of [R(s, a) + γ x the expected V of the next cell]. It stops after the first sweep in which no value moved by more than 1e-6, and that sweep counts. Value iteration has no randomness: `--seed` changes only the simulated check.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Sweeps value iteration needs at γ 0.9 in the slippery world (slip 0.1), the last sweep included | num | | |
| P2 | The same world at γ 0.99: its sweeps divided by P1's sweeps, direction and size (`P2.sweeps_ratio`) | dir | | |
| P3 | Every move pays +1 instead of -1 (the cliff still pays -100, the goal still pays nothing), at γ 0.99. Follow the greedy policy from the start as if nothing ever slipped, for up to 96 moves. What does that route do? Pick one with a confidence: (a) it reaches the goal by the same route as in the change step, without a fall, (b) it reaches the goal by a different route, without a fall, (c) it never reaches the goal and never moves into the cliff, (d) it moves into the cliff at least once. The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m10-reinforcement-learning    # from ml-learning/, where sessions start
$ python scripts/47_mdps_and_value_iteration.py --download
$ python scripts/47_mdps_and_value_iteration.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: γ 0.9 sets the sweep count the change step is compared with, and two checks test the answer: `numpy.linalg.solve` gives the exact values of the greedy policy, and 10,000 simulated episodes give its average discounted return from the start.

Before the slippery world, the run solves the same world with no slip and prints its sweeps and its route (`baseline.det_sweeps`, `baseline.det_route_gap`). The route is the greedy policy followed from the start as if nothing ever slipped. Its gap is the number of rows between the route and the cliff at its closest point: 1 means it walks along the edge.

```
$ python scripts/47_mdps_and_value_iteration.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: γ 0.99 instead of 0.9 (`report("change", ...)` in the script). The world, the stop rule and the start from V = 0 stay the same. P2 is logged above.

Why: γ sets how far ahead the policy looks. A reward t moves away counts γ^t, so 1 / (1 - γ) is a rough horizon: 10 moves at 0.9, 100 moves at 0.99.

```
$ python scripts/47_mdps_and_value_iteration.py --change
(paste your RESULT lines)
```

`P2.sweeps_ratio` prints only after a `--baseline` run with the same seed.

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: every move pays +1 instead of -1 (`mdp(step=+1.0)`), at γ 0.99. The cliff and the goal are unchanged. P3 is logged above.

Why: a per-move number can be a cost or a reward, and a sign written the wrong way round is an easy slip.

After the P3 lines, `--break` solves the same +1 world at γ 1, no discount at all, for at most 10,000 sweeps. No prediction rides on it. Its lines go in the Record table.

```
$ python scripts/47_mdps_and_value_iteration.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/47_value_iteration.py`, write `value_iteration()` from memory, about 10 lines, then run `python rebuild/47_value_iteration.py`. Its `check()` solves the Bellman equation of your greedy policy exactly with `numpy.linalg.solve` on four random MDPs and compares, then checks that no random policy beats yours. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: the trade-off. The repo link's loop (ranked high, more clicks, ranked higher) is a policy that changes its own future inputs. Would you rank for the next click, a γ near 0, or for visits over the next weeks, a γ near 1? Say what each one gives up, in 2 sentences from the repo link (§8, the loop and clickbait bullets). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.det_sweeps`, sweeps with no slip at γ 0.9 | | | script |
| `baseline.det_route_gap`, rows between the no-slip route and the cliff | | | script |
| `P1.sweeps`, slip 0.1, γ 0.9 | | | script |
| `baseline.v_start`, V at the start cell | | | script |
| `baseline.exact_gap`, largest gap between V and `numpy.linalg.solve` for the greedy policy | | | script |
| `baseline.route_reaches_goal`, `baseline.route_gap` and `baseline.route_moves`, the greedy route with no slips | | | script |
| `baseline.sim_return`, mean discounted return of 10,000 simulated episodes (compare with `baseline.v_start`) | | | script |
| `baseline.sim_fall_share`, share of episodes that fell at least once | | | script |
| `baseline.sim_goal_share` and `baseline.sim_moves_to_goal`, share that reached the goal within 1,000 moves, and their mean moves | | | script |
| `P2.sweeps`, slip 0.1, γ 0.99 | | | script |
| `P2.sweeps_ratio`, P2 sweeps divided by P1 sweeps | | | script |
| `change.v_start`, `change.exact_gap` and the route lines at γ 0.99 | | | script |
| `change.sim_return`, `change.sim_fall_share`, `change.sim_goal_share` and `change.sim_moves_to_goal` | | | script |
| `break.sweeps`, `break.v_start` and `break.exact_gap`, +1 per move at γ 0.99 | | | script |
| `break.route_reaches_goal` and the `break.sim_*` lines | | | script |
| `P3.behaviour`, the greedy route with no slips: same_route (a), different_route (b), never_enters_goal (c) or cliff (d) | | | script |
| `break.gamma1_sweeps`, +1 per move at γ 1 (`none` when the 10,000-sweep cap is hit) | | | script |
| `break.gamma1_v_start`, V at the start cell after those sweeps | | | script |
