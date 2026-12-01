# 42. Generative vs discriminative: reference answers

> Spoilers. Open one `<details>` block at a time, only after that step's row exists in `../prediction-log.md` and the learner pasted their own RESULT lines (`../CLAUDE.md` §2).

**HW:** `HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=cpu`
**Reference:** `answers/42_generative_vs_discriminative_ref.py`, run from `m8-classical-models/` with `PYTHONHASHSEED=0`. Level C: the reference holds the TODO bodies; `--check` passes on it.
**Seeds and runs:** light lane, seeds 0, 1 and 2 for every step: 9 measured runs. Every RESULT line by seed is in `42-generative-vs-discriminative.json`; the raw seed-0 output is in `42-generative-vs-discriminative.out`. Seed-0 wall time: baseline 18 s, change 13 s, break 7 s, 38 s in all, on a Mac shared with other builders, so the timings are loaded.
**Tolerance:** a value's tolerance is its seed spread, max minus min over seeds 0, 1 and 2 (`tolerance_rule` in the JSON). Hit and Off by follow the rules at the top of `../prediction-log.md`. A pick is graded right or wrong, with its Brier score: (1 - c/100)² for a right pick at confidence c%, (c/100)² for a wrong one.

<details><summary>P1. 50 training posts per class, 60 draws at seed 0: the mean gap, Naive Bayes minus logistic regression accuracy, in points</summary>

**Answer: 7.26298** points (Naive Bayes ahead), tolerance 0.4526. Seeds 1 and 2: 7.02917 and 7.48177.

- **The two accuracies.** Naive Bayes 0.755127, logistic regression 0.682497, means over 60 draws. One draw's gap has a std of 3.28731 points, which is why the lab averages 60.
- **Why Naive Bayes is ahead with 100 posts.** A draw's vocabulary holds about 3726.75 words. Logistic regression must fit that many weights to 100 posts. With almost no penalty and far more words than posts, many weight vectors separate the training posts perfectly, and the one lbfgs stops at depends on tiny details: high variance. Naive Bayes estimates each word's weight on its own, from counts pooled over every post of a class, with one pseudo-count of prior. Its independence assumption is wrong for text, but it is a strong constraint, and with 100 posts the constraint is worth more than the flexibility.
- **Ng and Jordan (2001).** Naive Bayes approaches its asymptotic error with on the order of log d examples, logistic regression needs on the order of d (d = number of features). That is the generative model's speed advantage, measured here.

</details>

<details><summary>P2. Every training post (1,168): the gap, Naive Bayes minus logistic regression, in points (`P2.gap_points`)</summary>

**Answer: 1.6731** points, still with Naive Bayes ahead, at every seed: tolerance 0. With every post there is nothing to draw: the vocabulary, Naive Bayes and lbfgs are deterministic. Against P1 the gap moved by -5.58487 points, against twice the larger spread (0.4526): a real change.

- **The learning curve, record lines.** Gap at 10 posts per class 4.85199, at 50 per class (P1) 7.26298, at 200 per class 4.38867, at all 1,168 1.6731. Naive Bayes rose from 0.755127 to 0.879022, logistic regression from 0.682497 to 0.862291. The discriminative model gained more with data, so the gap closed. With 16284 words and 1,168 posts it is still in the regime of more features than examples.
- **No crossing on this pair.** Ng and Jordan's second claim, that logistic regression's asymptotic error is lower, needs either many more examples than features or a dataset where the independence assumption costs more. Here the curves had not crossed by 1,168 posts. The taught effect, a gap that shrinks as data grows, is real; a crossover is not shown, and the learner should not be told it was.
- **GDA against logistic regression, record lines, synthetic 2-D.** Gaussian classes with a shared covariance: GDA ahead by 1.34228 points at 5 per class (spread 0.19476), and 0.008 at 2,000 per class, a tie (spread 0.017), because both are then the right model. With 20% of class 1 moved further out on its own side, GDA falls behind: GDA minus logistic regression is -5.2967 points at 5 per class and -4.755 at 2,000. The moved points drag class 1's mean and inflate the pooled covariance, which shifts GDA's boundary. Logistic regression gives points far on the correct side a gradient p - y near 0, so they barely move it. That is the notes' §4.1.3 trade-off: GDA is more data efficient when its assumptions hold, and more data does not cure it when they do not.

</details>

<details><summary>P3. Every training post, Naive Bayes with α = 0: test accuracy against α = 1, pick one</summary>

**Answer: `falls`** (`P3.outcome=falls` at seeds 0, 1 and 2). Accuracy went from 0.879022 to 0.60103, a change of -27.7992 points. Grading: the pick is right for (b) `falls`; Brier (1 - c/100)² on that pick, (c/100)² on any other.

- **Why no crash.** `np.log(0)` returns -inf with a warning, not an error. The sparse product X @ log φᵀ multiplies only the counts a post has, so no 0 x (-inf) appears: 0 NaN scores.
- **Why it falls.** The vocabulary comes from the training posts, so every word was seen in at least one class, but most words were seen in only one. With α = 0, a word seen only in mac posts has log φ = -inf for the ibm class. 0.724582 of the test posts contain at least one word unseen in each class: both scores are -inf, a tie, and numpy's argmax gives class 0. A further 0.247104 are decided by a single unseen word, whatever the rest of the post says. The tied posts score about the class-0 share of the test set, 0.504505.
- **The lesson.** One zero probability vetoes everything else in a product. Laplace smoothing is a prior, not a fudge: it keeps every word's probability above 0. The notes (§4.2.1) show the same 0/0 for one unseen word ("neurips").
- **A dense variant.** With a dense count matrix, 0 x (-inf) = NaN for every word a post lacks. numpy's argmax returns the first NaN's index, class 0 again, so it falls too, silently.

</details>

<details><summary>Rebuild check</summary>

`rebuild/42_naive_bayes.py`: the reference body (`answers/rebuild/42_naive_bayes.py`) prints `check: PASS`; the empty stub stops at `NotImplementedError: write this from memory`. The check fits `MultinomialNB(force_alpha=True)` on three random sparse count matrices (2 and 3 classes, 15 to 200 words) at α = 1, 0.1 and 0, and compares the log priors, the log likelihoods and the joint log-likelihoods of 10 new rows, with no NaN allowed. The lab's own `--check` catches a dense product (NaN), a uniform prior, a missing α·V in the denominator and a missing prior term.

</details>

<details><summary>Card drafts</summary>

| ID | Card | Key | Must mention |
|---|---|---|---|
| 42-M | Why does multinomial Naive Bayes on text need Laplace smoothing, and what does α = 0 do to a test document? | A word never seen with class c gets probability 0, log -inf, so any document containing it scores -inf for c; a document with unseen words for both classes ties at -inf. Smoothing adds α per word and α·V to the denominator, so no probability is 0. Lab 42: accuracy 0.879022 to 0.60103 | zero probability vetoes the product; -inf ties; α and α·V |
| 42-N | IBM against Mac hardware posts: how far ahead of logistic regression was Naive Bayes with 50 training posts per class, and with all 1,168? | 7.26298 points at 50 per class (mean of 60 draws), 1.6731 with all posts: the gap shrank but did not cross | both gaps; shrinking with data |
| 42-T | A fraud team has 40 labelled examples of a new attack and will have thousands in two months. Which model family do you fit first, which assumption are you betting on, and what tells you when to switch? | A generative or strongly constrained model first (Naive Bayes style, or rules), betting on its independence or class-shape assumptions; switch to the discriminative model (the GBDT) when a learning curve on held-out data shows it ahead; Ng and Jordan's two regimes | small-data generative choice; the assumption; a learning curve to decide |

</details>

<details><summary>Build notes</summary>

- **Data source.** scikit-learn's `fetch_20newsgroups` downloads from figshare, which answered HTTP 403 to scripted downloads on 2026-12-01. The lab fetches the same archive from Jason Rennie's page with `labkit.fetch`; its SHA-256 matched scikit-learn's recorded checksum (8f1b2514...). Headers are cut as scikit-learn's `remove=("headers",)` does: everything before the first blank line. Footers and quotes stay.
- **Pair choice.** Prototyping tried five pairs. `comp.sys.ibm.pc.hardware` against `comp.sys.mac.hardware` showed the largest shrink of the gap with data. No pair showed logistic regression ahead at full size with count features and the same features for both models.
- **Vocabulary per draw.** A vocabulary fit on all 1,168 posts made small-sample Naive Bayes nearly useless: thousands of words unseen in a 100-post draw each added a class-dependent smoothing term, biasing every test post toward the class with fewer training tokens. Fitting the vocabulary on each draw's own posts removes that and matches how one would build it with only those posts.
- **P1 size.** The task suggested 20 posts per class. At 20 the seed spread over 60 draws was about 1.3 points in prototyping, a third of the effect to clear twice over. At 50 the reference spread is 0.4526. The lab uses 50, so the effect stands well clear of twice the spread.
- **Penalty.** Ng and Jordan compare plain maximum-likelihood fits, so logistic regression uses C = 10,000. In prototyping, C = 1 gave nearly the same gaps on text but turned GDA's small-sample lead into a deficit in 2-D and 10-D (a strong penalty is itself a small-sample prior). With C = 10,000 in 10-D, GDA's full covariance still lost at 5 per class: it estimates d(d + 1)/2 covariance entries. The record lines use 2-D for that reason.
- **Direct claims kept out of the README:** Naive Bayes led logistic regression at 100 posts and still led, by less, at 1,168; GDA led at 5 per class on Gaussian data, tied at 2,000, and trailed when the Gaussian assumption broke.
- **Effects.** `P2.gap_points` minus `P1.gap_points` -5.58487 against twice 0.4526: ok. `P3.acc_change_points` -27.7992: ok. GDA small Gaussian 1.31939 (spread 0.19476): ok, record only. GDA large Gaussian: a null, as designed. Far-side lines: ok.
- **Timing.** Seed-0 wall time 38 s for the three modes, loaded by other builders.
- No precomputed steps.

</details>
