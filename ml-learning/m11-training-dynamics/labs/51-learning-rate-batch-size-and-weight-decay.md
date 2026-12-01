# 51. Learning rate, batch size and weight decay

> Goal: after this I can write warmup-plus-cosine and WSD (warmup-stable-decay) learning-rate schedules, pick the best of 5 peak rates for a 0.8 M-parameter character transformer trained on MPS (Metal Performance Shaders, PyTorch's backend for the Apple GPU, the graphics processing unit), measure how far the best rate moves at 4x the batch, and show what an L2 penalty inside Adam does in place of AdamW's decoupled weight decay. (No result values anywhere in this file.)

**Level:** C (see `ml-learning/CLAUDE.md`). **Output style:** Learning
**Concept link:** [`../README.md#learning-rate-batch-size-and-weight-decay`](../README.md#learning-rate-batch-size-and-weight-decay) (read after the lab)
**Borrowed from:** Stanford CS312 Deep Learning Alchemy (Fall 2026), Lecture 3, "Noisy Quadratic Model, Momentum & Weight Decay" ([video](https://www.youtube.com/watch?v=wdjnAOrS7f8)): "AdamW recap and decoupled weight decay" ([11:12](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=672s)), "Steady-state loss and critical batch size" ([27:32](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=1652s)) and "Norm growth and effective learning rate" ([59:28](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=3568s)); Lecture 2, "Step Law: learning rate and batch size" ([16:37](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=997s)); the quiz reviews on WSD decay length ([11:48](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=708s)), warmup and the optimal rate ([15:40](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=940s)) and large-batch scaling ([17:12](https://www.youtube.com/watch?v=hpkd9OYyrXU&t=1032s)); Assignment 2, "Hyperparameter Scaling", Problems 1 and 3.2 ([a2_hyperparameter_scaling.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a2_hyperparameter_scaling.pdf)). Loshchilov and Hutter, "Decoupled Weight Decay Regularization" ([arXiv 1711.05101](https://arxiv.org/abs/1711.05101)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** TinyShakespeare, 1,115,394 characters, a 65-character vocabulary, 1.1 MB, https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt. The first 90% of the file trains (1,003,854 characters) and the last 10% validates (111,540), nanoGPT's split. The text is public domain; char-rnn's Readme says MIT, though the repo has no LICENSE file. Shared with labs 38 and 39 in `~/ml-data/nanoGPT/data/shakespeare_char/input.txt`.
**Runs on:** mps. **Lane:** light. **Compute:** 3 runs: baseline 3 min, change 2, break 2 (rounded up from the reference runs; other work on the Mac adds time), at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (1.1 MB; it lists the file and moves on if lab 38 or 39 already fetched it), then `--smoke`, which passes with the TODO still open. Close other GPU-heavy apps.
**Interview question:** You move a training job from 8 GPUs to 32, so the global batch grows 4x. What happens to the best learning rate, what else do you retune, and how do you check it before the full run?
**Repo link:** [`hld/cluster-manager/solution.md`, §10.11 Evolution](../../../hld/cluster-manager/solution.md#1011-evolution), the "GPUs and gang scheduling" bullet (a training job needs all N GPUs at once or none)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none (you write the `lr_at()` body, and `--check` grades it)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level C: predict first. You write the `TODO(human)` in section 3, before the baseline runs.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same model organism. A character-level GPT (generative pre-trained transformer) like lab 39's, smaller: 4 pre-norm blocks, width 128, 4 heads, a 64-character context, no dropout, PyTorch's default init, about 0.8 M parameters. Every run sees 2,000,000 training tokens (characters), drawn as random 64-character windows, so a run at batch 32 takes 976 steps and a run at batch 128 takes 244. The optimizer is AdamW (betas 0.9 and 0.95, weight decay 0.1 on every 2-D weight and embedding, none on LayerNorm gains and biases) with gradient clipping at norm 1.0. The schedule warms up linearly over the first 10% of steps, then decays on a cosine to 10% of the peak at the last step. The sweep's 5 peak rates are 0.0005, 0.0015, 0.0045, 0.0135 and 0.0405 (x 3 per step). Loss is the mean cross-entropy, in nats, on 512 fixed, evenly spaced 64-character windows of the validation split. At one seed, every run starts from the same weights, and every run at one batch size draws the same windows.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Batch 32, seed 0: which of the 5 peak rates ends with the lowest validation loss? | pick | | |
| P2 | Batch 128, the same 2,000,000 tokens (a quarter of the steps), the same 5 rates, seed 0. Fit a parabola in log10 of the rate through each sweep's best point and its two neighbours, and take its lowest point as that batch's best rate. Best rate at batch 128 divided by best rate at batch 32: up, down or same, and by what factor | dir | | |
| P3 | At P1's best rate, batch 32, seed 0: `torch.optim.Adam(weight_decay=0.1)`, which adds 0.1 x w to every decayed weight's gradient (an L2 penalty in the loss), in place of `torch.optim.AdamW(weight_decay=0.1)`. The same groups, betas, schedule and clipping. Its validation loss minus AdamW's: better by more than 0.02, within 0.02, worse by 0.02 to 0.3, or worse by more than 0.3 nats? | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m11-training-dynamics    # from ml-learning/, where sessions start
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --download
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --smoke
```

`--smoke` trains 2 rates on 40,000 tokens through every mode, with torch's own schedulers standing in for your TODO, and prints `SMOKE <name> ok` lines, never values.

## 3. Baseline (0:12, 10 min)

Why: the peak learning rate is the hyperparameter that matters most, and a log-spaced sweep is how you find it.

First the TODO: write the body of `lr_at()` in `scripts/51_learning_rate_batch_size_and_weight_decay.py` (marked `TODO(human)`; its docstring is the spec). It covers both schedules: warmup plus cosine, and WSD, which holds the peak and then decays in a straight line over the last steps. The AI may give hints, or a draft explained line by line that you type. Then run `python scripts/51_learning_rate_batch_size_and_weight_decay.py --check` until it prints `check: PASS`. It compares your rate at every step of 12 short schedules with torch's `LinearLR`, `ConstantLR`, `CosineAnnealingLR` and `SequentialLR` chained the same way. A failure names the schedule and the first step that differs. Every measured mode calls your function at every step.

```
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --check
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --baseline
(paste your RESULT lines)
```

The baseline trains the 5 rates, prints one loss per rate, the best rate and the parabola's best rate, then trains once more at the best rate with WSD (the last 20% of steps decay) for the Record table.

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: batch 128 instead of 32, with the same 2,000,000 tokens, so a quarter of the steps. The warmup stays 10% of the steps. The 5 rates, the model, the seed and the optimizer stay. P2 is logged above. Run `--baseline` first: P2 divides by the baseline's fitted best rate at the same seed.

Why: more GPUs usually means a bigger global batch at the same token budget, so a rate tuned at the old batch needs checking at the new one.

```
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: swap `torch.optim.AdamW` for `torch.optim.Adam` with the same `weight_decay=0.1`, at the baseline's best rate. One word in the optimizer line changes. P3 is logged above.

Why: in Adam the weight-decay argument adds an L2 term to the gradient, and both spellings are common in code you will review.

```
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --break
(paste your RESULT lines)
```

Record only: `--break` also reruns AdamW at the best rate, so the comparison is paired, and trains the top rate, 0.0405, with no warmup (step 0 at the peak). No prediction rides on that run. Its line, and its gap to the baseline's run at the same rate, go in the Record table.

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/51_lr_schedule.py` and write the body of `lr_at()` from memory, about 10 lines, without looking at your TODO. Then run `python rebuild/51_lr_schedule.py`. Its `check()` compares every step of 12 schedules with torch's `LinearLR`, `ConstantLR`, `CosineAnnealingLR` and `SequentialLR`, never with this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up (failure modes): the gang scheduler in §10.11 can only place 8 of the job's 32 GPUs, and the team restarts from the last checkpoint on 8 so the run keeps moving. How would you know whether the 32-GPU learning rate and schedule still fit a quarter of the global batch, and which one setting keeps the old recipe valid without retuning, at a quarter of the speed? Answer in 2 sentences from the repo link. Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.val_loss_lr_0.0005` to `baseline.val_loss_lr_0.0405`: final validation loss at each rate, batch 32 (nats) | | | script |
| `baseline.sec_lr_0.0005` to `baseline.sec_lr_0.0405`: seconds per run, mps, batch 32 | | | script |
| `P1.best_lr`: the rate with the lowest loss, batch 32 | | | script |
| `baseline.best_val_loss`: that loss (nats) | | | script |
| `baseline.fitted_best_lr`: the parabola's best rate, batch 32 | | | script |
| `baseline.wsd_val_loss`: WSD at `P1.best_lr`, decay over the last 20% (nats) | | | script |
| `change.val_loss_lr_0.0005` to `change.val_loss_lr_0.0405`: the same at batch 128 (nats) | | | script |
| `change.sec_lr_0.0005` to `change.sec_lr_0.0405`: seconds per run, mps, batch 128 | | | script |
| `change.best_lr`: the rate with the lowest loss, batch 128 | | | script |
| `change.best_val_loss`: that loss (nats) | | | script |
| `change.fitted_best_lr`: the parabola's best rate, batch 128 | | | script |
| `P2.lr_factor`: fitted best rate at batch 128 over the baseline's at batch 32 | | | script |
| `change.grid_factor`: the same ratio from the grid picks alone | | | script |
| `break.adamw_val_loss`: AdamW at `P1.best_lr`, rerun (nats) | | | script |
| `break.l2_val_loss`: Adam with an L2 penalty at the same rate (nats) | | | script |
| `P3.l2_minus_adamw`: the gap (nats) | | | script |
| `P3.outcome`: the gap's bin: better, within_0.02, worse_0.02_to_0.3 or worse_over_0.3 | | | script |
| `break.no_warmup_val_loss_top_lr`: rate 0.0405 with no warmup (nats) | | | script |
| `break.no_warmup_minus_warmup_top_lr`: minus the baseline's loss at 0.0405 (nats) | | | script |
