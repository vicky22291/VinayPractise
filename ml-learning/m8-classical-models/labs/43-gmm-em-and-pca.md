# 43. Gaussian mixtures, EM and PCA

> Goal: after this I can write one EM (expectation-maximization) iteration for a full-covariance Gaussian mixture in about 8 lines, match scikit-learn's `GaussianMixture` step for step, and compare its clusters with k-means' on 1,200 synthetic points by the adjusted Rand index. (No result values anywhere in this file.)

**Level:** C (see `ml-learning/CLAUDE.md`). **Output style:** Learning
**Concept link:** [`../README.md#gaussian-mixtures-em-and-pca`](../README.md#gaussian-mixtures-em-and-pca) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026: Lecture 9 ([video](https://www.youtube.com/watch?v=bSmIGBCoffA)), k-means from 6:27, why the start matters and k-means++ from 18:16, "k-means will return something, but it won't be meaningful" at 23:07, the Gaussian mixture from 29:51, latent variables from 42:39, the E-step and the M-step from 50:09; Lecture 10 ([video](https://www.youtube.com/watch?v=sUS-eTa0l6s)), EM as a lower bound through Jensen's inequality from 4:26, why the likelihood never falls from 18:18, EM for the Gaussian mixture from 37:48, PCA (principal component analysis) from 48:55, centring from 51:37, the direction of maximum variance from 1:02:02. The CS229 notes (Ma and Ng), chapter 10 "Clustering and the k-means algorithm", chapter 11, §11.1 "EM for mixture of Gaussians", and chapter 12 "Principal components analysis" ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Synthetic: three round 2-D Gaussian blobs of 700, 350 and 150 points, stretched by one shared linear map (a shear like the one in scikit-learn's "Demonstration of k-means assumptions" example) and moved to around (40, 25). Built at run time from the constants at the top of the script; `--seed` changes the draw. Nothing to download, no licence.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x under 1 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (it only says there is nothing to fetch), then `--smoke`, which passes with the TODO still open. Lab 18 first: it ran k-means and its scaling and outlier traps.
**Interview question:** Your k-means customer segments do not match what the business sees. When do you switch to a Gaussian mixture, and how do you know EM found a good answer?
**Repo link:** [`hld/news-aggregator/deep-dives/dedup-and-story-clustering.md`](../../../hld/news-aggregator/deep-dives/dedup-and-story-clustering.md#8-level-5-story-clustering), §8 "Level 5: story clustering" (the "Entity blocking" and "Splits are a repair job" bullets)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none (you write the `em_step()` body, and `--check` grades it)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level C: predict first. You write the `TODO(human)` in section 3, before the baseline runs.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same synthetic data. Three Gaussian blobs in 2-D: 700, 350 and 150 points (1,200 in all), with stds 1.2, 0.8 and 0.5, centred at (-6, -2), (0, 4) and (3, -4). Every point is then multiplied by the matrix [[0.6, -0.6], [-0.4, 0.8]], which stretches each blob into a tilted ellipse, and moved by (40, 25). Each point keeps the label of its blob. `--seed` changes the draw of the points and k-means' starts. k-means is scikit-learn's `KMeans` with k = 3 and `n_init` = 10. EM fits three Gaussians with full covariance matrices, adds 1e-6 to each covariance's diagonal in every M-step, and stops when the mean log-likelihood per point rises by less than 1e-8 in one iteration (at most 1,000 iterations). A point's cluster is the component with the largest responsibility; ties go to component 0. The ARI (adjusted Rand index) compares a clustering with the true blobs: 1 is a perfect match up to renaming the clusters, and about 0 is what random labels score.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | The ARI of k-means against the true blobs, seed 0 | num | | |
| P2 | EM from the k-means start: each k-means cluster's share of the points, mean and covariance are the starting weights, means and covariances. Its ARI against k-means' ARI at the same seed (`P2.ari_change`, EM minus k-means): direction and size | dir | | |
| P3 | EM with all three components started at the same place: the mean of all 1,200 points, their covariance, and weights of 1/3 each. Pick one, with a confidence: (a) `error`: EM raises, or ends with NaN or infinite values; (b) `identical`: the three components end with the same mean (the largest distance between two means is below 1e-9 x the std of the points); (c) `recovers`: they separate, and the ARI ends within 0.05 of the k-means-start EM's ARI in the same run, either way; (d) `other_split`: they separate, and the ARI ends more than 0.05 away from it, either way. The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m8-classical-models    # from ml-learning/, where sessions start
$ python scripts/43_gmm_em_and_pca.py --download
$ python scripts/43_gmm_em_and_pca.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: k-means is the clustering everyone runs first (lab 18). Its ARI is the yardstick the mixture is compared with.

First the TODO: write the body of `em_step()` in `scripts/43_gmm_em_and_pca.py` (marked `TODO(human)`; its docstring is the spec, and `log_gaussian()` above it is given). The AI may give hints, or a draft explained line by line that you type. Then run `python scripts/43_gmm_em_and_pca.py --check` until it prints `check: PASS`. It uses two fixtures: 20 rows in 2-D with k = 3 and floor 1e-6, and 20 rows in 3-D with k = 2 and floor 0.01. For each it runs your `em_step()` and one iteration of scikit-learn's `GaussianMixture` from the same starting parameters. It compares the new weights, means and covariances, the responsibilities and the log-likelihood. A failure names the fixture and what differs, never the values. `--change` and `--break` run EM with your `em_step()`.

Record only: after the P1 line, `--baseline` runs PCA by SVD (singular value decomposition) on the same points. It prints the share of the total sum of squares on the first component, once with the points centred and once on the raw coordinates. It also prints the angle between those two first directions, the angle between the uncentred first direction and the mean point, and a check against scikit-learn's `PCA`.

```
$ python scripts/43_gmm_em_and_pca.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: EM with full covariances, started from k-means' clusters, instead of k-means' own labels. The points and k-means' run stay the same. P2 is logged above.

Why: k-means gives every point to the nearest centre, so each cluster is the set of points closer to one centre than to the others. A mixture gives every component its own shape and size and every point a soft share in each.

Record only, after the P2 lines: the number of EM iterations, the mean log-likelihood of the first 10 iterations and the last, how many iterations lowered it, the fitted weights, and the ARI of scikit-learn's own `GaussianMixture` (k-means start, the same stop rule).

```
$ python scripts/43_gmm_em_and_pca.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: all three components start at the same place, the mean and covariance of all 1,200 points, with equal weights. P3 is logged above.

Why: "start every component at the overall mean" looks like a neutral start with no bias toward any cluster, and it is an easy default to write.

The run first repeats the k-means-start EM, for the comparison the pick uses. After the P3 line it prints the iterations, the largest distance between two component means, the ARI and the final log-likelihood, next to the log-likelihood of one Gaussian fit to all the points, as a yardstick.

```
$ python scripts/43_gmm_em_and_pca.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/43_em_step.py` and write `em_step()` from memory, about 8 lines (`log_gaussian()` is given). Run `python rebuild/43_em_step.py`. Its `check()` compares one iteration with scikit-learn's `GaussianMixture` in 2-D, 3-D and 4-D, then checks that 30 iterations with no floor never lower the log-likelihood. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: what pages at 3 am. The repo link's story clusterer gives each article to the nearest frozen centroid, by cosine: a hard, nearest-centre assignment, as k-means makes. When a story's members spread out along one direction, which alarm in the repo link fires, at what threshold, and what does the repair job then do? Answered in 2 sentences from the repo link (§8, the "Splits are a repair job" bullet). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `P1.kmeans_ari` | | | script |
| `baseline.pc1_share_centered` and `baseline.pc1_share_uncentered`, the first component's share of the sum of squares (fraction) | | | script |
| `baseline.pc1_angle_centered_vs_uncentered` and `baseline.pc1_uncentered_angle_to_mean` (degrees) | | | script |
| `baseline.pc1_vs_sklearn_pca`, the gap to scikit-learn's explained variance ratio | | | script |
| `P2.em_ari` and `P2.ari_change`, EM minus k-means at the same seed | | | script |
| `change.em_iterations` | | | script |
| `change.loglik_first_10` and `change.loglik_final`, mean log-likelihood per point (nats) | | | script |
| `change.loglik_decreases`, iterations that lowered it | | | script |
| `change.weights`, the fitted weights, largest first | | | script |
| `change.sklearn_gmm_ari`, scikit-learn's `GaussianMixture` | | | script |
| `break.kmeans_start_em_ari`, the comparison P3 uses | | | script |
| `break.em_iterations`, `break.max_mean_distance` and `break.ari` | | | script |
| `break.loglik_final` and `break.one_gaussian_loglik` (nats) | | | script |
| `P3.outcome`: error, identical, recovers or other_split | | | script |
