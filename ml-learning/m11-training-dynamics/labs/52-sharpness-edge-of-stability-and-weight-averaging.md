# 52. Sharpness, the edge of stability and weight averaging

> Goal: after this I can measure sharpness, the largest eigenvalue of the loss's Hessian, by power iteration on Hessian-vector products while a 2-layer MLP (multi-layer perceptron) trains by full-batch gradient descent, compare it with 2 / learning rate at two step sizes, and test when averaging two nets' weights keeps their accuracy. (No result values anywhere in this file.)

**Level:** S (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#sharpness-the-edge-of-stability-and-weight-averaging`](../README.md#sharpness-the-edge-of-stability-and-weight-averaging) (read after the lab)
**Borrowed from:** Stanford CS312 Deep Learning Alchemy (Fall 2026), Lecture 6, "Sharpness, Edge of Stability & Flat Minima" ([video](https://www.youtube.com/watch?v=Om_E0KNlXrE)); Lecture 5, "Loss Landscapes: Basins, River Valleys & Saddle Points" ([video](https://www.youtube.com/watch?v=yYdwC786e1A)): the two chapters on weight averaging ([7:24](https://www.youtube.com/watch?v=yYdwC786e1A&t=444s) and [8:56](https://www.youtube.com/watch?v=yYdwC786e1A&t=536s)) and "Hessian crash course: eigenvalues and curvature" ([26:14](https://www.youtube.com/watch?v=yYdwC786e1A&t=1574s)); Assignment 3, "Optimization 2", Problems 1 and 3 ([a3_optimization2.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a3_optimization2.pdf)). Cohen et al. 2021 ([arXiv 2103.00065](https://arxiv.org/abs/2103.00065)), the paper that named the edge of stability. Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Fashion-MNIST (Zalando), training rows 0 to 5,999 (2,000 to train, two sets of 2,000 to fine-tune) and test rows 0 to 1,999, 28x28 in 10 classes, 36.11 MB of parquet from [Hugging Face](https://huggingface.co/datasets/zalando-datasets/fashion_mnist), MIT licence. Shared with labs 36 and 50 in `~/ml-data/fashion_mnist`.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs: baseline 1 min, change 1, break 2 (rounded up from the reference runs; other work on the Mac adds time), at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (36.11 MB into `~/ml-data/fashion_mnist`, skipped if lab 36 or 50 fetched it), then `--smoke` (both work on the starter before you write any code)
**Interview question:** When can you average two networks' weights into one model instead of serving both, and how do you measure the curvature of a loss with 90,000 weights?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/latency-budget-and-hot-path.md`, §1 The 100 ms, line by line](../../../hld/payments-risk-decisioning/deep-dives/latency-budget-and-hot-path.md#1-the-100-ms-line-by-line) (the model's row) and [§5 What else is in process, and why](../../../hld/payments-risk-decisioning/deep-dives/latency-budget-and-hot-path.md#5-what-else-is-in-process-and-why) (the challenger's CPU cost)
**Captured by the script:** baseline, change and break (every row of the Record table). **Human steps:** none (you write the run plan in section 1, and the three contract lines and `sharpness()` in section 3)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level S: first read `load_data()` and `report()` in `scripts/52_sharpness_edge_of_stability_and_weight_averaging.py` (2 minutes). They fix the rows and the RESULT names your harness must print. There is no model or loop to read yet: predict from the setup below.

Every step uses one model organism. An MLP: 784 inputs, two hidden layers of 100 tanh units, 10 outputs, PyTorch's default `nn.Linear` init after `torch.manual_seed(seed)`. The loss is the squared error against one-hot labels: half the sum over the 10 outputs of (output minus target)², averaged over the 2,000 training images. Training is full-batch gradient descent: every step uses all 2,000 images, with no momentum and no weight decay, at a constant step size, for 2,000 steps. Sharpness is the largest (most positive) eigenvalue of the training loss's Hessian, the matrix of second derivatives over all about 90,000 weights. It is measured at step 0 and every 100 steps, and "final sharpness" is the mean of the last 5 measurements (steps 1,600 to 2,000). Accuracy is on the 2,000 test images, in percent.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Step size 0.05, seed 0: final sharpness times the step size | num | | |
| P2 | Step size 0.1 instead, seed 0, everything else the same: final sharpness, up, down or same against P1's run, and the ratio new over old | dir | | |
| P3 | Two averages, seed 0, each scored on the test images: (a) the weights of the P1 net (seed 0) averaged with a net trained the same way from seed 1; (b) the P1 net fine-tuned twice, 500 more full-batch steps at step size 0.05 each, on its own 2,000 new images, and the two fine-tunes averaged. For each average, pick: near the endpoints (at least the two endpoints' mean accuracy minus 3 points), near chance (below 20%), or between. Two log rows | pick | | |

In the last minute, fill in your run plan, one row per mode. It copies the knobs from P1 to P3, and it opens your prompt in section 3.

| Mode | Nets trained | Seeds | Step size | Steps | Sharpness tracked | Averaged |
|---|---|---|---|---|---|---|
| baseline | | | | | | |
| change | | | | | | |
| break | | | | | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m11-training-dynamics    # from ml-learning/, where sessions start
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --download
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --smoke
```

`--smoke` on the starter checks the data and the RESULT contract with a stand-in (a linear least-squares fit, whose Hessian is known in closed form) and prints `SMOKE <name> ok` lines, never values.

## 3. Baseline (0:12, 10 min)

Why: on a quadratic, gradient descent is stable only while the curvature stays below 2 / step size (lab 35's concept section). This run measures the curvature of a real net's loss at every 100th step of training, next to that bound.

You write first, in this file, no AI (about 3 minutes). With your run plan from section 1, these lines are the prompt the AI builds from. `load_data()` and `report()` already exist.

- Data: what `load_data()` fixes, and what `--seed` changes.
- Metric: how sharpness, final sharpness and the averaged nets' accuracy are computed.
- RESULT contract: the dict each mode passes to `report()`, key by key.

Then write `sharpness(loss_fn, params, iters=20, v=None, gen=None)` yourself, in `scripts/52_sharpness_edge_of_stability_and_weight_averaging.py`, from this formula:

- Power iteration: repeat v ← H v / |H v|. The vector turns toward the eigenvector whose eigenvalue is largest in size, and v · H v (with |v| = 1) estimates that eigenvalue.
- Largest in size is not always largest. If the estimate is negative, run the iteration again on H + c I, with c = |estimate|: each product becomes H v + c v. That moves every eigenvalue up by c, so the negative one lands at 0 and the most positive one becomes the largest in size. Subtract c from the new estimate.
- Never form H. Take the gradient once with `torch.autograd.grad(loss_fn(), params, create_graph=True)`. Then H v is the gradient of (gradient · v): `torch.autograd.grad(grads, params, grad_outputs=v, retain_graph=True)`. This is Pearlmutter's trick, and it costs about two backward passes.
- v is a list of tensors shaped like `params`. Start from `v` when one is passed in (the previous measurement's vector, a warm start), else from `torch.randn` drawn with the generator `gen`. Normalize over all the tensors together.
- Run `iters` steps (and `iters` more after a shift, from a fresh draw with `gen`). Return (the eigenvalue as a float, the last v with no graph attached).

Then the AI writes four blocks from your prompt, using your `sharpness()`:

- **The training loop.** Full-batch gradient descent as in section 1, with `sharpness()` at step 0 and every 100 steps when tracking is on, each call warm-started from the last vector. It records every step's training loss.
- **The baseline and change runs.** One tracked net at step size 0.05, or 0.1 for `--change`, with the `report()` dict: the step size, the list of sharpness values, the final training loss, the test accuracy and the largest training loss seen.
- **The averages.** For the break: the second seed's net, the two fine-tunes, a function that averages two nets weight by weight, and the ensembles (the mean of the two nets' outputs) as a record. The loss barrier is the averaged net's training loss minus the mean of the two endpoints' (for the fine-tunes, on their 4,000 new images).
- **The main block.** It reads the mode, and `--smoke` runs every mode on the 200-row smoke sample with 20 steps, in place of the stand-in. Each mode ends with its `report()` call.

Write a one-line annotation above each of the four blocks. Run `python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --smoke` once, then the baseline.

```
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: step size 0.1 instead of 0.05. The change row of your plan already says this; nothing else moves. It divides by your baseline's final sharpness at the same seed, so run `--baseline` first. P2 is logged above.

Why: the step size is the knob the classic stability rule ties to curvature, so it is the one to move.

```
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: average weights. First two nets that share everything but the seed of their starting weights. Then two fine-tunes that share a parent. P3 is logged above.

Why: averaging two checkpoints is cheap, and the two cases here differ only in where the nets started.

```
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/52_top_hessian_eig.py`, write the body of `top_hessian_eig()` from memory, then run `python rebuild/52_top_hessian_eig.py`. Its `check()` compares with 2 quadratics whose Hessians are known and with the full Hessian of 6 tiny MLPs (`torch.autograd.functional.hessian`, then the largest eigenvalue from `torch.linalg.eigvalsh`), 3 of the 8 with a negative eigenvalue that is the largest in size, never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up (trade-off): say the champion in §1 were a small neural net, and you have two good fine-tunes of it. What does shipping both as an ensemble cost in the §1 and §5 budget, against one weight-averaged model, and which of your P3 results tells you when the cheaper option is safe? Answer in 2 sentences from the repo link. Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.sharpness_by_step`: sharpness at steps 0, 100, ..., 2,000, step size 0.05 | | | script |
| `baseline.sharpness_step0`: sharpness before the first step | | | script |
| `baseline.sharpness_min`: the lowest measurement | | | script |
| `baseline.sharpness_final`: the mean of the last 5 | | | script |
| `baseline.two_over_lr`: 2 / step size | | | script |
| `P1.sharpness_x_lr`: final sharpness times the step size | | | script |
| `baseline.train_loss`: training loss after 2,000 steps (squared error) | | | script |
| `baseline.test_acc`: test accuracy (percent) | | | script |
| `baseline.max_train_loss`: the largest training loss seen (squared error) | | | script |
| `change.sharpness_by_step`, `change.sharpness_step0`, `change.sharpness_min`, `change.sharpness_final`, `change.two_over_lr`: the same at step size 0.1 | | | script |
| `change.sharpness_x_lr`: final sharpness times 0.1 | | | script |
| `P2.sharpness_ratio`: final sharpness at 0.1 over final sharpness at 0.05 | | | script |
| `change.train_loss`, `change.test_acc`, `change.max_train_loss`: the same at step size 0.1 | | | script |
| `P3.avg_seeds`: the bin of the seed 0 and seed 1 average | | | script |
| `P3.avg_finetunes`: the bin of the two fine-tunes' average | | | script |
| `break.acc_a`, `break.acc_b`: the seed 0 and seed 1 nets (percent) | | | script |
| `break.acc_avg_seeds`: their weight average (percent) | | | script |
| `break.acc_ens_seeds`: their ensemble, outputs averaged (percent) | | | script |
| `break.acc_ft1`, `break.acc_ft2`: the two fine-tunes (percent) | | | script |
| `break.acc_avg_ft`: their weight average (percent) | | | script |
| `break.acc_ens_ft`: their ensemble (percent) | | | script |
| `break.barrier_seeds`: training loss of the seeds' average minus the endpoints' mean (squared error) | | | script |
| `break.barrier_ft`: the same for the fine-tunes, on their 4,000 images (squared error) | | | script |
