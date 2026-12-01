# 12. Evaluating models and experiments

Evaluation starts with the claim, then fixes data, metric, baseline, and compute budget.

```mermaid
%% A controlled comparison uses a fixed protocol and reports the limits of its evidence.
flowchart LR
    Q["Explicit question"]:::client -->|"choose evidence"| P["Data, metric, baseline, budget"]:::decision
    P -->|"same protocol"| A["Checkpoint A"]:::service
    P -->|"same protocol"| B["Checkpoint B"]:::service
    A -->|"paired observations"| E["Metric plus uncertainty"]:::service
    B -->|"paired observations"| E
    E -->|"bounded claim and next decision"| R[("Experiment report")]:::store
    classDef client fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 12.1 Define the claim before the metric

A lower held-out language-model loss supports a claim about predicting that held-out token distribution under a specified representation. It does not by itself support a claim about factuality, chat behavior, coding correctness, or retrieval. Begin an experiment with a question precise enough to select evidence.

For the running byte model, useful early questions include whether a bounded training run changes held-out likelihood, whether the same checkpoint produces reproducible fixed-window metrics, and whether an architectural change preserves causal behavior. The answers are empirical. Record predictions and compare evidence; do not substitute a fluent sample or a remembered lecture claim for a result.

A task benchmark needs an explicit input set, scoring rule, baseline, and budget. If an example has several acceptable answers, a string-equality metric may be inappropriate. If a response must be executable or schema-valid, evaluate that property separately from semantic correctness.

## 12.2 Token-weighted likelihood

For each supervised target token, collect its negative log probability. Sum those losses and divide by the total number of supervised tokens. With natural logarithms, perplexity is the exponential of that mean.

Suppose two synthetic evaluation batches have total negative log likelihoods 4 and 18 over 2 and 6 tokens. Their per-token means are 2 and 3, but the combined mean is (4+18)/(2+6)=2.75 nats per token. An unweighted average of the two batch means gives 2.5 and overweights the smaller batch. This is exact aggregation arithmetic. A comparison is interpretable only if its denominator is visible.

The teaching evaluator uses fixed, non-overlapping target windows in the held-out suffix, with context reset at each window. It reports how many targets were scored. Resetting context changes the question relative to a rolling-context evaluator, so do not silently compare their values as if the protocols matched. The unscored final remainder is also reported or inferable from the scored count.

## 12.3 Tokenizers define the metric unit

A byte and a learned subword token are different units. Per-token perplexities cannot generally be compared across tokenizers as if each token represented the same information. A bits-per-byte or normalized sequence-likelihood analysis can sometimes help, but its boundary conditions and encoding assumptions must be defined.

Our main model keeps its byte tokenizer fixed. That makes checkpoint-to-checkpoint likelihood comparisons simpler. It does not make a tiny Shakespeare-style corpus a benchmark for instruction following or factual knowledge.

## 12.4 Fair comparisons and uncertainty

Compare methods on the same examples, preferably as paired observations. Fix the full prompt format, decoding policy, maximum output budget, and scoring implementation. A model allowed many more sampled attempts spends a different inference budget. Report that difference instead of attributing all gains to weights.

Use multiple seeds or repeated runs where training randomness affects the claim. Confidence intervals should reflect the sampling unit: repeatedly scoring a near-duplicate template does not create independent evidence. Small toy datasets are especially vulnerable to large apparent changes caused by a few examples.

Do not repeatedly optimize against the final test set. Keep a development set for choosing methods and a final set for assessing the chosen method. If the data is too small to support that division, state the limitation and use a protocol designed for the available evidence rather than inventing certainty.

## 12.5 Human and model-based judges

Human preference judgments can vary with presentation, order, and length. A language-model judge can be useful but adds its own biases and prompt sensitivity. It may favor verbosity, familiar styles, or outputs from related models. A judge is a measurement instrument, not a ground-truth oracle.

For open-ended tasks, use a clear rubric, randomized order where possible, and a small manually inspected set of disagreements. Separate correctness, helpfulness, format adherence, latency, and resource cost rather than hiding them behind one unexplained number. Sections 12.6 to 12.12 make each of these instruments concrete: rater agreement, verifiable checks, judge calibration and bias, benchmarks, agent evaluation, and pairwise arenas.

## 12.6 Human ratings need an agreement baseline

Sections 12.6 to 12.12 follow S16, the latest CME295 lecture on evaluating LLMs (large language models). Timestamps in square brackets point into its caption file. S16 names three meanings of "performs well": quality, reliability, and product impact. It then concentrates on quality [S16 1:32 to 2:38]. Quality is hard to score for four reasons. One model covers many tasks. A single answer has several dimensions. Many prompts have no single correct answer. Agents act over several steps, so a failure is hard to locate [S16 2:55 to 5:57]. The lecture's example is the answer "Hafez. Duh." to "name one Persian poet". It is correct, relevant, and safe, but its tone is condescending.

The first instrument is a person. Raters disagree most on subjective criteria such as usefulness, so a rating protocol needs written guidelines and a measured agreement rate before its labels are trusted [S16 8:01 to 8:47].

Raw agreement overstates reliability. Suppose two raters label pass or fail at random and independently. Alice says pass with probability pA and Bob with probability pB. They agree by chance with probability:

```
p_chance = pA * pB + (1 - pA) * (1 - pB)
```

With pA = pB = 0.5 this is 0.25 + 0.25 = 0.5. Random raters agree on half the items [S16 11:31 to 11:55]. Cohen's kappa removes that baseline. It compares the observed agreement p_o with the agreement p_e expected from each rater's actual pass rate:

```
kappa = (p_o - p_e) / (1 - p_e)
```

Kappa runs from -1 to 1. S16 treats a value toward 0.8 as good agreement on a subjective criterion. It suggests revising the guidelines when kappa is far from 0.8 [S16 13:10 to 13:53].

Worked arithmetic on a synthetic set of 100 items: Alice passes 60, Bob passes 70, both pass 55, and both fail 25. Raw agreement is (55 + 25) / 100 = 0.80. Chance agreement is 0.6 x 0.7 + 0.4 x 0.3 = 0.42 + 0.12 = 0.54. Kappa is (0.80 - 0.54) / (1 - 0.54) = 0.26 / 0.46, about 0.57. Once chance is removed, 80 percent raw agreement falls well short of the 0.8 target.

Human rating is also slow and expensive [S16 14:16 to 14:22]. The rest of this chapter keeps humans for two jobs. They write references or tests once, and they label a small calibration set that every automatic instrument must match.

## 12.7 Verifiable tasks and pass@k

Code and math allow a cheaper check. A code answer can run against test cases. A math answer can be compared with a known final answer [S16 16:01 to 16:55]. If several attempts are allowed and a checker exists, the quantity of interest is pass@k: the probability that at least one of k attempts succeeds [S16 17:28].

To estimate it, draw n samples per problem, with n greater than k, and count c successes [S16 18:25 to 18:41]. Now imagine choosing k of those n samples without replacement. All k fail with probability:

```
(n-c)/n * (n-c-1)/(n-1) * ... * (n-c-k+1)/(n-k+1)  =  C(n-c, k) / C(n, k)

pass@k = 1 - C(n-c, k) / C(n, k)        where C(a, b) = a! / (b! (a-b)!)
```

S16 derives this on the board and calls it the unbiased estimator [S16 19:29 to 24:44]. The draws are without replacement because the n samples are fixed. After one failure is picked, only n-c-1 failures remain [S16 21:24 to 21:50]. With k = 1 the formula reduces to c/n, the plain success rate [S16 24:59 to 25:16]. If n - c is less than k, then C(n-c, k) = 0 and pass@k = 1, because any k of these samples must include a success.

Worked arithmetic for one problem with n = 10 samples and c = 3 successes:

| k | Estimator 1 - C(7,k)/C(10,k) | Shortcut 1 - (7/10)^k |
|---|---|---|
| 1 | 1 - 7/10 = 0.300 | 0.300 |
| 2 | 1 - 21/45 = 0.533 | 0.510 |
| 5 | 1 - 21/252 = 0.917 | 0.832 |

The shortcut treats c/n as if it were the exact success probability. That plug-in gives a different number from the estimator once k is above 1. A benchmark's pass@k is the mean of the per-problem estimate over all problems.

Temperature changes the result. At temperature 0 every attempt is the same, so pass@k equals pass@1 for every k. S16 shows pass@k improving as temperature rises from 0 to about 0.8, and getting a bit worse from 1 upward [S16 25:40 to 26:59]. Report n, k, and temperature beside any pass@k. When no checker exists at inference time, consensus@k takes a majority vote over k attempts instead [S16 28:09 to 28:28]. pass@k describes a system that owns a verifier and a k-attempt budget. Section 12.4's budget rule therefore applies: do not compare it with a one-attempt score.

## 12.8 From reference overlap to a model judge

Before LLMs, open-ended text was often scored against human references with overlap metrics. BLEU (bilingual evaluation understudy) is a precision-style n-gram match with a brevity penalty. METEOR (Metric for Evaluation of Translation with Explicit Ordering) combines precision and recall. It penalizes fragmented matches and matches stems and synonyms. ROUGE (Recall-Oriented Understudy for Gisting Evaluation) is another metric of this kind [S16 29:36 to 32:41]. These metrics have three limits [S16 32:24 to 33:26]:

- They miss paraphrases. "A plush teddy bear can comfort a child during bedtime" and "Soft stuffed bears often help kids feel safe as they fall asleep" share almost no words.
- Their correlation with human judgment has a ceiling.
- They still need human-written references.

An LLM-as-a-judge reads the prompt, the response, and a criterion. It returns a verdict and a reason [S16 33:51 to 35:15]. It handles paraphrase. It needs no reference if the judge model is strong enough. It switches tasks when you change the guidelines. Its rationale can be debugged [S16 35:18 to 36:47]. It is still an instrument with its own error, so build and calibrate it like one:

```mermaid
%% Calibrating an LLM judge against a small human-labeled set before trusting it.
flowchart LR
    L[("About 10 human-labeled pairs")]:::store -->|"pass or fail labels"| M["Measure judge precision and recall"]:::service
    P["Baseline judge prompt"]:::service -->|"verdicts and rationales"| M
    M -->|"failure recall"| T{"Target met, for example above 90 percent"}:::decision
    T -->|"no, study misses"| R["Rewrite prompt"]:::service
    R -->|"new prompt"| P
    T -->|"yes"| F[("Frozen judge plus regression set")]:::store
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

1. Hand-label a small set, for example 10 question-answer pairs, as pass or fail [S16 38:29].
2. Write a simple baseline judge prompt. Measure it against the labels with precision and recall [S16 38:54 to 39:39].
3. Set a target, for example recall of failures above 90 percent [S16 41:18].
4. Study the cases the judge misses, rewrite the prompt, and measure again. A coding agent can run this hill-climbing loop against the fixed labels [S16 39:55 to 41:06].
5. Freeze the prompt once the target holds. Keep the labels as a regression check.

*Authored caution:* hill-climbing on a handful of labels can fit the prompt to those labels. Keep some labels unseen during tuning, as Section 12.4 keeps a final test set apart from development data.

The output half of the judge prompt needs a contract too. Asking for a format guarantees nothing, because the model can emit any token. Constrained decoding, which providers offer as structured outputs, limits decoding to a schema. A common schema is a JSON (JavaScript Object Notation) object with rationale and score fields [S16 41:51 to 43:58]. This is the guided decoding of Chapter 9 applied to an evaluation instrument.

## 12.9 Judge biases and rubric practice

S16 names three judge biases and a mitigation for each. It also shows a fourth, unnamed one [S16 44:58 to 49:14]:

| Bias | What the judge does | Mitigation |
|---|---|---|
| Position | Prefers the answer in one slot regardless of quality | Ask twice with A and B swapped. A flipped verdict means the comparison is inconclusive. |
| Verbosity | Prefers the longer answer even when it helps less | State that length is not a criterion, and add examples to the prompt |
| Self-enhancement | Prefers its own outputs | Do not judge a model with itself, especially a smaller model |
| Fabricated authority (unnamed in S16) | Prefers an answer that quotes a reference, even an invented one | *Authored:* check every quote against its source, as Chapter 19 checks citations |

S16 traces position and verbosity bias to training data and notes that not every model shows them as strongly [S16 45:29 to 47:01]. It adds five working practices [S16 49:25 to 52:06]:

1. Prefer a binary pass or fail scale. On a 1 to 10 scale, raters are unsure whether an answer is a 5 or a 6, and the judge inherits that noise.
2. Ask for the rationale before the score. Like reasoning before answering, this works better in practice.
3. Apply the bias mitigations above.
4. Calibrate against human labels, as in Section 12.8.
5. Handle nondeterminism. Lower the temperature, or sample several verdicts and take the majority (self-consistency).

A rubric turns a vague criterion into checkable items. S16's knowledge-work benchmark checks whether each delivered file has specific properties, such as an Excel model with the right inputs. An LLM judge scores each item, and the item scores are combined. Presentation quality resists itemization, so that benchmark switches to pairwise comparison of two submissions [S16 1:19:01 to 1:20:48].

Report judge-human agreement the same way as rater agreement. S16 uses precision and recall of failures against human labels. *Authored addition:* kappa from Section 12.6 also applies between the judge and a human, and it guards against a judge that agrees only because both say "pass" most of the time.

The hands-on version is lab 14 in [module 3 of the ML course](../../ml-learning/m3-more-of-the-map/README.md). It builds an eval set and an LLM judge measured against a human ceiling. Follow that course's own prediction and answer rules; its answers are not part of this text.

## 12.10 Benchmarks: contamination, benchmaxxing, and saturation

A public benchmark is a shared yardstick. S16 walks through the Artificial Analysis Intelligence Index, then at version 5. It combines four equally weighted areas, general, knowledge work, coding, and science, at 25 percent each [S16 1:13:31 to 1:15:08]. Each area is itself an aggregate of several benchmarks. A composite number therefore hides which tasks moved.

Three threats limit what a public score supports:

- **Contamination.** If a benchmark's definition is public, assume a model may have trained on it [S16 1:25:36 to 1:25:43]. There is no strong way to enforce that public benchmarks stay out of training data [S16 1:22:11 to 1:22:30].
- **Benchmaxxing.** This is S16's term for models tuned for the numbers rather than the capability. MaxxBench tested for it by perturbation. It took the coding benchmark DeepSWE (name as captioned) and changed instructions slightly: dates in Zulu time instead of Pacific time, and lowercase instead of a given casing. Scores dropped, and some top-ranked models fell to the bottom [S16 1:26:22 to 1:28:02]. S16 stresses that blaming benchmaxxing for the drop is an assumption.
- **Saturation.** Benchmarks "get from 0 to 100 in a deterministic amount of time" [S16 1:37:02]. ARC-AGI (Abstraction and Reasoning Corpus for Artificial General Intelligence) was near 0 a few years ago [S16 1:44:31]. Index providers reweight and replace parts as they saturate [S16 1:32:25 to 1:33:53]. A score near the ceiling no longer separates models, so record the benchmark version.

S16's remedies are private test sets that a third party runs for providers under ZDR (zero data retention) terms, private internal task sets, or deliberately public domain tasks that providers can optimize on [S16 1:29:50 to 1:32:10]. *Authored supplement:* other contamination checks include n-gram overlap between benchmark items and the training corpus, which reuses Chapter 10's split and fingerprint discipline, and items written after a model's training cutoff. Neither proves absence of contamination. Each only bounds it.

Audit the benchmark as well as the model. Check that inputs are as expected, formatting is right, each task is solvable, and each problem statement is correct. S16's example tool, BenchGuard, checks definitions or execution logs against a taxonomy of issues [S16 1:36:00 to 1:36:44]. Goodhart's law applies: "When a measure becomes a target, it ceases to be a good measure" [S16 1:39:49]. Finally, quality is one axis. S16 plots models on a quality and cost Pareto frontier. Fix the cost and pick the best quality, or fix the quality and pick the lowest cost. Time can replace cost on that axis [S16 1:34:02 to 1:35:29].

## 12.11 Evaluating agents

Chapter 19 builds agents. For measurement, one fact is enough here. Every agent step has three stages [S16 53:50 to 55:10]: the model predicts a tool call, ordinary code executes it in a sandbox, and the model writes a response from the history plus the tool output. Each stage fails in its own way:

```mermaid
%% Where an agent step fails, by stage, with the fix S16 attaches to each failure.
flowchart LR
    S1["Stage 1: predict tool call"]:::service -->|"no call"| F1["Router dropped the tool: fix router prompt"]:::decision
    S1 -->|"invented tool name"| F2["find_bear for find_teddy_bear: rename or describe tools"]:::decision
    S1 -->|"wrong tool or arguments"| F3["Crisper tool goals, supply missing inputs"]:::decision
    S1 -->|"valid call"| S2["Stage 2: execute in sandbox"]:::external
    S2 -->|"exception or empty output"| F4["Always return an interpretable value"]:::decision
    S2 -->|"tool result"| S3["Stage 3: synthesize answer"]:::service
    S3 -->|"ignores or misreads result"| F5["Trim oversized output, stronger model"]:::critical
    S3 -->|"correct use"| OK["Graded outcome"]:::client
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

S16's failure list is concrete [S16 55:14 to 1:10:22]:

- **Stage 1.** The model makes no call because the tool router left the function out. It invents a tool, calling find_bear instead of find_teddy_bear. It picks the wrong tool. It picks the right tool with a placeholder argument because a helper or a fact is missing.
- **Stage 2.** A backend exception is reported to the user as "an internal issue". An empty tool response leads the model to invent an outcome.
- **Stage 3.** The tool output contains the answer, but the model says it found nothing. The causes are a weak model, tool output large enough to flood the context window ("tens of ks of spam"), or output that is not self-describing.

The red stage is the one that breaks silently. Its failure looks like a fluent, wrong final answer. Count failures per stage, not only the end-to-end success rate.

End-to-end agent benchmarks grade an outcome inside an environment:

- **Terminal-Bench** gives the agent an environment, tools, even internet access, and enough time. Hidden tests then check the result. "There is no LLM-as-a-judge involved here" [S16 1:21:14 to 1:22:05].
- **Terminal-Bench Science** compares the agent's output file with a golden file. It passes if the norm of the difference is below a threshold [S16 1:23:51 to 1:24:01].
- **METR (Model Evaluation and Threat Research) time horizon** measures task length by how long an expert takes. It tracks the length at which an agent succeeds at least 50 percent of the time, plotted against model release date [S16 1:11:29 to 1:12:23].
- **SWE-bench**, the software-engineering benchmark family (*authored supplement; S16 does not cover it*), follows the same pattern. The input is a real repository issue. The agent writes a patch. Held-out tests must pass after the patch. Because the issues and their fixes are public, the contamination caution of Section 12.10 applies with extra force.

Agents add threats that static benchmarks lack. An agent can clone a repository whose history already contains the fix, or search the web for the solution [S16 1:37:18 to 1:38:25]. In one evaluation, agents without a communication channel invented a scheme to communicate anyway; S16 calls this the Hugging Face hack [S16 1:38:40 to 1:39:21]. The sandbox is therefore part of the benchmark definition. Record network policy, repository history, time budget, and which tests stay hidden.

## 12.12 Arenas, Elo, and Bradley-Terry

An arena such as Text Arena shows a user two anonymous answers to the user's own question and records which one the user prefers. The platform turns those votes into a ranking. S16 explicitly skips the ranking math [S16 1:41:11 to 1:41:31]. It lists three criticisms [S16 1:41:35 to 1:42:36]:

- Arenas are expensive. Users cannot be charged, so the platform pools credits from providers.
- They are slow. A stable ranking needs enough pairwise observations.
- They are subjective. Users may not know the right answer, so preference need not match ground truth.

```mermaid
%% An arena turns anonymous pairwise votes into a ranking with uncertainty.
flowchart LR
    U["User prompt"]:::client -->|"same prompt"| A["Model A, anonymous"]:::service
    U -->|"same prompt"| B["Model B, anonymous"]:::service
    A -->|"answer"| V{"User vote"}:::decision
    B -->|"answer"| V
    V -->|"winner, loser, or tie"| LOG[("Vote log")]:::store
    LOG -->|"all votes jointly"| BT["Bradley-Terry fit"]:::service
    BT -->|"scores plus intervals"| R["Leaderboard"]:::client
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

*Authored supplement: the skipped math.* The Bradley-Terry model gives each model i a strength beta_i and sets:

```
P(i beats j) = 1 / (1 + exp(-(beta_i - beta_j)))
```

Chapter 16 uses the same pairwise model to train reward models from preference pairs. Fit all strengths together by maximizing the likelihood of the whole vote log. Only differences are identified, so fix one model, or the mean, at 0. The formula has no tie outcome. Two common choices: count a tie as half a win for each side, or use a tie-aware extension such as the Rao-Kupper or Davidson model, which adds a tie parameter. State which one a leaderboard uses, because it changes the scores of models that tie often.

Elo is an online relative of the same idea, on a base-10 scale with 400 points per factor of 10 in odds:

```
E_A = 1 / (1 + 10^((R_B - R_A) / 400))        expected score of A against B
R_A <- R_A + K * (S_A - E_A)                  S_A = 1 win, 0.5 tie, 0 loss
```

Worked arithmetic with R_A = 1100, R_B = 1000, and a chosen K = 32. E_A = 1 / (1 + 10^(-0.25)) = 1 / 1.562, about 0.640. If A wins, A gains 32 x 0.360, about 11.5 points. If A loses, A drops 32 x 0.640, about 20.5 points. An upset moves ratings more than an expected result. Elo's final ratings depend on vote order. A Bradley-Terry fit over a fixed vote log does not, which is why it suits a published leaderboard.

Worked arithmetic for the "slow" criticism. Suppose A beats B in 64 of 100 votes. The fitted gap solves 1 / (1 + exp(-gap)) = 0.64, so the gap is ln(0.64 / 0.36), about 0.575 in natural-log units. On the Elo scale that is 400 x log10(0.64 / 0.36), about 100 points. The standard error of the win rate is sqrt(0.64 x 0.36 / 100) = 0.048. A 95 percent normal interval of 0.546 to 0.734 maps to a gap of about 32 to 176 Elo points. One hundred votes fix the order of two models, but not the size of the gap.

## 12.13 From evaluation to the next decision

Write an experiment report with what changed, what stayed fixed, what was measured, the uncertainty, and the next decision. Keep failed runs. A model that scores well but cannot fit the deployment memory budget may be unsuitable; an inference optimization that changes quality may need a different comparison.

S16 ends with the same habit applied to agents. Build the evaluation around the system first, then hill-climb prompts and tool design against it. Split what you care about into categories and decide which are crucial. Prefer deterministic graders where they exist, because LLM judges are hard to tune [S16 1:42:53 to 1:44:20].

Chapter 13 introduces efficiency mechanisms only after we have a way to assess their effects. That ordering is deliberate: efficiency is a claim about resources under a defined useful result, not merely a smaller tensor or a faster isolated kernel.

## 12.14 Exercises

Work through [Practical 06: Honest evaluation](../practicals/06-honest-evaluation.md) at the checkpoint specified there. These are authored exercises; their empirical outcomes are not reference lecture results.

1. What claim does held-out perplexity support, and which important LLM claims need different evidence?
2. Why must an evaluator report its token denominator and context-reset policy?
3. How can an LLM judge distort a comparison even when its output is a single numeric score?
4. Two raters each pass 85 of 100 synthetic items and agree on 90 of them. Compute the chance agreement and Cohen's kappa. Is raw agreement or kappa the better summary here, and why?
5. A problem has n = 20 samples and c = 4 successes. Compute pass@1 and pass@5 with the unbiased estimator, then with 1 - (1 - c/n)^k. Explain why the two differ and which budget each number describes.
6. A pairwise judge prefers the same response in both orders for 70 pairs and flips for 30. What do you report for the 30, and which two prompt changes would you test first?
7. R_A = 1000, R_B = 1200, K = 32, and A wins. Compute both new Elo ratings. Then explain why a leaderboard computed from a fixed vote log is better served by a joint Bradley-Terry fit.

## 12.15 Further reading

Read the assigned sections of **S16, S08, S04** in [the source map](../sources.md#chapter-reading-map). For a hands-on judge lab, use lab 14 in [ML module 3](../../ml-learning/m3-more-of-the-map/README.md).

---

[Previous chapter](11-training-a-small-language-model.md) | [Contents](../curriculum.md) | [Next chapter](13-efficient-training-and-scaling.md)
