# Representations and generative models: contrastive learning and diffusion

> Learn an encoder from unlabelled images with a contrastive loss and score it with a linear probe, then train a diffusion model that turns noise into data, both small enough for the Mac.

Two 60-minute labs that bring Stanford CS229 (Spring 2026) Lectures 11 to 13 into this curriculum: diffusion models, pretraining with linear probes and fine-tuning, and contrastive representation learning for semantic search. They build on earlier labs and do not repeat them. Lab 01 reused all, part or none of a network pretrained with labels. Labs 05 and 33 learned embeddings from ratings. Lab 12 searched with sentence embeddings someone else had trained. Labs 34 and 35 trained CNNs (convolutional neural networks). Lab 45 trains the embedding itself, with no labels at all, the way SimCLR (a simple framework for contrastive learning of visual representations) does, and measures it the way CS229 Lecture 12 does: a linear probe on frozen features. Lab 46 opens a new family of ideas, generative models: a DDPM (denoising diffusion probabilistic model) learns to sample from a synthetic 2D distribution. A new family restarts the fading at level W, so lab 46 is level W, and lab 45, a new use of the convolutions you already know, is level S ([`../CLAUDE.md`](../CLAUDE.md#7-code-by-level) §7). The language side, contrastive text embeddings and two-stage retrieval, is section 19.3 of the LLM (large language model) track: [`../../llm-learning/chapters/19-retrieval-tools-and-compound-systems.md`](../../llm-learning/chapters/19-retrieval-tools-and-compound-systems.md#193-dense-retrieval-contrastive-embeddings-and-two-stage-ranking).

## Labs

| Lab | Title | Level | Runs on | Interview question | Status |
|---|---|---|---|---|---|
| [45](labs/45-contrastive-learning.md) | Contrastive learning: an encoder from unlabelled images | S | mps | You have 5 M unlabelled product photos and 2,000 labelled ones. How do you get an embedding for visual search, and how do you know it is any good before users see it? | todo |
| [46](labs/46-diffusion-from-scratch.md) | Diffusion from scratch: a DDPM on 8 Gaussians | W | cpu | Why does a diffusion model generate with many small denoising steps, and what do you give up when you cut the steps to make sampling cheaper? | todo |

At a lab's close, set its Status in three places: the lab file's header, this table and [`../README.md`](../README.md).

## Before you start

**Prerequisites.** M6 ([labs 34 to 37](../m6-deep-nets-on-a-mac/README.md)): lab 45's encoder is a small CNN trained on the Apple GPU (graphics processing unit), and lab 46 trains an MLP (multi-layer perceptron) with Adam. [Lab 12](../m3-more-of-the-map/labs/12-lexical-vs-dense-retrieval.md): retrieval with embeddings and why the query and the documents must share one model; lab 45 scores its own embeddings with a nearest-neighbour search. Softmax cross-entropy (lab 29) is the loss inside lab 45.

**Base install.** Follow [`../README.md`](../README.md): Python 3.13 in `~/.venvs/ml` with every pin. One install serves every module.

**Extra packages: none.** The labs use `torch==2.14.1`, `scikit-learn==1.9.1`, `numpy`, `pandas`, `pyarrow` and Pillow from the base install.

**Data.** Download each dataset once, from this folder. Files land under `~/ml-data/`, never in the repo. If lab 36, 50 or 52 already fetched Fashion-MNIST, `--download` lists it and moves on.

| Lab | Dataset | Download | Licence | Command |
|---|---|---|---|---|
| 45 | Fashion-MNIST parquet: 60,000 train and 10,000 test images at 28x28. Contrastive training uses the training images without labels; training rows 0 to 9,999 with labels fit the probe. Shared with labs 36, 50 and 52 | 0 MB if lab 36, 50 or 52 fetched it, else 36.11 MB | MIT | `python scripts/45_contrastive_learning.py --download` |
| 46 | Synthetic: 8 Gaussians on a ring, drawn at run time | 0 MB | none | `python scripts/46_diffusion_from_scratch.py --download` (it only says there is nothing to fetch) |

```
$ source ~/.venvs/ml/bin/activate
$ cd ml-learning/m9-representations-and-diffusion
$ python scripts/45_contrastive_learning.py --download
$ python scripts/46_diffusion_from_scratch.py --download
```

**Smoke.** Before each session, run that lab's `--smoke`. It prints `SMOKE <name> ok` lines and no values. The level S starter (45) passes it before you write any code.

**GPU lab, 45.** Close other GPU-heavy apps and run nothing else GPU-heavy beside it. Leave `PYTORCH_ENABLE_MPS_FALLBACK` unset: a silent CPU fallback hides unsupported ops and distorts MPS timings ([`../CLAUDE.md`](../CLAUDE.md#10-running-scripts) §10).

**Order.** Either order works. 45 then 46 follows the lectures backwards (13, then 11 and 12); 46 then 45 follows them forwards.

## Concepts (read after the lab)

Each section is the second contact for its lab, 1 to 3 days later, together with the Stanford lecture it names. The sections hold mechanisms, formulas and published figures. The numbers come from your own runs.

### Contrastive learning and linear probes

**Lab:** [45](labs/45-contrastive-learning.md). From CS229 Lecture 13 to 53:30 (Spring 2026, [video](https://www.youtube.com/watch?v=lNTajqxxOn4)), Lecture 12 from 36:51 ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)) and the CS229 notes, chapters 15 and 16. A representation is a function φ(x) from an input to a vector. Contrastive learning trains it from pairs the data makes by itself, with no labels, and a linear probe then asks how much a label can read off it.

- **Pretrain, then adapt.** The foundation-model recipe has two phases (notes chapter 15): pretrain φ on a large dataset, often unlabelled, then adapt it to a task with few labels. Supervised pretraining (notes §16.1) keeps a classifier's penultimate layer, but needs many diverse labels: with only "black or white" as labels, the features learn little else (Lecture 13 from 5:40).
- **Pairs instead of labels.** Two random augmentations of one image form a positive pair. Views of two different images form a negative pair, which the notes call a random pair, since two images of one class are still pushed apart (Lecture 13 from 38:51). The augmentations define the task: the encoder is rewarded for giving one embedding to whatever they leave unchanged, and for telling apart the images it sees side by side in a batch.
- **Why negatives.** A loss that only pulled positive pairs together would be minimized by mapping every image to one point (Lecture 13 from 13:49). The negatives in the denominator are what rule that out.
- **InfoNCE (noise-contrastive estimation) is softmax cross-entropy.** Each view's "class" is its partner among the 2B - 1 other views in the batch (lab 29's loss, with similarities as logits). The CS229 notes write a one-direction B by B form; SimCLR's NT-Xent (normalized temperature-scaled cross-entropy) uses all 2B views as anchors, cosine similarity, and a temperature τ. With B = 256, each anchor has 1 positive and 510 negatives.
- **What τ does inside the loss.** The gradient with respect to one negative's similarity is p_ij / τ, where p_ij is that negative's softmax weight among the anchor's candidates. Dividing by τ rescales every logit, so τ decides how the weight is split across the negatives: concentrated on the few most similar ones, or spread over all of them. Which split gives better features for a given use is an empirical question; lab 45 asks it for two uses.
- **Two outputs, two uses.** The encoder's output h feeds a small projection head whose output z is what the loss compares. SimCLR keeps h for downstream tasks and throws the head away (Chen et al. 2020, §4.2). Lab 45 scores retrieval on both.
- **The linear probe.** Freeze φ and fit only a linear classifier w on φ(x) with the task's labels (notes eq. 15.2). It measures what a simple readout can extract, so it compares representations, not training tricks. Fine-tuning updates φ too, starting from the pretrained weights (eq. 15.3 to 15.5, lab 01). LP-FT probes first, then fine-tunes from the probe, so a random head does not distort the features early on (Kumar et al. 2022, Lecture 12 from 1:00:25). LoRA (low-rank adaptation) trains only a low-rank update to frozen weights (notes §15.2, lab 40).
- **Yardsticks.** A probe score means little alone. The same probe on the same encoder at its initial weights, and on the raw pixels, separate what training added from what the architecture and the probe bring by themselves.
- **Semantic retrieval.** Precompute φ(d) for every document, embed the query, return the documents with the largest cosine similarity (notes §16.3, Lecture 13 from 49:27). A brute-force search costs O(N m) per query for N documents of m numbers; ANN (approximate nearest neighbour) indexes such as HNSW (hierarchical navigable small world graphs) trade a small chance of a miss for speed. Recall@k scores it: the share of queries with a relevant item in the top k. Lab 45 counts an item as relevant when its class matches the query's.

Key formulas (CS229 notes §15.1 and §16.2; Chen et al. 2020, eq. 1):

```
views            x̂_i = aug(x_i),  x̃_i = aug(x_i)          two independent draws per image
embeddings       h = f(x) (the encoder),  z = g(h) (the head),  u = z / ||z||
similarity       s_ij = u_i · u_j / τ                       over all 2B views, s_ii left out
NT-Xent          ℓ_i = -log( exp(s_i,p(i)) / Σ_(j ≠ i) exp(s_ij) ) = logsumexp_(j ≠ i) s_ij - s_i,p(i)
                 L = (1 / 2B) Σ_i ℓ_i,   p(i) = the other view of the same image
gradient         ∂ℓ_i / ∂s_ij = p_ij for a negative j,   p_i,p(i) - 1 for the positive;   ∂s_ij / ∂(u_i · u_j) = 1 / τ
linear probe     min_w (1 / n) Σ ℓ_task(y, w^T h(x)),   h frozen
recall@1         share of queries whose most similar gallery item is relevant
```

```mermaid
%% SimCLR in lab 45: two views per image, one shared encoder, a head that only the loss sees. After training, the frozen features feed a probe and a nearest-neighbour index. Red: the encoder, run on 2B views every step, the cost that grows with the batch.
flowchart LR
    X[("Unlabelled images<br/>a batch of B")]
    A["Two random views<br/>crop, flip, brightness, noise"]
    F["Encoder f<br/>small CNN, 2B forward passes"]
    G["Head g<br/>h to z"]
    S["Similarity matrix<br/>2B by 2B cosines over τ"]
    L["InfoNCE<br/>softmax over each row"]
    P["Linear probe<br/>logistic regression on h"]
    K[("Retrieval index<br/>embeddings of the gallery")]
    Y[("A few labels<br/>after training")]
    X -->|"images"| A
    A -->|"2B views"| F
    F -->|"h"| G
    G -->|"z"| S
    S -->|"logits"| L
    L -.->|"gradient"| F
    F -->|"frozen h"| P
    Y -->|"labels"| P
    F -->|"frozen h or z"| K
    class X,K,Y store
    class A,G,S,L,P service
    class F critical
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

- **Numbers.** Chen et al. 2020 (SimCLR) trained with batch sizes from 256 to 8,192; at 8,192 each positive pair has 16,382 negatives. CLIP (Radford et al. 2021) trained the same kind of loss on 400 M image and text pairs, so a photo and its caption share one embedding space (Lecture 13 pairs images with text from 39:50). Lecture 13 puts a typical batch at B = 128, 1,000 or 4,000 (from 46:09).
- **Comes back.** Lab 12 searched with sentence embeddings trained by this kind of loss, and lab 13 put a reranker after them. Section 19.3 of the LLM track works the same loss for text, with hard negatives and the two-stage pipeline: [`chapter 19`](../../llm-learning/chapters/19-retrieval-tools-and-compound-systems.md#193-dense-retrieval-contrastive-embeddings-and-two-stage-ranking). Lab 01 fine-tuned a pretrained network; lab 40 trained LoRA adapters.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 13 ([video](https://www.youtube.com/watch?v=lNTajqxxOn4)) to 53:30; Lecture 12 ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)) from 36:51 to the end. The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), chapter 15 and §16.1 to §16.3. Chen et al. 2020 ([arXiv 2002.05709](https://arxiv.org/abs/2002.05709)), §2 and §4.2.
- **Repo link.** An embedding whose cosine threshold decides a production merge: [`dedup-and-story-clustering.md` §8 "Level 5: story clustering"](../../hld/news-aggregator/deep-dives/dedup-and-story-clustering.md#8-level-5-story-clustering), the precision-first bullet. A new embedding model means a new threshold.
- **Trade-off.** Contrastive pretraining turns unlabelled data into features for many tasks at once, and into an index for search. It costs two forward passes per image and a batch large enough to hold many negatives. The augmentations are assumptions about what does not matter: a flip is harmless for a shoe and wrong for a digit 6 or a line of text, and a tight crop can cut out the one detail that is the label.

### Diffusion models

**Lab:** [46](labs/46-diffusion-from-scratch.md). From CS229 Lecture 11 (Spring 2026, [video](https://www.youtube.com/watch?v=dqUMCzWjZSI)), Lecture 12 to 34:00 ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)) and the CS229 notes, chapter 14. A diffusion model never learns to make data in one shot. It learns to undo a small, fixed amount of noise, and generates by undoing it many times, starting from pure noise.

- **The forward process is fixed.** Start from a data point x_0 and add a little Gaussian noise T times: x_t = sqrt(1 - β_t) x_(t-1) + sqrt(β_t) ε_t, with small β_t (notes eq. 14.3). Each step shrinks the point by sqrt(1 - β_t) and adds fresh noise of variance β_t, so Cov(x_t) = (1 - β_t) Cov(x_(t-1)) + β_t I (eq. 14.4): every step moves the covariance a little toward I while the signal fades. The variance stays fixed only for data that already have unit variance, which is why the notes assume normalized data; lab 46's ring has a larger variance per coordinate, so its variance shrinks toward 1 along the way. Nothing here is learned (Lecture 11 from 27:58): the model only has to learn to reverse a corruption you chose.
- **One jump instead of t steps.** Gaussians added to Gaussians stay Gaussian, so x_t given x_0 has a closed form: x_t = sqrt(ᾱ_t) x_0 + sqrt(1 - ᾱ_t) ε, with ᾱ_t = (1 - β_1)(1 - β_2)...(1 - β_t) (notes eq. 14.5, Lecture 11 from 16:42). Training uses this jump, so one training step costs one network call whatever t is. Lab 46's rebuild writes it and checks it against the chain.
- **ᾱ_T sets where sampling starts.** As ᾱ_T goes to 0, x_T forgets x_0 and becomes N(0, I) for every x_0 (eq. 14.10). Sampling starts from N(0, I) because the method assumes this. Since log(1 - β) ≈ -β for small β, ᾱ_T ≈ exp(-Σ β_t), so the sum of the betas is the number to check. Ho et al. used β from 1e-4 to 0.02 over T = 1,000, a sum of about 10; lab 46 uses the same sum over T = 100.
- **The reverse process is a chain of Gaussians.** p_θ(x_(t-1) | x_t) = N(μ_θ(x_t, t), σ_t² I), with σ_t² = β̃_t = (1 - ᾱ_(t-1)) / (1 - ᾱ_t) β_t, the variance of the true posterior q(x_(t-1) | x_t, x_0) (eq. 14.12 to 14.19). §14.4 gives the continuous-time reason for the Gaussian form: the time reverse of a diffusion is again a diffusion (Anderson 1982), and its drift contains the score, the gradient of the log density.
- **Predict the noise.** The ELBO (evidence lower bound) splits into one term per step (eq. 14.16). Each term compares two Gaussians with the same covariance, so it is a squared distance between means. Writing the mean through the noise, μ_θ = (x_t - β_t / sqrt(1 - ᾱ_t) ε_θ(x_t, t)) / sqrt(α_t) (eq. 14.23), turns every term into a weighted ||ε - ε_θ||². Ho et al. drop the weights: the loss is plain mean squared error on the noise (Lecture 12 from 26:31).
- **The training loop** (Ho et al. Algorithm 1, notes §14.3): draw x_0, draw t uniformly from 1 to T, draw ε, form x_t in one jump, take a gradient step on ||ε - ε_θ(x_t, t)||². The net sees t through an embedding, so one set of weights serves every noise level.
- **Sampling** (Algorithm 2): draw x_T ~ N(0, I), then for t = T down to 1 compute μ_θ and add σ_t ξ, with no noise at the last step (eq. 14.29). T steps cost T network calls.
- **Fewer steps.** Keep a subsequence of steps, for example every 10th, and give each jump from t to t' the beta 1 - ᾱ_t / ᾱ_(t'). ᾱ is unchanged at the kept steps, so each jump starts and ends at noise levels the net was trained on (respacing, Nichol and Dhariwal 2021). DDIM (denoising diffusion implicit models, Song et al. 2021) is a second route: it predicts x_0 from ε_θ and moves deterministically to the next kept step. Both reuse the trained net unchanged; the cost per sample is the number of kept steps.
- **Scoring a 2D sampler.** Images need learned metrics such as FID (Fréchet inception distance). In 2D you can count: the share of samples near a true mode, the number of modes hit, the spread within each mode, and MMD (maximum mean discrepancy), a kernel distance between two distributions. With a Gaussian kernel, its population value is 0 exactly when they match. An estimate from two finite samples scatters around the population value; lab 46's unbiased estimate leaves out each point's kernel with itself, so for two draws from one distribution it lands near 0 on either side. Together the four compare different aspects of two point clouds: where the mass sits, how tight each cluster is, and how the whole distribution matches.

Key formulas (CS229 notes, eq. 14.3, 14.5, 14.19, 14.23, 14.28 and 14.29):

```
one forward step     x_t = sqrt(1 - β_t) x_(t-1) + sqrt(β_t) ε_t
closed form          x_t = sqrt(ᾱ_t) x_0 + sqrt(1 - ᾱ_t) ε,      ᾱ_t = Π_(s ≤ t) (1 - β_s)
the start            ᾱ_T ≈ exp(-Σ_t β_t)      x_T ≈ N(0, I) only when ᾱ_T ≈ 0
training loss        L(θ) = || ε - ε_θ( sqrt(ᾱ_t) x_0 + sqrt(1 - ᾱ_t) ε , t ) ||²,   t ~ Uniform{1..T}
reverse mean         μ_θ(x_t, t) = ( x_t - β_t / sqrt(1 - ᾱ_t) · ε_θ(x_t, t) ) / sqrt(1 - β_t)
reverse step         x_(t-1) = μ_θ(x_t, t) + sqrt(β̃_t) ξ,   β̃_t = (1 - ᾱ_(t-1)) / (1 - ᾱ_t) · β_t,   ξ = 0 at t = 1
respaced jump        t to t':   β = 1 - ᾱ_t / ᾱ_(t'),  then the same two lines
DDIM jump            x̂_0 = ( x_t - sqrt(1 - ᾱ_t) ε_θ ) / sqrt(ᾱ_t),   x_(t') = sqrt(ᾱ_(t')) x̂_0 + sqrt(1 - ᾱ_(t')) ε_θ
```

```mermaid
%% A DDPM: training jumps from x_0 to a random noise level in one step and regresses the noise. Sampling starts from pure noise and calls the same net once per step. Red: the per-step network call, which sets the cost of every sample.
flowchart LR
    D[("Synthetic data x_0<br/>8 Gaussians on a ring")]
    SCH[("Schedule<br/>betas, alpha_bar")]
    J["Jump to x_t<br/>sqrt ab x_0 plus sqrt 1 minus ab eps"]
    NET["Noise predictor<br/>MLP with a t embedding"]
    L["Loss<br/>squared error on the noise"]
    Z[("x_T from N of 0, I")]
    STEP["Reverse step<br/>mean from eps, plus noise"]
    OUT[("Samples x_0")]
    D -->|"clean points"| J
    SCH -->|"alpha_bar at t"| J
    J -->|"x_t and t"| NET
    NET -->|"predicted noise"| L
    Z -->|"start"| STEP
    STEP -->|"x_t and t"| NET
    NET -->|"eps for this step"| STEP
    STEP -->|"after the last step"| OUT
    SCH -.->|"betas"| STEP
    class D,SCH,Z,OUT store
    class J,L service
    class STEP service
    class NET critical
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

- **Numbers.** Ho et al. 2020: T = 1,000, β from 1e-4 to 0.02, linear. Nichol and Dhariwal 2021 proposed the cosine schedule and respaced sampling, with fewer steps than training used. The CS229 notes give β_t "on the order of 10^-4 to 10^-2".
- **Comes back.** Lab 45's encoder is the other half of this module: one learns to map data to features, this one learns to map noise to data. In CS229 the ELBO here is the one from EM (expectation maximization) and the VAE (variational autoencoder), notes chapter 11.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 11 ([video](https://www.youtube.com/watch?v=dqUMCzWjZSI)), the whole lecture; Lecture 12 to 34:00 ([video](https://www.youtube.com/watch?v=_kREM2UAiJ8)). The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), chapter 14. Ho et al. 2020 ([arXiv 2006.11239](https://arxiv.org/abs/2006.11239)), Algorithms 1 and 2. Nichol and Dhariwal 2021, "Improved Denoising Diffusion Probabilistic Models" ([arXiv 2102.09672](https://arxiv.org/abs/2102.09672)), the section on sampling with fewer steps. Song et al. 2021, DDIM ([arXiv 2010.02502](https://arxiv.org/abs/2010.02502)).
- **Repo link.** Sampling cost is network calls times items: [`processing-pipeline-and-reprocessing.md` §7 "Two lanes, one GPU pool"](../../hld/streetview-ingestion/deep-dives/processing-pipeline-and-reprocessing.md#7-two-lanes-one-gpu-pool), the floor bullet and the workload table.
- **Trade-off.** A diffusion model buys stable training, a plain regression loss with no adversary and no learned encoder, with expensive sampling: one network call per step. Every speed-up (fewer steps, a different sampler, distillation into a few-step model) changes the sampler the net was trained for. Measure what it does on your own data, with metrics that catch more than one failure, before you bank the saving.
