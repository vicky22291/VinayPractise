# 46. Diffusion from scratch: a DDPM on 8 Gaussians: reference answers

> Spoilers. The AI opens one block at a time, only after that step's row in `prediction-log.md` holds a prediction and the learner has pasted their own RESULT lines (`../CLAUDE.md` §2).

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`

- Seeds: 0, 1 and 2 for every step (light lane), `PYTHONHASHSEED=0`, run from `m9-representations-and-diffusion/`. Seed 0 is the graded value.
- Reference script: `m9-representations-and-diffusion/scripts/46_diffusion_from_scratch.py` (level W: the script is its own reference), sha256 `cc67ece345649d15...`.
- Runs and wall times in seconds for seeds 0, 1 and 2 (cpu, 4 threads): baseline 66, 68, 63; change 61, 70, 48; break 135, 86, 43. Other builders' jobs shared the Mac during these runs, so the times are loaded and vary several-fold from seed to seed. `baseline.train_seconds` at seed 1 ran with the least contention.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1 and 2. Hit uses the learner's own 80% range; Off by is against the seed-0 value.
- Raw seed-0 output: `answers/46-diffusion-from-scratch.out`. Values here are rendered from `answers/46-diffusion-from-scratch.json`, never retyped.

<details><summary>P1. The fraction of the 5,000 samples near a mode, ancestral sampling with all 100 steps (seed 0)</summary>

**Answer: 0.9598** (fraction), tolerance 0.0194 (the seed spread). Seeds 1 and 2: 0.9792 and 0.9744.

- The reference draw: 5,000 fresh synthetic points score 0.9914 by the same metric (theory: 1 - e^(-4.5) = 0.989). The sampler misses a few more points than the data does. A build-time check at seed 0 found every miss on the ring itself (distance 1.5 to 2.5 from the origin), spread along it between the centres, none far out.
- All 8 modes are hit at every seed (`baseline.modes_hit` = 8). The near samples are a little tighter than the data: within-mode std 0.0909945 against the data's 0.0972087. The MMD estimate against fresh data is 0.00597189; for two independent draws of real points it is -0.000538578 (seeds 1 and 2: 0.00167805 and -0.000937048), which is what an unbiased estimate of a zero population value looks like. Read the sampler's MMD against that scatter, not against 0.
- Q1 key. Σβ = 100 x (0.001 + 0.2) / 2 = 10.05, so ᾱ_T ≈ e^(-10.05) ≈ 4.3e-5. The exact product is 2.03901e-05: smaller, because log(1 - β) < -β and the gap grows for β near 0.2. x_T keeps sqrt(ᾱ_T), under 0.005, of x_0: for every x_0 it is N(0, I) to within a rounding error, which is what lets sampling start from N(0, I).
- Q2 key. The net outputs its estimate of the noise ε that made x_t. A net that always outputs zeros scores E[ε²] = 1, because `F.mse_loss` averages over the 2 coordinates. The trained net ends at `baseline.final_loss` = 0.218494. The rest cannot be learned: at small t the added noise is no bigger than a mode's own spread of 0.1, so no net can tell the noise from the data.
- Q3 key. b = 1 - ᾱ_t / ᾱ_(t'). With `steps == T`, t' = t - 1 and ᾱ_t / ᾱ_(t-1) = 1 - β_t, so b = β_t exactly and the respaced sampler is the plain one. With fewer steps, reusing β_t would take a one-step-sized step while jumping 10 noise levels; recomputing b makes each jump cover exactly the noise between the two kept levels.
- Training took 66 s for 10,000 steps at seed 1, the least loaded run (seed 0: 63 s).

</details>

<details><summary>P2. The same trained net sampled with 10 respaced steps instead of 100: the near fraction against P1, direction and size in points</summary>

**Answer: down, -21.98 points** (`P2.change_points`), tolerance 4.62 points (the seed spread). Seeds 1 and 2: -20 and -17.36. The mean change over the three seeds is -19.8 points, more than 2x the spread, with the same sign at every seed. `P2.near_frac_10_steps` = 0.74 at seed 0.

- The curve at seed 0, all from one trained net: 100 steps 0.9598, 50 steps 0.9432, 20 steps 0.883, 10 steps 0.74, 5 steps 0.2626. Halving the steps costs about one seed spread (mean -1.2 points, spread 1.1). From 20 steps down, the loss is real and grows fast: -6.1 points at 20, -66.0 at 5.
- What fails. All 8 modes are still hit (`change.modes_hit` = 8), and the near samples are tighter than with 100 steps (within-mode std 0.078828 against 0.0909945). The lost points sit on the ring between neighbouring modes (a build-time check at seed 0: 97% of the misses within 1.5 to 2.5 of the origin, and most of them more than 11 degrees from any centre's direction), and the MMD rises from 0.00597189 to 0.0292059. Each reverse step is a Gaussian centred on the posterior mean. That is a good model of q(x_(t-1) | x_t) only when the step is small (notes §14.4). Over a jump of 10 noise levels, the true reverse distribution from a point between two modes is split between them, and its mean lies between them: the Gaussian puts the sample there.
- DDIM at 10 steps scored 0.721 at seed 0. Against respaced ancestral sampling at 10 steps the mean difference is 0.5 points with a spread of 4.4: no measurable difference here. On images, Song et al. 2021 report DDIM producing high-quality samples 10x to 50x faster than DDPM in wall-clock time; that gain did not show on this toy with this net, so measure before you assume it.
- The cost side: 10 steps are 10 network calls instead of 100. The speed-ups used in production (DDIM, learned variances, distillation into few-step students) are separate methods with their own training or tuning, not a free knob on a model trained for 100 steps.

</details>

<details><summary>P3. Every beta divided by 1,000, the net retrained, then sampled with all 100 steps from pure N(0, I): which bin does P3.near_frac land in?</summary>

**Answer: (c) `most_miss`** (`P3.outcome=most_miss` at seeds 0, 1 and 2). Grading: the pick is right for `most_miss`; Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other. `P3.near_frac` = 0.1712 at seed 0 (seeds 1 and 2: 0.171 and 0.1756, spread 0.0046), about 3.5x the pure-noise level `break.noise_near_frac` = 0.052, and 80 points below P1 on average. Every seed sits well inside the bin: the nearest edges are 1.5 x the pure-noise level and 0.5.

- Why. `break.alpha_bar_T` = 0.99: x_100 is 0.995 x_0 plus noise of std 0.1. The net only ever saw points within a few tenths of the ring, at every t. Sampling still starts from N(0, I), mostly inside the ring and far from anything it trained on. Each reverse step moves a point by about β_t / sqrt(1 - ᾱ_t) times the net's noise estimate, and β_t is now at most 2e-4. The samples drift outward (`break.mean_radius` = 1.54392, against sqrt(π / 2) ≈ 1.25 for N(0, I) and 2 for the ring) but most never arrive.
- All 8 modes still count as hit (`break.modes_hit` = 8): the 1% bar is low, and some starting points begin near a mode. The near points are smeared, within-mode std 0.149067 against the data's 0.0972087, and the MMD is 0.142301.
- The loss gave no warning. `break.final_loss` = 0.789916 is higher than the baseline's, because every t is now a low-noise step where the noise hides inside a mode's own spread, and it still went down like a healthy run. Check ᾱ_T, or Σβ, before you train.
- Record, betas divided by 100: ᾱ_T = 0.904324, yet `break.div100_near_frac` = 0.9594 at seed 0, a mean of -2.0 points against P1 with a spread of 4.0: no measurable loss. x_100 still keeps 0.95 x_0, but the net's extrapolation from the ring carried the N(0, I) starts to the modes. So the failure is a matter of degree and of luck in extrapolation. ᾱ_T ≈ 0 (notes eq. 14.10) is what makes the start right without luck. In high dimension, for an image, N(0, I) lies much further from anything seen in training; that is a reasoned expectation, not measured here.

</details>

<details><summary>Rebuild check</summary>

`rebuild/46_forward_noising.py` with the reference bodies (`answers/rebuild/46_forward_noising.py`) prints `check: PASS`. The shipped stub raises `NotImplementedError: write this from memory`, so it fails. Three wrong bodies were tried and each fails `check()`:

- indexing ᾱ at t instead of t - 1: the zero-noise comparison with the chain fails at t = 1;
- weighting the noise by (1 - ᾱ_t) instead of its square root: the covariance comparison fails at t = 1;
- returning sqrt of the running product as ᾱ: the zero-noise comparison fails at t = 1.

The check uses no lab result: the chain is the one-step forward process run in torch (notes eq. 14.3), on a linear, a cosine (Nichol and Dhariwal 2021) and a random schedule, with 200,000 samples for the moment checks.

</details>

<details><summary>Card drafts</summary>

- **46-M.** Why can DDPM training draw one random t per example and jump straight to x_t, and what does the net regress? Key: (1) Gaussians added to Gaussians stay Gaussian, so x_t = sqrt(ᾱ_t) x_0 + sqrt(1 - ᾱ_t) ε in closed form; (2) the net predicts ε, with plain mean squared error; (3) so one training step costs one network call at any t.
- **46-N.** In lab 46, the same trained net sampled with 10 respaced steps instead of 100: how many points did the near-mode fraction move, and where did the lost samples go? Key: (1) down 20 points on average (seed 0: -21.98); (2) all 8 modes still hit; the lost samples sit between modes, because a big jump's Gaussian step puts mass at the mean of a split posterior.
- **46-D.** A diffusion model's training loss falls normally, yet samples drawn from N(0, I) come out as smeared blobs nowhere near the data. What do you check first? Key: (1) ᾱ_T of the schedule, roughly exp(-Σβ); (2) if it is far from 0, x_T was never N(0, I) in training, so the sampler starts off-distribution; (3) fix the schedule (or start from q(x_T)), not the net.
- Alternative T card, if the last close drew a D: **46-T.** Your diffusion model serves 1 image per request at 50 steps and the GPU bill doubles. Which knob do you try first, and what do you measure before shipping it? Key: (1) fewer sampling steps or a few-step sampler, since cost is steps x network calls; (2) measure sample quality per step count on your own data with more than one metric (mode coverage and a distribution distance), because quality can fall off a cliff below some step count.

</details>

<details><summary>Build notes</summary>

- Spec: DDPM on synthetic 8 Gaussians on a ring, MLP noise predictor with a sinusoidal time embedding, T = 100, linear schedule. Metric: the fraction of samples within 0.3 (3 std) of a centre; modes hit (1% bar), within-mode std and MMD as record lines. As specified.
- P2 deviation, within the brief's options: the graded change is ancestral sampling with 10 respaced steps (the brief's "skipping steps"), not DDIM. In prototyping, DDIM at 10 steps moved by a similar amount but its per-seed differences were noisier, and DDIM changes two things at once (the sampler and the step count). DDIM at 10 steps stays as a record line. The P2 effect: mean -19.78 points, spread 4.62, more than 2x the spread, same sign at every seed.
- P3 knob: betas divided by 1,000 (ᾱ_T ≈ 0.99). The first candidate, betas divided by 100 (ᾱ_T ≈ 0.90), does not break sampling in this 2D toy (record line `break.div100_*`, mean -2.0 points, spread 4.0), so the build divided by 1,000, the smallest change tried that breaks it at every seed. The P3 bins are two-sided where they say "within" and each label is derived from `P3.near_frac`, the quantity the question names; `P3.outcome` prints only after a baseline at the same seed.
- Effects (`effects` in the .json): P2.change_points and the P3 drop against P1 and against the pure-noise level all exceed 2x their seed spread with one sign at every seed. Record effects that do not (50 steps, DDIM against respaced at 10 steps, betas / 100) are reported above as no measurable difference.
- Device: cpu with 4 threads. In prototyping the Apple GPU was several times slower per step for this 35,714-parameter MLP on batches of 512 2D points (kernel-launch overhead dominates), so the lab runs on the CPU.
- Training length: 10,000 steps. At 4,000 steps P1's seed spread was about twice as large; 10,000 steps keeps every mode under the 6-minute cap even on a loaded Mac.
- Timing: the Mac was shared with other builders' jobs (load average 30 to 50) during the reference runs, so wall times are loaded. Seed-0 wall time: baseline 66 s, change 61 s, break 135 s, 262 s for the three modes.
- Review fixes (second build pass): the MMD is now the unbiased estimate (each point's kernel with itself left out), so two draws from one distribution scatter around 0 instead of sitting above it; every mode was re-run at seeds 0, 1 and 2, and the numbers above come from those runs. The lab file now calls the fresh synthetic draw a reference, not a ceiling, and says the pure-noise level, not a floor. The script's comment comparing cpu and mps speed was removed; the measurement stays in the Device bullet above.
- Published figures kept out of the README (they would prime predictions): Ho et al. 2020 report an FID (Fréchet inception distance) of 3.17 on CIFAR-10 with a 35.7 M-parameter U-Net at T = 1,000; Song et al. 2021 report DDIM samples of high quality 10x to 50x faster in wall-clock time than DDPM. Use them in the debrief, after P2 and P3.
- The run store `~/ml-data/runs/lab46/` was deleted after the reference runs, so no measured value sits on disk for the learner.

</details>
