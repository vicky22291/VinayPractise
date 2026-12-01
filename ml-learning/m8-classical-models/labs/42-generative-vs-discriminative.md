# 42. Generative vs discriminative: Naive Bayes against logistic regression

> Goal: after this I can write multinomial Naive Bayes with Laplace smoothing in log space in about 6 lines, match scikit-learn's `MultinomialNB` on a fixture, and measure how its accuracy gap to logistic regression depends on the number of training documents, from 100 posts to 1,168. (No result values anywhere in this file.)

**Level:** C (see `ml-learning/CLAUDE.md`). **Output style:** Learning
**Concept link:** [`../README.md#generative-vs-discriminative`](../README.md#generative-vs-discriminative) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 5 ([video](https://www.youtube.com/watch?v=zRdE8A4UZes)): generative against discriminative models from 3:51, the GDA (Gaussian discriminant analysis) model from 24:15, "GDA implies logistic regression" from 59:44, the usual trade-off, stronger assumptions and more data efficient against weaker assumptions and more robust, from 1:04:39, Naive Bayes for a spam filter from 1:12:42, Laplace smoothing from 1:20:02. The CS229 notes (Ma and Ng), chapter 4: §4.1.3 "Discussion: GDA and logistic regression", §4.2 "Naive bayes", §4.2.1 "Laplace smoothing" and §4.2.2 "Event models for text classification" ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Ng and Jordan 2001, "On Discriminative vs. Generative Classifiers: A comparison of logistic regression and naive Bayes", NeurIPS 14. Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** 20 Newsgroups, the "bydate" split from Jason Rennie's page (http://qwone.com/~jason/20Newsgroups/): 18,846 posts in 20 groups, a 14.5 MB tar.gz that unpacks to about 98 MB, the same archive scikit-learn's `fetch_20newsgroups` downloads; no licence is stated. This lab uses two groups, `comp.sys.ibm.pc.hardware` and `comp.sys.mac.hardware`: 1,168 training and 777 test posts. The GDA record lines use synthetic 2-D data built at run time. Saved in `~/ml-data/20newsgroups`.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x under 1 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (14.5 MB into `~/ml-data/20newsgroups`, unpacked to about 98 MB), then `--smoke`, which passes with the TODO still open.
**Interview question:** You have 50 labelled examples of a new spam campaign today and will have thousands in a month. Naive Bayes or logistic regression today, and when do you switch?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/rules-engine-and-attack-response.md`](../../../hld/payments-risk-decisioning/deep-dives/rules-engine-and-attack-response.md#1-rules-and-the-model-do-different-jobs), §1 "Rules and the model do different jobs" (the "A new attack pattern tonight" row)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none (you write the `nb_fit()` and `nb_joint_log()` bodies, and `--check` grades them)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level C: predict first. You write the `TODO(human)` in section 3, before the baseline runs.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. Two newsgroups from the bydate split: `comp.sys.ibm.pc.hardware` (class 0) and `comp.sys.mac.hardware` (class 1), 1,168 training posts and 777 test posts, with each post's header cut (everything before its first blank line). Features are word counts from scikit-learn's `CountVectorizer` with its defaults, fit on the training posts of each run, so the vocabulary holds only words those posts contain. Naive Bayes is your multinomial model with Laplace smoothing α = 1; a tie between the two classes goes to class 0. Logistic regression is scikit-learn's `LogisticRegression` with C = 10,000, a negligible L2 penalty, close to the plain maximum likelihood of the CS229 notes. Accuracy is the share of the 777 test posts classified right. The gap is Naive Bayes accuracy minus logistic regression accuracy, in points (one point is 0.01), negative when logistic regression is ahead.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | 50 training posts per class drawn at random (100 in all), both models fit and scored on the 777 test posts; 60 draws at seed 0. The mean gap, in points | num | | |
| P2 | Every training post, 1,168 in all, one fit each (`P2.gap_points`). The gap in points: its sign is the direction (Naive Bayes ahead or behind), its size the size | dir | | |
| P3 | Every training post, Naive Bayes with α = 0, no smoothing. Its test accuracy against α = 1 in the same run. Pick one, with a confidence: (a) `crash`: fitting or scoring raises; (b) `falls`: accuracy drops by more than 1 point; (c) `within_1_point`: within 1 point either way; (d) `rises`: accuracy goes up by more than 1 point. The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m8-classical-models    # from ml-learning/, where sessions start
$ python scripts/42_generative_vs_discriminative.py --download
$ python scripts/42_generative_vs_discriminative.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: 100 labelled posts is the small-data regime where the choice of model family matters most. Averaging 60 random draws keeps one lucky draw from deciding the answer.

First the TODO: write the bodies of `nb_fit()` and `nb_joint_log()` in `scripts/42_generative_vs_discriminative.py` (marked `TODO(human)`; their docstrings are the spec). The AI may give hints, or a draft explained line by line that you type. Then run `python scripts/42_generative_vs_discriminative.py --check` until it prints `check: PASS`. It fits a 20-row fixture of word counts (12 posts of class 0, 8 of class 1, 12 words) with your functions and with scikit-learn's `MultinomialNB`, at α = 1, 0.5 and 0. It compares the log priors, the log likelihoods, and the joint log-likelihoods of the 20 rows and of 5 new rows. A failure names the function, α and what differs, never the values. Every measured mode scores Naive Bayes with your functions.

```
$ python scripts/42_generative_vs_discriminative.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: every training post, 1,168 in all, instead of 50 per class. Both models, the features and the test set stay the same. P2 is logged above.

Why: Ng and Jordan (2001) compared the two families by how fast each approaches its best accuracy as the training set grows. This step puts a second size next to P1's.

Record only, after the P2 lines. `--change` measures the gap at 10 and at 200 posts per class (20 draws each). Then GDA against logistic regression on synthetic 2-D data: two Gaussian classes with one shared covariance, then the same classes with 20% of class 1 moved further out on its own side of the boundary. GDA is scikit-learn's `LinearDiscriminantAnalysis`, the same logistic regression as above. Each case runs at 5 examples per class (200 draws) and at 2,000 per class (5 draws), scored on 10,000 synthetic test points per class. No prediction rides on these lines.

```
$ python scripts/42_generative_vs_discriminative.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: Naive Bayes with α = 0 on every training post. P3 is logged above.

Why: smoothing is one constant in a config. Setting it to 0, "plain maximum likelihood, no fudge factor", is an easy slip.

The run fits α = 1 and α = 0 on the same counts. After the P3 lines it prints, over the 777 test posts, the share whose joint log-likelihood is -inf for both classes, the share with -inf for one class, the number of NaN scores and the share of class 0 in the test set.

```
$ python scripts/42_generative_vs_discriminative.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/42_naive_bayes.py` and write `nb_fit()` and `nb_joint_log()` from memory, about 6 lines, for any number of classes. Run `python rebuild/42_naive_bayes.py`. Its `check()` compares with scikit-learn's `MultinomialNB` on random count matrices with 2 and 3 classes and α = 1, 0.1 and 0, never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: the trade-off. In the repo link a new attack is answered by rules tonight, because the GBDT (gradient-boosted decision trees) model "needs labels that take weeks". With 50 labelled examples of the attack in hand, would you ship a small Naive Bayes score beside the rules, or wait for the GBDT retrain? Say what each choice gives up, in 2 sentences from the repo link (§1, the "A new attack pattern tonight" row). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.nb_acc` and `baseline.lr_acc`, 50 posts per class, mean of 60 draws (fraction) | | | script |
| `P1.gap_points`, Naive Bayes minus logistic regression (points) | | | script |
| `baseline.gap_sd_across_draws`, the spread of one draw's gap (points) | | | script |
| `baseline.vocab`, mean vocabulary size of a draw (words) | | | script |
| `change.nb_acc` and `change.lr_acc`, all 1,168 training posts (fraction) | | | script |
| `P2.gap_points`, all training posts (points) | | | script |
| `change.vocab` (words) | | | script |
| `change.gap_points_at_10` and `change.gap_points_at_200`, posts per class, 20 draws each (points) | | | script |
| `change.gda_minus_lr_gauss_small` and `change.gda_minus_lr_gauss_large`, synthetic Gaussian classes, 5 and 2,000 per class (points) | | | script |
| `change.gda_minus_lr_far_small` and `change.gda_minus_lr_far_large`, the same with 20% of class 1 moved further out (points) | | | script |
| `break.acc_alpha1` and `break.acc_alpha0` (fraction) | | | script |
| `P3.acc_change_points`, α = 0 minus α = 1 (points) | | | script |
| `P3.outcome`: crash, falls, within_1_point or rises | | | script |
| `break.both_classes_neg_inf`, `break.one_class_neg_inf`, `break.nan_scores` and `break.class0_share_of_test` | | | script |
