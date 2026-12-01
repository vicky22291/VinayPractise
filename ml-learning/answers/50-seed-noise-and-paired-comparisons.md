# 50. Seed noise and paired comparisons: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 50'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `answers/50_seed_noise_and_paired_comparisons_ref.py` (script sha256 prefix `0ca949e4e32eb457`). Level B ships no starter: the learner's `scripts/50_seed_noise_and_paired_comparisons.py` is written in the session from the lab file's Terms, so its numbers match the reference only as closely as its arithmetic does (see Build notes).
- Runs and wall times in seconds for seeds 0, 1 and 2 (cpu, torch on 1 thread, other CPU jobs sharing the Mac): baseline 19, 20, 20; change 20, 43, 18; break 104, 111, 59.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2.
- Raw seed-0 output: `answers/50-seed-noise-and-paired-comparisons.out`. Values by seed, spreads and effects: `answers/50-seed-noise-and-paired-comparisons.json`.

<details><summary>P1. Config A trained 8 times at seed 0: the sample std of the 8 final test losses, in nats</summary>

**Answer: 0.00409** (nats), tolerance 0.0013 (the seed spread). Seeds 1 and 2: 0.00322 and 0.00283.

- The same 8 runs: mean test loss 0.5390 nats, mean accuracy 80.97%, accuracy std 0.260 points (seeds 1 and 2: 0.242 and 0.138).
- So one config moves by well under 1% of its loss between seeds. That sounds small until it is set next to the changes people test: the tiny change C lowers the mean loss by 0.0038 nats, 0.92 times this std at seed 0.
- An 8-run std is itself noisy: its relative standard error is about 1 / sqrt(2 x 7), about 27%, which is why the three seeds' values differ by a third.
- Record only, the split by source: init only (order fixed) gives 0.0032 nats and order only (init fixed) gives 0.00125 at seed 0, the same ordering at all three seeds. In this organism the starting weights matter more than the batch order. CS312's d8 found the sources about equal. Plausible reasons: 2 epochs with the rate decayed toward 0 leave the end of training insensitive to the order, while 128 hidden units drawn at random never fully forget their start. That is a model-organism lesson: measure your own setting.
- Grading: num. Hit when the actual is inside the learner's 80% range. Off by = actual / predicted.

</details>

<details><summary>P2. 48 pairs of A (lr 0.05) and B (lr 0.0625): std of B minus A unpaired divided by std of B minus A paired, on test loss</summary>

**Answer: 6.698**, tolerance 1.1. Seeds 1 and 2: 6.22 and 5.59.

- Paired: the mean of B minus A is -0.0169 nats with a std of 0.00097. Unpaired: std 0.0065. B, the higher rate, is better at every seed: a short run with a rate decayed toward 0 is still under-trained, and a larger step covers more ground.
- From the ratio, the paired runs correlate with rho = 1 - 1 / ratio² = 0.978 at seed 0. Shared weights and batch order fix almost everything about a run's final loss except what the rate itself changes.
- Runs needed: independent arms need ratio² as many runs for the same standard error, 45 at seed 0 (31 to 45 over the three seeds). One paired run is worth that many unpaired runs per arm.
- The tests: paired t = -121.5, p = 2.3e-60; Welch's unpaired p = 2.6e-32. Both reject at 48 runs, because this change is 2.6 unpaired stds of a difference. The gain shows on small effects (P3).
- Record only, accuracy: the same ratio on accuracy is 3.32 (seeds 1 and 2: 2.73 and 2.41), lower than on loss at every seed by 3.3 on average. Accuracy counts argmax flips on borderline images, and a tiny weight change flips a different handful, so it keeps less of the shared part. The mean accuracy gain of B is 0.53 points.
- The effect is real: ratio minus 1 is 5.17 on average against a seed spread of 1.11, more than 2x.
- Grading: num, as P1.

</details>

<details><summary>P3. C (lr 0.0525) against A, one run each, 100 times, unpaired: the share of wrong verdicts</summary>

**Answer: 0.27** (fraction of 100), tolerance 0.06. Seeds 1 and 2: 0.24 and 0.30.

- The truth: C has the lower test loss, by 0.0038 nats on the mean of 100 paired differences at held-out seeds (offset 800), with a standard error of 4.3e-05. The sign is certain, the gap is tiny. No scored verdict uses those runs, so the truth does not favour either way of judging.
- Paired, the same 100 comparisons give 0.00 wrong verdicts at every seed: one paired run per arm is enough for this change.
- The model: with a true gap delta and a difference std s, a one-run verdict is wrong with probability Phi(-|delta| / s). With this step's delta and the unpaired s of the change step at the same seed, that gives 0.28 at seed 0 (0.25 and 0.22 at seeds 1 and 2). The measured shares sit within about two binomial standard errors of the model (one standard error is about 0.04).
- The A/A gap: two runs of A alone differ by up to 0.012 nats at the 95th percentile, 3.2 times the real effect. A single-run "win" smaller than that says nothing.
- On accuracy the same verdicts are wrong 0.42 of the time (seeds 1 and 2: 0.36 and 0.40), close to a coin flip: C's accuracy gain is 0.107 points, under half the accuracy std.
- Grading: num, as P1.

</details>

<details><summary>Rebuild check</summary>

- `answers/rebuild/50_paired_test.py` (the stub with its body written) prints `check: PASS (30 paired fixtures: t, p and the interval match scipy.stats.ttest_rel)`.
- The empty stub, `m11-training-dynamics/rebuild/50_paired_test.py`, raises `NotImplementedError: write this from memory`.
- The fixtures share a large per-pair component (std 3) and add smaller independent noise (std 1), the shape of paired runs, with true gaps of 0, 0.5 and -2, n from 3 to 59 and confidence levels 0.9, 0.95 and 0.99. The scale is arbitrary on purpose, so the stub carries no hint of lab 50's sizes.

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 50-M | 50 | M | Two arms share their init seed and batch-order seed run by run. Why does the std of their difference shrink, and what sets by how much? |
| 50-N | 50 | N | In lab 50, what was the ratio of the unpaired to the paired std of B minus A on test loss, and how many unpaired runs does that make one paired run worth? |
| 50-D | 50 | D | A teammate reports a 0.1-point accuracy win for a new rate from one run of each config. What two numbers do you ask for before you believe it? |

Keys:

- 50-M: (1) both runs start from the same weights and see the same batches, so whatever that luck did to the final loss appears in both and cancels in B - A; (2) Var(B - A) = 2 sigma² (1 - rho), so the shrink is 1 / sqrt(1 - rho); (3) rho falls as the change perturbs training earlier and harder, and on a flip-counting metric such as accuracy.
- 50-N: (1) 6.70 at seed 0, 5.59 to 6.70 over seeds 0 to 2; (2) runs scale with the ratio squared, about 45 unpaired runs per paired run; (3) on accuracy the ratio was lower, 3.32.
- 50-D: (1) the run-to-run std of the metric at one config (or the A/A gap), to see if the win is above noise; (2) a paired comparison over several seeds, the mean difference and its confidence interval; in lab 50 one-run verdicts on a tiny real gain were wrong 0.27 of the time unpaired and 0.00 paired.

</details>

<details><summary>Build notes</summary>

- Knob search before the reference runs (scratch prototypes, not shipped; their figures are in `notes` in the .json). With momentum 0.9 at a constant rate, the last steps' noise swamped the shared part and pairing barely helped. A linear decay toward 0 cut the run-to-run std several-fold. Without momentum, pairing helped on accuracy but its ratio's seed spread was too wide for a taught effect, while on test loss the ratio was larger and steadier. So the lab uses test loss for P2 and P3 and keeps accuracy as record lines.
- Pairs and comparisons: 16 pairs left the ratio's seed spread too wide (`notes`); 48 pairs brought it to 1.11 against an effect of 5.17. The break uses 100 comparisons, so a share's binomial standard error is about 0.04.
- Effects that the lab teaches as real, each above 2x its seed spread and of one sign at all seeds (`effects` in the .json): the pairing ratio minus 1; B's paired gain; the wrong-verdict share, unpaired; its gap to the paired share; C's true gain.
- Record-only effects, reported as measured: the init-only std above the order-only std at all seeds, by 0.0021 nats on average (CS312's d8 found the sources about equal; this organism differs); the accuracy ratio below the loss ratio at all seeds.
- A learner's harness that rounds differently (for example `torch.optim.SGD` instead of the manual `p -= lr * g`) or seeds in another order draws different runs: training amplifies float differences into seed-sized ones. Compare its values with the reference within the seed spread, not to the last digit.
- Truth on held-out seeds: the first build set the truth from the same paired runs it then graded, so the paired verdicts were scored against their own mean. A review flagged it, and the shipped break draws the truth from 100 extra paired runs at offset 800 that no verdict uses. The break went from 400 to 600 runs.
- Schedule: step t runs at lr x (1 - t / 314), so the last step, t = 313, still has lr / 314. The lab file says so.
- `--smoke` uses 1,000 images, 3 seeds, 3 pairs and 4 comparisons, and prints only `SMOKE <name> ok`.
- Timing: `baseline.sec_per_run` is the mean over the 8 runs, 1 thread, with other CPU jobs on the Mac during the reference runs.

</details>
