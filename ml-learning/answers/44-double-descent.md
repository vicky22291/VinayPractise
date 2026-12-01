# 44. Double descent: reference answers

> Spoilers. Open one `<details>` block at a time, only after that step's row exists in `../prediction-log.md` and the learner pasted their own RESULT lines (`../CLAUDE.md` §2).

**HW:** `HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`
**Reference:** `answers/44_double_descent_ref.py`, run from `m8-classical-models/` with `PYTHONHASHSEED=0`. Level S: the reference adds `min_norm_fit()` and the harness to the starter's `load_data()` and `report()`.
**Seeds and runs:** light lane, seeds 0, 1 and 2 for every step: 9 measured runs. Every RESULT line by seed is in `44-double-descent.json`; the raw seed-0 output is in `44-double-descent.out`. Seed-0 wall time: baseline 6 s, change 13 s, break 14 s, 32 s in all, on a Mac shared with other builders, so the timings are loaded.
**Tolerance:** a value's tolerance is its seed spread, max minus min over seeds 0, 1 and 2 (`tolerance_rule` in the JSON). Hit and Off by follow the rules at the top of `../prediction-log.md`. A pick is graded right or wrong, with its Brier score: (1 - c/100)² for a right pick at confidence c%, (c/100)² for a wrong one.

<details><summary>P1. Minimum-norm least squares over the sweep, seed 0: at which p / n is the test error highest?</summary>

**Answer: 1** (`P1.peak_p_over_n=1` at seeds 0, 1 and 2): p = n = 1,000 features. Grading: the pick is right for 1; Brier (1 - c/100)² on that pick, (c/100)² on any other.

- **The curve.** Test error at p / n = 0.1, 0.25, 0.5, 0.9, 1, 1.1, 2, 4 and 8: 0.2607,0.2353,0.2558,0.5107,0.8842,0.5233,0.2447,0.2095,0.1975. The peak, 0.884167, is close to the 0.9 of random guessing among 10 classes. The far end, p / n = 8, is the best point of the sweep: 0.1975.
- **Training error, record line.** 0.1813,0.0750,0.0097,0.0000,0.0000,0.0000,0.0000,0.0000,0.0000. The training classification error is already 0 below p = n. From p = n on, the squared training error is 0 too: every fit past the threshold interpolates.
- **The norm explains it.** log10 of the norm of B: 0.1606,0.3064,0.5357,1.0253,2.7104,1.0521,0.5495,0.3093,0.1245. It peaks at p = n with the error, the notes' Figure 8.12 middle panel. At p = n the feature matrix is square, and the smallest singular value of a square random matrix sits near 0. For an n x p random matrix the smallest one scales like the gap between the square roots of n and p (Marchenko and Pastur), which vanishes at p = n. The minimum-norm fit divides by it, so one nearly arbitrary direction gets a huge weight and dominates every prediction on new images. Away from p = n on either side that gap grows, the norm falls, and the error with it.
- **Why the second descent.** Past the threshold, many exact fits exist and the minimum-norm one spreads the weight over many features, which acts as an implicit regularizer (notes §9.2).

</details>

<details><summary>P2. Ridge 0.1: the peak's height against the minimum-norm sweep's (`P2.peak_change_points`), direction and size</summary>

**Answer: down, -43.0167** points, from 0.884167 to 0.454. Tolerance 1.75. Seeds 1 and 2: -44.7667 and -43.0333. The effect is far beyond twice the spread (0.020167 in error, as a fraction).

- **The curve with ridge.** 0.2605,0.2352,0.2545,0.4180,0.4540,0.4148,0.2438,0.2092,0.1975. Far from the threshold it nearly equals the minimum-norm curve, 0.2607,0.2353,0.2558,0.5107,0.8842,0.5233,0.2447,0.2095,0.1975: there every squared singular value is far above 0.1, and the ridge filter s² / (s² + 0.1) is almost 1. Near p = n the filter switches off the few near-zero directions that blew up the norm: log10 of the norm, minimum-norm 0.1606,0.3064,0.5357,1.0253,2.7104,1.0521,0.5495,0.3093,0.1245, against ridge 0.1599,0.3045,0.5292,0.8980,0.9465,0.9058,0.5434,0.3078,0.1239: the fifth entries, at p = n, differ most.
- **Why 0.1 counts as small.** Away from p = n the two test-error curves and the two norm curves agree. So every singular value that carries the fit there has s² far above 0.1, and the filter s² / (s² + 0.1) is close to 1. Only near p = n do singular values fall to the size of the penalty.
- **Smaller, still there.** The peak stays at p = n (`change.peak_p_over_n` = 1), lower but not gone. Nakkiran et al. (2020): an optimally tuned penalty removes the peak in linear models. This fixed small one removed most of the bump above the surrounding curve.
- **Practice.** A little weight decay or early stopping is the usual guard: either one keeps a model from sitting on the threshold with an unregularized fit.

</details>

<details><summary>P3. 20% of the training labels shuffled: where is the peak, against the clean sweep in the same run?</summary>

**Answer: `same`** (`P3.peak_moves=same` at seeds 0, 1 and 2): the peak stays at p / n = 1. Grading: the pick is right for (a) `same`; Brier (1 - c/100)² on that pick, (c/100)² on any other.

- **Why it stays.** The threshold is where the feature matrix turns square and its smallest singular value nears 0. That depends on n and p only, not on the labels.
- **Everything else rose, record lines.** The shuffle changed 0.178 of the training labels (some of the 200 drew their own class back). The noisy curve: 0.2743,0.2692,0.3703,0.6977,0.8958,0.7158,0.4320,0.3390,0.3092. The neighbours of the threshold rose the most, and the far end went from 0.1975 to 0.309167 (0.110389 on average, spread 0.041333). The training error is still 0 past the threshold, 0.3177,0.1997,0.0583,0.0000,0.0000,0.0000,0.0000,0.0000,0.0000: an interpolating fit memorizes the wrong labels too. The best point of the noisy sweep, 0.269167, now sits below the threshold, not at the far end.
- **The height did not move much, and that is a ceiling.** The noisy peak, 0.895833, against the clean 0.884167: 0.00949967 on average, inside twice the spread (0.008833). The clean peak is already near chance, so a classification error cannot rise much further. Nakkiran et al. (2019) see label noise sharpen the peak in test loss, which has no ceiling. Here it shows in the neighbours and the far end instead.

</details>

<details><summary>Rebuild check</summary>

`rebuild/44_min_norm_fit.py`: the reference body (`answers/rebuild/44_min_norm_fit.py`) prints `check: PASS`; the empty stub stops at `NotImplementedError: write this from memory`. The check compares with `np.linalg.pinv(F, rtol=None)` and `np.linalg.lstsq(F, Y, rcond=None)` at 40 x 10, 40 x 40 and 40 x 120, with scikit-learn's `Ridge(fit_intercept=False, solver="svd")` at ridge 0.1 and 10, and with pinv on a matrix with three copied columns, where the minimum-norm fit must split each weight evenly between copies. The check passes `rtol=None` to `pinv`, which selects the cutoff max(n, p) x machine epsilon x the largest singular value: the convention `lstsq(rcond=None)` uses and the one the docstring states. `pinv(F)` with neither argument keeps numpy's legacy relative cutoff of 1e-15. After review, the check also builds two matrices with one singular value at 3 x the cutoff and one at 0.3 x it, and the fixture itself asserts that `lstsq` drops exactly one and that the legacy `pinv` keeps it. A body using 1e-15, machine epsilon, 1e-10 or 0 as its cutoff fails; the lab's start-up check does the same.

</details>

<details><summary>Card drafts</summary>

| ID | Card | Key | Must mention |
|---|---|---|---|
| 44-M | Why does the test error of minimum-norm least squares spike when the number of random features equals the number of training points, and why does a small ridge penalty fix most of it? | At p = n the feature matrix is square and its smallest singular value is near 0; the minimum-norm fit divides by it, so one arbitrary direction gets a huge weight (the norm peaks with the error). Ridge's filter s² / (s² + λ) switches off exactly those directions | smallest singular value near 0; dividing by s; ridge filter |
| 44-N | Random ReLU features on 1,000 Fashion-MNIST images: the test error at the peak with minimum norm, and with ridge 0.1? | 0.884167 at p = n, near the 0.9 of guessing; 0.454 with ridge 0.1, still at p = n; the far end p = 8n reached 0.1975 | both heights; the location p = n |
| 44-T | Your team's model has about as many parameters as labelled rows and does worse offline than a model half its size. Which two cheap experiments tell an interpolation peak from a bad model class? | Sweep the size well past the number of rows (a peak falls again), and add a small penalty or stop early at the same size (a peak shrinks). Changing n moves an interpolation peak, a bad model class does not move | a size sweep; a small penalty; the peak tracks n |

</details>

<details><summary>Build notes</summary>

- **Metric.** In prototyping, the test MSE at p = n ranged over three orders of magnitude between feature draws (one draw near 160, another near 300,000), because it goes as 1 / s_min². Classification error is bounded and stable, so P1 to P3 use it, and the norm line shows the mechanism.
- **P3's form.** The task suggested the peak's height under label noise. At p = n the clean error is already near chance (0.884167 at seed 0), so noise moved the peak by 0.00949967 on average, inside twice the seed spread: a ceiling, not a mechanism. P3 asks where the peak sits instead, which is robust (the neighbours at 0.9 and 1.1 stay well below it in both sweeps), and the record lines carry the height and the rise elsewhere. The height result is reported above as a null.
- **Size.** n = 1,000 training images (the notes' figure uses 500), p up to 8,000, 2,000 test images, 3 feature draws per seed. Ridge 0.1 was chosen between 0.01 (the peak at about 0.62 in prototyping) and 1.0 (about 0.28, a nearly flat curve), so a visible but smaller peak remains.
- **Direct claims kept out of the README:** after review it no longer links interpolation, small singular values and the ridge filter, and the lab file no longer says why 0.1 is small (see the P2 block). The claims: the test error peaks at p = n; a small ridge penalty cut the peak from 0.884167 to 0.454 while leaving the rest of the curve; label noise does not move the peak.
- **Effects.** Ridge minus minimum-norm peak -0.436056 (as a fraction) against twice 0.020167: ok. Noisy minus clean far end 0.110389: ok, record only. Noisy minus clean peak height: a null, as explained in P3.
- **Timing.** Seed-0 wall time 32 s for the three modes, loaded by other builders; `--change` and `--break` each run two sweeps.
- No precomputed steps.

</details>
