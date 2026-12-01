# 45. Contrastive learning: an encoder from unlabelled images: reference answers

> Spoilers. The AI opens one block at a time, only after that step's row in `prediction-log.md` holds a prediction and the learner has pasted their own RESULT lines (`../CLAUDE.md` §2).

`HW chip='Apple M4 Pro' cpu=14 gpu=20 mem_gib=24 macos=26.7.3 python=3.13.18 torch=2.14.1 device=mps`

- Seeds: 0, 1 and 2 for every step (light lane), `PYTHONHASHSEED=0`, run from `m9-representations-and-diffusion/`. Seed 0 is the graded value.
- Reference script: `answers/45_contrastive_learning_ref.py` (the starter plus `info_nce()` and the harness), sha256 `b68ab5d7e495718c...`.
- Runs and wall times in seconds for seeds 0, 1 and 2 (mps): baseline 67, 74, 69; change 62, 67, 63; break 83, 71, 72. Other builders' jobs shared the Mac during these runs, so the times are loaded.
- Tolerance rule (from the .json): tol = spread (max - min) over seeds 0, 1 and 2. Hit uses the learner's own 80% range; Off by is against the seed-0 value.
- Raw seed-0 output: `answers/45-contrastive-learning.out`. Values here are rendered from `answers/45-contrastive-learning.json`, never retyped.

<details><summary>P1. Linear-probe test accuracy on the contrastive encoder's frozen features h, temperature 0.5 (seed 0)</summary>

**Answer: 0.8509** (fraction), tolerance 0.0035 (the seed spread). Seeds 1 and 2: 0.8487 and 0.8474.

- The yardsticks. The same probe on the same encoder at its initial weights scores 0.8219, and on the 784 raw pixels 0.8018. Training added 3.2 points over the untrained encoder on average (spread 0.4), and the probe beats raw pixels by 4.7. Most of the score was there before any training: a random convolutional net with average pooling already gives features a linear probe can use (Saxe et al. 2011, "On Random Weights and Unsupervised Feature Learning"). Without the untrained yardstick, the whole score would look like the loss's work.
- Retrieval. Recall@1 on h is 0.7961 and on z 0.7487; the untrained encoder's h gives 0.7456. Training lifted recall@1 on h by 4.9 points over the untrained encoder. Raw-pixel nearest neighbours still win, 0.8155, ahead of h by 2.0 points at every seed. Fashion-MNIST items are centred, upright and on a blank background, so plain pixel distance is already a strong similarity, and 1,500 steps of contrastive training do not beat it. Run the simple baseline before you claim an embedding.
- z retrieves worse than h here, in line with SimCLR §4.2: the head is trained to be invariant to the augmentations, so it can drop details that still separate classes.
- The diagnostics: positive pairs of z sit at cosine 0.93757 on average and negative pairs at 0.0263374: views of one image agree, different images are close to orthogonal. `baseline.final_loss` = 4.56769. At τ 0.5 the logits lie between -2 and 2, so even perfect embeddings cannot push this loss below about log(e^2 + 510 e^(-2)) - 2 ≈ 2.3. The loss is a training signal, not a score.
- Training took 52.7096 s at seed 0 (mps, loaded Mac).

</details>

<details><summary>P2. Temperature 0.1 instead of 0.5: the change in recall@1 on z, then in the probe on h, each in points</summary>

**Answer: up, 3.65 points** for recall@1 on z (`P2.recall1_z_change_points`), tolerance 1.27 points (the seed spread). Seeds 1 and 2: 4.28 and 4.92. The mean over the three seeds is 4.3 points, more than 2x the spread, with the same sign at every seed. `P2.recall1_z` = 0.7852.

- The probe on h, the second number (not graded): -0.33 points at seed 0, -0.05 and 0.33 at seeds 1 and 2. The mean, -0.02, is inside its spread of 0.66: no measurable change. Recall@1 on h moved a little: 0.7995 against the baseline's 0.7961 at seed 0.
- Why z moves and h does not. The gradient on one negative's similarity is p_ij / τ, with p_ij its softmax weight. At τ 0.1 the logits spread five times wider, so the weight piles onto the few most similar negatives: the loss spends its effort separating near neighbours in z, which is exactly what recall@1 counts. The linear probe reads h, one layer below the head. The head absorbs most of what the temperature changes, and a linear readout of h finds the same classes either way.
- The diagnostics: positive pairs fell from cosine 0.93757 to 0.82737, and negative pairs rose from 0.0263374 to 0.0439834. At τ 0.1 a gap of 0.1 in cosine is already 1 nat of logit, so the loss is satisfied by ranking the partner above the nearest negatives rather than by pulling views tight. `change.final_loss` = 1.42199 cannot be compared with the baseline's: the logits are similarities divided by τ, so the loss's whole range moves with τ.
- The lesson for production: tune the temperature on the metric of the use you ship. A retrieval system indexes the embedding the loss shaped; a classifier on top of the features may not care.

</details>

<details><summary>P3. Identical views, no augmentation: where does recall@1 on h land against the baseline and the random-init encoder?</summary>

**Answer: (c) `no_better_than_random_init`** (`P3.outcome=no_better_than_random_init` at seeds 0, 1 and 2). Grading: the pick is right for `no_better_than_random_init`; Brier (1 - c/100)^2 on that pick, (c/100)^2 on any other. `P3.recall1_h` = 0.7063 at seed 0 (seeds 1 and 2: 0.71 and 0.7309, spread 0.0246), against 0.7456 for the random-init encoder. It sits 7.9 points below the baseline's recall@1 on h on average (spread 2.8, more than 2x), and below the random-init encoder's at every seed: by 3.9, 3.8 and 1.4 points at seeds 0, 1 and 2. The size of that gap moves with the seed (spread 2.5), so the lab claims only that the encoder ends no better than its random start, not by how much it falls below it. Every seed sits more than 2 points inside the edge of (c), the random-init encoder's recall plus 1 point.

- Why. With identical views the positive pair always has cosine 1, so the numerator of every row is the same constant and the positive term teaches nothing. The loss only rewards pushing the other 510 views away. Nothing asks the encoder to ignore a crop, a shift or a brightness change, so the cheapest way to tell 512 images apart is by exact pixel detail, and that detail separates two shirts as well as it separates a shirt from a shoe. The training left class neighbourhoods no better than random weights had them, and at these three seeds somewhat worse.
- The diagnostics show it. With the baseline's augmentations, two views of one image now sit at cosine 0.463104 in z (the baseline's: 0.93757), and negatives at 0.150561. The encoder never learned that two crops are the same image.
- The loss gave no warning: `break.final_loss` = 4.29479, lower than the baseline's 4.56769, because the broken task is easier. Nothing crashed.
- Record, the linear probe: `break.probe_acc` = 0.8161, 3.4 points below P1, and level with the untrained encoder (mean -0.2 points against it, spread 0.7). The linear probe says the training added nothing; the nearest-neighbour probe says it did harm.
- Lecture 13's point, measured: the augmentations are the specification. Whatever differs between two views is what the encoder learns to ignore.

</details>

<details><summary>Rebuild check</summary>

`rebuild/45_info_nce.py` with the reference body (`answers/rebuild/45_info_nce.py`) prints `check: PASS`. The shipped stub raises `NotImplementedError: write this from memory`, so it fails. Four wrong bodies were tried and each fails `check()`:

- no unit-length scaling: the value differs from `F.cross_entropy` at B = 2;
- partners taken from the second half for every row (`arange(n, 2n)` twice), so each second-half row is paired with its own masked self: the loss is infinite at B = 1;
- self-similarity left in (masked with 0 instead of minus infinity): the value differs at B = 1;
- a sum instead of a mean: the value differs at B = 2.

The check uses no lab result: it builds the masked similarity matrix with torch and compares value and gradient with `torch.nn.functional.cross_entropy` at five batch sizes and temperatures, checks that swapping the views changes nothing, and checks one case worked by hand, log(1 + 2 / e).

</details>

<details><summary>Card drafts</summary>

- **45-M.** Why does a contrastive loss need negatives, and what do the augmentations decide? Key: (1) with positives only, mapping every image to one point minimizes the loss; (2) the negatives in the softmax push other images apart; (3) whatever the augmentations change between two views is what the encoder learns to ignore.
- **45-N.** In lab 45, temperature 0.1 instead of 0.5: how many points did recall@1 on z move, and what did the linear probe on h do? Key: (1) up about 4 points (seed 0: 3.65); (2) the probe on h did not move measurably: the temperature shapes the space the loss sees, and the head shields h.
- **45-T.** Your team trains a contrastive embedding for product photos where orientation matters, for example a left shoe against a right shoe. What do you change in lab 45's augmentations, and what do you check before launch? Key: (1) drop the left-right flip, which teaches the encoder to ignore exactly that difference; (2) recall@k on a labelled held-out set against a simple baseline, such as raw features or the previous model.
- Alternative D card, if the last close drew a T: **45-D.** A retrained contrastive embedding ends with a lower training loss than last week's, yet nearest-neighbour search is no better than with an untrained encoder. What do you check first? Key: (1) that the two views really differ: an augmentation flag switched off, or both views built from one tensor; (2) the cosine of positive pairs under real augmentations.

</details>

<details><summary>Build notes</summary>

- Spec followed: SimCLR on Fashion-MNIST (lab 36's data path), a small CNN encoder, two random views per image (crop with a shift, flip, brightness, pixel noise), the symmetric InfoNCE loss with a temperature, labels never used in training, a linear probe (logistic regression on frozen features) and nearest-neighbour recall@1. Device mps: in prototyping the CPU was about 5x slower per step.
- P2 knob: temperature 0.5 to 0.1, not the batch size. In prototyping at seed 0, the linear probe on h stayed within about half a point across temperatures 0.1 to 5, across 14 or 510 negatives per anchor (the loss computed within groups of 8 images), and across a stronger augmentation set. Only recall@1 on z moved with the temperature. So P2 grades recall@1 on z, and asks for the probe change too, taught as null: mean -0.02 points, spread 0.66. The graded effect: mean 4.28 points, spread 1.27, more than 2x, same sign at every seed.
- P3 deviation: the brief asked to "pick the probe outcome". The linear probe of the identical-view encoder landed within about a point of the untrained encoder's at every seed (mean -0.25 points, spread 0.72), so a pick on it sat on a bin edge and, in the first build, flipped between seeds 0 and 1. P3 therefore grades the nearest-neighbour probe, recall@1 on h, which falls far below the baseline's at every seed and ends below the untrained encoder's at every seed. The gap below the untrained encoder is not stable in size (mean -3.03 points, spread 2.52, under 2x after the batch-sampling fix), so the second build merged the first build's "about random init" and "below random init" choices into one, `no_better_than_random_init`: no more than 1 point above the untrained encoder's recall, or below it. The taught effect is the drop from the baseline, which clears 2x its spread. The linear probe stays as the record line `break.probe_acc`. Every label comes from `P3.recall1_h`, the quantity the question names, and each one-sided choice says so.
- Review fixes (second build pass): batches are now drawn without replacement, a fresh random order of the 60,000 images each epoch (234 full batches of 256, the 96 left over dropped), so no image appears twice in one batch and turns into its own negative. The first build drew indices with replacement. Every mode was re-run at seeds 0, 1 and 2 with the final script, and every number in this file comes from those runs. The lab file's setup and the S-level spec say the same, so the learner's harness samples the same way.
- Published figures kept out of the README (they would prime predictions): Chen et al. 2020 report 76.5% top-1 on ImageNet for a linear probe on a SimCLR ResNet-50 (4x), 85.8% top-5 after fine-tuning on 1% of the labels, and, in §4.2, a better linear probe from h than from z. Use them in the debrief, after P1 and P2.
- Augmentations and length: in prototyping, a stronger set (crop side 0.4 to 1, noise 0.2, random erasing) scored a lower probe than the milder set under the same 2,000-step cosine schedule, so the lab keeps the milder set. 1,500 steps of 256 images keep each mode near 1.5 min on a shared Mac.
- Honest record: raw-pixel nearest neighbours beat the trained encoder's recall@1 on h at every seed. The lab file does not hide it: `baseline.pixels_recall1` is a record line.
- Timing: the Mac was shared with other builders' jobs (load average 30 to 50). Seed-0 wall time: baseline 67 s, change 62 s, break 83 s, 212 s for the three modes.
- The run store `~/ml-data/runs/lab45/` was deleted after the reference runs, so no measured value sits on disk for the learner.
- Needs: base install only. Data: Fashion-MNIST, shared with labs 36, 50 and 52; no cross-lab artifact.

</details>
