# 43. Gaussian mixtures, EM and PCA: reference answers

> Spoilers. Open one `<details>` block at a time, only after that step's row exists in `../prediction-log.md` and the learner pasted their own RESULT lines (`../CLAUDE.md` §2).

**HW:** `HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`
**Reference:** `answers/43_gmm_em_and_pca_ref.py`, run from `m8-classical-models/` with `PYTHONHASHSEED=0`. Level C: the reference holds the TODO body; `--check` passes on it.
**Seeds and runs:** light lane, seeds 0, 1 and 2 for every step: 9 measured runs. Every RESULT line by seed is in `43-gmm-em-and-pca.json`; the raw seed-0 output is in `43-gmm-em-and-pca.out`. Seed-0 wall time: baseline 1 s, change 2 s, break 2 s, 5 s in all, on a Mac shared with other builders, so the timings are loaded.
**Tolerance:** a value's tolerance is its seed spread, max minus min over seeds 0, 1 and 2 (`tolerance_rule` in the JSON). Hit and Off by follow the rules at the top of `../prediction-log.md`. A pick is graded right or wrong, with its Brier score: (1 - c/100)² for a right pick at confidence c%, (c/100)² for a wrong one.

<details><summary>P1. The ARI of k-means against the true blobs, seed 0</summary>

**Answer: 0.221789**, tolerance 0.032774. Seeds 1 and 2: 0.233415 and 0.254563.

- **Why so low.** k-means splits the plane between two centres along the perpendicular bisector. The shear turns each blob into a long ellipse, all tilted the same way, and the 700-point blob is the longest. Squared distance treats every direction alike, so the cheapest split cuts the long ellipses across their length and merges pieces of neighbouring blobs. `n_init = 10` does not help: in the build, the true blobs had a higher distortion than k-means' split at all three seeds, so the bad split is what k-means' objective prefers, not an unlucky start.
- **PCA, record lines.** Centred, the first component carries 0.950182 of the sum of squares: the sheared cloud as a whole is long and thin. Uncentred, the "first component" carries 0.994863, and it lies 0.0144303 degrees from the mean point (40, 25) and 87.0537 degrees from the centred direction. Without centring, SVD finds where the data sit, not how they spread: Lecture 10's "if you don't center, it will go wrong". scikit-learn's `PCA` matches the centred share to 6.72795e-14.

</details>

<details><summary>P2. EM with full covariances from the k-means start: its ARI against k-means' (`P2.ari_change`), direction and size</summary>

**Answer: up, by 0.778211**, from 0.221789 to 1: a perfect recovery. Tolerance 0.032774. Seeds 1 and 2: 0.766585 and 0.745437, with EM at 1 and 1. The effect 0.763411 is far beyond twice the spread (0.032774).

- **Why.** Each component gets its own covariance, so it can tilt and stretch to fit one ellipse. Responsibilities are soft, so points on the wrong side of k-means' bisectors can move, a little per iteration, to the component whose shape explains them.
- **The climb, record lines.** 21 iterations at seed 0 (14 and 14 at seeds 1 and 2). The mean log-likelihood per point over the first 10 iterations: -2.9533,-2.9272,-2.9188,-2.9145,-2.9114,-2.9086,-2.9050,-2.8994,-2.8877,-2.8556. It creeps at first, the k-means split being a near-plateau, then climbs fast once the components start to align with the ellipses, and ends at -2.25118. It never fell: `change.loglik_decreases` = 0. The fitted weights 0.583,0.292,0.125 are the true shares 700, 350 and 150 out of 1,200. scikit-learn's `GaussianMixture` gets 1.
- **Local, still.** On an earlier prototype geometry (two parallel stretched clusters close together), EM from the k-means start stayed in k-means' split at 1 of 6 seeds. A good start helps; it is not a guarantee.

</details>

<details><summary>P3. All three components started at the mean and covariance of all points, equal weights: pick one</summary>

**Answer: `identical`** (`P3.outcome=identical` at seeds 0, 1 and 2). Grading: the pick is right for (b) `identical`; Brier (1 - c/100)² on that pick, (c/100)² on any other.

- **What happened.** EM stopped after 2 iterations with the largest distance between two means at 0, ARI 0 (every point in component 0), and a final log-likelihood of -3.78244, exactly that of one Gaussian fit to all the points (-3.78244). The k-means start in the same run reached 1.
- **Why.** Identical components give every point identical responsibilities, 1/3 each. The M-step then computes the same weighted mean and covariance for all three, so they stay identical, bit for bit, forever: a symmetric start is a fixed point of EM. This start is also the one-Gaussian maximum-likelihood fit, so the first M-step returns it unchanged and the stop rule fires on the second iteration. It is not a maximum. In the build, nudging one mean by 1e-12 let the components separate within about a hundred iterations, but EM then settled on a different split with a much lower ARI than the k-means start: a tiny asymmetry escapes the fixed point, it does not guarantee a good answer.
- **The same trap elsewhere.** Hidden units of a neural net that start with equal weights get equal gradients and stay equal, which is why lab 36's inits are random draws, never constants. The cure is the same, break the symmetry: a k-means start, random responsibilities (scikit-learn's `init_params="random"`), several restarts, and a check of the final log-likelihood against a one-component fit.

</details>

<details><summary>Rebuild check</summary>

`rebuild/43_em_step.py`: the reference body (`answers/rebuild/43_em_step.py`) prints `check: PASS`; the empty stub stops at `NotImplementedError: write this from memory`. The check compares one iteration with `GaussianMixture(max_iter=1)` from the same parameters in 2-D (k = 3), 4-D (k = 2, floor 0.05) and 3-D (k = 4), including the log-likelihood (`lower_bound_`) and that each row of resp sums to 1, then runs 30 iterations with no floor and requires the log-likelihood never to fall. With a floor of 0.05 the reference itself saw a small fall, which is why the monotone test uses floor 0. The lab's `--check` catches covariances around the old means, a missing floor, a sum instead of a mean log-likelihood and stale weights.

</details>

<details><summary>Card drafts</summary>

| ID | Card | Key | Must mention |
|---|---|---|---|
| 43-M | Why does EM never lower the log-likelihood, and how can it still end at a bad answer? | Jensen gives a lower bound (the ELBO) that the E-step makes tight; the M-step maximizes the bound, so the likelihood cannot fall. It climbs to a local optimum, or sits at a fixed point such as identical components (lab 43's break) | tight lower bound; M-step maximizes it; local optima or symmetric fixed points |
| 43-N | Three sheared Gaussian blobs: what ARI did k-means reach, and EM with full covariances from the k-means start? | k-means 0.221789, EM 1, the fitted weights equal to the true shares (0.583,0.292,0.125) | both ARIs; why k-means cuts stretched clusters |
| 43-D | A Gaussian mixture in production returns three components with the same mean and puts every customer in segment 0. What do you check first? | The initialization: the components started with identical parameters, a fixed point of EM. Use a k-means or random-responsibility start and restarts; compare the log-likelihood with a one-Gaussian fit, which it will equal | identical start; symmetry fixed point; restarts or k-means init |

</details>

<details><summary>Build notes</summary>

- **Geometry.** Three geometries were tried over 6 to 10 seeds. Two parallel stretched clusters: k-means ARI about 0.2, but EM from the k-means start stuck at 1 of 6 seeds. A mixed set (one long, one big round, one small): EM reached about 0.9, limited by overlap. The shear of scikit-learn's "Demonstration of k-means assumptions" with unequal sizes (700, 350, 150) and spreads (1.2, 0.8, 0.5): k-means low at every seed, and EM at ARI 1 at 10 of 10 seeds. The lab uses the last.
- **Offset.** The points sit near (40, 25), so the uncentred PCA record lines have something to show. The offset changes nothing for k-means or EM.
- **One-iteration check.** `GaussianMixture` with `weights_init`, `means_init`, `precisions_init`, `max_iter=1` and `tol=0` matches one hand-written EM iteration to about 1e-15, and its `lower_bound_` after one iteration is the mean log-likelihood at the starting parameters.
- **Direct claims kept out of the README:** k-means failed on the stretched blobs while full-covariance EM recovered them exactly; a symmetric start stayed symmetric.
- **Effects.** EM minus k-means ARI 0.763411 against twice 0.032774: ok. Uncentred minus centred PC1 share 0.0455577: ok. The break's final log-likelihood minus the one-Gaussian one: 0, an exact null, as the symmetry argument says.
- **Timing.** Seed-0 wall time 5 s for the three modes, loaded by other builders.
- No precomputed steps.

</details>
