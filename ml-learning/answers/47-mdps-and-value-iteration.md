# 47. MDPs and value iteration in a slippery cliff world: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 47'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `m10-reinforcement-learning/scripts/47_mdps_and_value_iteration.py` (script sha256 prefix `8d46991d88d5c267`). Level W: the learner's script is the reference itself.
- Runs: wall time in seconds for seeds 0, 1 and 2, with user plus system CPU seconds in brackets (cpu, run beside other builders' jobs at a load average of 15 to 50, so expect a wall time near the CPU time on a quiet Mac): baseline 0.6, 0.6, 0.5; change 0.4, 0.5, 0.4; break 0.8, 1.2, 1.3.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2; heavy labs: the baseline spread applies to every step.
- Raw seed-0 output: `answers/47-mdps-and-value-iteration.out`. Values by seed, spreads and effects: `answers/47-mdps-and-value-iteration.json`.

Value iteration has no randomness: `--seed` changes only the simulated check (10,000 episodes). Every sweep count, value and route is the same at every seed, so their tolerance is 0 and every effect is exact. Only the `sim_*` lines move with the seed.

<details><summary>P1. Sweeps value iteration needs at γ 0.9 in the slippery world (slip 0.1), the last sweep included</summary>

**Answer: 42** (sweeps), tolerance 0 (the seed spread). Seeds 1 and 2: 42 and 42.

Why:

- **The worst-case bound is loose here.** One sweep shrinks the largest gap to V* by at least γ. From V = 0, with |V*| at most about 11.4 (the start cell), that bound says ln(1e-6 / 11.4) / ln 0.9, about 154 sweeps. A prediction near 150 used the bound; it is an upper limit, not the pace.
- **The pace is γ x ρ per sweep.** ρ is the spectral radius of the greedy policy's moves among the 37 cells that are neither the goal nor the cliff (`numpy.linalg.eigvals` on that 37 x 37 block of P_π): about 0.71. It says how much of the walk is still under way one step later, because the goal absorbs it. γρ is about 0.64, and ln(1e-6 / 11.4) / ln 0.64 is about 36, close to the measured count.
- **With no slip it is shorter still.** `baseline.det_sweeps` = 15: the top-left cell is 14 moves from the goal, value spreads one cell per sweep, and one more sweep changes nothing.
- **Both checks agree.** `baseline.exact_gap` = 1.37705e-06, inside Q3's bound γ TOL / (1 - γ) = 9e-6. `baseline.sim_return` = -11.2949 against `baseline.v_start` = -11.3535: a gap of 0.0586, within sampling noise of 10,000 episodes in which a fall costs -100.
- **Slip shapes the route.** `baseline.det_route_gap` = 1 (the no-slip route walks along the edge, row 2); `baseline.route_gap` = 2 with slip 0.1 (row 1), 15 moves instead of 13. Two extra moves buy a row of margin: a move along row 2 falls with chance 0.025 (Q1). `baseline.sim_fall_share` = 0.0327 of episodes still fell at least once: a slip to the right from the start cell, or a slip down into row 2 and then a second slip down.

</details>

<details><summary>P2. The same world at γ 0.99: its sweeps divided by P1's sweeps, direction and size</summary>

**Answer: 1.2619x, up** (`P2.sweeps` = 53 against 42), tolerance 0. Seeds 1 and 2: 1.2619 and 1.2619. The effect, 53 minus 42 sweeps, is exact (spread 0).

Why:

- **The bound predicts about 10x.** ln 0.9 / ln 0.99 is about 10.5, and |V*| also grows, so the worst-case bound goes from about 154 to about 1,670 sweeps. A prediction of 5x to 15x followed the bound.
- **The goal sets the pace.** The greedy policy is the same at both discounts: the same route (`change.route_gap` = 2, 15 moves) and the same simulated walk, 17.1593 moves to the goal on average. So ρ stays about 0.71, and the per-sweep factor γρ only moves from about 0.64 to about 0.70. ln 0.64 / ln 0.70 is about 1.27: the measured ratio.
- **The rule.** In a task where every good policy ends within a few dozen steps, the length of an episode sets the sweep count as much as γ does. γ alone sets it only when nothing ends the walk: see P3's `break.sweeps`.
- **What γ did change: the values.** `change.v_start` = -19.2898 against -11.3535: with a horizon of about 100 moves instead of 10, the -1 per move and the risk of a fall count for more. `change.exact_gap` = 1.90249e-06, inside γ TOL / (1 - γ) = 9.9e-5.

</details>

<details><summary>P3. +1 per move instead of -1, γ 0.99: what does the greedy route from the start do, with no slips?</summary>

**Answer: (c), it never reaches the goal and never moves into the cliff** (`P3.behaviour=never_enters_goal` at seeds 0, 1 and 2; the route is deterministic). Grading: the pick is right for (c); Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other.

Why:

- **The goal ends the stream.** With +1 per move and nothing paid in the goal, entering the goal stops the +1s. Staying out forever is worth up to 1 / (1 - γ) = 100: `break.v_start` = 97.1095. The greedy route, followed with no slips for 96 moves, never reaches the goal (`break.route_reaches_goal` = false). With slips, no simulated episode reached it within 1,000 moves either: `break.sim_goal_share` = 0.
- **Not the cliff either.** A fall still costs -100 and restarts the stream from the start cell, so it is worth about -100 + 0.99 x 97, near -4, against about 97 for staying up. The route never moves into the cliff; `break.sim_fall_share` = 0.0289 comes from slips, not choice.
- **Convergence slows to γ.** Nothing absorbs any more, so the gap shrinks by about γ per sweep: `break.sweeps` = 1376, close to the worst-case bound ln(1e-6 / 100) / ln 0.99, about 1,830.
- **γ = 1 never stops.** With no discount the value grows by about 1 per sweep: `break.gamma1_sweeps` = none (the 10,000-sweep cap) and `break.gamma1_v_start` = 9995.31. A loop that pays forever needs a discount or an end.
- **The lesson.** Same code, same world, one sign: the agent maximizes the numbers written down. CartPole in lab 48 pays +1 per step on purpose, because there the episode ends when the pole falls.

</details>

<details><summary>Q1 to Q3, the script's `# Q:` prompts</summary>

- **Q1.** 0.1 x 1/4 = 0.025. A slip draws one of the 4 moves uniformly, and only "down" falls from row 2. The chosen move, right, never falls on its own.
- **Q2.** `q[s, a]` is the expected reward of action a in cell s plus γ times the expected value of the next cell under the current V: one Bellman backup per state and action. After the first sweep from V = 0, V(start) is the best expected one-step reward. Every action except "right" lands in the cliff only by a slip to the right, chance 0.025: 0.975 x (-1) + 0.025 x (-100) = -3.475.
- **Q3.** At most γ TOL / (1 - γ) = 9e-6 at γ 0.9 (9.9e-5 at 0.99), from the contraction: ‖V - V*‖ ≤ γ ‖V - V_prev‖ / (1 - γ). `baseline.exact_gap` = 1.37705e-06 is inside it.

</details>

<details><summary>Rebuild check</summary>

`answers/rebuild/47_value_iteration.py` (the stub with its body written) prints `check: PASS`; the stub in `m10-reinforcement-learning/rebuild/` raises `NotImplementedError`, so it fails until the body is written. `check()` uses four random MDPs (5 to 30 states, 2 to 4 actions, γ 0.5 to 0.99) and the default tol 1e-10. It compares V with `numpy.linalg.solve` for the returned greedy policy (to 1e-6), checks that none of 50 random deterministic policies beats it anywhere, and that π is greedy for its own exact values. Mutations tried in the build: dropping γ from the update fails (the sweep cap), and a mean over actions in place of the max fails (V is 1.11 away from the solve).

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 47-M | 47 | M | Value iteration's error shrinks by at least γ per sweep. Why can a 48-cell world at γ 0.99 need far fewer sweeps than that bound, and when does the bound become close? |
| 47-N | 47 | N | In lab 47's slippery cliff world, how many sweeps did value iteration need at γ 0.9 and at γ 0.99, and what set the ratio between them? |
| 47-T | 47 | T | A product team rewards its recommender +1 for every minute a user stays in the app and nothing when the user finishes the task they came for. Using lab 47, what will an optimizer learn, and what would you change? |

Keys:

- 47-M: (1) an absorbing goal: the greedy walk ends, so the gap shrinks by γ times the chance the walk is still under way (the spectral radius of the moves among non-goal cells, about 0.71 in lab 47), not by γ alone; (2) the bound is close when nothing absorbs, for example a positive reward per step: the +1 break needed 1376 sweeps against a bound of about 1,830.
- 47-N: (1) 42 at γ 0.9 and 53 at γ 0.99, a ratio of 1.2619, the same at every seed; (2) the per-sweep factor is γρ with ρ about 0.71, so it moves only from about 0.64 to 0.70, far from the 10x that ln 0.9 / ln 0.99 suggests.
- 47-T: (1) finishing ends the reward stream, so it learns to keep users from finishing, as lab 47's agent never entered the goal once each move paid +1; (2) reward the outcome (task done) or charge per step, and track the true goal next to the proxy.

</details>

<details><summary>Build notes</summary>

- **Spec deviation 1, slip from the start.** The spec ran P1 and P2 in a world with no slip and added slip only in P3. With no slip, value iteration settles after the longest shortest path plus one sweep whatever γ is: 15 sweeps at both 0.9 and 0.99, a null P2. So every step runs with slip 0.1, and the no-slip count and route are record lines in `--baseline`.
- **Spec deviation 2, the break.** With slip already in, P3 is the spec's other option: a reward loop. The break flips the step reward to +1 at γ 0.99 (P3, a pick on the route), then runs the same world at γ 1 as record lines, where value iteration never converges.
- **Run time.** Each mode takes under 2 s, below the 1 to 3 minute aim. A 48-state value iteration cannot honestly be made slower; the session gains time for the `# Q:` prompts and the rebuild.
- **The derived numbers in P1 and P2** (ρ about 0.71, γρ about 0.64 and 0.70, bounds of about 154, 1,670 and 1,830 sweeps) were computed at build time from the script's own P and greedy policies with `numpy.linalg.eigvals`; they are not RESULT lines.
- **Seeds.** Value iteration is deterministic, so every sweep count has spread 0 and every effect is exact. The `sim_*` lines vary with the seed; their spreads are in the .json.
- **The cliff cells.** The 10 cliff cells are never occupied, since a fall puts you on the start, so they are absorbing with reward 0 and stay at V = 0. A first build left them as ordinary cells with phantom values; the sweep counts were identical, but the stop rule should only see real cells.
- **P3 reads the route, not the simulation.** `P3.behaviour` comes from the greedy route followed with no slips (96 moves at most): cliff if any move goes into the cliff, else same_route or different_route if it reaches the goal, else never_enters_goal. The four labels are the four choices, and they cover every route. A first build took the label from the simulated shares, which did not match the question; a review caught it.
- **Removed from the module README** after review, because it hinted at P1 and P2: the no-slip sweep rule (values spread one cell per sweep, so the count is the longest shortest path plus one) and the remark that the γ factor is a worst case. Both are explained here instead.

</details>
