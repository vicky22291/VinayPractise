# 41. Linear regression three ways: reference answers

> Spoilers. Open one `<details>` block at a time, only after that step's row exists in `../prediction-log.md` and the learner pasted their own RESULT lines (`../CLAUDE.md` §2).

**HW:** `HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`
**Reference:** `m8-classical-models/scripts/41_linear_regression_three_ways.py`, run from `m8-classical-models/` with `PYTHONHASHSEED=0`. Level W: the reference is the learner's own script.
**Seeds and runs:** light lane, seeds 0, 1 and 2 for every step: 9 measured runs. Every RESULT line by seed is in `41-linear-regression-three-ways.json`; the raw seed-0 output is in `41-linear-regression-three-ways.out`. Seed-0 wall time: baseline 1 s, change 17 s, break 1 s, 19 s in all, on a Mac shared with other builders, so the timings are loaded.
**Tolerance:** a value's tolerance is its seed spread, max minus min over seeds 0, 1 and 2 (`tolerance_rule` in the JSON). Hit and Off by follow the rules at the top of `../prediction-log.md`. A pick is graded right or wrong, with its Brier score: (1 - c/100)² for a right pick at confidence c%, (c/100)² for a wrong one.

<details><summary>P1. Standardized features: gradient-descent steps until the training MSE is within 1% of the closed form's, seed 0</summary>

**Answer: 90** steps, tolerance 2 (the seed spread). Seeds 1 and 2: 92 and 90.

- **The target.** The closed form's training MSE is 0.48274 (($100k)²), test MSE 0.485378. Gradient descent stops at 1.01 times the training value.
- **Why so few steps.** The standardized Hessian's condition number is 254.614. With learning rate 1 / λ_max the slowest direction shrinks by 1 - 1/κ per step, so cutting its error by a factor e takes about κ steps. The run needed fewer than κ steps because the starting error (θ = 0 predicts 0 for every house) lies mostly along directions with eigenvalues within a few times λ_max: the intercept direction alone holds most of it. The slowest directions, total bedrooms against households, then a mix of rooms, latitude and longitude, hold very little of it, so the 1% target is met before they converge.
- **Newton, record lines.** Least squares: 1 step, and its coefficients differ from the closed form's by 2.88658e-15 at most, which is rounding. J is a quadratic, so ∇J(θ) = H(θ - θ*) and the step θ - H⁻¹∇J lands on θ* from any start (Q3). Logistic regression on "above the training median": 7 steps to bring the gradient below 1e-10 of its starting size, every step roughly doubling the correct digits. scikit-learn's unpenalized lbfgs agrees to 3.1912e-06, the gap of its own stopping rule. Test accuracy 0.833818.
- **The `# Q:` prompts, for the debrief.** Q1: the columns of X must be linearly independent. Then XᵀX is invertible and the answer is unique; if not, any vector in the null space of X can be added to θ without changing a prediction (Lecture 2 from 1:15:22). Q2: along an eigenvector of H = XᵀX / n with eigenvalue λ, the error is multiplied by 1 - αλ per step. It shrinks only if α < 2 / λ_max, the 2 / curvature rule of lab 35. With α = 1 / λ_max the factor is 1 - λ/λ_max, slowest for λ_min at 1 - 1/κ, so the slowest direction needs about κ steps per factor e. Q3: for least squares ∇J(θ) = H(θ - θ*) with H the same everywhere, so one Newton step lands on θ* from any start.

</details>

<details><summary>P2. Raw, unscaled features, run for P1's step count: the training MSE as a multiple of the raw closed form's (`P2.mse_ratio`), direction and size</summary>

**Answer: up, 5.46965 x** the closed form after 90 steps (P1's count at seed 0), tolerance 0.0411. Seeds 1 and 2: 5.45078 and 5.49188. P1's run stopped at 1.01 or below, so the effect against that line is 4.46077, far beyond twice the spread (0.0411).

- **The condition number.** Raw κ = 2.62509e+11, against 254.614 standardized: 1.03e+09 times larger. Rescaling one column by c multiplies one row and one column of XᵀX by c, so the eigenvalues move; correlated columns add small eigenvalues on top. Total rooms and population run to tens of thousands while median income sits near 1 to 15, and the intercept column of ones mixes with every large mean. λ_max is set by the big-unit columns, so the step 1/λ_max is tiny for the income and intercept directions.
- **It stalls, it does not diverge.** The learning-rate rule keeps every direction stable. The raw run's ratio: 3.86601 after 1,000 steps, 2.36574 after 10,000 and 2.29911 after 100,000. It never came within 1% (`change.gd_steps` = none). The fast directions are done within the first thousands of steps. What is left sits in directions with eigenvalues near λ_max/κ, which would need on the order of κ steps.
- **The closed form does not care.** Raw features give the same training MSE (0.48274) and test MSE (0.485378) as standardized ones: rescaling a column only rescales its coefficient. Newton does not care either: 1 step, MSE ratio 1. A linear change of variables changes H and ∇J together, so the Newton step is the same point.
- **Lesson.** Standardizing is not about the model, which is the same fit in other units. It is about the optimizer: gradient descent's step count scales with κ, and units set κ. Lab 28 never met this because every pixel shares one scale.

</details>

<details><summary>P3. Standardized features plus an exact copy of `median_income`, fit with `np.linalg.lstsq`: what does it give the two copies?</summary>

**Answer: `split_evenly`** (`P3.outcome=split_evenly` at seeds 0, 1 and 2). The two copies got 0.383545,0.383545, against c = 0.767091 without the copy, and the test MSE ratio is 1. Grading: the pick is right for (a) `split_evenly`; Brier (1 - c/100)² on that pick, (c/100)² on any other.

- **The diagnosis.** X has rank 9 with its 10 columns, and rank 9 with the 9 columns before the copy: one direction, income minus its copy, has a singular value of 0 up to rounding. log10 of the condition number of XᵀX is 16.77 (`inf` means infinite): at or past 1 / machine epsilon, about 1e16, a matrix is singular for float64.
- **Why an even split.** Every θ whose two copy coefficients a and b add up to c fits the data equally well. `lstsq` works through the SVD of X, drops the singular value below its cutoff, and returns the solution with the smallest |θ|. Minimizing a² + b² with a + b = c gives a = b = c / 2. The rest of θ is the fit without the copy, so the predictions do not change.
- **`np.linalg.solve` on XᵀX, record only.** At seed 0 it gave `error` (seeds 1 and 2: `error` and `error`). Repeated for a copy of each of the 8 features, seed 0 gave 6 errors, 1 huge and 1 normal-sized solutions; seed 1 4, 3 and 1; seed 2 3, 2 and 3. XᵀX is singular in exact arithmetic. LU (lower-upper) factorization with partial pivoting raises only when a pivot comes out exactly 0; a pivot made of rounding error passes, and the solve divides by it. Which one happens depends on the elimination order and on how the BLAS and LAPACK build rounds, so another build can give another label. That is why it is a record line and not the graded question.
- **Ridge, record line.** With 1.0 on the diagonal, the copies get 0.383556,0.383556, equal and within a hair of c / 2, and the test MSE ratio is 1.00002.
- **In production.** Check the rank of X, or the correlation of each pair of columns, before a closed-form fit, and use a solver that tolerates rank deficiency: SVD or QR least squares, or a small ridge term.

</details>

<details><summary>Rebuild check</summary>

`rebuild/41_normal_equations.py`: the reference body (`answers/rebuild/41_normal_equations.py`) prints `check: PASS`; the empty stub stops at `NotImplementedError: write this from memory`. The check compares with scikit-learn's `LinearRegression` (no penalty) and `Ridge` (penalties 0.5 and 50) on three random problems with mixed scales and offsets, plus a copied column with ridge 1.0, where both copies must get equal coefficients. Common slips it catches: penalizing the intercept, forgetting to centre y, using `np.linalg.inv` on a singular matrix.

</details>

<details><summary>Card drafts</summary>

| ID | Card | Key | Must mention |
|---|---|---|---|
| 41-M | Why does one Newton step solve least squares exactly from any start, while logistic regression needs several? | J is quadratic, so its Hessian is the same everywhere and the gradient is H(θ - θ*): the Newton step lands on θ*. The logistic Hessian Xᵀ diag(p(1 - p)) X changes with θ, so the quadratic model is only local. Lab 41: 1 step against 7 | constant Hessian; gradient linear in θ; logistic Hessian depends on θ |
| 41-N | California housing, gradient descent at learning rate 1/λ_max: how many steps to come within 1% of the closed-form training MSE on standardized features, and where was the raw-feature run after the same budget? | 90 steps; the raw run was at 5.46965 x the closed form, still 2.29911 x after 100,000 steps. κ 254.614 standardized against 2.62509e+11 raw | the step count; the raw ratio; κ as the reason |
| 41-D | A nightly linear-model retrain starts failing with `LinAlgError: Singular matrix` after a feature-store change. On another night the same job succeeds, but two coefficients are near ±1e13. What do you check first? | Exactly collinear columns, such as one feature delivered twice under two names: check the rank of X or the column correlations. Whether `solve` raises or returns garbage is a rounding accident. Fit with ridge or with lstsq/QR | a duplicated or collinear column; a rank check; ridge or an SVD/QR solver |

</details>

<details><summary>Build notes</summary>

- **Data source.** The task named `sklearn.datasets.fetch_california_housing`. Its figshare URL answered HTTP 403 to scripted downloads on 2026-12-01, with or without a browser User-Agent. The lab uses the same StatLib data from OpenML 537 "houses" through `labkit.openml`, with the 8 raw census columns instead of scikit-learn's derived averages (rooms per household and so on). The target is divided by 100,000 to match scikit-learn's units.
- **Learning rate.** The task asked for the largest stable learning rate. The lab uses 1/λ_max, half of the 2/λ_max edge, so the steepest direction converges without oscillating. Both P1 and P2 use the same rule on their own Hessian.
- **P2's form.** The suggested P2 compared step counts. Raw gradient descent did not reach 1% within 100,000 steps at any seed (it would need on the order of κ steps), so a step count would have been a cap, not a measurement. P2 therefore measures the raw run's MSE ratio after P1's own step count, and the 100,000-step record lines show it stalls.
- **P3 after review.** The first build graded the outcome of `np.linalg.solve` on the copied columns. In prototyping a copy of `median_income` raised at 12 of 12 split seeds, but the other columns gave all three outcomes, and the label depends on LAPACK's pivot order and rounding: another BLAS build (OpenBLAS instead of Accelerate) could differ. A review asked for a platform-independent question, so P3 now grades what `lstsq` returns, which the minimum-norm definition fixes, and `solve` stays as record lines with a note before prediction.
- **Direct claims kept out of the README** (it is always showable): standardizing is what made gradient descent converge here, lowering κ from 2.62509e+11 to 254.614 at seed 0, and the closed form and Newton were indifferent to it. After the review the README also lost the uniqueness condition, the per-direction contraction of gradient descent, Newton's one-step result and the copied-column behaviour; they are in the P1 to P3 blocks above.
- **Effects.** `P2.mse_ratio` against 1.01: 4.46077, against twice its spread (0.0411): ok. κ raw minus standardized: ok. The P3 label agrees at all three seeds.
- **Timing.** Seed-0 wall time 19 s for the three modes, most of it the 100,000 raw steps in `--change`. Loaded: other builders shared the Mac.
- No precomputed steps.

</details>
