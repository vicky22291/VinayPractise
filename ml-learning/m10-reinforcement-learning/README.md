# Reinforcement learning: from MDPs to PPO

> Plan with a known model, then learn a policy from its own episodes: value iteration, REINFORCE with a baseline, and PPO's clipped ratio, on synthetic worlds that run on the CPU.

Three 60-minute labs on reinforcement learning (RL), where the training data comes from the model's own actions. Lab 47 writes down a whole world as an MDP (Markov decision process) and plans in it with value iteration. Lab 48 drops the model of the world: a policy learns to balance a pole from its own episodes with REINFORCE, with and without a baseline. Lab 49 reuses each batch of episodes for 10 epochs and measures what PPO's (proximal policy optimization's) clip is for, with a record-only run of GRPO (group relative policy optimization), the variant used to train reasoning in language models. All three worlds are synthetic and written in numpy, so nothing is downloaded and no RL package is installed. Before this module, only [Capstone D](../capstones/d-recommendations-bandits/README.md) touched RL, through bandits and exploration. RL is a new family of ideas, so lab 47 restarts the fading at level W before the module moves to C and S ([`../CLAUDE.md`](../CLAUDE.md#7-code-by-level) §7). The language-model side, rewards from preferences and verifiers, PPO with a reference policy and GRPO for reasoning, is chapter 16 of the LLM (large language model) track: [`../../llm-learning/chapters/16-preferences-rewards-and-reasoning.md`](../../llm-learning/chapters/16-preferences-rewards-and-reasoning.md).

## Labs

| Lab | Title | Level | Runs on | Interview question | Status |
|---|---|---|---|---|---|
| [47](labs/47-mdps-and-value-iteration.md) | MDPs and value iteration in a slippery cliff world | W | cpu | Your ranking model's choices change what users do next week: when do you treat it as an MDP instead of a one-shot prediction, and what does the discount factor decide? | todo |
| [48](labs/48-reinforce-with-a-baseline.md) | REINFORCE with a baseline on CartPole | C | cpu | Why do policy-gradient methods subtract a baseline, why does it not bias the gradient, and how would you show it helped? | todo |
| [49](labs/49-ppo-clipping.md) | PPO clipping: reuse each batch for 10 epochs | S | cpu | Why does PPO clip the probability ratio, and what goes wrong when you reuse one batch of rollouts for many gradient steps without it? | todo |

At a lab's close, set its Status in three places: the lab file's header, this table and [`../README.md`](../README.md).

## Before you start

**Prerequisites.** Labs 28 to 30 (SGD, stochastic gradient descent; softmax and cross-entropy; backpropagation): labs 48 and 49 lean on `log_softmax`, autograd and Adam. [Capstone D](../capstones/d-recommendations-bandits/README.md): a bandit is an MDP with one state, and its logged propensities are the same likelihood ratios that lab 49 clips.

**Base install.** Follow [`../README.md`](../README.md): Python 3.13.7 in `~/.venvs/ml` with every pin. One install serves every module.

**Extra packages: none.** No gymnasium and no RL library. The labs use `numpy==2.5.4` and `torch==2.14.1` from the base install. CartPole is written out in numpy in labs 48 and 49, with the equations of Barto, Sutton and Anderson (1983) and the constants of Gymnasium's CartPole-v1, 500-step cap included.

**Data: none to download.** Every world is synthetic and built at run time. `--download` only says so, so the command order stays the same as in the other modules.

| Lab | World | Size | Download | Command |
|---|---|---|---|---|
| 47 | Synthetic cliff world, Sutton and Barto's Example 6.6 with a slip: 4 x 12 cells, 4 actions | 48 states | 0 MB | `python scripts/47_mdps_and_value_iteration.py --download` |
| 48 | Synthetic CartPole in numpy: 4 state numbers, 2 actions, at most 500 steps | 32 runs of 500 episodes per seed | 0 MB | `python scripts/48_reinforce_with_a_baseline.py --download` |
| 49 | The same synthetic CartPole | 32 runs of 50,000 steps per seed | 0 MB | `python scripts/49_ppo_clipping.py --download` |

```
$ source ~/.venvs/ml/bin/activate
$ cd ml-learning/m10-reinforcement-learning
$ python scripts/47_mdps_and_value_iteration.py --download
$ python scripts/48_reinforce_with_a_baseline.py --download
$ python scripts/49_ppo_clipping.py --download
```

**Smoke.** Before each session, run that lab's `--smoke`. It prints `SMOKE <name> ok` lines and no values. The level C starter (48) and the level S starter (49) pass it before you write any code.

**Order.** 47, 48, 49. Lab 49 reuses lab 48's CartPole, policy net and value baseline.

**Many runs per number.** One RL training run is noisy: the same code with a different seed can balance the pole or not. CS312's Assignment 7 asks for at least 3 seeds per comparison. Labs 48 and 49 go further: each seed trains 32 independent runs and prints their mean, so one lucky or unlucky run cannot decide a number you predict.

## Concepts (read after the lab)

Each section is the second contact for its lab, 1 to 3 days later, together with the Stanford lecture it names. The sections hold mechanisms, formulas and published figures. The numbers come from your own runs.

### MDPs and value iteration

**Lab:** [47](labs/47-mdps-and-value-iteration.md). From CS229 Lecture 18 (Spring 2026, [video](https://www.youtube.com/watch?v=xveNBYVTrqw)) and the CS229 notes, chapter 19. When you can write the whole world down, you do not need to learn by trial: you can plan. Value iteration plans by applying one update to every state until nothing moves.

- **The pieces.** An MDP is a set of states S, a set of actions A, transition probabilities P(s' | s, a), a reward R(s, a) and a discount γ in [0, 1) (notes §19.1). Markov means the next state depends only on the current state and action, not on the path that led there. Lecture 18's running example is a robot on a 1D tape whose controller does not always move as told; lab 47's slip is the same idea in 2D.
- **Return and value.** The return from step t is r_t + γ r_(t+1) + γ² r_(t+2) + ... A reward k steps away counts γ^k, so 1 / (1 - γ) is a rough horizon: 10 steps at γ 0.9, 100 at 0.99. The value V^π(s) is the expected return from s when you act with policy π.
- **Bellman equation for one policy.** V^π(s) = R(s, π(s)) + γ Σ P(s' | s, π(s)) V^π(s'). It is one linear equation per state, so `numpy.linalg.solve` gives V^π exactly: v = (I - γ P_π)^(-1) R_π. Lecture 18 derives it from 46:11. Lab 47's `exact_gap` and its rebuild use it.
- **Bellman optimality.** V*(s) = max over a of [R(s, a) + γ Σ P(s' | s, a) V*(s')]. The max makes it non-linear, so one solve is not enough. The optimal policy is greedy with respect to V*: in each state it takes the action that attains the max (notes eq. 19.2 and 19.3).
- **Value iteration.** Start from V = 0 and apply the optimality update to every state at once, over and over (notes Algorithm 4). After k sweeps, V(s) is the best expected return of a k-step game that starts in s.
- **Why it converges.** One sweep shrinks the largest gap to V* by at least a factor γ: the update is a contraction. So when no value moved by more than TOL in a sweep, V is within γ TOL / (1 - γ) of V*.
- **Slip shapes the route.** If a move can go the wrong way, a route along the cliff edge risks the fall at every step. The optimal policy weighs that risk against the extra moves of a route with a margin. Sutton and Barto's Example 6.6 makes the same point with exploration noise: Q-learning learns the edge route and falls during training, SARSA (state, action, reward, state, action) learns the safer route.
- **Reward design.** The agent maximizes the numbers you wrote, not what you meant, so the rewards are part of the problem statement, not a detail. A policy that scores well on the written reward and badly on the real goal is reward hacking: see the section "Reward hacking and evaluation" in [LLM chapter 16](../../llm-learning/chapters/16-preferences-rewards-and-reasoning.md).
- **γ = 1.** With no discount the return is a plain sum and the contraction argument above no longer applies, so γ no longer guarantees that value iteration stops. Lab 47's break records one such run.
- **Policy iteration.** Solve V^π exactly, make π greedy with respect to it, repeat (notes Algorithm 5). Few iterations, each one a linear solve of size |S|. Value iteration does many cheap sweeps instead. For 48 states both are instant. For millions of states neither fits: you approximate V with a model (notes §19.4), or skip V and learn π directly (lab 48).

Key formulas (CS229 notes, eq. 19.2 to 19.4):

```
return            G_t = r_t + γ r_(t+1) + γ² r_(t+2) + ...
one policy        V^π = R_π + γ P_π V^π        so   V^π = solve(I - γ P_π, R_π)
optimal           V*(s) = max_a [ R(s, a) + γ Σ_s' P(s' | s, a) V*(s') ]
value iteration   V_(k+1) = max_a [ R + γ P V_k ],  V_0 = 0
stop rule         max |V_(k+1) - V_k| < TOL   gives   max |V_(k+1) - V*| <= γ TOL / (1 - γ)
greedy policy     π(s) = argmax_a [ R(s, a) + γ Σ_s' P(s' | s, a) V(s') ]
```

```mermaid
%% Value iteration: repeat the Bellman optimality sweep from V = 0 until the largest change is below TOL, then read off the greedy policy and check it two ways. Red: the reward, which every value inherits.
flowchart LR
    M[("MDP<br/>states, actions, P, R, γ")]
    V0[("V = 0")]
    SW["Bellman sweep<br/>every state at once<br/>max over actions"]
    D{"Largest change<br/>below TOL?"}
    PI["Greedy policy<br/>argmax over actions"]
    EX["Exact check<br/>solve I minus γ P_π"]
    SIM["Simulated check<br/>episodes with slips"]
    RW["Reward design<br/>cost or reward per step"]
    M -->|"P and R"| SW
    V0 -->|"start"| SW
    SW -->|"new V"| D
    D -->|"no, sweep again"| SW
    D -->|"yes"| PI
    PI -->|"V of the policy"| EX
    PI -->|"mean return"| SIM
    RW -.->|"sets R"| M
    class M,V0 store
    class SW,PI,EX,SIM service
    class D decision
    class RW critical
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

- **Numbers.** Sutton and Barto's cliff walk: 4 x 12 cells, -1 per step, -100 and back to the start for the cliff, ε-greedy exploration with ε 0.1 in their Example 6.6. Lab 47 keeps the grid and the rewards and swaps the exploration noise for a slip of 0.1 in the world itself.
- **Comes back.** Lab 48, where nobody hands you P or R. Lab 49. Capstone D, a one-state MDP.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 18 ([video](https://www.youtube.com/watch?v=xveNBYVTrqw)) from the start to 56:00: the 1D robot, the discount from 26:32, the Bellman equation from 46:11. The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), §19.1 and §19.2. Sutton and Barto, *Reinforcement Learning: An Introduction*, 2nd ed. ([book](http://incompleteideas.net/book/the-book-2nd.html)), chapter 4 and Example 6.6.
- **Repo link.** A ranking policy that changes its own future inputs: [`ranking-and-cold-start.md` §8 "Feedback loops and popularity bias"](../../hld/news-aggregator/deep-dives/ranking-and-cold-start.md#8-feedback-loops-and-popularity-bias), the loop bullet (ranked high, more clicks, ranked higher) and the clickbait bullet (a proxy reward).
- **Trade-off.** Planning needs P and R. With them, value iteration is exact and cheap for small state spaces. Most products have neither, so they learn from samples instead (lab 48). The discount is a modelling choice: it decides how much a reward far in the future counts.

### REINFORCE and the baseline

**Lab:** [48](labs/48-reinforce-with-a-baseline.md). From CS229 Lecture 18 from 56:22 ([video](https://www.youtube.com/watch?v=xveNBYVTrqw)) and Lecture 20 to 37:30 ([video](https://www.youtube.com/watch?v=J7CossjMvEg)), Spring 2026, and the CS229 notes, chapter 21, §21.1. No model of the world: play episodes, then make the actions that went better than expected more likely.

- **A stochastic policy.** π_θ(a | s) is a small net with a softmax over the actions, and the action is sampled. The objective is η(θ) = E[Σ_t γ^t r_t] over the episodes the policy plays.
- **The log-derivative trick.** You cannot backpropagate through the world: its dynamics are unknown and the actions are sampled. Instead ∇ E_τ[f(τ)] = E_τ[∇ log P_θ(τ) f(τ)], and ∇ log P_θ(τ) = Σ_t ∇ log π_θ(a_t | s_t), because the transition terms do not depend on θ (notes eq. 21.3 to 21.8). So the gradient needs only the log-probabilities of the actions taken.
- **Reward-to-go.** An action cannot change the rewards that came before it. Those terms have mean zero, so drop them: weight ∇ log π(a_t | s_t) by G_t = Σ_(j ≥ t) γ^(j - t) r_j (eq. 21.10). Same expected gradient, less noise. The name REINFORCE is Williams's (1992) acronym for the update rule.
- **The baseline.** Subtract any b(s_t) that does not depend on a_t. Since E[∇ log π(a_t | s_t)] = 0 for a fixed s_t, E[∇ log π(a_t | s_t) b(s_t)] = 0 too, so the expected gradient is unchanged (eq. 21.11; Lecture 20 from 15:57). What a baseline does to one sampled estimate is what lab 48 measures.
- **The advantage.** A_t = G_t - b(s_t), how much better than expected the rest of the episode went. A common b is the value V(s_t); Algorithm 7 fits it by least squares to the reward-to-go, which is what lab 48's value net does. Positive A makes a_t more likely, negative A less likely.
- **The surrogate loss.** L(θ) = -(1 / N) Σ log π_θ(a_t | s_t) Â_t, with Â held constant. Its gradient is the policy-gradient estimate. Its value is not a score of the policy: CS312's Assignment 7 says so directly. Watch the return instead.
- **Keep the baseline out of the gradient.** b is fit by its own loss and optimizer. Inside the policy loss it is a constant, so detach it.
- **The sign.** The surrogate loss is written with a minus sign because optimizers minimize.
- **Measuring variance.** At one fixed policy, draw many batches and compute one gradient per batch, with and without the baseline, on the same episodes. The variance across batches, summed over the weights, is the noise a single update carries. CS312's Assignment 7 adds the gradient noise scale, tr(Σ) / ‖g‖², as a batch-size guide (McCandlish et al. 2018).

Key formulas (CS229 notes, eq. 21.8 to 21.13):

```
objective        η(θ) = E_τ [ Σ_t γ^t r_t ]
gradient         ∇η ≈ E_τ [ Σ_t ∇ log π_θ(a_t | s_t) (G_t - b(s_t)) ]     the γ^t factor in front is dropped, as in practice (notes, footnote 4)
reward-to-go     G_t = Σ_(j ≥ t) γ^(j - t) r_j        backwards: G_t = r_t + γ G_(t+1)
baseline         any b(s_t): E[ ∇ log π(a_t | s_t) b(s_t) ] = 0
surrogate loss   L(θ) = -(1 / N) Σ_t log π_θ(a_t | s_t) · stopgrad(G_t - b(s_t))
softmax gradient ∂ log softmax(z)_a / ∂z = onehot(a) - softmax(z)
```

```mermaid
%% One REINFORCE update with a learned baseline: play a batch, weight each action's log-probability by its advantage, step the policy, then refit the value net.
flowchart LR
    PI["Policy net<br/>softmax over 2 actions"]
    ENV[("CartPole in numpy<br/>+1 per step, 500 cap")]
    B[("Batch of 10 episodes<br/>states, actions, rewards")]
    G["Reward-to-go<br/>backwards over steps"]
    V["Value net<br/>baseline b of s"]
    A["Advantage<br/>G minus b, detached"]
    L["Surrogate loss<br/>minus mean log π times A"]
    OPT["Adam step<br/>on the policy only"]
    PI -->|"sampled actions"| ENV
    ENV -->|"episodes"| B
    B -->|"rewards"| G
    B -->|"states"| V
    G -->|"reward-to-go"| A
    V -->|"baseline"| A
    A -->|"weights"| L
    L -->|"gradient"| OPT
    OPT -->|"new θ"| PI
    G -.->|"least-squares target"| V
    class PI,G,V,A,L,OPT service
    class ENV external
    class B store
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef external fill:#e5e7eb,stroke:#6b7280,stroke-width:2px,color:#111,stroke-dasharray:4 3
```

- **Numbers.** Gymnasium's CartPole-v1: +1 per step, the episode ends past 12 degrees or 2.4 m, truncated at 500 steps, reward threshold 475. The equations are Barto, Sutton and Anderson (1983), "Neuronlike adaptive elements that can solve difficult learning control problems".
- **Comes back.** Lab 49 (PPO starts from this estimator). Capstone D, session 3: IPS (inverse propensity scoring) is the same likelihood-ratio idea, and doubly robust estimation uses a model as its baseline.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 18 from 56:22 ([video](https://www.youtube.com/watch?v=xveNBYVTrqw)); Lecture 20 to 37:30 ([video](https://www.youtube.com/watch?v=J7CossjMvEg)). The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), §21.1 and Algorithm 7. CS312 Assignment 7, the Preliminaries ([a7_exotic_rl.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a7_exotic_rl.pdf)).
- **Repo link.** Learning from a policy's own randomized actions, weighted by their logged probability: [`model-lifecycle-shadow-and-labels.md` §3 "Two exploration slices, because 3DS biases one"](../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#3-two-exploration-slices-because-3ds-biases-one) (3DS is 3-D Secure), item 3.
- **Trade-off.** A learned baseline costs a second network, its training steps and one more thing to debug. A constant baseline, such as the batch mean, costs nothing. Neither changes the expected gradient.

### PPO and the clipped ratio

**Lab:** [49](labs/49-ppo-clipping.md). From CS229 Lecture 20 from 23:42 (Spring 2026, [video](https://www.youtube.com/watch?v=J7CossjMvEg)) and the CS229 notes, §21.2. Rollouts are the expensive part, so PPO takes several gradient steps per batch and clips each sample's probability ratio.

- **Reuse.** Vanilla policy gradient is on-policy: after one step, the batch came from an older policy. Playing episodes is slow (for a language model, it is generating text), which is why methods take several steps per batch.
- **The importance ratio.** r_t(θ) = π_θ(a_t | s_t) / π_old(a_t | s_t) reweights each sampled action from the old policy to the new one (eq. 21.15 to 21.17). At θ = θ_old, r = 1 and the gradient equals the vanilla one. The ratio corrects the actions, not the states, which still come from the old policy: the notes call the result a local surrogate (eq. 21.16).
- **The clip.** C_t = min(r_t Â_t, clip(r_t, 1 - ε, 1 + ε) Â_t), with ε 0.2 (Schulman et al. 2017, eq. 7). With Â > 0, once r passes 1 + ε the term is flat, so its gradient is exactly 0. With Â < 0, the same below 1 - ε. The min makes it a pessimistic bound: a ratio that moved the wrong way keeps its full slope, so the clip never stops the update from undoing a bad move.
- **KL per update.** The KL (Kullback-Leibler) divergence KL(π_old ‖ π_new), averaged over the batch's states, says how far one batch moved the policy. CS312's Assignment 7 gives a rule of thumb: about 0.01 to 0.03 per batch is healthy, the range of targets in the PPO paper; above about 0.1, with most samples clipped, the policy is lurching. The clip fraction, the share of samples whose ratio left [1 - ε, 1 + ε], is the second diagnostic.
- **Advantages.** Lab 49 uses the reward-to-go minus a value baseline, standardized per batch, as in lab 48. GAE (generalized advantage estimation, Schulman et al. 2016) blends one-step errors δ_t = r_t + γ V(s_(t+1)) - V(s_t) with a weight λ: λ = 1 gives back the Monte Carlo advantage, lower λ trades a little bias for less variance.
- **GRPO.** Sample a group of G answers to the same prompt, score each, and give every token of answer i the advantage (R_i - mean R) / std R (Shao et al. 2024, DeepSeekMath). No value net: the group mean is the baseline, and it depends only on the prompt, so it is a valid baseline (Lecture 20 from 1:10:47). One reward per answer means no per-step credit: every step of an answer gets the same advantage. Lab 49 records a CartPole version: 8 episodes from one shared start state.
- **For language models.** The state is the prompt plus the tokens so far, the action is the next token, and the reward usually comes at the end, from a verifier or a reward model (Lecture 20 from 1:03:55). A KL penalty to a reference model keeps the policy near where it started (the section "A reference policy constrains drift" in [LLM chapter 16](../../llm-learning/chapters/16-preferences-rewards-and-reasoning.md)).

Key formulas (CS229 notes, eq. 21.15 to 21.19; Schulman et al. 2017):

```
ratio            r_t(θ) = π_θ(a_t | s_t) / π_old(a_t | s_t) = exp(log π_θ - log π_old)
no clip          J_IS(θ)  = -mean_t [ r_t Â_t ]
PPO              J_PPO(θ) = -mean_t [ min( r_t Â_t , clip(r_t, 1 - ε, 1 + ε) Â_t ) ]
zero gradient    Â > 0 and r > 1 + ε,   or   Â < 0 and r < 1 - ε
KL per update    mean over states of Σ_a π_old(a | s) (log π_old(a | s) - log π_new(a | s))
GRPO advantage   Â_i = (R_i - mean_g R_g) / std_g R_g,  the same for every step of answer i
```

```mermaid
%% One PPO update: the old policy plays a batch once, then 10 epochs of minibatch steps on the clipped ratio. Red: the step that reuses one batch for many updates, where the clip acts. The KL per update says how far the batch moved the policy.
flowchart LR
    OLD["Old policy π_old<br/>plays 8 episodes"]
    B[("Batch<br/>states, actions, old log-probs")]
    ADV["Advantages<br/>reward-to-go minus V, standardized"]
    NEW["Policy being trained π_θ<br/>new log-probs"]
    R["Ratio<br/>exp of new minus old"]
    C{"Clip<br/>ratio outside 0.8 to 1.2?"}
    L["Loss<br/>minus mean of the min"]
    STEP["Adam step<br/>10 epochs of minibatches"]
    KL["KL per update<br/>and clip fraction"]
    OLD -->|"rollouts"| B
    B -->|"rewards"| ADV
    B -->|"states"| NEW
    NEW -->|"new log-probs"| R
    B -->|"old log-probs, constant"| R
    R -->|"ratio"| C
    ADV -->|"advantages"| C
    C -->|"flat term, zero gradient"| L
    C -->|"inside, full slope"| L
    L -->|"gradient"| STEP
    STEP -->|"new θ"| NEW
    STEP -->|"after the epochs"| KL
    class OLD,ADV,NEW,R,L,KL service
    class B store
    class C decision
    class STEP critical
    classDef service  fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#111
    classDef store    fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#111
    classDef decision fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#111
    classDef critical fill:#fee2e2,stroke:#dc2626,stroke-width:4px,color:#111
```

- **Numbers.** Schulman et al. 2017 used ε 0.2 as the default and, for MuJoCo, 10 epochs per batch of 2,048 steps with minibatches of 64. CS312's default agent: 10 passes over each batch in 32 minibatches, ratio clip 0.2, gradient norms clipped at 0.5.
- **Comes back.** [LLM chapter 16](../../llm-learning/chapters/16-preferences-rewards-and-reasoning.md): rewards from preferences, a reward model or a verifier, a reference policy that limits drift, DPO (direct preference optimization) as a way around the reward model, and GRPO for reasoning.
- **Second contact (1 to 3 days after the lab).** CS229 Lecture 20 from 23:42 to the end ([video](https://www.youtube.com/watch?v=J7CossjMvEg)). The CS229 notes ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)), §21.2. CS312 Assignment 7, the Preliminaries and Problem 2 ([a7_exotic_rl.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a7_exotic_rl.pdf)). Schulman et al. 2017 ([arXiv 1707.06347](https://arxiv.org/abs/1707.06347)); Shao et al. 2024, DeepSeekMath, for GRPO ([arXiv 2402.03300](https://arxiv.org/abs/2402.03300)).
- **Repo link.** Moving a live system from one policy to another in bounded steps: [`ranking-and-cold-start.md` §7 "Cold start, and moving to a learned model"](../../hld/news-aggregator/deep-dives/ranking-and-cold-start.md#7-cold-start-and-moving-to-a-learned-model), the Rollout bullet (shadow, 1%, then 5, 25, 50 and 100%, a permanent holdout).
- **Trade-off.** More epochs per batch use each rollout more often. ε and the number of epochs set how far one batch can move the policy, and the KL per update reports how far it did. GRPO drops the value net, and with it a second model to train and serve, at the price of more rollouts per prompt and no per-step credit.
