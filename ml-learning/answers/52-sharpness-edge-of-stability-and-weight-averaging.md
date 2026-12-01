# 52. Sharpness, the edge of stability and weight averaging: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 52'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `answers/52_sharpness_edge_of_stability_and_weight_averaging_ref.py` (script sha256 prefix `6afe851967e79d4e`). Its `download()`, `load_data()`, `bin_of()` and `report()` are the starter's, `m11-training-dynamics/scripts/52_sharpness_edge_of_stability_and_weight_averaging.py`. `sharpness()` is the learner's part; the rest is the harness the AI writes from the learner's spec.
- Runs and wall times in seconds for seeds 0, 1 and 2 (cpu, torch on 4 threads, other jobs sharing the Mac): baseline 55, 29, 56; change 33, 52, 25; break 87, 67, 42.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2.
- Raw seed-0 output: `answers/52-sharpness-edge-of-stability-and-weight-averaging.out`. Values by seed, spreads and effects: `answers/52-sharpness-edge-of-stability-and-weight-averaging.json`.

<details><summary>P1. Step size 0.05, seed 0: final sharpness times the step size</summary>

**Answer: 2.028**, tolerance 0.085. Seeds 1 and 2: 2.026 and 2.110.

- Final sharpness 40.55, against 2 / 0.05 = 40: the edge of stability. Sharpness settles at the quadratic rule's limit and a little above it, as Cohen et al. report ("hovers just above").
- The path (`baseline.sharpness_by_step`): 41.4 at step 0, so this init starts just above the limit (sharpness times η is 2.07). The first steps knock it down to a minimum of 33.5, then progressive sharpening carries it back up by 7.0 on average, and it stays near the limit from about step 600 to the end.
- The loss falls over the run, if not at every step: 0.0598 at the end, from 0.631 at step 0, with test accuracy 83.7%.
- The classic reading, "stable only while sharpness < 2 / η", would predict a product below 2 for a run that converges. Full-batch gradient descent instead drives the curvature up to the limit and holds it there.
- Grading: num. Hit when the actual is inside the learner's 80% range. Off by = actual / predicted.

</details>

<details><summary>P2. Step size 0.1: final sharpness, direction and ratio against P1's run</summary>

**Answer: down, ratio 0.529** (`P2.sharpness_ratio`), tolerance 0.023. Seeds 1 and 2: 0.510 and 0.506. Grading: dir. Hit when the direction is down and the ratio is inside the learner's range.

- Final sharpness 21.45 against 2 / 0.1 = 20; the product with the step size is 2.145. Doubling the step size halves the curvature the run settles at, within a few percent.
- The start is the same net (41.4 at step 0), now with sharpness times η at 4.14: twice the limit of 2. The first steps are unstable along the top direction. The training loss jumps to 0.749, above its step-0 value, and the weights land in a flatter region (minimum sharpness 19.2): the catapult. Training then resumes and sharpens back to the new limit.
- The larger step ends at a lower training loss, 0.0400, with test accuracy 84.0% (seeds 1 and 2: 82.7% and 82.9%), close to the baseline's.
- The effect is real: the ratio minus 1 is -0.485 on average against a seed spread of 0.023.

</details>

<details><summary>P3. Two weight averages: (a) seed 0 net with seed 1 net; (b) two fine-tunes of the seed 0 net. Bin of each average's test accuracy</summary>

**Answer: (a) between, (b) near the endpoints** (`P3.avg_seeds=between`, `P3.avg_finetunes=near_endpoints` at seeds 0, 1 and 2). Grading: two picks, each right or wrong on its own; Brier on each.

| Seed 0 | Endpoints | Weight average | Ensemble |
|---|---|---|---|
| (a) seeds 0 and 1 | 83.70% and 83.20% | 51.20% | 84.15% |
| (b) two fine-tunes | 84.00% and 85.05% | 85.35% | 85.35% |

- (a) The seeds' average loses 34.9 points on average (32.2, 44.7 and 27.7 at seeds 0, 1 and 2). It keeps far more than chance, so it lands "between" at every seed: the spread is wide, but every seed is more than 15 points from both bin edges. The training-loss barrier is 0.343 (squared error), several times the endpoints' own loss. Two nets from different seeds hold similar features in different hidden units, so their average mixes unrelated units. Plausibly, with only 2 hidden layers of 100 tanh units, part of the function survives the mix. CS312's d8, with 8 transformer blocks, fell to near random guessing.
- (b) The fine-tunes' average is above the endpoints' mean at every seed, by 0.81 points (spread 0.05), and above both fine-tunes at seed 0. Its barrier is negative, -0.0106: the midpoint has lower loss than the endpoints. They share a basin. Plausibly, the average also cancels part of the oscillation that the edge of stability keeps up along the sharp directions (the river-valley picture), which would let it beat both endpoints.
- Ensembles work in both cases (84.15% and 85.35% at seed 0) because they average outputs, not weights. For the fine-tunes, one averaged model matches the ensemble at half the inference cost.
- Effects that the lab teaches as real: the seeds' drop (mean -34.9 points, spread 17.0, so just over 2x) and the barrier gap between the two cases (mean 0.340, spread 0.046). The fine-tunes' gain over their endpoints is small and taught as small ("near the endpoints"), though it is above 2x its spread.

</details>

<details><summary>Rebuild check</summary>

- `answers/rebuild/52_top_hessian_eig.py` (the stub with its body written) prints `check: PASS (2 quadratics and 6 tiny MLPs, 3 of them with a dominant negative eigenvalue, match eigvalsh's largest)`.
- The empty stub, `m11-training-dynamics/rebuild/52_top_hessian_eig.py`, raises `NotImplementedError: write this from memory`.
- The fixtures run in float64. Two 6 x 6 quadratics: eigenvalues 9, 4, 2, 1, 0.5 and -1, then the same with -20 in place of -1, so plain power iteration finds -20 and only the shift finds 9 (the answer and its vector, both times). Six tanh MLPs of 4, 5 and 3 units on 30 rows, whose output layer is scaled up so the largest eigenvalue stands clear of the next. Two of them subtract 12 or 16 x |W1|² / 2 from the loss, which makes the most negative eigenvalue the largest in size (the check asserts it). With 500 power steps each, the result matches the largest eigenvalue from `torch.linalg.eigvalsh` to 1e-4.

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 52-M | 52 | M | How do you get the top Hessian eigenvalue of a 90,000-weight net without forming the Hessian? |
| 52-N | 52 | N | In lab 52, what was final sharpness times the step size at step size 0.05, and what happened to final sharpness when the step size doubled? |
| 52-D | 52 | D | Someone averages the weights of two models trained from different seeds and the accuracy drops by tens of points, but averaging two fine-tunes of one checkpoint works. What explains the difference, and how would you check it? |

Keys:

- 52-M: (1) power iteration v <- H v / |H v| with v . H v as the estimate; (2) H v as the gradient of (gradient . v), with create_graph on the first gradient (Pearlmutter's trick), about two backward passes; (3) warm-start v from the last measurement.
- 52-N: (1) 2.028 at seed 0, 2.026 to 2.110 over seeds 0 to 2, the edge of stability at 2 / η; (2) it fell to a ratio of 0.529, near 2 / (2η); (3) a catapult first, the loss spiking to 0.749.
- 52-D: (1) nets from different seeds hold their features in permuted hidden units and sit in different basins, with a loss barrier between them; fine-tunes of one parent share a basin; (2) check the loss along the line between the two weight vectors (the midpoint barrier), and compare with an ensemble of outputs, which works in both cases.

</details>

<details><summary>Build notes</summary>

- Model organism: Cohen et al.'s setting scaled down: squared error, tanh, full batch, 2,000 Fashion-MNIST images, a 784-100-100-10 MLP. The first prototype at step size 0.05 showed the full pattern (an early drop, progressive sharpening, then a plateau at 2 / η) in 2,000 steps, so no knob changed.
- Step size: 0.05 starts this init near the limit, and 0.1 starts it at twice the limit, which adds the catapult to P2. A smaller base step size, 0.025 with a limit of 80, was still sharpening at step 2,000, well below its limit (`notes` in the .json), so it would need a much longer run.
- Final sharpness is the mean of the last 5 measurements, because at the edge of stability the value moves by several percent between measurements.
- Power iteration: 20 Hessian-vector products per measurement, warm-started, with the first vector from `torch.Generator().manual_seed(seed)`, so the training trajectory is not touched by the measurement.
- Largest, not largest in size: a review found that the first build's power iteration returned the eigenvalue of largest size, while the lab defines sharpness as the most positive one. The shipped `sharpness()` shifts by |estimate| and iterates again when the estimate is negative, and the rebuild tests a dominant negative eigenvalue. In the reference runs every first estimate was positive, so the shift never ran: the rerun gave the first build's RESULT lines exactly.
- P3 bins: "near the endpoints" is at least the endpoints' mean minus 3 points, "near chance" is below 20%. The seeds' average landed between at every seed, with a wide spread; the fine-tunes' average landed near the endpoints, above them in fact.
- `--smoke` on the reference runs every mode on 200 rows with 20 steps; on the starter it runs a closed-form least-squares stand-in. Both print only `SMOKE <name> ok`.
- Timing: each mode ran in under 75 s with other jobs on the Mac. torch uses 4 threads.

</details>
