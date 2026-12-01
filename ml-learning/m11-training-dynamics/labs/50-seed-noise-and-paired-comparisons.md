# 50. Seed noise and paired comparisons

> Goal: after this I can measure the run-to-run spread of a small model's test loss over 8 seeds, show how much sharing the seeds between two arms shrinks the noise in their difference, and count how often a one-run-each comparison of 100 names the wrong winner. (No result values anywhere in this file.)

**Level:** B (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#seed-noise-and-paired-comparisons`](../README.md#seed-noise-and-paired-comparisons) (read after the lab)
**Borrowed from:** Stanford CS312 Deep Learning Alchemy (Fall 2026), Lecture 2, "Hyperparameter Tuning, Scaling Laws & Debugging" ([video](https://www.youtube.com/watch?v=tc5AVfyWkVs)): chapters "Sources of randomness in training" ([40:27](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2427s)) and "Run-to-run variance and paired tests" ([49:58](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2998s)); the quiz review "Basic Hyperparameter Tuning and Scaling Predictions" ([video](https://www.youtube.com/watch?v=GaUI0MqNx-Q)), Q1 "Run-to-run std across seeds" ([1:40](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=100s)) and Q8 "One-token perturbation and run variance" ([28:13](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=1693s)); Assignment 1, "Stochasticity", Problems 3 and 4 ([a1_basics.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a1_basics.pdf)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Fashion-MNIST (Zalando), the first 10,000 of the 60,000 training images and all 10,000 test images, 28x28 in 10 classes, 36.11 MB of parquet from [Hugging Face](https://huggingface.co/datasets/zalando-datasets/fashion_mnist), MIT licence. Shared with lab 36 in `~/ml-data/fashion_mnist`.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs: baseline 1 min, change 1, break 2 (rounded up from the reference runs; other work on the Mac adds time), at most 6 min per run. Precomputed steps: none
**Needs:** base install only (torch and scipy)
**Before the session** (from the module folder, see section 2): fetch the data with lab 36's script, `python ../m6-deep-nets-on-a-mac/scripts/36_initialization.py --download` (36.11 MB into `~/ml-data/fashion_mnist`; it lists the files and moves on if lab 36 already fetched them). There is no script yet. In section 3 you start `scripts/50_seed_noise_and_paired_comparisons.py` with `train_once()`, the AI extends it from your design, and `--smoke` runs then.
**Interview question:** A teammate's change beats the baseline by 0.3 points of accuracy on one training run. Do you ship it? What experiment would convince you, and how many runs does it cost?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md`, §5 Proving a model before it declines anyone](../../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#5-proving-a-model-before-it-declines-anyone) (the offline gate and the shadow, where both models score the same payments)
**Captured by the script:** P1 to P3 and every Record row. **Human steps:** none (you write the experiment design, the RESULT contract and `train_once()`)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level B: there is no script to read. Predict from the Terms below.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Config A trained 8 times at seed 0 (runs r + 0 to r + 7, each with its own init and batch order): the sample standard deviation (std) of the 8 final test losses, in nats | num | | |
| P2 | 48 runs of A (learning rate 0.05) and 48 of B (learning rate 0.0625) at seed 0. Paired: B's run k shares its init seed and order seed with A's run k. Unpaired: B's runs use seeds of their own. The std of (B minus A) unpaired divided by the std of (B minus A) paired, over the 48 differences of test loss | num | | |
| P3 | C (learning rate 0.0525) against A, decided from one run of each, 100 times at seed 0, unpaired. The true winner is the side favoured by the mean of 100 more paired differences on held-out seeds, runs that no scored comparison uses. The share of the 100 one-run verdicts that name the wrong winner (a tie counts as wrong), as a fraction | num | | |

Terms, fixed so your numbers compare with the reference:

- **Data.** The first 10,000 rows of the Fashion-MNIST training parquet train, and all 10,000 test rows score. Pixels are divided by 255, then standardized with one mean and one std taken over the 10,000 training images, for both sets.
- **Model.** 784 inputs, 128 ReLU (rectified linear unit) units, 10 outputs, with biases that start at 0. One `torch.Generator`, seeded with the init seed, draws `W1 = randn(784, 128) * sqrt(2 / 784)` and then `W2 = randn(128, 10) * sqrt(1 / 128)`, in that order.
- **Training.** Plain SGD (stochastic gradient descent): no momentum, no weight decay. Batch 64, 2 epochs, so 157 steps per epoch (the last batch has 16 rows) and T = 314 steps. Step t, from 0 to 313, uses the rate lr x (1 - t / 314): a linear decay toward 0, so the last step runs at lr / 314. Each epoch's order is `torch.randperm(10000)` from a second `torch.Generator`, seeded with the order seed, split into batches of 64.
- **Arms.** A: lr 0.05. B: lr 0.0625 (A x 1.25), the small change. C: lr 0.0525 (A x 1.05), the tiny change. Nothing else differs.
- **Metric.** Test loss: the mean cross-entropy over the 10,000 test images, in nats (natural log). Test accuracy in percent is recorded beside it.
- **Seeds.** At `--seed S`, r = 1000 x S. Run k of an arm uses init seed = order seed = r + offset + k. Baseline: A at offset 0, k = 0 to 7. Change: A and B (paired) at offset 0, B unpaired at offset 100, k = 0 to 47. Break: A at offset 200, C paired at offset 200, C unpaired at offset 400, a second set of A runs at offset 600 for an A/A check, and A and C paired at offset 800 for the truth, k = 0 to 99.
- **Spread.** Every std is the sample std, dividing by n - 1.
- **Record-only splits.** Init only: init seed r + k, order seed r, k = 0 to 7. Order only: init seed r, order seed r + k.
- **Truth.** The mean of C minus A over the 100 held-out pairs at offset 800. No scored verdict uses those runs, so the truth is independent of what it grades.
- **Verdict.** One run of each arm. The verdict names the arm with the lower test loss. It is wrong when it does not name the arm that the truth favours. A tie is wrong.
- **A/A gap.** The 95th percentile of |A' minus A| over the 100 A/A comparisons (offsets 600 and 200): the gap pure noise produces between two runs of one config.

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m11-training-dynamics    # from ml-learning/, where sessions start
$ python ../m6-deep-nets-on-a-mac/scripts/36_initialization.py --download
```

Level B ships no script. Once the script exists (you start it in section 3, and the AI extends it):

```
$ python scripts/50_seed_noise_and_paired_comparisons.py --download
$ python scripts/50_seed_noise_and_paired_comparisons.py --smoke
```

`--download` lists the two parquet files. `--smoke` runs every mode on 1,000 images with 3 or 4 runs per arm and prints `SMOKE <name> ok` lines, never values.

## 3. Baseline (0:12, 10 min)

Why: a difference between two configs means nothing until you know how far one config moves between seeds.

You write first, in this file, no AI (about 5 min). This is the prompt the AI builds from:

1. The experiment design for all three steps: what varies, what is fixed, the repeats and the stop rule. Write it, then check it against the Terms. Add one line each for the choices the Terms leave open:
   - The sources of randomness in one run here, and which source each record-only split keeps fixed. Name one more source a GPU (graphics processing unit) run would add.
   - Your stop rule for a real launch decision: how many pairs, fixed before the first run, and why "stop at the first p below 0.05" is not one (lab 25).
   - Why test loss and not accuracy as the metric for P2 and P3, and what the choice costs you when you report to a product team.
   - The standard error of a share estimated from 100 comparisons, near your P3 prediction.
2. The RESULT contract: every name in the Record table, the mode that prints it, and its unit. Each mode prints only its own rows.

Then write `train_once(init_seed, order_seed, lr, data)` yourself (about 15 lines), from the Model and Training terms. It returns `(test_loss, test_accuracy_percent)`. Put it in a new file, `scripts/50_seed_noise_and_paired_comparisons.py`, which the AI then extends. Every run in this lab goes through it, so the two generators are where pairing lives.

The AI then extends the file from your prompt: `--download` and the data loading (lab 36's parquet path), the three modes, the seed offsets, the statistics and the RESULT lines, plus the paired t-test (`scipy.stats.ttest_rel`) and Welch's unpaired t-test (`scipy.stats.ttest_ind` with `equal_var=False`) as record lines. Annotate each block with one line before the first run.

```
$ python scripts/50_seed_noise_and_paired_comparisons.py --smoke
$ python scripts/50_seed_noise_and_paired_comparisons.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: how B's runs are seeded. Paired, B's run k reuses A's run k init seed and order seed. Unpaired, B's run k gets seeds of its own. The learning rates and everything else stay as in the Terms. P2 is logged above.

Why: a comparison is a difference of two noisy numbers. Sharing the seeds is the cheapest thing that can change how noisy that difference is.

```
$ python scripts/50_seed_noise_and_paired_comparisons.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: decide a tiny change, C against A, from one run of each, 100 times over, with independent seeds. P3 is logged above.

Why: "we tried it once and it was better" is how most single-run wins get shipped.

```
$ python scripts/50_seed_noise_and_paired_comparisons.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/50_paired_test.py`, write the body of `paired_t()` from memory, then run `python rebuild/50_paired_test.py`. Its `check()` compares with `scipy.stats.ttest_rel` (the statistic, the two-sided p-value and the confidence interval, on 30 fixtures), never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up (cost): the offline gate in §5 retrains the challenger and compares it with the champion. With your measured P2 ratio, how many unpaired runs per side match the noise of 8 paired runs, and what does the shadow stage, where both models score the same payments, have in common with pairing? Answer in 2 sentences from the repo link. Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `P1.loss_std`: std of A's test loss over 8 runs (nats) | | | script |
| `baseline.loss_mean`: mean test loss of the same 8 runs (nats) | | | script |
| `baseline.acc_std`: std of their test accuracy (points) | | | script |
| `baseline.acc_mean`: mean test accuracy (percent) | | | script |
| `baseline.loss_std_init_only`: std over 8 runs that vary only the init seed (nats) | | | script |
| `baseline.loss_std_order_only`: std over 8 runs that vary only the order seed (nats) | | | script |
| `baseline.sec_per_run`: seconds per run, cpu, 1 thread, mean of 8 | | | script |
| `P2.std_ratio`: unpaired std over paired std of B minus A, 48 differences | | | script |
| `change.paired_diff_mean`: mean of B minus A, paired (nats) | | | script |
| `change.paired_diff_std`: std of B minus A, paired (nats) | | | script |
| `change.unpaired_diff_std`: std of B minus A, unpaired (nats) | | | script |
| `change.paired_t`: the paired t statistic, `ttest_rel(B, A)` | | | script |
| `change.paired_p`: its two-sided p-value | | | script |
| `change.welch_p`: Welch's two-sided p-value, unpaired B against A | | | script |
| `change.acc_paired_diff_mean`: mean of B minus A in accuracy, paired (points) | | | script |
| `change.acc_std_ratio`: the P2 ratio, computed on accuracy | | | script |
| `P3.wrong_unpaired`: share of 100 one-run unpaired verdicts that are wrong | | | script |
| `break.wrong_paired`: the same share when C's run shares A's seeds | | | script |
| `break.true_diff`: the truth, mean of C minus A over the 100 held-out pairs (nats) | | | script |
| `break.true_diff_se`: its standard error (nats) | | | script |
| `break.aa_gap_p95`: 95th percentile of the A/A gap (nats) | | | script |
| `break.acc_wrong_unpaired`: the P3 share, judged on accuracy | | | script |
| `break.acc_true_diff`: the same held-out mean in accuracy (points) | | | script |
