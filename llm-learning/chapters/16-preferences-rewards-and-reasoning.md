# 16. Preferences, rewards, and reasoning

Preference and reward training change what the model is optimized to do.

```mermaid
%% Feedback optimizes a policy relative to a chosen signal, whose quality must be evaluated independently.
flowchart LR
    P["Prompt"]:::client -->|"sample responses"| M["Policy model"]:::service
    M -->|"response pairs or scored outputs"| F["Human, reward model, or verifier"]:::decision
    F -->|"feedback objective"| L["Preference or policy loss"]:::service
    R[("Fixed reference policy")]:::store -->|"relative probabilities or drift penalty"| L
    L -->|"update trainable parameters"| M
    M -->|"held-out behavior"| E["Independent evaluation"]:::service
    classDef client fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef cache fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 16.1 Feedback changes the objective

Instruction tuning imitates selected responses. A preference dataset instead states that one response is preferred to another for the same prompt. A reward-based method assigns or learns a score and optimizes the policy's generated behavior. These forms of feedback can be related, but they supply different information.

A language model used as a policy defines probabilities for token sequences. Its actions are generated tokens, and the prompt plus generated prefix is its current context. A final response score must somehow influence the probabilities of the token decisions that produced it. That is the credit-assignment problem behind many reinforcement-learning approaches to LLMs.

The feedback source matters. Human preference, a learned reward model, a test suite, and an arithmetic verifier can all be useful, but none defines universal correctness. A program that passes a narrow set of tests may still fail other cases. A reward model can have exploitable patterns that are unrelated to the behavior the designer intended.

## 16.2 A reference policy constrains drift

A common reward objective balances expected reward with a penalty for departing from a reference policy. The reference is a fixed comparison model, often an earlier checkpoint. The constraint discourages optimizing the reward by moving too far from the original distribution, but the coefficient and estimator are substantive choices.

Policy-gradient methods use generated samples to estimate how changing sequence probabilities affects expected reward. Sections 16.3 to 16.7 derive them in prerequisite order. Generation is cast as a decision process. The log-derivative trick turns the gradient of an expectation into an expectation. Baselines and advantages cut its variance. PPO (proximal policy optimization) reuses samples within a clipped ratio. GRPO (group relative policy optimization) replaces a learned value model with a group of sampled answers.

## 16.3 Generation as a decision process

Sections 16.3 to 16.7 derive the policy gradient. They follow two CS229 Spring 2026 lectures: S17 on reinforcement learning (RL) basics and S18 on policy gradient, PPO, and RL for LLMs (large language models). Timestamps in square brackets point into their caption files. S10 places the same methods in the LLM training pipeline.

A Markov decision process (MDP) is the tuple (S, A, {P_sa}, R, gamma) [S17 29:43 to 29:54]:

- S is the set of states and A the set of actions.
- P_sa(s') is the probability of landing in state s' after taking action a in state s. For each (s, a), these probabilities sum to 1 [S17 12:09 to 16:14].
- R(s) is a scalar reward. It is often between -1 and 1, and variants such as R(s, a) change little in the theory [S17 18:29 to 19:41].
- gamma, between 0 and 1 and often about 0.99, discounts later rewards [S17 25:51 to 26:58].

S17's toy example is a robot on a tape of cells 1 to 10 with actions left and right. From cell 7, action left reaches cell 6 with probability 0.9 and stays at 7 with probability 0.1. The goal cell 9 pays 1 and every other cell pays -0.1, so the robot should reach 9 quickly and stay there [S17 14:45 to 20:50]. Reward design matters. A shaped reward that pays more near the goal can be exploited, for example by a "teleporting tunnel from state 2 to state 9" [S17 21:11 to 24:34]. This is the reward-hacking problem of Section 16.10 in miniature.

The return is R(s_0) + gamma R(s_1) + gamma^2 R(s_2) + ... If every |R(s)| is at most M, the return is at most M (1 + gamma + gamma^2 + ...) = M / (1 - gamma) [S17 28:10 to 28:53]. Worked arithmetic: with gamma = 0.99 the bound is 100M.

The Markov property says s_{t+1} depends only on (s_t, a_t), so a policy can depend on the current state alone [S17 32:41 to 34:46]. Some deterministic policy is always optimal. Training still uses a stochastic policy pi(a | s), because probabilities can move smoothly from 50/50 to 40/60 to 30/70, where a deterministic rule can only switch [S17 35:54 to 39:20]. Exploration against exploitation is a real trade-off, but S17 sets it aside: the sampling in these algorithms already explores to some degree [S17 3:00 to 4:30].

The value of a policy from state s is V^pi(s) = E[R(s_0) + gamma R(s_1) + ... | s_0 = s]. For a deterministic policy it satisfies the Bellman equation [S17 46:15 to 50:21]:

```
V^pi(s) = R(s) + gamma * sum_{s'} P_{s, pi(s)}(s') * V^pi(s')
```

That is one linear equation per state, solvable with a linear solver [S17 51:33 to 53:12]. S17 notes that the Bellman equation matters more for classical RL than for RL on language models [S17 43:34 to 43:47].

Text generation fits this frame exactly [S18 1:02:42 to 1:06:40]. The state is the prompt plus every token generated so far, s_t = (x, y_1, ..., y_{t-1}). The action is the next token, a_t = y_t. The transition just appends the token. S18 calls it "deterministic and trivial", yet the policy is still hard to control. The reward arrives only at the end and scores the whole response. In the language case gamma is 1 [S18 34:17 to 34:20].

```mermaid
%% An LLM as an MDP: the state is the token prefix, the action is the next token, and reward comes at the end.
flowchart LR
    X["State: prompt plus tokens so far"]:::client -->|"context"| PI["Policy: the LLM"]:::service
    PI -->|"sample next token"| A["Action: one token"]:::service
    A -->|"append, deterministic"| X
    A -->|"end-of-answer token"| Y["Full response"]:::client
    Y -->|"parse answer"| V{"Verifier or reward model"}:::decision
    V -->|"one scalar reward"| G["Policy-gradient update"]:::service
    G -->|"new parameters"| PI
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

## 16.4 The policy gradient and the zero-mean score

Let pi_theta(a | s) be a neural network. We must be able to evaluate its probability for any (a, s) and to sample from it [S17 57:59 to 58:45]. The objective is the expected discounted return, with the start state drawn from a distribution D_0 [S17 58:54 to 1:00:37]:

```
eta(theta) = E[ sum_t gamma^t R(s_t) ]     where s_0 ~ D_0, a_t ~ pi_theta(. | s_t), s_{t+1} ~ P_{s_t a_t}
```

The difficulty is that theta does not appear inside the expectation. It appears in the distribution we sample from, so the gradient cannot simply move inside [S17 1:01:21 to 1:03:11]. The log-derivative trick handles this. For any distribution p_theta(x) and function f(x) [S17 1:03:28 to 1:09:13]:

```
grad E_{x ~ p_theta}[f(x)] = grad INT p_theta(x) f(x) dx
                           = INT grad p_theta(x) f(x) dx
                           = INT p_theta(x) (grad log p_theta(x)) f(x) dx     since grad log p = grad p / p
                           = E_{x ~ p_theta}[ grad log p_theta(x) * f(x) ]
```

The last line is an expectation again, so it can be estimated from samples. Apply it with x as a whole trajectory tau and f as its return. The log probability of a trajectory is a sum of three kinds of terms: log D_0(s_0), the policy terms log pi_theta(a_t | s_t), and the transition terms log P_{s_t a_t}(s_{t+1}). Only the policy terms depend on theta. The others have zero gradient, which also means we never need to know the transition dynamics [S17 1:12:08 to 1:13:11]:

```
grad eta(theta) = E_tau[ ( sum_t grad log pi_theta(a_t | s_t) ) * ( sum_t gamma^t R(s_t) ) ]
```

S18 reads this as reward-weighted log-likelihood [S18 3:01 to 3:41]. Sampled actions are pushed up in proportion to the return that followed, and a return of 0 means a weight of 0. Compare Chapter 14: supervised fine-tuning raises the log probability of given responses with weight 1. The policy gradient raises the log probability of the model's own samples with a reward weight. The expectation is replaced by an average over sampled trajectories. S17 mentions sampling 5 or 10, and S18 gives about 120 trajectories as an example batch [S17 1:15:06; S18 27:53 to 27:57].

One fact drives every later simplification. The expected score is zero [S18 4:14 to 7:33]:

```
E_{x ~ p_theta}[ grad log p_theta(x) ] = INT p_theta(x) grad p_theta(x) / p_theta(x) dx
                                       = INT grad p_theta(x) dx = grad INT p_theta(x) dx = grad 1 = 0
```

It still holds after multiplying by any quantity C that does not depend on the sampled action, including one that depends on the state [S18 7:52 to 8:12].

Worked arithmetic (authored). Take one state and two actions with logits (theta, 0), so pi(a_1) = sigmoid(theta). The scores are grad log pi(a_1) = 1 - pi(a_1) and grad log pi(a_2) = -pi(a_1). At theta = 1, pi(a_1) = 0.731. The expected score is 0.731 x 0.269 + 0.269 x (-0.731) = 0, as claimed.

## 16.5 Reward-to-go, baselines, and advantages

The basic estimator multiplies every action's score by the whole trajectory's return, including rewards earned before that action. Those earlier rewards cannot depend on a_t. S18 conditions on the history up to s_t, treats the past reward sum B as a constant, and uses the Markov property and the zero-mean score to show that E[grad log pi_theta(a_t | s_t) * B] = 0 [S18 10:05 to 14:14]. "Whatever you cannot change shouldn't affect your decision" [S18 14:23 to 14:43]. Dropping those terms leaves the reward-to-go form [S18 14:46 to 15:46]:

```
R_{>=t} = sum_{t' >= t} gamma^{t'} R(s_{t'}, a_{t'})
grad eta(theta) = E[ sum_t grad log pi_theta(a_t | s_t) * R_{>=t} ]
```

The same fact allows subtracting a baseline b(s_t) that depends on the state but not on the action or the future. The expectation is unchanged, and the variance of the sample estimate can fall [S18 16:05 to 17:28]:

```
grad eta(theta) = E[ sum_t grad log pi_theta(a_t | s_t) * ( R_{>=t} - b(s_t) ) ]
```

S18's example has rewards always between 10 and 11. Subtracting 10.5 leaves values between -0.5 and 0.5 [S18 17:33 to 18:08]. Different states can have different reward ranges, so a useful baseline tracks the state. In one state rewards lie in [10, 11], so subtract 10.5. In another they lie in [0, 1], so subtract 0.5 [S18 19:43 to 20:29]. With a baseline, an action with reward 10 in a state where 11 is possible becomes a negative example. Only relative differences matter [S18 22:25 to 23:32]. In practice the baseline estimates the average reward-to-go [S18 18:10 to 18:21]. Classical systems learn a value function for it [S18 1:10:57 to 1:11:05].

The advantage is the reward-to-go minus the baseline, A_hat_t = R_{>=t} - b(s_t) [S18 36:21 to 38:08]. A positive value means the action did better than expected from that state, and a negative value means worse.

Worked arithmetic (authored), continuing the two-action example at theta = 0, so each action has probability 0.5. Let R(a_1) = 1 and R(a_2) = 0. The true gradient of eta = pi(a_1) is pi(a_1)(1 - pi(a_1)) = 0.25. A single sample gives the estimate score x (R - b):

| Baseline b | Estimate if a_1 sampled | Estimate if a_2 sampled | Mean | Variance |
|---|---|---|---|---|
| 0 | 0.5 x 1 = 0.5 | -0.5 x 0 = 0 | 0.25 | 0.0625 |
| 0.25 | 0.5 x 0.75 = 0.375 | -0.5 x (-0.25) = 0.125 | 0.25 | 0.015625 |
| 0.5 | 0.5 x 0.5 = 0.25 | -0.5 x (-0.5) = 0.25 | 0.25 | 0 |

Every baseline gives the correct mean of 0.25. The baseline equal to the expected reward, 0.5, removes the variance in this one-state case. In this one-state problem a constant baseline is already a state baseline. With many states, a single constant cannot match every state's reward level, which is S18's point.

## 16.6 PPO: reusing samples inside a clipped ratio

The plain loop is: sample trajectories with the current policy, average the gradient estimate, and update theta <- theta + alpha * grad eta(theta). Strictly, a second update on the same samples is not allowed, because they came from the old parameters [S18 26:44 to 29:25]. Each sample is used once and then discarded.

PPO (proximal policy optimization) reuses samples with importance sampling. The identity is E_{x ~ p}[f(x)] = E_{x ~ q}[(p(x) / q(x)) f(x)] [S18 34:46 to 35:40]. PPO corrects the action distribution with the ratio below, but approximates the state distribution by the old policy's states. S18 calls that "a big approximation" [S18 29:25 to 33:58; 38:30 to 38:39]. The surrogate objective is [S18 37:20 to 38:41]:

```
r_t(theta) = pi_theta(a_t | s_t) / pi_old(a_t | s_t)
L(theta)   = E_{old}[ r_t(theta) * A_hat_t ]
```

Optimizing L freely would push r_t far from 1, exactly where the approximation fails. PPO clips it [S18 44:17 to 44:53]:

```
J_PPO(theta) = E[ min( r_t * A_hat_t ,  clip(r_t, 1 - eps_low, 1 + eps_high) * A_hat_t ) ]
```

S18 walks through four cases [S18 39:18 to 44:06]. A good action (A_hat > 0) that is already much more likely than before (r_t > 1 + eps_high) gets no further push. A good action below that bound gets the normal gradient. A bad action (A_hat < 0) that is already much less likely (r_t < 1 - eps_low) gets no further push. A bad action that is not yet unlikely enough is pushed down. Typical values are eps = 0.2 or 0.28 [S18 40:45 to 40:57; 49:22].

Worked arithmetic with eps_low = eps_high = 0.2:

| A_hat | r_t | r_t x A | clip(r_t) x A | min | Gradient flows? |
|---|---|---|---|---|---|
| +1 | 1.1 | 1.1 | 1.1 | 1.1 | yes |
| +1 | 1.5 | 1.5 | 1.2 | 1.2 (constant) | no |
| +1 | 0.5 | 0.5 | 0.8 | 0.5 | yes |
| -1 | 0.5 | -0.5 | -0.8 | -0.8 (constant) | no |
| -1 | 1.5 | -1.5 | -1.2 | -1.5 | yes, pushes the action down |

The third row is S18's own example: with r_t = 0.5 and the clip at 0.8, the unclipped term is smaller and wins [S18 47:38 to 47:45]. The min always takes the more pessimistic objective.

```mermaid
%% Whether one token's PPO term passes a gradient, by the sign of its advantage and the size of its ratio.
flowchart TD
    T["Sampled token with ratio r and advantage A"]:::client -->|"read sign of A"| S{"A positive"}:::decision
    S -->|"yes"| H{"r above 1 plus eps_high"}:::decision
    S -->|"no"| L{"r below 1 minus eps_low"}:::decision
    H -->|"yes"| Z1["Clipped: no gradient, already reinforced"]:::cache
    H -->|"no"| G1["Gradient raises the token's probability"]:::service
    L -->|"yes"| Z2["Clipped: no gradient, already suppressed"]:::cache
    L -->|"no"| G2["Gradient lowers the token's probability"]:::service
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef cache    fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

Clipping removes the incentive to move the new policy far from the old one, so the state approximation stays reasonable. The price is slower learning [S18 48:30 to 49:06]. Clipping shapes the surrogate objective. It is not a hard bound: several gradient steps can still push some ratios past the clip range, which is why implementations also monitor the Kullback-Leibler (KL) divergence between the old and new policies. eps_high is often set higher, such as 0.28, so a token with a positive advantage keeps its gradient until its ratio reaches 1.28 instead of 1.2. Past 1.28 the clipped term is flat and that token stops contributing. eps_low stays near 0.2 to avoid over-penalizing actions and collapsing diversity [S18 49:19 to 51:16]. S18 also describes CISPO (S18 does not expand the name), which caps a large ratio but still passes a gradient instead of zeroing it. It notes that new clipping rules appear "every few months" and that stability in post-training remains open [S18 51:20 to 56:16; 23:42 to 24:57]. For language models, the ratio is per token: r_t = pi_theta(y_t | x, y_<t) / pi_old(y_t | x, y_<t) [S18 1:08:50 to 1:10:19].

Classical PPO setups add a learned value model to estimate advantages. Value and advantage estimates reduce variance and assign credit to individual tokens. Implementation details are substantial, and the toy practical does not implement full PPO.

## 16.7 GRPO, verifiable rewards, and long chains of thought

A verifiable reward needs no learned judge. If the dataset has a ground-truth answer, such as a math result, the reward is 1 when the model's answer matches and 0 otherwise. The model is asked to put its answer in tags such as `<answer>...</answer>`, and a simple parser extracts it. S18 is explicit that another AI model should not do the extraction [S18 1:06:42 to 1:08:50]. RL with verifiable rewards needs no labeled reasoning, only a way to check the answer [S18 1:02:46 to 1:02:53].

The baseline comes from a group of samples instead of a value network [S18 1:10:47 to 1:13:13]. Sample, say, G = 8 responses to the same question x and score each. The *expected* group reward depends only on x, so it is a valid baseline: it measures how hard the question currently is for this policy. The *sampled* mean r_bar is not quite that, because it includes response i's own reward. *Authored note, worked algebra:* write the leave-one-out mean of the other G - 1 rewards as m_-i. Then r_i - r_bar = ((G - 1) / G) x (r_i - m_-i). The leave-one-out mean does not depend on response i, so r_i - m_-i is an unbiased advantage, and GRPO's self-inclusive centering is the same thing scaled by a constant (G - 1) / G. Each response's advantage is r_i - r_bar, optionally divided by the group's standard deviation. That division is not a constant: it reweights questions by how spread their rewards are, which adds a small bias that implementations accept for stability. S18's examples:

- One success among 8: r_bar = 1/8. The success gets 7/8 and each failure gets -1/8.
- Four successes among 8: r_bar = 0.5. Advantages are +0.5 and -0.5.

S18 names GRPO (group relative policy optimization) as an advanced version of PPO with the same clipping [S18 52:19 to 52:34]. *Authored synthesis:* GRPO combines this group-relative advantage with the clipped ratio of Section 16.6, applying each response's advantage to all of its tokens. Worked arithmetic for standard-deviation normalization, using the population standard deviation:

| Rewards in the group of 8 | Mean | Std | Success advantage | Failure advantage |
|---|---|---|---|---|
| 1 success, 7 failures | 0.125 | 0.331 | +2.646 | -0.378 |
| 2 successes, 6 failures | 0.25 | 0.433 | +1.732 | -0.577 |
| 4 successes, 4 failures | 0.5 | 0.5 | +1 | -1 |
| 0 or 8 successes | 0 or 1 | 0 | none | none |

A rare success is pushed up strongly. A group where every response gets the same reward has no variation, so it gives no signal, and dividing by a zero standard deviation must be handled deliberately. Group size, reward variance, normalization, response length, and token-level aggregation all change the objective. Dropping the separate value model does not make the rest of the training system trivial.

Two practical warnings follow from the group baseline [S18 1:13:23 to 1:16:52]. First, the starting policy must sometimes succeed. S18's account is that a model with almost no reasoning ability stays at zero reward. A model that occasionally succeeds bootstraps, because one success in a group is reinforced with weight 7/8. Supervised data with reflective reasoning can warm-start a weak model. Second, without ground truth, an LLM used as the reward function can be hacked on format and style. Section 16.10 returns to this.

The reference-policy penalty of Section 16.2 can be added to this objective. S18 reports that it was "very useful at the beginning" and is unsure whether it is still needed [S18 1:10:32 to 1:10:44]. Generation, not the gradient step, usually dominates RL compute. Decoding goes token by token and long responses hold a large key-value (KV) cache [S18 1:17:19 to 1:18:39]. Chapter 18 explains why.

**Long chains of thought.** A chain-of-thought response puts thinking tokens between the prompt and the answer [S18 56:33 to 57:49]. Prompting alone helps: adding "let's think step by step" improved accuracy "by like 5%, 10% or maybe even sometimes 20%" in S18's account [S18 59:32 to 1:00:27]. Supervised fine-tuning on hand-written reasoning is hard to scale. S19, the CS229 lecture on attention variants and fine-tuning, calls it potential "micromanagement" that is better than nothing but probably not as good as RL [S19 1:09:45 to 1:10:46]. RL with a verifiable reward scores only the final answer and leaves the thinking tokens free. The traces that emerge are not tidy. S18 describes back-and-forth, terse shorthand, skepticism about the question, trying several ideas, and reflection [S18 1:00:51 to 1:02:39]. Section 16.9 explains why such a trace is not a faithful account of the computation.

```mermaid
%% One GRPO-style step: a group of sampled answers, a verifier, a group baseline, and a clipped update.
flowchart LR
    Q["Question with known answer"]:::client -->|"sample 8 responses"| P["Current policy"]:::service
    P -->|"responses with answer tags"| V{"Parser and checker"}:::decision
    V -->|"rewards 1 or 0"| G["Group mean and std"]:::service
    G -->|"advantage per response"| U["Clipped ratio update per token"]:::service
    R[("Old policy snapshot")]:::store -->|"denominator of the ratio"| U
    U -->|"new parameters"| P
    G -->|"all rewards equal"| Z["No signal from this question"]:::critical
    classDef client   fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
```

The red node is where a training run silently stalls. If most groups are all-fail or all-pass, most of the sampling compute buys no gradient. For hands-on reinforcement-learning labs, see [ML module 10](../../ml-learning/m10-reinforcement-learning/README.md), and follow that course's own rules.

## 16.8 Direct preference optimization

DPO, or direct preference optimization, trains from preferred/rejected response pairs relative to a fixed reference model. A common pair loss is:

```
margin = beta * [log pi(chosen|x) - log pi_ref(chosen|x)
                 - log pi(rejected|x) + log pi_ref(rejected|x)]
loss = -log sigmoid(margin)
```

Here sequence log probabilities are sums over the chosen response tokens under a defined template and mask. This formula does not make response length irrelevant. Longer sequences contain more log-probability terms, and the pair dataset can contain its own length/style biases.

For a synthetic pair where the model/reference relative log-probability difference is 0.3 and beta is 2, the margin is 0.6. The loss is log(1 + exp(-0.6)). That is arithmetic about a pairwise objective, not evidence that the update will improve factuality or a downstream benchmark.

The toy practical exposes this scalar loss and its gradients. A real DPO experiment additionally needs compatible base/reference checkpoints, pair data, sequence likelihoods, masking, a training loop, and held-out evaluation.

## 16.9 Reasoning and inference-time computation

A model may improve performance on some tasks by producing intermediate tokens, sampling several attempts, using a verifier, or retrieving evidence. These mechanisms spend inference compute. Training can also reward outputs that succeed on verifiable tasks. Prompting, supervised demonstrations, and reinforcement learning therefore provide different routes to behavior that looks like multi-step reasoning.

More intermediate tokens are not a universal guarantee of correctness. A generated rationale may omit the actual causal factors or rationalize an answer after the fact. Evaluating answer accuracy, resource use, and sensitivity to controlled changes is stronger than treating a fluent reasoning trace as a faithful account of internal computation.

## 16.10 Reward hacking and evaluation

Suppose a synthetic score rewards the presence of a particular phrase. A model can maximize that score without satisfying the user's task. More subtle reward hacking can exploit verbosity, formatting, or a judge's preferences. This is an objective-design failure even if optimization itself is functioning correctly.

Use a held-out task set and inspect failure modes that the reward did not capture. Record generation budget, number of sampled responses, verifier reliability, and any human feedback. Do not compare a single-attempt model with a many-attempt system without accounting for the extra compute.

The trade-off is that feedback can target useful behavior beyond imitation, while the optimization learns the feedback's imperfections too. Chapter 17 returns to the numerical representation of model weights so we can compress and adapt the resulting model under an explicit quality evaluation.

## 16.11 Exercises

Work through [Practical 09: Preference objectives](../practicals/09-preference-objectives.md) at the checkpoint specified there. These are authored exercises; their empirical outcomes are not reference lecture results.

1. What extra artifacts and computation separate a toy DPO scalar from an actual DPO training experiment?
2. Why can a correct optimizer still produce reward hacking?
3. Why is a generated reasoning trace insufficient evidence of the model's internal causal process?
4. Using the log-derivative trick, explain why the transition probabilities and the start-state distribution drop out of the policy gradient. What practical advantage does that give an LLM trainer?
5. In the two-action example of Section 16.5, compute the single-sample estimates, their mean, and their variance with baseline b = 0.75. Is the estimator still unbiased?
6. With A_hat = -2 and eps_low = eps_high = 0.2, evaluate the PPO term and say whether a gradient flows at r_t = 0.6, 0.9, and 1.4.
7. A group of 8 sampled answers has rewards 1, 1, 0, 0, 0, 0, 0, 0. Compute the mean-centered and the standard-deviation-normalized advantages. What should a trainer do with a group whose 8 rewards are all 0?

## 16.12 Further reading

Read the assigned sections of **S17, S18, S10, S07, S11** in [the source map](../sources.md#chapter-reading-map). For hands-on reinforcement-learning labs, see [ML module 10](../../ml-learning/m10-reinforcement-learning/README.md).

---

[Previous chapter](15-low-rank-adaptation.md) | [Contents](../curriculum.md) | [Next chapter](17-quantization-and-qlora.md)
