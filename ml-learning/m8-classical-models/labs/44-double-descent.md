# 44. Double descent: random features through the interpolation threshold

> Goal: after this I can fit minimum-norm least squares by SVD (singular value decomposition) in about 7 lines, sweep the number of random features p through the number of training images n = 1,000, and say where an interpolating model's test error peaks and what a ridge penalty of 0.1 does to that peak. (No result values anywhere in this file.)

**Level:** S (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#double-descent`](../README.md#double-descent) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 6 ([video](https://www.youtube.com/watch?v=llnEgyyuYkQ)): interpolation from 14:22, the bias-variance decomposition from 20:04, ridge regression from 43:44, the minimum-norm solution from 49:25 and 51:47, double descent from 1:02:35. The CS229 notes (Ma and Ng), §8.1 "Bias-variance tradeoff", §8.2 "The double descent phenomenon" (its Figure 8.12 uses this lab's setup: random ReLU features on Fashion-MNIST), §9.1 "Regularization" and §9.2 "Implicit regularization effect" ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Belkin et al. 2019, "Reconciling modern machine learning practice and the bias-variance trade-off" ([arXiv 1812.11118](https://arxiv.org/abs/1812.11118)); Nakkiran et al. 2020, "Optimal Regularization Can Mitigate Double Descent", §5.2 ([arXiv 2003.01897](https://arxiv.org/abs/2003.01897)); Nakkiran et al. 2019, "Deep Double Descent: Where Bigger Models and More Data Hurt" ([arXiv 1912.02292](https://arxiv.org/abs/1912.02292)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Fashion-MNIST (Zalando), 60,000 train and 10,000 test images of clothing at 28x28 in 10 classes, 36.11 MB of parquet from [Hugging Face](https://huggingface.co/datasets/zalando-datasets/fashion_mnist) (fallback: the gz files at https://github.com/zalandoresearch/fashion-mnist, 30.88 MB), MIT licence. This lab draws 1,000 training images from the first 10,000 and scores the first 2,000 test images. Shared with labs 36, 50 and 52 in `~/ml-data/fashion_mnist`.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x under 1 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (0 MB if lab 36, 50 or 52 fetched the files, else 36.11 MB into `~/ml-data/fashion_mnist`), then `--smoke` (both work on the starter before you write any code).
**Interview question:** A model with more parameters did worse offline than a smaller one. Do you stop scaling? What experiment tells you whether you are sitting on an interpolation peak?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md`](../../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#1-where-labels-come-from-and-when), §1 "Where labels come from, and when" (the "Not disputed yet is not legitimate" and "mature windows" bullets)
**Captured by the script:** baseline, change and break (every row of the Record table). **Human steps:** none (you write the plan in section 1, and the three contract lines and `min_norm_fit()` in section 3)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level S: first read `load_data()` and `report()` in `scripts/44_double_descent.py` (2 minutes). They fix the images, the sweep and the RESULT names your harness must print.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. Data: Fashion-MNIST, n = 1,000 training images drawn at seed from the first 10,000 training images, and the first 2,000 test images. Pixels are centred with the training images' per-pixel mean and divided by their overall std. Features: p random ReLU (rectified linear unit) features, max(0, x W), where W is a 784 x p matrix of independent N(0, 1/784) entries. The p features are the first p columns of one W with 8,000 columns, so a larger p keeps the smaller p's features and adds more. Targets: one-hot, 10 outputs per image. The fit is linear in the features, with no bias: minimum-norm least squares, the solution with the smallest norm among those with the lowest training squared error. The prediction is the class with the largest output. The test error is the share of the 2,000 test images predicted wrong. The sweep: p / n = 0.1, 0.25, 0.5, 0.9, 1, 1.1, 2, 4 and 8. One draw of W is noisy, so every curve is the mean of 3 draws per seed (draw k seeded with 1000 x seed + k). The peak is the sweep point with the highest test error.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Minimum-norm least squares at every point of the sweep, seed 0: at which p / n is the test error highest? Pick one of the 9 sweep points, 0.1, 0.25, 0.5, 0.9, 1, 1.1, 2, 4 or 8, with a confidence. The pick is graded, with its Brier score | pick | | |
| P2 | The same sweep with a ridge penalty of 0.1: B = V diag(s / (s² + 0.1)) Uᵀ Y in place of the minimum-norm B. The peak's height, the highest test error over the sweep, against the minimum-norm sweep's at the same seed (`P2.peak_change_points`, ridge minus minimum-norm, in points): direction and size | dir | | |
| P3 | Minimum-norm again, with 20% of the training labels shuffled: 200 of the 1,000 training images, picked at random, swap labels among themselves (some keep their own). The test labels are untouched. Where is the peak now, against the clean sweep in the same run? Pick one, with a confidence: (a) `same`: the same p / n; (b) `larger`: a larger p / n; (c) `smaller`: a smaller p / n. The pick is graded, with its Brier score | pick | | |

In the last minute, fill in your plan, one row per mode. It copies the knobs from P1 to P3, and it opens your prompt in section 3.

| Mode | Training labels | Fit | Sweeps run |
|---|---|---|---|
| baseline | | | |
| change | | | |
| break | | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m8-classical-models    # from ml-learning/, where sessions start
$ python scripts/44_double_descent.py --download
$ python scripts/44_double_descent.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: the minimum-norm fit is what gradient descent from zero finds for a linear model (CS229 notes §9.2), so its sweep is the curve the change and the break are compared with.

You write first, in this file, no AI (about 3 minutes). With your plan from section 1, these lines are the prompt the AI builds from. `load_data()` and `report()` already exist.

- Split: what `load_data()` fixes and what `--seed` changes.
- Metric: how the test error, the training error, the weight norm and the peak are computed.
- RESULT contract: what each mode passes to `report()`.

Then write `min_norm_fit(F, Y, ridge=0.0)` yourself, in `scripts/44_double_descent.py`, from this formula (CS229 notes §9.2; Lecture 6 from 49:25):

- Take the thin SVD, F = U diag(s) Vᵀ, with `np.linalg.svd(F, full_matrices=False)`. F is n x p, Y is n x 10.
- ridge = 0: B = V diag(1 / s) Uᵀ Y, over the singular values above max(n, p) x machine epsilon x the largest one. Treat the others as 0. That is numpy's cutoff in `lstsq(rcond=None)` and in `pinv(rtol=None)`; `pinv` with neither argument uses a fixed 1e-15 instead.
- ridge > 0: B = V diag(s / (s² + ridge)) Uᵀ Y, over every singular value.
- No `pinv` and no `lstsq` inside: those are what the checks compare with. Return B, p x 10.

Then the AI writes four blocks from your prompt, using your `min_norm_fit()`:

- **The features.** For draw k, seeded 1000 x seed + k: W, 784 x 8,000, of N(0, 1/784) entries, then max(0, x W) for the training and the test images. p features are the first p columns.
- **The sweep.** For each p / n in the list: fit on the first p feature columns and the one-hot targets, then record the test error, the training error and log10 of the norm of B, averaged over the 3 draws.
- **The label noise.** For `--break`: a generator seeded seed + 10,000 picks 200 training images and permutes their labels. It prints `break.labels_changed`, the share that actually changed.
- **The main block.** At start-up it checks your `min_norm_fit()` against `numpy.linalg.pinv(rtol=None)`, `numpy.linalg.lstsq` and the ridge normal equations on random matrices, and on a built matrix with one singular value just above the cutoff and one just below, as `rebuild/44_min_norm_fit.py` does. It stops on a mismatch. `--smoke` runs the real harness on the smoke data (100 training and 200 test images) with 1 draw, in place of the majority-class stand-in. `--change` runs the minimum-norm sweep and the ridge sweep, and `--break` the clean sweep and the noisy one. Each mode ends with its `report()` call.

Write a one-line annotation above each of the four blocks. Run `python scripts/44_double_descent.py --smoke` once, then the baseline. If this block runs over, the change step absorbs it: it is one plan row and one run, so the break still finishes by 0:40.

```
$ python scripts/44_double_descent.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: a ridge penalty of 0.1 in `min_norm_fit()`. The features, the draws and the sweep stay the same. The change row of your plan already says this. P2 is logged above.

Why: ridge is the standard regularizer for least squares (lab 41 used it on a copied column). This step measures what a penalty of 0.1 does across the sweep.

```
$ python scripts/44_double_descent.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: shuffle 20% of the training labels: 200 images, picked at random, swap labels among themselves. The break row of your plan says this. P3 is logged above.

Why: production labels are noisy. In the repo link, a payment that has not been disputed yet trains as legitimate even when it is fraud.

```
$ python scripts/44_double_descent.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/44_min_norm_fit.py`, write the body from memory, about 7 lines, then run `python rebuild/44_min_norm_fit.py`. Its `check()` compares with `numpy.linalg.pinv(rtol=None)` and `numpy.linalg.lstsq` (fewer, as many and more columns than rows, copied columns, and singular values just above and just below the cutoff) and with scikit-learn's `Ridge`, never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: failure modes. The repo link warns that "not disputed yet" is not "legitimate": a fresh payment trains as a negative while its fraud is still invisible, which is label noise. A retrain on a narrow segment leaves a model with about as many parameters as labelled rows. What does that combination do to the model, going by this lab's break, and what does the repo link do to keep those labels out? Answered in 2 sentences from the repo link (§1, the two bullets under the table). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.test_error_by_p`, minimum-norm, one value per sweep point (fraction) | | | script |
| `baseline.train_error_by_p` (fraction) | | | script |
| `baseline.log10_norm_by_p`, log10 of the norm of B (log10) | | | script |
| `P1.peak_p_over_n` | | | script |
| `baseline.peak_test_error`, `baseline.best_test_error` (with its p / n) and `baseline.far_end_test_error` at p / n = 8 (fraction) | | | script |
| `change.test_error_by_p`, `change.train_error_by_p` and `change.log10_norm_by_p`, ridge 0.1 | | | script |
| `P2.peak_test_error`, ridge 0.1, and `change.min_norm_peak_test_error` (fraction) | | | script |
| `P2.peak_change_points`, ridge minus minimum-norm (points) | | | script |
| `change.peak_p_over_n`, ridge 0.1 | | | script |
| `break.labels_changed`, the share of training labels the shuffle changed | | | script |
| `break.test_error_by_p` and `break.train_error_by_p`, shuffled labels (fraction) | | | script |
| `break.peak_test_error`, `break.best_test_error` (with its p / n) and `break.far_end_test_error` (fraction) | | | script |
| `break.clean_peak_p_over_n` and `break.peak_p_over_n` | | | script |
| `P3.peak_moves`: same, larger or smaller | | | script |
