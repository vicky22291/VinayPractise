# 48. REINFORCE with a baseline on CartPole: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 48'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `answers/48_reinforce_with_a_baseline_ref.py` (script sha256 prefix `ec4338a90ff6fe0e`). The learner's starter, `m10-reinforcement-learning/scripts/48_reinforce_with_a_baseline.py`, is the same file with the `reward_to_go()` and `reinforce_loss()` bodies stubbed.
- Runs: wall time in seconds for seeds 0, 1 and 2, with user plus system CPU seconds in brackets (cpu, run beside other builders' jobs at a load average of 15 to 50, so expect a wall time near the CPU time on a quiet Mac): baseline 48.9 (CPU 39.1), 54.7 (CPU 38.8), 48.9 (CPU 34); change 236.4 (CPU 138.6), 225.2 (CPU 139), 224.8 (CPU 137); break 56.4 (CPU 21.5), 42.5 (CPU 19.2), 33.7 (CPU 17.1).
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2; heavy labs: the baseline spread applies to every step.
- Raw seed-0 output: `answers/48-reinforce-with-a-baseline.out`. Values by seed, spreads and effects: `answers/48-reinforce-with-a-baseline.json`.

Every number is a mean over 32 independent training runs per seed (run k uses seed 1000 x seed + k). Single runs vary a lot (`baseline.run_sd`), which is why the lab averages.

<details><summary>P1. No baseline: the mean return of the last 50 episodes of a run, averaged over the 32 runs (seed 0)</summary>

**Answer: 376.551** (steps), tolerance 27.571 (the seed spread). Seeds 1 and 2: 380.285 and 352.714.

Why:

- **It learns, unevenly.** The untrained policies last 21.5688 steps on average. After 500 episodes the mean is far above that, but the runs disagree: `baseline.run_sd` = 139.084 steps across the 32 runs. Some runs reach the 500-step cap; others are still low.
- **Every advantage is positive.** With +1 per step, every reward-to-go is at least 1, so every action taken is pushed up, and the ones followed by a long remainder are pushed up more. The signal is the difference between those weights; the shared part of the weights is noise. A step right before a fall still gets a positive weight.

</details>

<details><summary>P2. A learned value baseline: (a) the change in the last-50 return against P1, (b) the gradient variance without the baseline divided by with it</summary>

**Answer (a): 117.737 steps, up** (`P2.last50_return` = 494.288 against 376.551), tolerance 20.724. Seeds 1 and 2: 105.28 and 126.004. The effect beats 2x the larger seed spread (55.142) at every seed.

**Answer (b): 2.19447x** (`change.grad_var_none` = 1.24306, `change.grad_var_baseline` = 0.566451, averaged over 8 untrained policies), tolerance 0.16289. Seeds 1 and 2: 2.10217 and 2.03158.

Why:

- **Same expected gradient, centered weights.** The baseline subtracts what the state already predicts about the rest of the episode. The advantage is then centered: a step before a fall gets a negative weight, and its action is pushed down. The expectation is unchanged (CS229 notes eq. 21.11); the noise is not. The notes' footnote example: returns of 1001 or 998 give estimates 1001 z and -998 z; subtract a baseline of 1000 and they become z and 2 z. Lecture 20 (from 15:57) calls the baseline a control variate: something correlated with the noise, with mean zero, subtracted out.
- **Runs agree.** `change.run_sd` = 11.7295 against 139.084: almost every run reaches the cap by episode 500. The gain in the mean comes mostly from runs that no longer get stuck.
- **The variance ratio is measured at untrained policies**, where episodes last about 22 steps and the reward-to-go ranges from 1 to about 20. The build did not measure it later in training, where most reward-to-go values sit near 1 / (1 - γ) = 100 and the shared part is larger.
- **Why a ratio near 2 can matter more than it sounds.** Adam scales each weight's step by the running size of its own gradient, so what matters is the share of the gradient that points the right way, not its size. Halving the variance of each batch's estimate is like doubling the batch, every batch.

</details>

<details><summary>P3. The loss's sign flipped before backward(), value baseline on: the last-50 return</summary>

**Answer: (a), below 0.8 x the untrained return** (`P3.outcome=below_untrained` at seeds 0, 1 and 2; `P3.last50_return` = 9.35625 against `break.untrained_return` = 21.5688). Grading: the pick is right for (a); Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other.

Why:

- **Descent on the return.** With the sign flipped, Adam minimizes the return. Actions followed by long remainders become less likely and actions right before a fall more likely, so the policy learns to drop the pole as fast as it can.
- **The floor.** Pushing the same way every step ends an episode in about 9.35 steps from CartPole's start states (a build-time check: 10,000 simulated episodes of a constant push gave 9.36; random actions gave 22.2). The runs converge to that floor, which is why the seed spread is only 0.005.
- **Wrong sign, not no learning.** The machinery works perfectly in the wrong direction. Contrast lab 49's break, where no gradient reaches the policy at all.

</details>

<details><summary>Rebuild check</summary>

`answers/rebuild/48_reinforce_loss.py` (the stub with its body written) prints `check: PASS`; the stub in `m10-reinforcement-learning/rebuild/` raises `NotImplementedError`, so it fails until the body is written. `check()` uses 4 fixtures of 6 episodes padded to 9 steps with 3 actions, at γ 0.9, 0.99, 1.0 and 0.5. It compares the loss with `torch.distributions.Categorical` and a discount matrix, the gradient with -(onehot(a) - softmax) x A / N, with and without a baseline, and checks that no gradient reaches the baseline. Mutations tried in the build, each fails: no `.detach()` on the baseline, the sign flipped, a mean over all padded cells, the total return for every step. Leaving out the mask inside the backward loop passes, correctly: the padded rewards are 0, so the result is the same.

The script's own `--check` (a 4-episode fixture of 20 cells, 12 real steps) passed on the reference before the runs.

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 48-M | 48 | M | Why does subtracting a baseline b(s_t) leave the policy gradient's expected value unchanged, and what does it change? |
| 48-N | 48 | N | In lab 48, what did a learned value baseline do to the last-50 return after 500 CartPole episodes, and to the gradient variance at untrained policies? |
| 48-D | 48 | D | A policy-gradient run's return falls below the random policy's within a few updates, with no NaN and no error. What do you check first, and how do you test it in one batch? |

Keys:

- 48-M: (1) for a fixed s_t, E over a_t of ∇ log π(a_t | s_t) is 0, so E[∇ log π(a_t | s_t) b(s_t)] = 0 and the expectation is unchanged; (2) it lowers the variance: the advantages are centered, and steps before a fall get negative weight.
- 48-N: (1) +117.737 steps at seed 0 (376.551 to 494.288, mean of 32 runs), and the run-to-run spread fell from 139.084 to 11.7295; (2) the variance fell about 2.19447x at untrained policies.
- 48-D: (1) the sign of the loss: the loss must be minus log π times the advantage, so that descent on it is ascent on the return; (2) one-batch test: after one optimizer step, the log-probability of an action with a large positive advantage must rise.

</details>

<details><summary>Build notes</summary>

- **Tuning to clear 2x the spread.** First tries used 300 episodes, or 8 runs per seed: the baseline's gain was real but its smallest per-seed effect fell below 2x the seed spread. The final setting is 500 episodes in batches of 10, Adam at 0.03, 32 runs per seed. Effects (from the .json): return 105.28 to 126.004 steps against a tolerance of 27.571; summed variance 0.641378 to 0.692782 against 0.07828; the break 11.7863 to 12.8644 steps below the untrained return against 1.0813.
- **The variance measurement averages 8 untrained policies.** With one policy per seed, the ratio's seed spread was wide, because each initial policy and its value fit differ. Averaging the summed variance over the initial policies of runs 0 to 7 brought the spread down to 0.16289.
- **The break.** Of the spec's three bugs, the sign flip gives the cleanest pick. The total return for every step and the undetached baseline are caught by `--check` and the rebuild instead.
- **CartPole** follows Gymnasium's CartPole-v1 step function: Euler integration, the same constants, +1 on every step including the last, termination at 12 degrees or 2.4 m, truncation at 500 steps, starts uniform in [-0.05, 0.05]. The rollout runs the policy in numpy (the same weights) for speed; the loss uses torch.
- **P3's bands.** The untrained bands are checked first (below 0.8 x, then up to 1.25 x the untrained return), then the bands around P2 (above 1.1 x, 0.9 x to 1.1 x, below 0.9 x). The code and the lab file list them in the same order with the same bounds; a review caught a first version with no upper bound on "within 10%".
- **Moved out of the module README** after review: the notes' 1001 and 998 example and the control-variate remark, which answered P2's direction. Both are in the P2 block above.

</details>
