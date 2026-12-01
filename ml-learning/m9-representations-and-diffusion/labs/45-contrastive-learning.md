# 45. Contrastive learning: an encoder from unlabelled images

> Goal: after this I can write the InfoNCE (noise-contrastive estimation) loss of SimCLR (a simple framework for contrastive learning) over 2B views in about 6 lines, train a small CNN (convolutional neural network) encoder on 60,000 unlabelled images on the Apple GPU (graphics processing unit) in a couple of minutes, and score its frozen features two ways: a linear probe and nearest-neighbour recall@1. (No result values anywhere in this file.)

**Level:** S (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#contrastive-learning-and-linear-probes`](../README.md#contrastive-learning-and-linear-probes) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 13, contrastive learning and semantic search ([video](https://www.youtube.com/watch?v=lNTajqxxOn4)): features without labels from 6:53, augmentations from 7:44, why pulling pairs together is not enough from 13:49, SimCLR's loss from 26:29, normalized embeddings and cosine similarity from 29:10, positive and negative pairs from 38:51, hard negatives from 41:44, semantic search from 49:27. Lecture 12, pretraining and adaptation ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)): foundation models from 36:51, representations from 47:51, the linear probe from 50:06, fine-tuning from 54:55, LP-FT (linear probing, then fine-tuning) from 1:00:25. The CS229 notes (Ma and Ng), §15.1 "Linear probe and finetuning", §16.2 "Contrastive learning" and §16.3 "Semantic retrieval" ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). Chen et al. 2020, "A Simple Framework for Contrastive Learning of Visual Representations" (SimCLR, [arXiv 2002.05709](https://arxiv.org/abs/2002.05709)). The LLM (large language model) track's text version: [section 19.3](../../../llm-learning/chapters/19-retrieval-tools-and-compound-systems.md#193-dense-retrieval-contrastive-embeddings-and-two-stage-ranking). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Fashion-MNIST (Zalando), 60,000 train and 10,000 test images of clothing at 28x28 in 10 classes, 36.11 MB of parquet from [Hugging Face](https://huggingface.co/datasets/zalando-datasets/fashion_mnist), MIT licence. Contrastive training sees the 60,000 training images with their labels dropped. The labels of training images 0 to 9,999 fit the probe and label the retrieval gallery; the 10,000 test images score both. Shared with labs 36, 50 and 52 in `~/ml-data/fashion_mnist`.
**Runs on:** mps. **Lane:** light. **Compute:** 3 runs x at most 2 min (rounded up from the reference runs, which shared the Mac with other jobs), at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (36.11 MB into `~/ml-data/fashion_mnist`, skipped if lab 36, 50 or 52 fetched it), then `--smoke` (both work on the starter before you write any code). Close other GPU-heavy apps.
**Interview question:** You have 5 M unlabelled product photos and 2,000 labelled ones. How do you get an embedding for visual search, and how do you know it is any good before users see it?
**Repo link:** [`hld/news-aggregator/deep-dives/dedup-and-story-clustering.md`](../../../hld/news-aggregator/deep-dives/dedup-and-story-clustering.md#8-level-5-story-clustering), §8 "Level 5: story clustering" (the precision-first bullet: the 0.85 cosine threshold, recalibration, shadow and rollback)
**Captured by the script:** baseline, change and break (every row of the Record table). **Human steps:** none (you write the plan in section 1, and the three contract lines and `info_nce()` in section 3)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level S: first read `load_data()` and `report()` in `scripts/45_contrastive_learning.py` (2 minutes). They fix the data split and the RESULT names your harness must print.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. The encoder: three 3x3 convolutions with 32, 64 and 128 channels, each followed by BatchNorm and ReLU (rectified linear unit), 2x2 max-pooling after the first two, then the mean over positions: 128 features h per image. The projection head: 128 to 128 ReLU units to 64 numbers z. Only the loss sees z. Each image gets two random views: a square crop whose side is 0.6 to 1 times the image's, at a random position, resized back to 28x28; a left-right flip with probability 0.5; brightness times 0.6 to 1.4; Gaussian pixel noise with std 0.1. Training: 1,500 Adam steps at learning rate 1e-3, each on 256 distinct unlabelled images (512 views), the InfoNCE loss at temperature 0.5, seed 0. Each epoch walks through a fresh random order of the 60,000 images in 234 batches of 256 and drops the 96 left over, so no image appears twice in one batch. No label is used until training ends. Then, with the encoder frozen: the linear probe is a logistic regression on the standardized h of training images 0 to 9,999, scored on the 10,000 test images. Recall@1 asks, for each test image, which of those 10,000 training images is most cosine-similar, and counts a hit when its class matches; the script computes it on h and on z. A random guess scores 0.1 on both. A point is a percentage point (0.01). The record lines put the same probe and retrieval on the same encoder at its initial weights, never trained, and on the 784 raw pixels.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | Linear-probe test accuracy on the contrastive encoder's frozen features h (seed 0), as a fraction (`P1.probe_acc`) | num | | |
| P2 | Temperature 0.1 instead of 0.5, nothing else changed (seed 0). Write two numbers, each against the baseline at the same seed, as up, down or same plus a size range in points: first the change in recall@1 on z (`P2.recall1_z_change_points`), then the change in probe accuracy on h (`P2.probe_change_points`). Hit and Off by use only the recall@1 change | dir | | |
| P3 | Identical views: each image's two views are the image itself, with no crop, flip, brightness or noise. Temperature 0.5 and everything else as in P1 (seed 0). Where does recall@1 on h, `P3.recall1_h`, land? Pick one with a confidence: (a) `close_to_baseline`, no more than 1 point below the baseline's recall@1 on h (`baseline.recall1_h`), or above it; (b) `between`, more than 1 point below the baseline's and more than 1 point above the random-init encoder's (`break.random_recall1_h`); (c) `no_better_than_random_init`, no more than 1 point above the random-init encoder's, or below it. The pick is graded, with its Brier score | pick | | |

In the last minute, fill in your plan, one row per mode. It copies the knobs from P1 to P3, and it opens your prompt in section 3.

| Mode | Temperature | Views | Steps x images | Scored by |
|---|---|---|---|---|
| baseline | | | | |
| change | | | | |
| break | | | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m9-representations-and-diffusion    # from ml-learning/, where sessions start
$ python scripts/45_contrastive_learning.py --download
$ python scripts/45_contrastive_learning.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: the probe on frozen features is how CS229 Lecture 12 and the SimCLR paper score a representation. The two record baselines, the untrained encoder and the raw pixels, say how much of that score the training earned.

You write first, in this file, no AI (about 3 minutes). With your plan from section 1, these lines are the prompt the AI builds from. `load_data()` and `report()` already exist.

- Split: what `load_data()` gives contrastive training, what it gives the probe and the retrieval gallery, and what `--seed` changes.
- Metric: how the probe accuracy and recall@1 are computed, and on which features.
- RESULT contract: what each mode passes to `report()`.

Then write `info_nce(z1, z2, tau)` yourself, in `scripts/45_contrastive_learning.py`, from this formula (CS229 notes §16.2, in SimCLR's symmetric form over all 2B views):

- Scale every row of z1 and z2 to unit length and stack them: 2B rows. Row i of z1 and row i of z2 are two views of one image, a positive pair.
- For every pair of rows, s_ij = cos(z_i, z_j) / tau. Leave out s_ii, a row's similarity with itself.
- Row i's partner p(i) is i + B for the first B rows and i - B for the rest. The other 2B - 2 rows are its negatives.
- The loss of row i: -log( exp(s_i,p(i)) / Σ_(j ≠ i) exp(s_ij) ), which is logsumexp over j ≠ i of s_ij, minus s_i,p(i).
- Return the mean over the 2B rows. Use `torch.logsumexp`, not `F.cross_entropy`: the main block checks your function against `F.cross_entropy`.

Then the AI writes four blocks from your prompt, using your `info_nce()`:

- **The views.** `augment(x, g)` on the GPU: the crop as an affine transform (`F.affine_grid`, then `F.grid_sample`), the flip, the brightness, the noise. Two calls on one batch give two independent views.
- **The networks and the training loop.** The encoder and the head from section 1. Each step takes the next 256 images of a random order of the 60,000, drawn afresh every epoch (234 full batches, the leftover dropped), so no image appears twice in one batch: a repeat would make two copies of one image each other's negatives. It makes both views and runs all 512 views through the encoder in one pass, so BatchNorm sees both. Adam for 1,500 steps; `final_loss` is the mean over the last 100; `train_seconds` uses `labkit.clock("mps")`.
- **The scoring.** Features under no gradient, BatchNorm in eval mode. The probe: `StandardScaler`, then `LogisticRegression(max_iter=1000)` fit on the 10,000 probe images. Recall@1 by cosine on h and on z. `pos_cos` and `neg_cos`: 256 test images, two views each from a fixed generator, the mean cosine of matching and of non-matching pairs of z.
- **The main block.** At start-up it checks your `info_nce()` against `F.cross_entropy` on the masked similarity matrix, as `rebuild/45_info_nce.py` does, and stops on a mismatch. `--baseline` also scores the encoder at its initial weights and the raw pixels; `--break` scores the initial encoder again. `--smoke` runs all three modes with 20 steps of 64 images on the smoke sample, in place of the stand-in. Each mode ends with its `report()` call.

Write a one-line annotation above each of the four blocks. Run `python scripts/45_contrastive_learning.py --smoke` once, then the baseline. If this block runs over, the change step absorbs it: it is one plan row and one run, so the break still finishes by 0:40.

```
$ python scripts/45_contrastive_learning.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: temperature 0.1 instead of 0.5. The change row of your plan already says this; nothing else moves. It prints the changes against your baseline run at the same seed, so run `--baseline` first. P2 is logged above.

Why: the temperature is the one number inside the loss. It divides every similarity before the softmax. The SimCLR paper tuned it (its Table 5 tries values from 0.05 to 1), and the CS229 notes leave it out. This step measures what it does at this scale, on both feature sets.

```
$ python scripts/45_contrastive_learning.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: both views of every image are the image itself, with no augmentation (the break row of your plan). P3 is logged above.

Why: an augmentation pipeline switched off by a config flag, or two views built from one tensor, is an easy slip. `pos_cos` and `neg_cos` are measured with the baseline's augmentations in every mode, so they show what this encoder does with views that differ. The run also prints the linear probe (`break.probe_acc`) as a record line, to compare with P1.

```
$ python scripts/45_contrastive_learning.py --break
(paste your RESULT lines)
```

`P3.outcome` prints only after a `--baseline` run with the same seed.

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/45_info_nce.py`, write the body from memory, then run `python rebuild/45_info_nce.py`. Its `check()` compares your loss and its gradient with `torch.nn.functional.cross_entropy` on a similarity matrix built with torch, at five batch sizes and temperatures, plus one case worked by hand. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: migration. Level 5 of the repo link merges a new article into a story when their title-plus-lede embeddings reach cosine 0.85. The team retrains that embedding contrastively, with a new temperature. What has to happen before the new model's cosines decide any merge, and how do you roll back if it merges the wrong stories? Answered in 2 sentences from the repo link (§8, the precision-first bullet). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `P1.probe_acc`, the probe on h, temperature 0.5 (fraction) | | | script |
| `baseline.recall1_h` and `baseline.recall1_z`, recall@1 on h and on z (fraction) | | | script |
| `baseline.final_loss`, mean InfoNCE over the last 100 steps | | | script |
| `baseline.pos_cos` and `baseline.neg_cos`, mean cosine of positive and of negative pairs of z | | | script |
| `baseline.train_seconds`, the 1,500 training steps (s, mps) | | | script |
| `baseline.random_probe_acc` and `baseline.random_recall1_h`, the encoder at its initial weights | | | script |
| `baseline.pixels_probe_acc` and `baseline.pixels_recall1`, the 784 raw pixels | | | script |
| `P2.recall1_z`, recall@1 on z, temperature 0.1 (fraction) | | | script |
| `P2.recall1_z_change_points`, against the baseline at the same seed (points) | | | script |
| `P2.probe_acc` and `P2.probe_change_points`, the probe on h, and its change (points) | | | script |
| `change.recall1_h`, `change.final_loss`, `change.pos_cos`, `change.neg_cos` and `change.train_seconds` | | | script |
| `P3.recall1_h`, recall@1 on h, identical views (fraction) | | | script |
| `P3.recall1_h_change_points`, against the baseline's recall@1 on h at the same seed (points) | | | script |
| `break.probe_acc`, the linear probe on h, identical views (fraction) | | | script |
| `break.recall1_z`, `break.final_loss`, `break.pos_cos`, `break.neg_cos` and `break.train_seconds` | | | script |
| `break.random_probe_acc` and `break.random_recall1_h`, the encoder at its initial weights (P3's bins) | | | script |
| `P3.outcome`: close_to_baseline, between or no_better_than_random_init | | | script |
