# Classical models: the CS229 core

> Least squares three ways, generative against discriminative classifiers, Gaussian mixtures with EM (expectation-maximization) and PCA (principal component analysis), and double descent: the supervised and unsupervised core of Stanford CS229, each one predicted, then measured on the CPU (central processing unit).

Four 60-minute labs that bring the classical core of Stanford CS229, Machine Learning (Spring 2026, [playlist](https://www.youtube.com/playlist?list=PLaqpC4kq8Gpw), [notes by Ma and Ng](https://cs229.stanford.edu/main_notes.pdf)), into this curriculum. The rest of the curriculum used these models as tools. Lab 03 fit logistic regression and LightGBM, lab 18 ran k-means, lab 28 wrote an SGD (stochastic gradient descent) step, lab 29 wrote softmax and cross-entropy, lab 33 read one PCA axis and lab 37 regularised a CNN (convolutional neural network). This module opens them up. Lab 41 solves one least-squares problem by the normal equations, by gradient descent and by Newton's method. Lab 42 puts a generative classifier, Naive Bayes, against a discriminative one, logistic regression, at two training-set sizes. Lab 43 writes EM for a Gaussian mixture and runs PCA by SVD (singular value decomposition). Lab 44 sweeps a random-feature model through the point where it can just fit its training set. Classical probabilistic models are a new family of ideas, so lab 41 restarts the fading at level W before the module moves to C and S ([`../CLAUDE.md`](../CLAUDE.md#7-code-by-level) §7).

## Labs

| Lab | Title | Level | Runs on | Interview question | Status |
|---|---|---|---|---|---|
| [41](labs/41-linear-regression-three-ways.md) | Linear regression three ways: normal equations, gradient descent and Newton | W | cpu | When would you fit a linear model with the normal equations, with gradient descent or with Newton's method, and what breaks each one? | todo |
| [42](labs/42-generative-vs-discriminative.md) | Generative vs discriminative: Naive Bayes against logistic regression | C | cpu | You have 50 labelled examples of a new spam campaign today and will have thousands in a month. Naive Bayes or logistic regression today, and when do you switch? | todo |
| [43](labs/43-gmm-em-and-pca.md) | Gaussian mixtures, EM and PCA | C | cpu | Your k-means customer segments do not match what the business sees. When do you switch to a Gaussian mixture, and how do you know EM found a good answer? | todo |
| [44](labs/44-double-descent.md) | Double descent: random features through the interpolation threshold | S | cpu | A model with more parameters did worse offline than a smaller one. Do you stop scaling? What experiment tells you whether you are sitting on an interpolation peak? | todo |

At a lab's close, set its Status in three places: the lab file's header, this table and [`../README.md`](../README.md).

## Before you start

**Prerequisites.** [Lab 28](../m5-under-the-hood/labs/28-sgd-by-hand.md) (a gradient step by hand, and what a large learning rate does) and [lab 29](../m5-under-the-hood/labs/29-softmax-and-cross-entropy.md) (softmax, cross-entropy and logits). Lab 43 also needs [lab 18](../m3-more-of-the-map/labs/18-clustering-hygiene.md), which ran k-means and its scaling traps. Lab 44 reuses lab 36's Fashion-MNIST files and leans on lab 37's train-validation gap.

**Base install.** Follow [`../README.md`](../README.md): Python 3.13 in `~/.venvs/ml` with every pin. One install serves every module.

**Extra packages: none.** The four labs use `numpy==2.5.4`, `scipy==1.18.1`, `scikit-learn==1.9.1`, `pandas`, `pyarrow` and Pillow from the base install. No torch: every model here is a few lines of numpy, checked against scikit-learn.

**Data.** Download each dataset once, from this folder. Files land under `~/ml-data/`, never in the repo. If lab 36, 50 or 52 already fetched Fashion-MNIST, lab 44's `--download` lists the files and moves on.

| Lab | Dataset | Download | Licence | Command |
|---|---|---|---|---|
| 41 | California housing, OpenML 537 "houses": 20,640 census block groups, 8 features and the median house value | about 0.5 MB | OpenML "Public" | `python scripts/41_linear_regression_three_ways.py --download` |
| 42 | 20 Newsgroups, bydate split, from Jason Rennie's page. The lab uses 2 of the 20 groups: 1,168 training and 777 test posts. Plus synthetic 2-D data for the GDA (Gaussian discriminant analysis) record lines | 14.5 MB, about 98 MB unpacked | none stated | `python scripts/42_generative_vs_discriminative.py --download` |
| 43 | Synthetic: three stretched 2-D Gaussian blobs, 1,200 points, built at run time | 0 MB | none needed | `python scripts/43_gmm_em_and_pca.py --download` (it only says so) |
| 44 | Fashion-MNIST parquet: the lab draws 1,000 of the first 10,000 training images and scores the first 2,000 test images. Shared with labs 36, 50 and 52 | 0 MB if lab 36, 50 or 52 fetched it, else 36.11 MB | MIT | `python scripts/44_double_descent.py --download` |

```
$ source ~/.venvs/ml/bin/activate
$ cd ml-learning/m8-classical-models
$ python scripts/41_linear_regression_three_ways.py --download
$ python scripts/42_generative_vs_discriminative.py --download
$ python scripts/43_gmm_em_and_pca.py --download
$ python scripts/44_double_descent.py --download
```

About 51 MB of downloads in all, 15 MB if M6 ran first.

**Smoke.** Before each session, run that lab's `--smoke`. It prints `SMOKE <name> ok` lines and no values. The level C starters (42 and 43) pass it with their TODO still open, and the level S starter (44) passes it before you write any code.

**Order.** 41, 42, 43, 44. Lab 44 reuses lab 41's minimum-norm and ridge solutions.

**Averages, not single runs.** Some numbers here move with one random draw. Lab 42 averages 60 random training sets per seed for P1, and lab 44 averages 3 draws of the random features per seed. The lab files say where.

## Concepts (read after the lab)

Each section is the second contact for its lab, 1 to 3 days later, together with the CS229 lecture it names. The sections hold mechanisms, formulas and published figures. The numbers, and every comparison the labs ask you to predict, come from your own runs and the debriefs.

### Linear regression three ways

**Lab:** [41](labs/41-linear-regression-three-ways.md). From CS229 Lecture 2 ([video](https://www.youtube.com/watch?v=cmNIMjPYdgM)) and Lecture 3 ([video](https://www.youtube.com/watch?v=uJF_gL3jhxI)), Spring 2026, and the CS229 notes, chapter 1 and §2.4. One least-squares cost, J(θ) = ½ Σ (θᵀx⁽ⁱ⁾ − y⁽ⁱ⁾)², and several ways to its minimum. This section holds the general formulas. What each solver did on this data, and the answers to the script's `# Q:` prompts, are in the lab's debrief.

- **Why squares.** Assume y = θᵀx + ε with ε drawn from N(0, σ²), independently for every example. The log-likelihood of θ is a constant minus Σ (y⁽ⁱ⁾ − θᵀx⁽ⁱ⁾)² / 2σ², so maximum likelihood is least squares (notes §1.3, Lecture 3 from 32:17). Another noise model gives another loss: that is the step to GLMs below.
- **The normal equations.** ∇J = XᵀXθ − Xᵀy. Setting it to 0 gives XᵀXθ = Xᵀy (notes §1.2, Lecture 2 from 1:11:05). Lecture 2 takes up the case where XᵀX is not invertible from 1:15:22. Cost: about n d² to form XᵀX and d³ to solve it. Numerical code solves the system by a factorization; it never forms the inverse.
- **Gradient descent.** θ := θ − α ∇J / n, here on the whole training set (batch). Its Hessian is H = XᵀX / n, with eigenvalues λ_min to λ_max and condition number κ = λ_max / λ_min. Lecture 2 discusses the learning rate α from 37:33, and lab 35 measured how a network's loss responds to it.
- **Newton's method.** θ := θ − H⁻¹∇J (notes §2.4, Lecture 3 from 47:57). In one dimension it finds a zero of the derivative by following the tangent line to where it crosses 0. In many dimensions the Hessian takes the place of the second derivative. For logistic regression, ∇ = Xᵀ(p − y) / n and H = Xᵀ diag(p(1 − p)) X / n, with p the predicted probabilities. Near an optimum Newton converges quadratically: the number of correct digits roughly doubles per step.
- **The cost of Newton.** A Newton step costs about n d² + d³, against n d for a gradient step and b d for a minibatch of b (Lecture 3 from 55:44). With d in the tens, Newton or its cousin L-BFGS (limited-memory Broyden-Fletcher-Goldfarb-Shanno) is what statistics packages run. With millions of parameters, d³ rules it out, and SGD is the workhorse.
- **Ridge.** (XᵀX + λI)θ = Xᵀy. Every eigenvalue of XᵀX moves up by λ. The intercept is usually left out of the penalty, as in scikit-learn's `Ridge`.
- **Least squares by SVD.** Write X = U diag(s) Vᵀ. `np.linalg.lstsq` returns θ = V diag(1/s) Uᵀ y over the singular values above a small cutoff, X⁺y with X⁺ the pseudo-inverse. Among all θ with the lowest squared error, it is the one with the smallest |θ|. Lab 44 is built on this solution.
- **Reading: exponential families and GLMs.** Lecture 4 ([video](https://www.youtube.com/watch?v=8gVi4Rk21Eg)) from 0:09, the notes, chapter 3. A distribution is in the exponential family if p(y; η) = b(y) exp(ηᵀT(y) − a(η)), with η the natural parameter and T(y) the sufficient statistic (Lecture 4 from 4:40). A GLM (generalized linear model) assumes y given x is in that family with η = θᵀx, and predicts h(x) = E[T(y) | x] (from 28:08). A Gaussian gives least squares, a Bernoulli gives logistic regression, a categorical gives softmax regression (lab 29), and a Poisson gives a model for counts. For every one of them the log-likelihood gradient is Σ (y⁽ⁱ⁾ − h(x⁽ⁱ⁾)) x⁽ⁱ⁾, the same form as the LMS (least mean squares) update.

Key formulas (CS229 notes, chapter 1 and §2.4):

```
cost              J(θ) = ½ Σ_i (θᵀx_i − y_i)² = ½ |Xθ − y|²
gradient          ∇J = XᵀXθ − Xᵀy                     Hessian  XᵀX (divide both by n for the mean)
normal equations  XᵀX θ = Xᵀy
ridge             (XᵀX + λI) θ = Xᵀy
minimum norm      θ = X⁺y = V diag(1/s) Uᵀ y          X = U diag(s) Vᵀ, singular values above a cutoff
gradient descent  θ := θ − α (XᵀXθ − Xᵀy) / n
condition number  κ = λ_max / λ_min                    eigenvalues of XᵀX / n
Newton            θ := θ − H⁻¹ ∇J
logistic Newton   ∇ = Xᵀ(p − y)/n,  H = Xᵀ diag(p(1 − p)) X / n
GLM gradient      Σ_i (y_i − h(x_i)) x_i                for Gaussian, Bernoulli, categorical, Poisson
```

```mermaid
%% Four solvers for one least-squares problem. Each arrow names what the solver reads from the data and what it hands back.
flowchart LR
    D[("Training rows<br/>X and y")]
    G["XᵀX and Xᵀy<br/>d by d"]
    NE["Normal equations<br/>one solve"]
    GD["Gradient descent<br/>many cheap steps"]
    NT["Newton<br/>few costly steps"]
    SV["lstsq<br/>SVD of X"]
    TH[("θ")]
    D -->|"form once"| G
    G -->|"factorize and solve"| NE
    D -->|"gradient, every step"| GD
    D -->|"gradient and Hessian"| NT
    D -->|"singular values"| SV
    NE -->|"closed form"| TH
    GD -->|"iterates"| TH
    NT -->|"iterates"| TH
    SV -->|"minimum norm"| TH
    class D,TH store
    class G,NE,GD,NT,SV service
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
```

- **Numbers.** Lecture 3: Newton costs n d² + d³ per step, SGD O(d) per example. The California housing data: 20,640 block groups from the 1990 census, 8 features (Pace and Barry 1997).
- **Comes back.** Lab 44 (the minimum-norm solution and ridge, with far more columns). Lab 52 (the Hessian's top eigenvalue as sharpness). Lab 35 (choosing the learning rate).
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 2 from 24:15 to the end ([video](https://www.youtube.com/watch?v=cmNIMjPYdgM)). Lecture 3 from 11:07 to 59:00 ([video](https://www.youtube.com/watch?v=uJF_gL3jhxI)). The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), §1.1 to §1.3 and §2.4. For GLMs, Lecture 4 ([video](https://www.youtube.com/watch?v=8gVi4Rk21Eg)) and chapter 3.
- **Repo link.** Two versions of one feature alive at once: [`model-lifecycle-shadow-and-labels.md` §6 "Rolling a model back"](../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#6-rolling-a-model-back), the "Features are expand-then-contract" bullet.
- **Trade-off.** The closed form needs no learning rate, but it forms a d x d matrix and solves it once. Gradient descent is cheap per step and streams the data, at the price of a learning rate and a step count. Newton needs second derivatives, at d³ per step. The SVD costs more than one solve. Ridge adds a penalty, and with it a little bias.

### Generative vs discriminative

**Lab:** [42](labs/42-generative-vs-discriminative.md). From CS229 Lecture 5 (Spring 2026, [video](https://www.youtube.com/watch?v=zRdE8A4UZes)) and the CS229 notes, chapter 4. A discriminative model learns p(y | x) directly. A generative model learns how the inputs of each class look, p(x | y), and the class shares p(y), then applies Bayes' rule.

- **Bayes' rule.** p(y | x) = p(x | y) p(y) / p(x). To classify, compare p(x | y) p(y) across classes; p(x) is the same for all of them (Lecture 5 from 3:51).
- **GDA.** Each class is a Gaussian with its own mean μ_c and one shared covariance Σ. Maximum likelihood is closed form: φ is the class share, μ_c the class mean, Σ the pooled within-class covariance (notes §4.1.2). In d dimensions that is 2d + d(d + 1)/2 + 1 numbers, against d + 1 for logistic regression.
- **GDA implies a logistic posterior.** With a shared Σ, p(y = 1 | x) = 1 / (1 + exp(−θᵀx)) for some θ built from φ, μ_0, μ_1 and Σ (notes §4.1.3, Lecture 5 from 59:44). The converse fails: Poisson classes, among many others, also give a logistic posterior. GDA assumes more than logistic regression does.
- **Naive Bayes.** Assume the words of a document are independent given its class. The multinomial event model draws each word of a class c document from one distribution φ_c over the vocabulary (notes §4.2.2). Then log p(c | doc) = log p(c) + Σ_v count_v log φ_{v|c} + a constant. The model is linear in the counts, like logistic regression, but its weights are counted, not optimized.
- **Laplace smoothing.** φ_{v|c} = (count of v in class c + α) / (words in class c + α V), with V the vocabulary size (notes §4.2.1, Lecture 5 from 1:20:02). With α = 0, a word never seen with class c has φ_{v|c} = 0, so log φ_{v|c} = −inf, and any document containing it scores −inf for c. α = 1 adds one pseudo-count per word and class. Under a uniform Dirichlet prior it is the posterior mean, not the most likely value.
- **Log space.** A product of thousands of probabilities underflows float64, whose smallest positive value is about 1e-308. Sums of logs do not. Multiply only the counts that are present: a sparse X @ log φᵀ skips the zeros, while a dense one computes 0 x (−inf) = NaN.
- **Ng and Jordan (2001).** They compared Naive Bayes with logistic regression as the training set grows, on 15 datasets, and proved bounds on how many examples each needs to come close to its own asymptotic error. A learning curve has two parts, the asymptote and the speed of approach, and the two families can differ on both. Lab 42's debrief puts their result next to yours.
- **Lecture 5's caveat.** From 1:04:39 the lecture gives the textbook comparison of GDA and logistic regression, then calls it "a little bit misleading": modelling p(x) without labels turned out to be the more powerful idea of the last decade (diffusion models, GPT).
- **A penalty changes the picture.** The comparison above is between plain maximum-likelihood fits, so lab 42 uses logistic regression with a negligible penalty (C = 10,000). A strong L2 penalty makes logistic regression a different small-sample learner. A shrunk covariance (Ledoit and Wolf) does the same for GDA.

Key formulas (CS229 notes, §4.1 and §4.2):

```
Bayes' rule        p(y | x) ∝ p(x | y) p(y)
GDA                x | y = c ~ N(μ_c, Σ),  φ = mean of y,  μ_c = class mean,  Σ = pooled covariance
GDA posterior      p(y = 1 | x) = 1 / (1 + exp(−θᵀx))           (shared Σ)
multinomial NB     log p(c | doc) = log p(c) + Σ_v count_v · log φ_{v|c} + constant
Laplace smoothing  φ_{v|c} = (count_{v,c} + α) / (Σ_v count_{v,c} + α V)
decision           argmax over c;  ties go to the first class in numpy's argmax
```

```mermaid
%% Two ways to the same decision. The generative path models each class and applies Bayes' rule; the discriminative path fits the boundary directly. Pink: the assumption that decides which path a dataset favours.
flowchart LR
    X[("Labelled examples")]
    GEN["Generative<br/>fit p of x given y and p of y"]
    DIS["Discriminative<br/>fit p of y given x"]
    BAY["Bayes rule"]
    A{"Do the class<br/>assumptions hold?"}
    P[("Class probabilities")]
    X -->|"count or average per class"| GEN
    X -->|"optimize the log-loss"| DIS
    GEN -->|"likelihoods and priors"| BAY
    BAY -->|"posterior"| P
    DIS -->|"posterior"| P
    A -.->|"judges"| GEN
    class X,P store
    class GEN,DIS,BAY service
    class A decision
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

- **Numbers.** Lecture 5's spam filter featurizes an email by a dictionary of the top words of the training corpus (from 1:14:47). The 20 Newsgroups bydate split holds 18,846 posts in 20 groups.
- **Comes back.** [Lab 04](../m1-whole-game/labs/04-text-bag-of-words-vs-transformer.md) (bag-of-words features). [Lab 22](../m4-production-ml-payments/labs/22-calibration-and-thresholds.md): Naive Bayes probabilities are famously overconfident, because the independence assumption counts correlated words twice. Lab 43, the generative model without labels.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 5 ([video](https://www.youtube.com/watch?v=zRdE8A4UZes)), the whole lecture. The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), chapter 4. Ng and Jordan 2001, "On Discriminative vs. Generative Classifiers: A comparison of logistic regression and naive Bayes", NeurIPS 14.
- **Repo link.** A new attack with few labels: [`rules-engine-and-attack-response.md` §1 "Rules and the model do different jobs"](../../hld/payments-risk-decisioning/deep-dives/rules-engine-and-attack-response.md#1-rules-and-the-model-do-different-jobs), the "A new attack pattern tonight" row.
- **Trade-off.** A generative model writes down how the inputs of each class arise, so it can also use unlabelled data. When those assumptions are wrong, more data does not remove their bias. A discriminative model assumes only the form of p(y | x). Which one is ahead at the size you have is a measurement, not a rule: lab 42 makes it at two sizes.

### Gaussian mixtures, EM and PCA

**Lab:** [43](labs/43-gmm-em-and-pca.md). From CS229 Lecture 9 ([video](https://www.youtube.com/watch?v=bSmIGBCoffA)) and Lecture 10 ([video](https://www.youtube.com/watch?v=sUS-eTa0l6s)), Spring 2026, and the CS229 notes, chapters 10 to 12. A Gaussian mixture is a generative model with the label hidden: EM fits it by alternating a soft guess of the labels with a weighted fit of the Gaussians.

- **k-means.** Minimize the distortion J = Σ_i |x_i − μ_c(i)|² by coordinate descent: assign each point to its nearest centre, then move each centre to the mean of its points (notes chapter 10). J never rises, so it converges, but to a local minimum. Hence `n_init` and k-means++ (Lecture 9 from 18:16).
- **The shape k-means can draw.** Nearest-centre assignment splits the plane between two centres along the perpendicular bisector of the segment that joins them. Every cluster is a convex cell of straight edges (a Voronoi cell). Squared Euclidean distance treats every direction alike, whatever the spread of each cluster.
- **The mixture.** z ~ Multinomial(φ) picks a component, then x | z = j ~ N(μ_j, Σ_j) (notes §11.1). Each component has its own weight, centre and covariance, so its own size, orientation and stretch. The log-likelihood Σ_i log Σ_j φ_j N(x_i; μ_j, Σ_j) has a sum inside the log, so there is no closed form.
- **EM.** The E-step computes each point's responsibilities, w_ij = p(z_i = j | x_i), by Bayes' rule with the current parameters. The M-step refits each Gaussian to all the points, each weighted by w_ij: the GDA formulas with soft labels (Lecture 9 from 50:09). k-means is the limit of hard responsibilities with equal, round, shrinking covariances.
- **Why the likelihood never falls.** Jensen's inequality gives a lower bound on the log-likelihood (the ELBO, evidence lower bound) that touches it at the current parameters. The E-step makes the bound tight, and the M-step maximizes it, so the log-likelihood cannot go down (notes §11.3, Lecture 10 from 4:26 and 18:18). That holds when the M-step is an exact maximizer. A covariance floor added in the M-step bends the rule by a tiny amount.
- **A local method.** EM climbs from where it starts. Different starts can end at different answers, so the start is part of the algorithm. The usual guards: a k-means start, several restarts, and a check of the final log-likelihood across them (notes §11.1: "reinitializing at several different initial parameters may be a good idea").
- **Degenerate fits.** A component that collapses onto one point drives its covariance toward 0 and its likelihood toward infinity. The covariance floor (scikit-learn's `reg_covar`, 1e-6 by default) keeps every covariance invertible.
- **ARI.** The adjusted Rand index counts the pairs of points that two clusterings put together or apart, corrected for chance. 1 means the same partition up to renaming, about 0 means chance agreement, and it can go negative. It does not need the cluster numbers to match.
- **PCA.** Centre the data, then find the unit vector u that maximizes the variance of the projections uᵀx (notes chapter 12, Lecture 10 from 48:55). It is the top eigenvector of the covariance matrix, or the first right singular vector of the centred data matrix. The share of variance on component k is s_k² / Σ s². The notes also scale each feature to unit variance when the units differ.
- **Centring.** The SVD of an uncentred matrix finds the directions of the largest mean square, not of the largest variance. Far from the origin, the mean itself is the biggest direction of the mean square. "If you don't center, it will go wrong" (Lecture 10 at 52:59). Lab 43's record lines measure by how much.

Key formulas (CS229 notes, §11.1 and chapter 12):

```
mixture           p(x) = Σ_j φ_j N(x; μ_j, Σ_j)
E-step            w_ij = φ_j N(x_i; μ_j, Σ_j) / Σ_l φ_l N(x_i; μ_l, Σ_l)     (logsumexp in log space)
M-step            n_j = Σ_i w_ij,  φ_j = n_j / n,  μ_j = Σ_i w_ij x_i / n_j
                  Σ_j = Σ_i w_ij (x_i − μ_j)(x_i − μ_j)ᵀ / n_j + floor · I
monotone          log p(X; θ_(t+1)) ≥ ELBO(θ_(t+1)) ≥ ELBO(θ_t) = log p(X; θ_t)
k-means           c_i = argmin_j |x_i − μ_j|²,  μ_j = mean of its points
PCA               X_c = X − mean = U S Vᵀ,  components = rows of Vᵀ,  share_k = s_k² / Σ s²
```

```mermaid
%% EM for a Gaussian mixture: alternate soft labels and weighted fits until the log-likelihood stops rising. Red: the start, which decides which local optimum EM climbs to.
flowchart LR
    S["Start<br/>weights, means, covariances"]
    E["E-step<br/>responsibilities by Bayes rule"]
    M["M-step<br/>weighted shares, means, covariances"]
    F["Covariance floor<br/>on the diagonal"]
    L{"Log-likelihood rose<br/>by less than TOL?"}
    OUT[("Mixture and<br/>soft clusters")]
    S -->|"parameters"| E
    E -->|"soft labels"| M
    M -->|"new covariances"| F
    F -->|"new parameters"| L
    L -->|"no, iterate"| E
    L -->|"yes"| OUT
    class E,M,F service
    class L decision
    class OUT store
    class S critical
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

- **Numbers.** scikit-learn's `GaussianMixture` defaults: `reg_covar` 1e-6, `tol` 1e-3, `max_iter` 100, `n_init` 1, a k-means start. Lab 43 tightens the stop rule to 1e-8 per point.
- **Comes back.** Lab 18 (k-means hygiene, scaling first). [Lab 33](../m5-under-the-hood/labs/33-embeddings-from-scratch.md) (a PCA axis of learned factors). The diffusion models of CS229 Lecture 11 train on an ELBO too.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 9 from 6:27 ([video](https://www.youtube.com/watch?v=bSmIGBCoffA)). Lecture 10 ([video](https://www.youtube.com/watch?v=sUS-eTa0l6s)), EM to 48:13, then PCA. The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), chapters 10, 11 (§11.1 to §11.4) and 12.
- **Repo link.** Hard nearest-centroid clustering in production, and how it gets repaired: [`dedup-and-story-clustering.md` §8 "Level 5: story clustering"](../../hld/news-aggregator/deep-dives/dedup-and-story-clustering.md#8-level-5-story-clustering), the "Entity blocking" and "Splits are a repair job" bullets.
- **Trade-off.** k-means is fast, has one knob and scales to millions of points, and it draws convex cells around centres. A full-covariance mixture gives each cluster its own covariance and every point soft labels, at d(d + 1)/2 covariance numbers per component, several restarts and a floor to keep it sane.

### Double descent

**Lab:** [44](labs/44-double-descent.md). From CS229 Lecture 6 (Spring 2026, [video](https://www.youtube.com/watch?v=llnEgyyuYkQ)) and the CS229 notes, §8.2 and §9.2. Classical advice says test error rises once a model gets too complex. Measured against the number of parameters, test error can come back down for much larger models: a second descent.

- **Random features.** Fix a random matrix W and map each input to max(0, xW): p random ReLU (rectified linear unit) features. Only the linear layer on top is fitted, so every fit is least squares, solved exactly (Rahimi and Recht 2007). p is the model's size knob.
- **Interpolation.** A model interpolates when it fits every training example exactly, with training error 0 (Lecture 6 from 14:22). With n training rows and p features, least squares is a system of n equations in p unknowns.
- **The minimum-norm solution.** B = F⁺Y, with F⁺ the pseudo-inverse: among all B with the lowest squared training error, the one with the smallest |B|. Gradient descent from B = 0 converges to it for a linear model (notes §9.2). Lecture 6 calls it the solution these optimizers "pick" (from 49:25). Through the SVD, F = U diag(s) Vᵀ and F⁺ = V diag(1/s) Uᵀ over the singular values above a small cutoff.
- **Ridge.** B = (FᵀF + λI)⁻¹ FᵀY = V diag(s / (s² + λ)) Uᵀ Y (notes §9.1, Lecture 6 from 43:44). As λ → 0 it tends to the minimum-norm solution.
- **Label noise.** Shuffling a share of the training labels adds a component to Y that no input pattern explains.
- **Bias and variance.** For squared error, expected test error = noise + bias² + variance (notes §8.1, Lecture 6 from 20:04). The classical picture trades bias against variance as the model grows. The notes (§8.2) discuss double descent as a property of the learning algorithm, not only of the model class.
- **The name.** Belkin et al. (2019) called it "double descent". The notes trace it back to Opper (1995, 2001). Nakkiran et al. (2019) showed it in deep networks, as model size, as training time and as sample size. Nakkiran et al. (2020) studied what an optimally tuned ridge penalty does to it in linear models.

Key formulas (CS229 notes, §8.2 and §9.2):

```
random features    φ(x) = max(0, xW),  W: d x p, entries N(0, 1/d)
least squares      min_B |FB − Y|²,  F: n x p,  Y: n x 10 one-hot
minimum norm       B = F⁺Y = V diag(1/s) Uᵀ Y      (singular values above a small cutoff only)
ridge              B = V diag(s / (s² + λ)) Uᵀ Y  =  (FᵀF + λI)⁻¹ FᵀY
decomposition      E[test error] = noise + bias² + variance        (squared error)
```

```mermaid
%% One point of lab 44's sweep: p random ReLU features, a least-squares fit, then the test error. Each arrow names what flows on it.
flowchart LR
    X[("1,000 training images")]
    W["Random W<br/>784 by p"]
    F["Features<br/>max of 0 and xW"]
    FIT["Least-squares fit<br/>minimum norm or ridge"]
    B[("Weights B<br/>p by 10")]
    TE[("Test error<br/>2,000 images")]
    X -->|"pixels"| F
    W -->|"projection"| F
    F -->|"n by p matrix"| FIT
    FIT -->|"B"| B
    B -->|"predictions"| TE
    class X,B,TE store
    class W,F,FIT service
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
```

- **Numbers.** The notes' Figure 8.12 uses this setup at n = 500: random ReLU features on Fashion-MNIST with one-hot targets, from §5.2 of Nakkiran et al. (2020). Lab 44 uses n = 1,000 and 2,000 test images.
- **Comes back.** Lab 37 (the train-validation gap, from the other side). Lab 41 (ridge and the minimum-norm solution on a copied column). The LLM track's scaling chapters: [LLM chapter 13](../../llm-learning/chapters/13-efficient-training-and-scaling.md).
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 6 from 14:22 to 1:05:40 ([video](https://www.youtube.com/watch?v=llnEgyyuYkQ)). The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), §8.1, §8.2, §9.1 and §9.2. Belkin et al. 2019 ([arXiv 1812.11118](https://arxiv.org/abs/1812.11118)); Nakkiran et al. 2020 ([arXiv 2003.01897](https://arxiv.org/abs/2003.01897)); Nakkiran et al. 2019 ([arXiv 1912.02292](https://arxiv.org/abs/1912.02292)).
- **Repo link.** Noisy labels and how a training window keeps them out: [`model-lifecycle-shadow-and-labels.md` §1 "Where labels come from, and when"](../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#1-where-labels-come-from-and-when), the two bullets under the table.
- **Trade-off.** An offline comparison of two model sizes is one slice of a curve. Before calling a bigger model worse, sweep the size. A penalty costs a tuning knob and a little bias; what it buys along this curve is what lab 44 measures.
