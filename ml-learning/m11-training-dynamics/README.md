# Deep learning alchemy: training dynamics you can predict

> Seed noise, learning rate against batch size and weight decay, and sharpness, each predicted before a small model organism measures it.

Three 60-minute labs that bring Stanford CS312, Deep Learning Alchemy (Fall 2026, Hashimoto and Kotha, [course site](https://deep-learning-alchemy.github.io/), [playlist](https://www.youtube.com/playlist?list=PLXRTcAYPI4AU)), into this curriculum. CS312 teaches deep learning by prediction: students run a small "model organism" (d8, a 35 M-parameter transformer that trains in 10 to 15 minutes on one H100 GPU, graphics processing unit) and then take quizzes that ask for the outcome of a held-out experiment. That is this curriculum's method too, so each lab here uses a model organism small enough for the Mac: an MLP (multi-layer perceptron) on Fashion-MNIST in labs 50 and 52, and a 0.8 M-parameter character transformer in lab 51. The module builds on M6 and lab 39 and does not repeat them: lab 35 found a learning rate with lr_find and one-cycle, lab 36 measured activation statistics at init, lab 37 regularised a CNN (convolutional neural network), and lab 39 trained nanoGPT's character GPT (generative pre-trained transformer). Lab 50 is level B: you design the experiment. Lab 51 is level C and lab 52 is level S ([`../CLAUDE.md`](../CLAUDE.md#7-code-by-level) §7).

## Labs

| Lab | Title | Level | Runs on | Interview question | Status |
|---|---|---|---|---|---|
| [50](labs/50-seed-noise-and-paired-comparisons.md) | Seed noise and paired comparisons | B | cpu | A teammate's change beats the baseline by 0.3 points of accuracy on one training run. Do you ship it? What experiment would convince you, and how many runs does it cost? | todo |
| [51](labs/51-learning-rate-batch-size-and-weight-decay.md) | Learning rate, batch size and weight decay | C | mps | You move a training job from 8 GPUs to 32, so the global batch grows 4x. What happens to the best learning rate, what else do you retune, and how do you check it before the full run? | todo |
| [52](labs/52-sharpness-edge-of-stability-and-weight-averaging.md) | Sharpness, the edge of stability and weight averaging | S | cpu | When can you average two networks' weights into one model instead of serving both, and how do you measure the curvature of a loss with 90,000 weights? | todo |

At a lab's close, set its Status in three places: the lab file's header, this table and [`../README.md`](../README.md).

## Before you start

**Prerequisites.** M6 ([labs 34 to 37](../m6-deep-nets-on-a-mac/README.md)) and [lab 39](../m7-language-models/labs/39-gpt-from-scratch.md). Lab 50 also leans on lab 25's peeking result for its stop rule. Lab 51's model is a smaller cousin of lab 39's, and its schedule extends lab 35's one-cycle. Lab 52 starts from the 2 / curvature stability rule in lab 35's concept section.

**Base install.** Follow [`../README.md`](../README.md): Python 3.13 in `~/.venvs/ml` with every pin. One install serves every module.

**Extra packages: none.** The three labs use `torch==2.14.1`, `numpy`, `pandas`, `pyarrow`, Pillow and `scipy==1.18.1` from the base install.

**Data.** Download each dataset once, from this folder. Files land under `~/ml-data/`, never in the repo. If lab 36 or lab 39 already fetched a file, `--download` lists it and moves on.

| Lab | Dataset | Download | Licence | Command |
|---|---|---|---|---|
| 50 | Fashion-MNIST parquet: 60,000 train and 10,000 test images at 28x28. The lab uses the first 10,000 training images and all test images. Shared with lab 36 | 36.11 MB | MIT | `python ../m6-deep-nets-on-a-mac/scripts/36_initialization.py --download` (lab 50 has no script until its session) |
| 51 | TinyShakespeare `input.txt`, 1,115,394 characters. Shared with labs 38 and 39 | 1.1 MB | The text is public domain; char-rnn's Readme says MIT, though the repo has no LICENSE file | `python scripts/51_learning_rate_batch_size_and_weight_decay.py --download` |
| 52 | The same Fashion-MNIST files: training rows 0 to 5,999 and test rows 0 to 1,999 | 0 MB if lab 36 or 50 fetched them, else 36.11 MB | MIT | `python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --download` |

```
$ source ~/.venvs/ml/bin/activate
$ cd ml-learning/m11-training-dynamics
$ python ../m6-deep-nets-on-a-mac/scripts/36_initialization.py --download
$ python scripts/51_learning_rate_batch_size_and_weight_decay.py --download
$ python scripts/52_sharpness_edge_of_stability_and_weight_averaging.py --download
```

About 37 MB of downloads in all, none if M6 and M7 ran first.

**Smoke.** Before each session, run that lab's `--smoke`. It prints `SMOKE <name> ok` lines and no values. Lab 51's passes with its TODO still open. Lab 50's script does not exist before its session: you start it in section 3, and its smoke runs then.

**GPU lab, 51.** Lab 51 trains on the Apple GPU through MPS (Metal Performance Shaders), PyTorch's backend for it. Close other GPU-heavy apps and run nothing else GPU-heavy beside it. Leave `PYTORCH_ENABLE_MPS_FALLBACK` unset ([`../CLAUDE.md`](../CLAUDE.md#10-running-scripts) §10). Labs 50 and 52 run on the CPU (central processing unit).

## Concepts (read after the lab)

Each section is the second contact for its lab, 1 to 3 days later, together with the CS312 lecture it names. The sections hold mechanisms, formulas and published figures. The numbers come from your own runs.

### Seed noise and paired comparisons

**Lab:** [50](labs/50-seed-noise-and-paired-comparisons.md). From CS312 Lecture 2, "Run-to-run variance and paired tests". One config trained twice gives two numbers. A comparison of two configs is a difference of such numbers, so its noise depends on how each arm's runs are seeded.

- **Sources of randomness.** A run draws its starting weights (the init) and its batch order. On a GPU the order of floating-point sums adds a third source, hardware nondeterminism. Augmentation and dropout add more. CS312 Assignment 1, Problem 3, isolates each source in turn.
- **Amplification.** Assignment 1, Problem 4, changes one token of the training data with every seed fixed, and measures how far apart the two runs end. It asks how a tiny difference at step 0 grows over training.
- **Run-to-run spread.** The sample std of the final metric over n seeds at one config: the noise floor of a single run. The difference of two independent runs has a std sqrt(2) times larger.
- **The variance of a difference.** Var(B − A) = Var(A) + Var(B) − 2 Cov(A, B). Independent runs have no covariance. Paired runs, where run k of B uses the same init seed and order seed as run k of A, have whatever covariance the shared seeds leave after training, and lab 50 measures it. With equal variances σ² and correlation ρ, Var(B − A) = 2σ²(1 − ρ).
- **What sets ρ.** How long two trajectories that start together stay together: the size of the change, when it starts to act, the step size, the run length, and how the metric responds to small changes in the weights (a smooth loss, or a count of argmax flips such as accuracy).
- **Runs needed.** The standard error of a mean difference over n pairs is std(B − A) / sqrt(n). For a target error, the runs needed scale with Var(B − A).
- **One-run verdicts.** With a true gap δ and a difference std s, one run per arm names the wrong winner with probability Φ(−|δ| / s), where Φ is the standard normal's cumulative distribution. The A/A gap, between two runs of one config, shows how large a "win" noise alone produces.
- **A truth needs its own runs.** Grade verdicts against a direction measured on seeds the verdicts never use. A truth estimated from the graded runs themselves leans toward agreeing with them.
- **Stop rule.** Fix the number of pairs before the first run. Stopping at the first p below 0.05 inflates false positives ([lab 25](../m4-production-ml-payments/labs/25-experiments-with-late-labels.md)).
- **Sweeps are comparisons too.** Lab 51 starts every learning rate at one seed from the same weights and batch order, so the gaps between its rates are paired comparisons.

Key formulas (the first three are the form lab 50's rebuild checks):

```
d_k = a_k - b_k                          run k of a and of b share their seeds
t = mean(d) / (sd(d) / sqrt(n))          sd divides by n - 1; t has n - 1 degrees of freedom
CI = mean(d) +/- q * sd(d) / sqrt(n)     q = the (1 + confidence) / 2 quantile of that t distribution
Var(b - a) = Var(a) + Var(b) - 2 Cov(a, b)
P(wrong one-run verdict) = Phi(-|delta| / s)
```

```mermaid
%% Lab 50's design. Run k of each arm takes its weights and batch order from seeds. Paired, B's run k reuses A's seeds. Unpaired, B's runs draw their own. The lab compares the spread of the two differences.
flowchart LR
    SEED["Run seed k"]
    FRESH["Fresh seed"]
    INIT[("Weights at step 0")]
    ORD[("Batch order")]
    RA["Run A k<br/>lr 0.05"]
    RB["Run B k paired<br/>lr 0.0625"]
    RU["Run B k unpaired<br/>lr 0.0625"]
    DP{"B minus A<br/>paired"}
    DU{"B minus A<br/>unpaired"}
    SD["Std of each<br/>difference over k"]
    SEED -->|"init seed"| INIT
    SEED -->|"order seed"| ORD
    INIT -->|"same start"| RA
    INIT -->|"same start"| RB
    ORD -->|"same batches"| RA
    ORD -->|"same batches"| RB
    FRESH -->|"own init and order"| RU
    RA -->|"test loss"| DP
    RB -->|"test loss"| DP
    RA -->|"test loss"| DU
    RU -->|"test loss"| DU
    DP -->|"48 differences"| SD
    DU -->|"48 differences"| SD
    class SEED,FRESH client
    class INIT,ORD store
    class RA,RB,RU,SD service
    class DP,DU decision
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

Published figures:

- CS312 Lecture 2 ([video](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2427s)), on its d8 language model: data order, init and augmentation each give about the same final variance, and turning all of them on barely adds more. Lab 50's init-only and order-only record lines test the first half of that claim on a different organism.
- CS312 quiz review ([Q1 at 1:40](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=100s)): the seed-to-seed std of d8's validation loss, and the size of difference the staff treat as real. Watch it and compare with your P1.

Trade-off: pairing costs no extra compute. It needs arms that can share a seed: the same parameter shapes and the same data pipeline, so a change of architecture shares only the batch order. A paired comparison answers a narrower question, the effect at these seeds, so the number of pairs still sets how far the answer generalizes. A held-out truth costs a set of runs that grade the others and are never graded themselves.

**Second contact:** CS312 Lecture 2, "Sources of randomness in training" ([40:27](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2427s)), "Training as chaos and Edge of Stability" ([44:00](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2640s)) and "Run-to-run variance and paired tests" ([49:58](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=2998s)). The quiz review, Q1 and Q8 ([28:13](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=1693s)). Assignment 1, "Stochasticity", Problems 3 and 4 ([a1_basics.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a1_basics.pdf)). Summers and Dinneen, "Nondeterminism and Instability in Neural Network Optimization" (2021, [arXiv 2103.04514](https://arxiv.org/abs/2103.04514)).

**Repo:** [`hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md`](../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#5-proving-a-model-before-it-declines-anyone) §5 "Proving a model before it declines anyone". Shadow mode scores every payment with both the champion and the challenger, so each payment is a pair. The canary splits payments by hash, so its arms are independent samples.

### Learning rate, batch size and weight decay

**Lab:** [51](labs/51-learning-rate-batch-size-and-weight-decay.md). From CS312 Lectures 2 and 3. A best peak rate is tuned for one setting, and the batch size, the schedule and the way weight decay enters the update are all part of that setting. Sweep the rate on a log grid, and know which of those choices the sweep assumed.

- **Log-spaced sweeps.** Final loss is roughly a bowl in log(lr) (the Step Law sweeps in Lecture 2). So sweep on a multiplicative grid, then fit a parabola through the best point and its two neighbours to read an optimum between grid points.
- **Warmup.** At step 0 the weights are random and Adam's second-moment estimate rests on one batch, so a full-size first step can blow up activations. A linear warmup grows the rate over the first steps. CS312's quiz review found that a longer warmup raised both the best rate and the tolerance for high rates on d8. Pre-norm transformers, like lab 51's, are less dependent on warmup than post-norm ones (Xiong et al. 2020, [arXiv 2002.04745](https://arxiv.org/abs/2002.04745)).
- **Cosine against WSD.** Cosine decay needs the total step count before the run starts. WSD (warmup-stable-decay) holds the peak and decays only over a last fraction (MiniCPM, [arXiv 2404.06395](https://arxiv.org/abs/2404.06395)). Any stable-phase checkpoint can be cooled down, so one run serves several budgets. In the river-valley picture (Lecture 5, Wen et al. 2024, [arXiv 2410.05192](https://arxiv.org/abs/2410.05192)), a high rate bounces between the valley walls while it makes progress along the floor, and the decay drops the weights to the floor.
- **Batch size and noise.** A batch of B averages B per-example gradients, so the gradient noise variance falls as 1 / B. Several rules tie the best rate to the batch. For SGD (stochastic gradient descent) in the noise-dominated regime, the noisy quadratic model gives a linear rule (Goyal et al. 2017; Zhang et al. 2019, [arXiv 1907.04164](https://arxiv.org/abs/1907.04164)). For Adam, whose update is normalized, a square-root rule is the usual theory.
- **The ceiling.** No rule passes the stability limit: on a quadratic, the rate must stay below 2 over the largest curvature (lab 52). Past the critical batch size, more examples per step buy little (McCandlish et al. 2018, [arXiv 1812.06162](https://arxiv.org/abs/1812.06162)). Which regime a given model, budget and batch are in is the empirical question.
- **Fixed tokens or fixed steps.** At a fixed token budget, 4x the batch means a quarter of the steps. At a fixed step count, it means 4x the data. The two budgets ask different questions.
- **AdamW against Adam with L2.** Adam divides each coordinate's step by the square root of its running mean square gradient. With an L2 penalty, `torch.optim.Adam(weight_decay=λ)` adds λw to the gradient before that division, so the decay is normalized along with the data's gradient. AdamW applies w ← w − lr · λ · w outside the normalization (Loshchilov and Hutter 2019). For plain SGD the two are one update. For Adam they differ, and how much depends on the size of λw next to each coordinate's data gradient.
- **What weight decay controls.** LayerNorm makes the loss blind to a weight matrix's scale. Gradients are then orthogonal to the weights, each step pushes the norm outward, and the effective step, lr / |w|², shrinks. Weight decay balances the growth. Lecture 3 argues that in one-pass pretraining weight decay mainly sets this effective rate, not model complexity.

Key formulas (the first three are the form lab 51's TODO and rebuild check):

```
warmup:   lr_t = peak * (t + 1) / W                                            t < W
cosine:   lr_t = floor + (peak - floor) * (1 + cos(pi * j / n)) / 2           j = t - W, n = T - W - 1
wsd:      lr_t = peak until step T - D, then peak - (peak - floor) * j / (D - 1)
Adam:     m = b1 m + (1 - b1) g,  v = b2 v + (1 - b2) g^2,  u = m_hat / (sqrt(v_hat) + eps)
AdamW:    w <- w - lr * u - lr * lambda * w                                   decay outside the normalization
Adam+L2:  g <- g + lambda * w, then w <- w - lr * u                           decay inside it
noise:    Var(batch mean gradient) = Var(one example's gradient) / B
```

```mermaid
%% One Adam step with the two ways weight decay can enter. The schedule sets the rate. AdamW's decoupled decay acts outside the normalization. L2 adds the decay to the gradient, inside it.
flowchart LR
    G["Batch gradient g"]
    L2["g plus lambda w<br/>Adam weight_decay"]
    MV[("Adam moments<br/>m and v")]
    DIR["Direction<br/>m over sqrt v"]
    SCHED["lr_at<br/>warmup, cosine or WSD"]
    DEC["Decoupled decay<br/>lr times lambda w"]
    STEP["Weight update"]
    W[("Weights")]
    G -->|"AdamW path"| MV
    G -->|"L2 path"| L2
    L2 -->|"decay inside the moments"| MV
    MV -->|"normalized"| DIR
    DIR -->|"lr times direction"| STEP
    SCHED -->|"lr at step t"| STEP
    DEC -->|"AdamW only"| STEP
    STEP -->|"new w"| W
    class SCHED,G,DIR,DEC,STEP service
    class MV,W store
    class L2 decision
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

Published figures:

- CS312 quiz review on d8 ([Q4 at 11:48](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=708s)): a WSD cooldown over about 20% of training got within 0.02 loss of the best schedule. The staff note that the fraction depends on the setting. Lab 51's WSD record run uses the same 20%.
- The same review ([Q5 at 15:40](https://www.youtube.com/watch?v=GaUI0MqNx-Q&t=940s)): the best warmup on d8 was 20% to 30% of training, far above the 1% default.
- CS312 optimization quiz review ([Q2 at 5:04](https://www.youtube.com/watch?v=hpkd9OYyrXU&t=304s)): on d8 the lowest loss lies along a diagonal where lr x weight decay is constant.
- Loshchilov and Hutter, "Decoupled Weight Decay Regularization" (2019, [arXiv 1711.05101](https://arxiv.org/abs/1711.05101)): L2 and weight decay are the same for SGD and not for adaptive methods, and decoupling separates the choice of the decay from the choice of the rate.

Trade-off: a sweep costs one full run per grid point, and its answer holds for the batch, schedule and parameterization it ran with, so most teams sweep the rate only and keep the rest fixed. Gradient accumulation keeps the global batch fixed when the hardware changes, at the price of wall-clock time, so a tuned recipe stays the recipe it was tuned as. WSD trades cosine's fixed horizon for the freedom to stop at any checkpoint. Which optimizer class receives a `weight_decay` argument decides where the decay acts, and neither choice raises an error.

**Second contact:** CS312 Lecture 3 ([video](https://www.youtube.com/watch?v=wdjnAOrS7f8)): "Anatomy of SGD" ([3:09](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=189s)), "AdamW recap and decoupled weight decay" ([11:12](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=672s)), "The noisy quadratic model" ([22:03](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=1323s)), "Steady-state loss and critical batch size" ([27:32](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=1652s)) and "Norm growth and effective learning rate" ([59:28](https://www.youtube.com/watch?v=wdjnAOrS7f8&t=3568s)). Lecture 2, "Step Law: learning rate and batch size" ([16:37](https://www.youtube.com/watch?v=tc5AVfyWkVs&t=997s)). The optimization quiz review, Q7 on large-batch scaling ([17:12](https://www.youtube.com/watch?v=hpkd9OYyrXU&t=1032s)). Assignment 2, Problems 1 and 3.2 ([a2_hyperparameter_scaling.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a2_hyperparameter_scaling.pdf)). Goyal et al. 2017 ([arXiv 1706.02677](https://arxiv.org/abs/1706.02677)).

**Repo:** [`hld/cluster-manager/solution.md`](../../hld/cluster-manager/solution.md#1011-evolution) §10.11 "Evolution", the "GPUs and gang scheduling" bullet: a distributed training job needs all N GPUs at once. When fewer are free, the global batch shrinks unless gradient accumulation makes up the difference, and a learning rate tuned at the old batch has to be checked at the new one.

### Reading only: µP and Muon

**No lab.** CS312 Lecture 4, "µP & Muon: Scaling Optimizers to Infinite Width" ([video](https://www.youtube.com/watch?v=bZCbIoeY1fQ)), asks how to set each layer so that the best learning rate stays put when a model widens: the transfer problem behind lab 51's sweeps. Read it after lab 51.

- **µP (muP, maximal update parameterization).** Pick each layer's init scale, output multiplier and learning rate (the abc-parameterization) so that, as width grows, activations stay stable and every layer still learns features. The payoff: the best learning rate tuned on a narrow model transfers to a wide one (Yang et al., Tensor Programs V, [arXiv 2203.03466](https://arxiv.org/abs/2203.03466); Everett et al. 2024, [arXiv 2407.05872](https://arxiv.org/abs/2407.05872)). Assignment 2, Part 4, derives Kaiming init and µP from the same stability argument as lab 36.
- **Muon.** For each weight matrix, take the momentum and replace its singular values with ones (U Vᵀ from its singular value decomposition), which is steepest descent inside an operator-norm ball. A quintic Newton-Schulz iteration of matrix products approximates it without the decomposition. Scalars, embeddings and the output head stay on AdamW ([Keller Jordan's post](https://kellerjordan.github.io/posts/muon/)). The lecture notes that what seems to matter is boosting the small singular directions, not exact orthogonalization.
- **Chapters:** "µP and Tensor Programs: learning rate transfer" ([43:17](https://www.youtube.com/watch?v=bZCbIoeY1fQ&t=2597s)), "From µP to Muon: operator norm descent" ([49:33](https://www.youtube.com/watch?v=bZCbIoeY1fQ&t=2973s)), "Muon in practice: Newton-Schulz iteration" ([54:28](https://www.youtube.com/watch?v=bZCbIoeY1fQ&t=3268s)).

### Sharpness, the edge of stability and weight averaging

**Lab:** [52](labs/52-sharpness-edge-of-stability-and-weight-averaging.md). From CS312 Lectures 5 and 6. Sharpness is the curvature of the loss along its steepest upward direction. Lab 52 measures it during training, next to the bound a quadratic sets, and then asks what averaging two nets' weights does.

- **Hessian and sharpness.** The Hessian H is the matrix of second derivatives of the loss over all weights. Its largest (most positive) eigenvalue, λ_max, is the curvature along the steepest upward direction: the sharpness. H can also have negative eigenvalues, directions where the loss curves down. A saddle point has both.
- **The quadratic rule.** Along a direction of curvature h, one gradient step multiplies the distance to the bottom by (1 − η h), where η is the step size. The distance shrinks only while η h < 2 (lab 35's concept section).
- **Curvature moves.** The Hessian depends on where the weights are, so λ_max is not a constant of the model: every step can move it. CS312 Lecture 6 and Cohen et al. 2021 study how full-batch gradient descent moves it relative to 2 / η.
- **Adam and minibatches.** For Adam, the curvature that sets stability is the preconditioned Hessian, scaled by Adam's per-coordinate step sizes (CS312 Assignment 3). Minibatch noise adds its own fluctuations, which is why lab 52 uses full batches.
- **Hessian-vector products.** Pearlmutter's trick: H v is the gradient of (gradient · v), about the cost of two backward passes, so H is never formed.
- **Power iteration and the shift.** Repeating v ← H v / |H v| converges to the eigenvalue of largest size, at a rate set by the ratio of the two largest sizes. When a negative eigenvalue is the largest in size, the estimate comes out negative. Then shift: iterate on H + c I with c = |estimate|, which moves every eigenvalue up by c, and subtract c from the new estimate. Warm starts from the last vector help, and Lanczos iteration gets there in fewer products (CS312 Assignment 3).
- **Weight averaging and the barrier.** A weight average of two nets is the midpoint of the straight line between their weight vectors. The midpoint barrier compares its loss with the mean of the endpoints' losses: positive when the line climbs over higher loss, zero or below when it stays low (CS312 Assignment 3, Problem 1). Hidden units can be reordered without changing a net's function, so two nets can compute similar functions with weight vectors far apart. Ainsworth et al. 2022 match the units by a permutation before averaging.
- **Ensembles are not averages.** An ensemble averages the outputs, not the weights, at the cost of one forward pass per model.
- **Flat minima.** SAM (sharpness-aware minimization) minimizes the worst loss in a small ball around the weights ([arXiv 2010.01412](https://arxiv.org/abs/2010.01412)). Whether flatter means better generalization is debated: rescaling the weights behind a normalization layer changes the sharpness without changing the function (Assignment 3, Problem 4b).

Key formulas (the first three are the form lab 52's rebuild checks):

```
H v = grad_w( grad_w L(w) . v )                     a Hessian-vector product, no H formed
v <- H v / |H v|,  lambda = v . H v                 power iteration, |v| = 1: the eigenvalue largest in size
if lambda < 0:  lambda_max = top(H + c I) - c       c = |lambda|, the shift
one step along curvature h:  d <- (1 - eta h) d     stable while eta h < 2
w_avg = (w_1 + w_2) / 2;  barrier = L(w_avg) - (L(w_1) + L(w_2)) / 2
```

```mermaid
%% Top: one sharpness measurement, by power iteration on Hessian-vector products with a shift when the estimate is negative. Bottom: the two ways lab 52 combines two nets.
flowchart LR
    L["Training loss<br/>at step t"]
    G["Gradient g<br/>create_graph on"]
    HV["H v<br/>gradient of g dot v"]
    N["Normalize v"]
    RQ{"v dot H v<br/>negative?"}
    SH["Shift<br/>H v plus c v"]
    S[("Sharpness<br/>at step t")]
    B["Compare with<br/>2 over eta"]
    N1["Net 1"]
    N2["Net 2"]
    AV["Weight average<br/>the midpoint"]
    EN["Ensemble<br/>mean of outputs"]
    M["Test accuracy<br/>and barrier"]
    L -->|"backward once"| G
    G -->|"times v"| HV
    HV -->|"repeat"| N
    N -->|"next v"| HV
    HV -->|"after the last step"| RQ
    RQ -->|"yes"| SH
    SH -->|"top minus c"| S
    RQ -->|"no"| S
    S -->|"every 100 steps"| B
    N1 -->|"weights"| AV
    N2 -->|"weights"| AV
    N1 -->|"outputs"| EN
    N2 -->|"outputs"| EN
    AV -->|"score"| M
    EN -->|"score"| M
    class L,G,HV,N,SH,B,N1,N2,AV,EN,M service
    class S store
    class RQ decision
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

Published figures:

- CS312 Assignment 3 ([a3_optimization2.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a3_optimization2.pdf)): one Hessian-vector product on its 64-sequence probe of the d8 model takes about 2 s on an H100, so a measurement is budgeted in products. Its Problem 1 counts weight averaging as working when the midpoint barrier on validation loss is at most 0.01.

Trade-off: one sharpness reading costs about 20 Hessian-vector products, about 40 backward passes, so it is a diagnostic for small models and probe sets, not a metric to log every step at scale. A weight average gives one model at one model's inference cost, and whether it keeps the endpoints' quality depends on the barrier between them. An ensemble costs a forward pass per member and does not depend on the barrier. Measure the barrier before shipping an average.

**Second contact:** CS312 Lecture 6, "Sharpness, Edge of Stability & Flat Minima" ([video](https://www.youtube.com/watch?v=Om_E0KNlXrE)), the whole lecture. Lecture 5 ([video](https://www.youtube.com/watch?v=yYdwC786e1A)): the two chapters on weight averaging ([7:24](https://www.youtube.com/watch?v=yYdwC786e1A&t=444s) and [8:56](https://www.youtube.com/watch?v=yYdwC786e1A&t=536s)), "Permutation symmetry and weight matching" ([19:56](https://www.youtube.com/watch?v=yYdwC786e1A&t=1196s)), "Hessian crash course" ([26:14](https://www.youtube.com/watch?v=yYdwC786e1A&t=1574s)) and "River valley" ([38:26](https://www.youtube.com/watch?v=yYdwC786e1A&t=2306s)). Assignment 3, Problems 1 and 3. Cohen et al. 2021 ([arXiv 2103.00065](https://arxiv.org/abs/2103.00065)). Lewkowycz et al. 2020, the catapult mechanism ([arXiv 2003.02218](https://arxiv.org/abs/2003.02218)). Wortsman et al. 2022, model soups ([arXiv 2203.05482](https://arxiv.org/abs/2203.05482)). Frankle et al. 2020, linear mode connectivity ([arXiv 1912.05671](https://arxiv.org/abs/1912.05671)). Ainsworth et al. 2022, Git Re-Basin ([arXiv 2209.04836](https://arxiv.org/abs/2209.04836)). Central flows ([arXiv 2410.24206](https://arxiv.org/abs/2410.24206)).

**Repo:** [`hld/payments-risk-decisioning/deep-dives/latency-budget-and-hot-path.md`](../../hld/payments-risk-decisioning/deep-dives/latency-budget-and-hot-path.md#1-the-100-ms-line-by-line) §1 "The 100 ms, line by line": the model's row is one in-process model at a few milliseconds. An ensemble of two doubles that row, which §5 avoids for the shadow challenger by scoring it after the response. One averaged model keeps the row as it is.
