# 41. Linear regression three ways: normal equations, gradient descent and Newton

> Goal: after this I can solve one least-squares problem on 16,512 houses three ways (the normal equations, batch gradient descent and Newton's method), relate gradient descent's step count to the condition number of XᵀX, and diagnose two exactly copied feature columns by the rank of X. (No result values anywhere in this file.)

**Level:** W (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#linear-regression-three-ways`](../README.md#linear-regression-three-ways) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026: Lecture 2, least squares from 24:15, gradient descent and the learning rate from 37:33, batch against stochastic gradient descent from 1:05:41, the normal equations from 1:11:05 and "I assume that XTX is invertible" from 1:15:22 ([video](https://www.youtube.com/watch?v=cmNIMjPYdgM)); Lecture 3, Gaussian noise and maximum likelihood from 11:07, which reduces to least squares from 32:17, Newton's method from 47:57 and its cost against SGD (stochastic gradient descent) from 55:44 ([video](https://www.youtube.com/watch?v=uJF_gL3jhxI)). The CS229 notes (Ma and Ng), chapter 1, §1.1 "LMS algorithm", §1.2 "The normal equations" and §1.3 "Probabilistic interpretation", and §2.4 "Another algorithm for maximizing ℓ(θ)", Newton's method ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** California housing: 20,640 census block groups from the 1990 US census, 8 numeric features and the median house value, about 0.5 MB, OpenML 537 "houses" (https://www.openml.org/d/537), OpenML licence "Public"; the data come from StatLib (Pace and Barry 1997). An 80/20 split, `random_state` = seed: 16,512 training and 4,128 test rows. Cached in `~/ml-data/openml`.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x under 1 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): read `scripts/41_linear_regression_three_ways.py` (about 10 minutes) and answer its three `# Q:` prompts in section 1; then `--download` (about 0.5 MB into `~/ml-data/openml`) and `--smoke`.
**Interview question:** When would you fit a linear model with the normal equations, with gradient descent or with Newton's method, and what breaks each one?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md`](../../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#6-rolling-a-model-back), §6 "Rolling a model back" (the "Features are expand-then-contract" bullet)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level W only: before the session, read `scripts/41_linear_regression_three_ways.py` (about 10 minutes) and answer its three `# Q:` prompts here. At 0:05 you only predict. Start at `normal_equations()`: `download()`, `load_data()` and `design()` are plumbing.

- Q1, the solve line in `normal_equations()`: what must be true of the columns of X for XᵀX θ = Xᵀy to have exactly one answer?
- Q2, the update line in `gradient_descent()`: with learning rate 1 / λ_max, by what factor does the error along an eigenvector of the Hessian with eigenvalue λ shrink in one step? Which eigenvector shrinks slowest, and where does the condition number κ = λ_max / λ_min come in?
- Q3, the update line in `newton()`: for least squares the Hessian XᵀX / n does not depend on θ. After one Newton step from θ = 0, where are you? After `--baseline`, compare with `baseline.newton_steps_least_squares`.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. Data: California housing, the 8 raw features (median income in $10,000, house age, total rooms, total bedrooms, population, households, latitude, longitude), and the target, the median house value in $100,000. The split is 80/20 at `random_state` = seed, and seed 0 is the reference. The model is linear: a column of ones (the intercept) plus the features. Standardized means each feature minus its training mean, divided by its training std. The training MSE (mean squared error) is over the 16,512 training rows. The closed form is the normal-equations solution: no θ has a lower training MSE. Gradient descent starts at θ = 0, uses every training row in every step (batch), and minimizes J = MSE / 2 with learning rate 1 / λ_max, where λ_max is the largest eigenvalue of the Hessian XᵀX / n of the features it is given. `np.linalg.lstsq` is minimum-norm least squares by SVD (singular value decomposition), with numpy's default cutoff for small singular values. `--break` also solves the normal equations with `np.linalg.solve` on the copied columns, as a record line, not a prediction: whether that raises or returns, and what it returns, depends on the BLAS and LAPACK (basic linear algebra subprograms, linear algebra package) build numpy uses, not on the data alone.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Standardized features: the number of gradient-descent steps until the training MSE is within 1% of the closed form's (at most 1.01 x), seed 0 | num | | |
| P2 | The same gradient descent on the raw, unscaled features (learning rate 1 / λ_max of their own Hessian), run for as many steps as P1 took at the same seed: its training MSE as a multiple of the raw closed form's (`P2.mse_ratio`). P1's run stops at 1.01 or below by construction. Direction against that (up, down or same) and size | dir | | |
| P3 | Standardized features plus an exact copy of `median_income` as a 10th column, fit with `np.linalg.lstsq(X, y, rcond=None)`. Call c the coefficient `median_income` gets in the fit without the copy. What does `lstsq` give the two copies? Pick one, with a confidence: (a) `split_evenly`: each copy within 0.01 x \|c\| of c / 2, either way; (b) `one_takes_all`: one copy within 0.01 x \|c\| of c, the other within 0.01 x \|c\| of 0; (c) `huge`: some coefficient above 1,000 x the largest coefficient of the fit without the copy; (d) `error`: it raises; (e) `other`: none of these. The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m8-classical-models    # from ml-learning/, where sessions start
$ python scripts/41_linear_regression_three_ways.py --download
$ python scripts/41_linear_regression_three_ways.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: the closed form sets the lowest training MSE any θ can reach, so it is the target the iterative solvers chase.

The run solves the normal equations, prints the condition number κ of the standardized Hessian, then counts gradient-descent steps (`P1.gd_steps`). Two record lines follow. Newton's method on the same least squares, and Newton's method on logistic regression for a binary target: is the house value above the training median? The logistic fit is checked against scikit-learn's unpenalized `LogisticRegression`.

```
$ python scripts/41_linear_regression_three_ways.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: raw, unscaled features, `design(X_tr)` with no mean and std. The intercept column, the learning-rate rule and the start at θ = 0 stay the same. P2 is logged above.

Why: feature columns arrive in their own units, from about 1 (median income, in $10,000) to tens of thousands (rooms, people). This step measures what those units do to each solver.

The run first repeats P1's step count at this seed (`change.budget_steps`), then solves the raw problem in closed form and prints its κ. After the P2 line, the raw run continues to 100,000 steps: it prints its MSE ratio at 1,000, 10,000 and 100,000 steps, and the step at which it first came within 1% (`none` if it did not). Newton's method on the raw least squares is the last record line.

```
$ python scripts/41_linear_regression_three_ways.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: append an exact copy of the standardized `median_income` column, then fit the 10 columns with `np.linalg.lstsq`. P3 is logged above.

Why: a feature pipeline can deliver one column twice under two names. The repo link's expand-then-contract rule keeps an old and a new version of a feature group alive together for two model versions.

Before the P3 line, `--break` prints the rank of X without and with the copy, log10 of the condition number of XᵀX with the copy, c, and the two copies' coefficients from `lstsq` with its test MSE. After it come record lines that depend on the BLAS and LAPACK build, not only on the data: `np.linalg.solve` on XᵀX with the copy, then the same solve for a copy of each of the 8 features in turn, counted by outcome. Last, ridge, with 1.0 added to the diagonal of XᵀX (the intercept left out): the two copies' coefficients and the test MSE against the fit without the copy.

```
$ python scripts/41_linear_regression_three_ways.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/41_normal_equations.py`, write `normal_equations()` from memory, about 6 lines: centre X and y, solve (XcᵀXc + ridge I) w = Xcᵀyc, then the intercept. Run `python rebuild/41_normal_equations.py`. Its `check()` compares with scikit-learn's `LinearRegression` and `Ridge`, a copied column included, never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: migration. The repo link's expand-then-contract rule keeps the old and the new version of a feature group in production for two model versions. A retrain picks up both versions of one feature. Which solver choice and which check in the training pipeline stop that from shipping a broken model, and when in the migration do you add them? Answered in 2 sentences from the repo link (§6, the expand-then-contract bullet). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.train_mse` and `baseline.test_mse`, the closed form on standardized features (($100k)²) | | | script |
| `baseline.condition_number`, κ of the standardized Hessian | | | script |
| `P1.gd_steps`, standardized features (steps) | | | script |
| `baseline.newton_steps_least_squares` and `baseline.newton_vs_closed_form`, the largest coefficient gap | | | script |
| `baseline.newton_steps_logistic`, `baseline.newton_vs_sklearn_logistic` and `baseline.logistic_test_acc` | | | script |
| `change.budget_steps`, P1's step count repeated at this seed | | | script |
| `change.condition_number`, κ of the raw Hessian | | | script |
| `change.closed_form_train_mse` and `change.closed_form_test_mse`, raw features (($100k)²) | | | script |
| `P2.mse_ratio`, raw gradient descent after P1's step count (x the raw closed form) | | | script |
| `change.mse_ratio_at_1000`, `change.mse_ratio_at_10000` and `change.mse_ratio_at_100000` | | | script |
| `change.gd_steps`, raw features (`none` when 100,000 steps were not enough) | | | script |
| `change.newton_steps_least_squares` and `change.newton_mse_ratio`, raw features | | | script |
| `break.rank_without_copy` and `break.rank_with_copy`, the rank of X | | | script |
| `break.log10_cond_xtx`, log10 of the condition number of XᵀX with the copy (`inf` when it is infinite) | | | script |
| `break.original_coef`, c, `median_income`'s coefficient without the copy | | | script |
| `break.lstsq_copy_coefs` and `break.lstsq_test_mse_ratio`, the two copies' coefficients and the test MSE against the fit without the copy | | | script |
| `P3.outcome`: split_evenly, one_takes_all, huge, error or other | | | script |
| `break.solve_outcome` and `break.solve_max_abs_coef`, `np.linalg.solve` on XᵀX (depends on the BLAS and LAPACK build) | | | script |
| `break.solve_copies_error`, `break.solve_copies_huge` and `break.solve_copies_normal`, the same solve for a copy of each of the 8 features | | | script |
| `break.ridge_copy_coefs` and `break.ridge_test_mse_ratio`, ridge 1.0 | | | script |
| `change.seconds`, wall time of `--change` | | | script |
