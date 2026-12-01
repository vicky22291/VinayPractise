# 49. PPO clipping: reuse each batch for 10 epochs: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 49'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `answers/49_ppo_clipping_ref.py` (script sha256 prefix `437730f867685f51`). The learner's starter, `m10-reinforcement-learning/scripts/49_ppo_clipping.py`, keeps the environment, `load_data()`, `report()` and the mode parsing; this reference adds the harness and `ppo_clip_loss()`.
- Runs: wall time in seconds for seeds 0, 1 and 2, with user plus system CPU seconds in brackets (cpu, run beside other builders' jobs at a load average of 15 to 50, so expect a wall time near the CPU time on a quiet Mac): baseline 140.4 (CPU 73.9), 155.8 (CPU 77), 155.4 (CPU 76.1); change 110 (CPU 104.1), 113.2 (CPU 105), 113.4 (CPU 104.9); break 144.6 (CPU 105.2), 143.9 (CPU 104.5), 146.2 (CPU 106.2).
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2; heavy labs: the baseline spread applies to every step.
- Raw seed-0 output: `answers/49-ppo-clipping.out`. Values by seed, spreads and effects: `answers/49-ppo-clipping.json`.

Every number is a mean over 32 independent training runs per seed (run k uses seed 1000 x seed + k), each with a budget of 50,000 environment steps.

<details><summary>P1. PPO, clip ε 0.2: the mean return of the last 50 episodes of a run, averaged over the 32 runs (seed 0)</summary>

**Answer: 470.38** (steps), tolerance 4.48 (the seed spread). Seeds 1 and 2: 474.86 and 472.723.

Why:

- **Close to the cap, in about 27.5938 updates.** The untrained return is 21.9688 steps. Each batch is reused for 10 epochs, so 50,000 steps go a long way. The runs agree: `baseline.run_sd` = 21.5445.
- **The clip keeps each update small.** `baseline.mean_kl` = 0.00691031 nats per update, under CS312's healthy band of 0.01 to 0.03, and `baseline.clip_frac` = 0.0846103: a small share of each batch's steps hit the clip by the end of the 10 epochs.

</details>

<details><summary>P2. No clip, still 10 epochs per batch: the change in the last-50 return against P1</summary>

**Answer: -109.723 steps, down** (`P2.last50_return` = 360.657 against 470.38), tolerance 14.167. Seeds 1 and 2: -123.89 and -111.269. The effect beats 2x the larger seed spread (20.968) at every seed.

Record lines: `change.mean_kl` = 0.373402 nats, `change.kl_ratio` = 54.0356x P1's (seeds 1 and 2: 51.3859 and 52.5926); `change.clip_frac` = 0.563809; `change.run_sd` = 93.2851.

Why:

- **Nothing stops the drift.** Without the clip, each of the 10 epochs keeps pushing the ratio of good actions up and bad actions down. The importance weights correct for the actions, not for the states, which still come from the old policy, so the surrogate stops being a good guide once the policy has moved far.
- **The KL shows it.** The KL per update is about 54.0356 times PPO's, above CS312's line of about 0.1 where "the policy is lurching", and more than half of each batch's steps end with a ratio outside [0.8, 1.2].
- **Runs spread out, and some collapse.** `change.run_sd` = 93.2851 against 21.5445. A 12-run build-time check at seed 0 tracked each no-clip run's best 50-episode stretch: most ended at their best but below PPO's level, and 2 of the 12 fell far from it (one from 436 to 116 steps). So the mean drops for both reasons.
- **It depends on the step size.** At Adam 0.001 a build-time test (8 runs) found no clear gap; at 0.003, 10 epochs can overshoot. The clip makes PPO safe across step sizes; it does not make the unclipped version always fail.

GRPO, record only: `change.grpo_last50_return` = 197.831 (seeds 1 and 2: 171.109 and 232.192, spread 61.083), `change.grpo_run_sd` = 122.976, `change.grpo_mean_kl` = 0.00623483. It learns with no value net, but slower and less evenly than PPO at this budget: one advantage per episode gives no per-step credit, and a group of 8 from one start state is a noisy baseline. Its seed spread is wide, so read it as a direction, not a number.

</details>

<details><summary>P3. Clip 0.2, the new log-prob detached inside the update: the last-50 return</summary>

**Answer: (b), from 0.8 x to 1.25 x the untrained return** (`P3.outcome=near_untrained` at seeds 0, 1 and 2; `P3.last50_return` = 21.7925 against `break.untrained_return` = 21.9688). Grading: the pick is right for (b); Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other.

Why:

- **No path to θ.** The gradient flows only through the new log-prob in the ratio's numerator. Detached, the ratio is a constant, the loss has no gradient with respect to the policy's weights, their `.grad` stays `None`, and Adam skips them. The policy never moves: `break.mean_kl` = 0 and `break.clip_frac` = 0 exactly.
- **Many updates, no learning.** Episodes stay at about 22 steps, so the 50,000-step budget buys `break.updates` = 293.281 batches, every one of them wasted.
- **Contrast lab 48's break.** A flipped sign learns the wrong thing; a detached log-prob learns nothing. Both run without an error, so the KL per update and the clip fraction are the cheap alarms: both are exactly 0 here.

</details>

<details><summary>Rebuild check</summary>

`answers/rebuild/49_ppo_clip_loss.py` (the stub with its body written) prints `check: PASS`; the stub in `m10-reinforcement-learning/rebuild/` raises `NotImplementedError`, so it fails until the body is written. `check()` uses `torch.distributions.Categorical` on 64 samples with 3 actions: at ratio 1 the gradient equals -mean(log π A)'s, with the clip on and off; with ratios pushed to exp(±0.5) and exp(±0.05), the loss matches the clipped surrogate, the gradient is exactly 0 where the clip is active, -r A / n elsewhere, and non-zero where the ratio moved against the advantage; with ε = infinity it is -r A / n everywhere. Mutations tried in the build, each fails: the inverted ratio exp(old - new), max in place of min, the minus sign dropped, the clip term dropped, and the new log-prob detached (an autograd error).

The reference's start-up `check_loss()` runs the first two of those tests before every mode.

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 49-M | 49 | M | In PPO's clipped objective, when is a sample's gradient exactly zero, and why does the min keep the gradient when the ratio moved the wrong way? |
| 49-N | 49 | N | In lab 49, with each batch reused for 10 epochs, what did removing the clip do to the last-50 return and to the KL per update? |
| 49-T | 49 | T | A language-model RL job reuses each batch of generations for 4 epochs. Which two training numbers would you page on, and at what levels? |

Keys:

- 49-M: (1) when Â > 0 and r > 1 + ε, or Â < 0 and r < 1 - ε: the min picks the clipped term, which is constant in θ; (2) the min is a pessimistic bound: a ratio that moved against its advantage keeps the unclipped slope, so the update can undo a bad move.
- 49-N: (1) the return fell from 470.38 to 360.657 (-109.723 steps at seed 0, 32 runs each); (2) the KL per update rose from 0.00691031 to 0.373402, about 54.0356x, past the 0.1 lurching line, and more than half the steps left [0.8, 1.2].
- 49-T: (1) the KL between the policy before and after each batch: about 0.01 to 0.03 is healthy, page above about 0.1; (2) the clip fraction: most samples clipped means little gradient per batch; a KL or clip fraction of exactly 0 means no gradient reaches the policy.

</details>

<details><summary>Build notes</summary>

- **Step size.** Adam at 0.003, not PPO's usual 0.0003: an 8-run test at 0.001 showed no clear gap between clip and no clip, because small steps rarely overshoot within 10 epochs. The lab teaches what the clip guards against, so it runs where the guard matters. The KL per update says so directly.
- **Effects (from the .json).** Return, P1 minus P2: 109.723 to 123.89 steps against a tolerance of 10.484. KL per update, no clip minus clip: 0.354274 to 0.366492 nats against 0.012261. The break, P1 minus P3: 448.587 to 452.789 steps against 4.48.
- **GRPO** is record only, in `--change`, and its seed spread (61.083) is wide even at 32 runs; it was kept because it fits the time cap and shows the group baseline working without a value net, not to grade a number.
- **The batch is whole episodes** (8 per update), not a fixed number of steps with bootstrapped values, so no GAE (generalized advantage estimation) and no time-limit bootstrap are needed; the batch that crosses 50,000 steps is finished and used.
- **Smoke.** The starter's `--smoke` runs random actions through `report()`; the reference's `--smoke` runs 2 real runs of 400 steps per mode. Both print the same SMOKE names, plus a seconds line in the reference.
- **P3's bands.** The untrained bands are checked first (below 0.8 x, then up to 1.25 x the untrained return), then the bands around P1 (above 1.1 x, 0.9 x to 1.1 x, below 0.9 x), in the same order and with the same bounds as the lab file; a review caught a first version with no upper bound on "within 10%".
- **Moved out of the module README** after review: "the reweighted objective is only trustworthy near θ_old", that the clip stops a batch from moving the policy too far, and the bullet saying the gradient flows only through the new log-prob. They implied P2's direction and P3's answer. The mechanism is in the P2 and P3 blocks above.

</details>
