# 51. Learning rate, batch size and weight decay: reference answers

> Spoilers. The AI opens one block at a time, only after that step's prediction row exists and the learner pasted their own RESULT lines, or after 'debrief 51'.

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=mps`

- Seeds: 0, 1 and 2 for every step (light lane). Seed 0 is the learner's default.
- Reference script: `answers/51_learning_rate_batch_size_and_weight_decay_ref.py` (script sha256 prefix `7722bac4e10f4804`). The learner's starter, `m11-training-dynamics/scripts/51_learning_rate_batch_size_and_weight_decay.py`, is the same file with the `lr_at()` body stubbed.
- `--check` on the reference: `check: PASS` (first lines of the .out).
- Runs and wall times in seconds for seeds 0, 1 and 2 (mps, float32, other jobs sharing the Mac): baseline 126, 106, 112; change 67, 49, 58; break 70, 51, 50.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1, 2.
- Raw seed-0 output: `answers/51-learning-rate-batch-size-and-weight-decay.out`. Values by seed, spreads and effects: `answers/51-learning-rate-batch-size-and-weight-decay.json`.

<details><summary>P1. Batch 32, seed 0: which of the 5 peak rates (0.0005, 0.0015, 0.0045, 0.0135, 0.0405) ends with the lowest validation loss?</summary>

**Answer: 0.0045** (`P1.best_lr=0.0045` at seeds 0, 1 and 2). Grading: the pick is right for 0.0045; Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other.

| Peak rate | 0.0005 | 0.0015 | 0.0045 | 0.0135 | 0.0405 |
|---|---|---|---|---|---|
| Loss, seed 0 (nats) | 2.1427 | 1.8658 | 1.6859 | 1.7522 | 1.8225 |
| Seed spread | 0.014 | 0.006 | 0.015 | 0.023 | 0.016 |

- The bowl in log(lr): the loss falls steeply up to the best rate, then rises more gently. The second-best rate, 0.0135, is behind by 0.066 nats at seed 0 (0.048 and 0.036 at seeds 1 and 2), more than 2x the best loss's seed spread of 0.015.
- The parabola through 0.0015, 0.0045 and 0.0135 puts the optimum at 0.0058 (seeds 1 and 2: 0.0063 and 0.0065): between the grid's best and the next point up, a bit nearer the best.
- 0.0405 still trains with warmup and clipping, but ends behind. Without warmup it is far worse (P3 block, record).
- Record only, WSD at the best rate, decay over the last 20%: 1.6727 nats, 0.011 below cosine on average over the seeds, below at every seed (spread 0.004). Small, but not noise: holding the peak longer and decaying late beats a cosine that starts decaying at once, at this budget.

</details>

<details><summary>P2. Batch 128 at the same 2,000,000 tokens: best rate at batch 128 over best rate at batch 32 (fitted parabolas): direction and factor</summary>

**Answer: up, 2.91x** (`P2.lr_factor`), tolerance 0.52. Seeds 1 and 2: 2.39 and 2.60. Grading: dir. Hit when the direction is up and the factor is inside the learner's range.

| Peak rate | 0.0005 | 0.0015 | 0.0045 | 0.0135 | 0.0405 |
|---|---|---|---|---|---|
| Loss, batch 128, seed 0 (nats) | 2.4252 | 2.2024 | 1.9444 | 1.8279 | 1.8769 |

- The grid pick moves one step, from 0.0045 to 0.0135 (`change.grid_factor=3` at all seeds). The fitted optimum moves from 0.0058 to 0.0169.
- In log2, the move is 1.54 doublings at seed 0 (1.26 and 1.38). The square-root rule for Adam predicts 1 (2x); the linear rule predicts 2 (4x). The measurement sits between them at every seed.
- Two causes mix at a fixed token budget: 4x less gradient noise per step, and 4x fewer steps, which a bigger step partly makes up for.
- Keeping the old rate costs a lot: at batch 128, 0.0045 ends 0.116 nats behind the retuned best at seed 0.
- Record only, the price of the bigger batch at fixed tokens: the best loss at batch 128 is 0.141 nats above the best at batch 32 on average. With 244 steps instead of 976 the model is less trained, so batch 32 to 128 is not past the critical batch size here: past it, 4x the batch would cost little.
- The effect is real: factor minus 1 is 1.63 on average against a seed spread of 0.52, more than 2x, and the grid pick moves at all three seeds.

</details>

<details><summary>P3. Adam with weight_decay=0.1 (L2 in the gradient) in place of AdamW at the best rate: the loss gap's bin</summary>

**Answer: worse by more than 0.3** (`P3.outcome=worse_over_0.3` at seeds 0, 1 and 2). Grading: the pick is right for "worse by more than 0.3"; Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other.

- The gap: 0.895 nats at seed 0 (0.900 and 0.896), spread 0.006. AdamW at the same rate, rerun: 1.6859; Adam with L2: 2.5805.
- Why so large: Adam divides the whole gradient, L2 term included, by the root of its running mean square. Where the data gradient is small, the λw term dominates and the normalized step is about lr in size toward 0, for every such weight on every step. The step sizes of the whole run add up to 2.40, more than the typical size of a weight drawn from PyTorch's N(0, 1) embedding init, so the penalty can drag such weights most of the way to 0. The model keeps the shape of a much smaller one.
- AdamW's decay is lr x λ x w per step: at the peak, 0.0045 x 0.1, so 0.045% of each weight per step. Over the whole schedule the decay alone leaves 0.79 of each weight. The same `weight_decay=0.1` means a mild shrink in AdamW and a dominant force in Adam.
- One word changes, and nothing errors: this is why Loshchilov and Hutter separated the two, and why code review should check which optimizer class a `weight_decay` argument goes to.
- Record only, no warmup at 0.0405: 2.5587 nats, 0.736 worse than the same rate with warmup (seeds 1 and 2: 0.735 and 0.686). At the top of the sweep, warmup is the difference between a usable run and a ruined one, even with clipping at 1.0. The prototype found no clear effect without warmup at the best rate (`notes`), which matches CS312's finding that warmup mostly widens the range of usable rates.

</details>

<details><summary>Rebuild check</summary>

- `answers/rebuild/51_lr_schedule.py` (the stub with its body written) prints `check: PASS (12 schedules, every step matches torch.optim.lr_scheduler)`.
- The empty stub, `m11-training-dynamics/rebuild/51_lr_schedule.py`, raises `NotImplementedError: write this from memory`.
- The torch side chains `LinearLR(start_factor=1/W, end_factor=1, total_iters=W-1)` for the warmup with `CosineAnnealingLR(T_max=T-W-1, eta_min=floor)`, or with `ConstantLR(factor=1.0)` and `LinearLR(start_factor=1, end_factor=min_ratio, total_iters=D-1)`, in `SequentialLR`. The relative error is below 1e-9 at every step, the edge cases included: one warmup step, a 2-step decay and a floor of 0.

</details>

<details><summary>Card drafts</summary>

| ID | Lab | Type | Question |
|---|---|---|---|
| 51-M | 51 | M | Why does `torch.optim.Adam(weight_decay=0.1)` regularize far harder than `torch.optim.AdamW(weight_decay=0.1)` at the same learning rate? |
| 51-N | 51 | N | In lab 51, at a fixed token budget, by what factor did the best peak rate move when the batch went from 32 to 128, and which scaling rule did that fall closest to? |
| 51-T | 51 | T | A WSD schedule holds the peak until the last 20% of steps, then decays linearly to 10% of the peak. Write its learning rate at step t for warmup W, total T and decay D. |

Keys:

- 51-M: (1) Adam's weight_decay adds λw to the gradient before the normalization by the root of the running mean square; (2) where data gradients are small, the normalized λw term gives a step of about lr toward 0 regardless of the weight's size; (3) AdamW subtracts lr x λ x w outside the normalization, a shrink proportional to the weight.
- 51-N: (1) 2.91x at seed 0, 2.39 to 2.91 over seeds 0 to 2, the grid pick from 0.0045 to 0.0135; (2) between the square-root rule (2x) and the linear rule (4x); (3) at a fixed token budget the move mixes less noise with fewer steps.
- 51-T: (1) t < W: peak x (t + 1) / W; (2) W <= t < T - D: peak; (3) t >= T - D: peak - (peak - floor) x j / (D - 1), with j = t - (T - D) and floor = 0.1 x peak.

</details>

<details><summary>Build notes</summary>

- First config: nanoGPT's init (N(0, 0.02) weights, scaled residual projections) on the same model. Its grid pick did not move with the batch (`notes` in the .json): the best rate sat near the same value at both batches, and 0.0405 was far worse at batch 128, as if a stability ceiling capped the rate. With PyTorch's default init (N(0, 1) embeddings, Kaiming-uniform linear layers) the pick moved one grid step at every seed, and the fitted factor was stable. The lab ships the default init and says so in section 1. The lesson for the debrief: the best rate's dependence on batch is a property of the whole parameterization, which is what µP addresses (README, "Reading only").
- Grid: x 3 steps, from 0.0005 to 0.0405, so that both sweeps' bests are interior points and each neighbour is clearly worse (`derived.p1_margin` and `derived.change_margin` in the .json).
- Effects that the lab teaches as real, each above 2x its seed spread and of one sign at all seeds: the fitted factor minus 1, the grid factor minus 1 (spread 0), and the L2 gap.
- Record-only effects, reported as measured: no warmup at 0.0405, worse at all seeds; WSD below cosine at the best rate at all seeds, by about 1% of the loss; the loss cost of batch 128 at fixed tokens.
- MPS (Metal Performance Shaders) runs were deterministic to 4 decimals here: `break.adamw_val_loss` reproduces `baseline.best_val_loss` at seeds 0 and 1 and within 2e-5 at seed 2.
- Timing: each mode stayed under 2.5 minutes with other jobs on the Mac; the `sec_lr_*` lines vary by a few seconds between seeds for the same reason.
- `--smoke` trains 2 rates on 40,000 tokens through every mode with torch's schedulers in place of `lr_at()`, and prints only `SMOKE <name> ok`.

</details>
