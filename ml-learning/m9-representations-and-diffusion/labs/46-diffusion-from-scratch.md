# 46. Diffusion from scratch: a DDPM on 8 Gaussians

> Goal: after this I can write the closed-form forward process of a DDPM (denoising diffusion probabilistic model) in one line, train its noise predictor, an MLP (multi-layer perceptron) of about 36,000 parameters, on the CPU (central processing unit) in under a minute, and measure what the number of sampling steps and the noise schedule do to the samples. (No result values anywhere in this file.)

**Level:** W (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#diffusion-models`](../README.md#diffusion-models) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 11, diffusion models ([video](https://www.youtube.com/watch?v=dqUMCzWjZSI)): one noising step from 7:40, alpha_bar from 16:42, the jump from x_0 to x_t from 26:51, the reverse process as a chain of Gaussians from 29:17, the ELBO (evidence lower bound) from 55:31. Lecture 12, the end of diffusion ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)): predict the noise from 26:31, the training loop from 26:52, sampling from 29:28, why many small steps from 32:17. The CS229 notes (Ma and Ng), chapter 14, §14.1 to §14.3, equations 14.5, 14.23 and 14.27 to 14.29 ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Ho et al. 2020, "Denoising Diffusion Probabilistic Models" ([arXiv 2006.11239](https://arxiv.org/abs/2006.11239)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Synthetic: 8 Gaussians with std 0.1, centred on a circle of radius 2, drawn fresh at run time from the constants at the top of the script. Nothing to download, no licence.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x at most 2.5 min (rounded up from the reference runs, which shared the Mac with other jobs; alone they run faster), at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): read `scripts/46_diffusion_from_scratch.py` (about 10 minutes) and answer its three `# Q:` prompts in section 1; then `--download` (it only says there is nothing to fetch) and `--smoke`.
**Interview question:** Why does a diffusion model generate with many small denoising steps, and what do you give up when you cut the steps to make sampling cheaper?
**Repo link:** [`hld/streetview-ingestion/deep-dives/processing-pipeline-and-reprocessing.md`](../../../hld/streetview-ingestion/deep-dives/processing-pipeline-and-reprocessing.md#7-two-lanes-one-gpu-pool), §7 "Two lanes, one GPU pool" (the fresh lane's floor and the workload table)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level W only: before the session, read `scripts/46_diffusion_from_scratch.py` (about 10 minutes) and answer its three `# Q:` prompts here. At 0:05 you only predict. Start at `schedule()`: `gen()`, `ring()`, `score()`, `mmd()` and `report()` are plumbing.

- Q1, the `alpha_bar` line in `schedule()`: with `BETA_MIN = 1e-3` and `BETA_MAX = 0.2` over T = 100 steps, about what is alpha_bar_T? Use log(1 - b) ≈ -b. What does x_T look like then, whatever x_0 was? After `--baseline`, compare with `baseline.alpha_bar_T`.
- Q2, the loss line in `train()`: what does the net learn to output? What would this loss be for a net that always outputs zeros? After `--baseline`, compare with `baseline.final_loss`.
- Q3, the `b = 1 - ab / ab_next` line in `sample()`: why recompute b from alpha_bar instead of reusing the schedule's own beta for step t? What is b when `steps == T`?

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. The data: 8 synthetic Gaussians with std 0.1 in each coordinate, centred evenly on a circle of radius 2, equally likely. The forward process: T = 100 steps, betas rising linearly from 1e-3 to 0.2 (Ho et al.'s 1e-4 to 0.02 over 1,000 steps, rescaled to 100). The noise predictor: an MLP that takes the noisy point and a sinusoidal embedding of t, three hidden layers of 128 SiLU (sigmoid linear unit) units, and outputs 2 numbers. Training: 10,000 Adam steps at learning rate 1e-3, each on 512 fresh synthetic points with a random t from 1 to 100, mean squared error between the true and the predicted noise, seed 0. Sampling: 5,000 points, starting from x_100 ~ N(0, I), the reverse step of the CS229 notes (eq. 14.23 and 14.29, variance beta_tilde), no noise added at the last step. A sample is "near a mode" when it lies within 0.3 (3 std) of one of the 8 centres. For scale, a true point lands within 3 std of its own centre with probability 1 - e^(-4.5), about 0.989. A point is a percentage point (0.01).

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | The fraction of the 5,000 samples near a mode, ancestral sampling with all 100 steps (seed 0) (`P1.near_frac`) | num | | |
| P2 | The same trained net, sampled with 10 steps instead of 100: every 10th step (100, 90, ..., 10), each jump's beta recomputed so alpha_bar at the kept steps is unchanged. The near fraction against P1 at the same seed, direction and size in points (`P2.change_points`) | dir | | |
| P3 | Every beta divided by 1,000 (from 1e-6 to 2e-4), the net trained again exactly as before on that schedule, then sampled with all 100 steps from pure N(0, I) as before. Where does `P3.near_frac` land? Pick one with a confidence: (a) `close_to_p1`, no more than 10 points below P1 (or above it); (b) `below_p1`, more than 10 points below P1 but 0.5 or more; (c) `most_miss`, under 0.5 but at least 1.5 x the pure-noise level; (d) `like_noise`, under 1.5 x the pure-noise level. The pure-noise level is the near fraction of 5,000 draws from N(0, I), scored the same way (`break.noise_near_frac`). The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m9-representations-and-diffusion    # from ml-learning/, where sessions start
$ python scripts/46_diffusion_from_scratch.py --download
$ python scripts/46_diffusion_from_scratch.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: all 100 steps is the sampler the training objective was derived for (notes §14.3). It sets the number the change and the break are compared with. The run also scores 5,000 fresh synthetic points the same way (`baseline.true_*`): a reference draw from the target distribution, not a ceiling. Read each metric against it. A sampler that matched the data exactly would give a near fraction and a within-mode std close to the reference draw's, up to sampling noise in either direction; a sampler can also beat the reference on the near fraction by packing its points too tightly around the centres.

Two more metrics come with every sampler. `within_mode_std` is the std, per coordinate, of the near samples around their centre (points past 0.3 are not counted); compare it with `baseline.true_within_mode_std`. `mmd` is an unbiased estimate of the squared maximum mean discrepancy (MMD) between 2,000 samples and 2,000 fresh synthetic points. Its population value is 0 exactly when the two distributions match. The estimate leaves out each point's kernel with itself, so it scatters around the population value and can dip slightly below 0. Read it against `baseline.true_mmd`, the same estimate for two independent draws of real points.

```
$ python scripts/46_diffusion_from_scratch.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: 10 sampling steps instead of 100 (`sample(net, alpha_bar, 10, ...)` in the script). The trained net is the same: `--change` trains it again with the same seed and the same data, so its weights match the baseline's. P2 is logged above.

Why: each sampling step is one call to the network, so a sampler with 10 steps costs a tenth of one with 100. Respacing (Nichol and Dhariwal 2021) keeps alpha_bar at the kept steps, so each jump starts and ends at noise levels the net was trained on.

Record only: after the P2 lines, the run samples with 50, 20 and 5 steps, then with DDIM (denoising diffusion implicit models, Song et al. 2021) at 10 steps, a sampler that adds no noise after the start. No prediction rides on them. Their lines go in the Record table.

```
$ python scripts/46_diffusion_from_scratch.py --change
(paste your RESULT lines)
```

`P2.change_points` prints only after a `--baseline` run with the same seed.

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: every beta divided by 1,000 (`schedule(BETA_MIN / SLIP, BETA_MAX / SLIP)`), then train and sample exactly as in the baseline, starting from pure N(0, I). P3 is logged above.

Why: a schedule copied with the wrong exponent is an easy slip. The run prints `break.alpha_bar_T`, so you can see how much of x_0 is left at the last step.

Record only: after the P3 lines, the run repeats the break with every beta divided by 100 instead of 1,000 (`break.div100_*`). No prediction rides on it.

```
$ python scripts/46_diffusion_from_scratch.py --break
(paste your RESULT lines)
```

`P3.outcome` prints only after a `--baseline` run with the same seed.

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/46_forward_noising.py`, write `alpha_bar()` and `q_sample()` from memory, about 5 lines in all, then run `python rebuild/46_forward_noising.py`. Its `check()` runs the one-step forward process in torch, x_t = sqrt(1 - beta_t) x_(t-1) + sqrt(beta_t) eps_t, t times, on three schedules. With the noise switched off your jump must match the chain exactly; with noise, the mean and covariance of 200,000 samples must match. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: cost. The repo link's blur stage costs about 1 GPU-s (one second of a graphics processing unit) per panorama on a fresh-lane floor of 175 GPUs. Suppose the team swaps blurring for diffusion inpainting, a synthetic face drawn into each blurred box, and each sampling step costs as much as today's detector pass. What does a 100-step sampler do to the fresh lane and to a backfill of current imagery, and what would you measure before shipping 10 steps instead? Answered in 2 sentences from the repo link (§7, the floor bullet and the workload table). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.alpha_bar_T`, alpha_bar at the last step (compare with your Q1) | | | script |
| `baseline.params`, parameters in the noise predictor | | | script |
| `baseline.final_loss`, mean training loss over the last 500 steps (compare with your Q2) | | | script |
| `baseline.train_seconds`, wall time of the 10,000 training steps | | | script |
| `P1.near_frac`, all 100 steps (fraction) | | | script |
| `baseline.modes_hit` (of 8), `baseline.within_mode_std` and `baseline.mmd` | | | script |
| `baseline.true_near_frac`, `baseline.true_within_mode_std` and `baseline.true_mmd`, fresh synthetic data scored the same way | | | script |
| `P2.near_frac_10_steps`, 10 respaced steps (fraction) | | | script |
| `change.modes_hit`, `change.within_mode_std` and `change.mmd`, 10 steps | | | script |
| `P2.change_points`, 10 steps minus P1 at the same seed (points) | | | script |
| `change.near_frac_50_steps`, `change.near_frac_20_steps` and `change.near_frac_5_steps` | | | script |
| `change.ddim_near_frac_10_steps`, DDIM at 10 steps | | | script |
| `break.noise_near_frac`, 5,000 draws from N(0, I): the pure-noise level | | | script |
| `break.alpha_bar_T` and `break.final_loss`, betas divided by 1,000 | | | script |
| `P3.near_frac`, betas divided by 1,000 (fraction) | | | script |
| `break.modes_hit`, `break.within_mode_std`, `break.mmd` and `break.mean_radius` (the mean distance of a sample from the origin) | | | script |
| `P3.outcome`: close_to_p1, below_p1, most_miss or like_noise | | | script |
| `break.div100_alpha_bar_T`, `break.div100_near_frac` and `break.div100_modes_hit`, betas divided by 100 | | | script |
