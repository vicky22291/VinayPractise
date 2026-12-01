# 49. PPO clipping: reuse each batch for 10 epochs

> Goal: after this I can write the clipped surrogate of PPO (proximal policy optimization) in 3 lines, say where its gradient flows and where it is exactly zero, and measure what the clip does to the return and to the KL (Kullback-Leibler divergence) per update when each batch is reused for 10 epochs. (No result values anywhere in this file.)

**Level:** S (see `ml-learning/CLAUDE.md`). **Output style:** Explanatory
**Concept link:** [`../README.md#ppo-and-the-clipped-ratio`](../README.md#ppo-and-the-clipped-ratio) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026, Lecture 20 ([video](https://www.youtube.com/watch?v=J7CossjMvEg)): PPO from 23:42, importance sampling from 29:30, the clipped objective from 44:30, GRPO (group relative policy optimization) and other clipping variants from 52:32, a language model's generation as an MDP (Markov decision process) from 1:03:55, the group-mean baseline from 1:10:47. The CS229 notes (Ma and Ng), chapter 21, §21.2 "PPO", equations 21.14 to 21.19 ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). CS312 Deep Learning Alchemy, Assignment 7 "Exotic: Reinforcement Learning": the Preliminaries (the clipped surrogate, the KL per update and the clip fraction as diagnostics) and Problem 2, data from an older policy ([a7_exotic_rl.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a7_exotic_rl.pdf)). Schulman et al. 2017, "Proximal Policy Optimization Algorithms" ([arXiv 1707.06347](https://arxiv.org/abs/1707.06347)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Synthetic: the CartPole of lab 48, simulated in numpy at run time (the same class, copied into this starter). Nothing to download, no licence.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x 1.5 to 3 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (it only says there is nothing to fetch), then `--smoke` (both work on the starter before you write any code). Lab 48 first.
**Interview question:** Why does PPO clip the probability ratio, and what goes wrong when you reuse one batch of rollouts for many gradient steps without it?
**Repo link:** [`hld/news-aggregator/deep-dives/ranking-and-cold-start.md`](../../../hld/news-aggregator/deep-dives/ranking-and-cold-start.md#7-cold-start-and-moving-to-a-learned-model), §7 "Cold start, and moving to a learned model" (the Rollout bullet)
**Captured by the script:** baseline, change and break (every row of the Record table). **Human steps:** none (you write the plan in section 1, and the three contract lines and `ppo_clip_loss()` in section 3)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level S: first read `load_data()` and `report()` in `scripts/49_ppo_clipping.py` (2 minutes). They fix the environment, the two network shapes and the RESULT names your harness must print.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. CartPole as in lab 48: +1 per step, at most 500 steps, so an episode's return is its number of steps. The policy is lab 48's net (4 to 32 tanh units to 2 action scores); the value net is 4 to 64 tanh units to 1. One update: play 8 whole episodes with the current policy (one batch), compute the advantages, then make 10 passes (epochs) over the batch's steps in shuffled minibatches of 256, with Adam at learning rate 0.003, then refit the value net with 20 Adam steps. The advantage of a step is its reward-to-go at γ 0.99 minus the value net's prediction, standardized within the batch to mean 0 and std 1. A run repeats updates until it has played 50,000 environment steps; the batch that crosses the budget is finished and used. Each seed trains 32 independent runs (run k uses seed 1000 x seed + k), and every number below is the mean over those 32 runs. The KL per update is KL(π_old ‖ π_new) after the 10 epochs, averaged over the batch's states. "The untrained return" is the mean return of the first batch of every run.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | PPO, clip ε 0.2: the mean return of the last 50 episodes of a run, averaged over the 32 runs (seed 0), in steps | num | | |
| P2 | Remove the clip (ε = infinity, so the loss is -mean(r A)), still 10 epochs per batch. The change in the last-50 return against P1 at the same seed, direction and size in steps (`P2.return_change`). The KL per update is printed as a record line | dir | | |
| P3 | Clip 0.2, but the new log-prob is detached inside the update (computed, then `.detach()`) before it reaches your loss. The last-50 return, pick one with a confidence. The untrained bands are checked first: (a) below 0.8 x the untrained return, (b) from 0.8 x to 1.25 x the untrained return. Above 1.25 x the untrained return, against P1's last-50 return at the same seed: (c) more than 10% above P1's, (d) within 10% of P1's (0.9 x to 1.1 x), (e) more than 10% below P1's. The pick is graded, with its Brier score | pick | | |

In the last minute, fill in your plan, one row per mode. It copies the knobs from P1 to P3, and it opens your prompt in section 3.

| Mode | Advantage | Clip ε | Epochs per batch | Gradient through the new log-prob |
|---|---|---|---|---|
| baseline | | | | |
| change | | | | |
| break | | | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m10-reinforcement-learning    # from ml-learning/, where sessions start
$ python scripts/49_ppo_clipping.py --download
$ python scripts/49_ppo_clipping.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: PPO with ε 0.2 is the default in most libraries; it sets the return and the KL per update that the change and the break are compared with.

You write first, in this file, no AI (about 3 minutes). With your plan from section 1, these lines are the prompt the AI builds from. `load_data()` and `report()` already exist.

- Rollouts: what one batch is, how the 50,000-step budget is counted, and what `--seed` changes.
- Metric: how the last-50 return, the KL per update and the clip fraction are computed.
- RESULT contract: what each mode passes to `report()`.

Then write `ppo_clip_loss(new_logp, old_logp, advantage, clip_eps)` yourself, in `scripts/49_ppo_clipping.py`, from this formula (CS229 notes, eq. 21.15, 21.18 and 21.19):

- The ratio of the policy being trained to the policy that played the batch: r_t = π_θ(a_t | s_t) / π_old(a_t | s_t) = exp(new_logp - old_logp).
- The PPO term: C_t = min(r_t A_t, clip(r_t, 1 - ε, 1 + ε) A_t).
- The loss is -mean of C_t over the samples. `clip_eps = float("inf")` turns the clip off.
- `old_logp` and `advantage` are constants from the batch; only `new_logp` carries a gradient.

Then the AI writes four blocks from your prompt, using your `ppo_clip_loss()`:

- **The rollout.** 8 whole episodes from the current policy, as states, actions, rewards and a mask of the steps taken.
- **The update.** Reward-to-go at γ 0.99, the value baseline, standardized advantages, and the old log-probs under no gradient. Then 10 epochs of shuffled minibatches of 256 with Adam at 0.003. Then the KL and the clip fraction over the whole batch, then 20 Adam steps on the value net (learning rate 0.01, target the reward-to-go / 100).
- **The run loop.** Updates until 50,000 environment steps; 32 runs per mode, run k seeded with 1000 x seed + k.
- **The main block.** At start-up it checks your `ppo_clip_loss()` as `rebuild/49_ppo_clip_loss.py` does (at ratio 1 the gradient equals the vanilla policy gradient; where the clip is active it is exactly 0), and stops on a mismatch. `--smoke` runs 2 runs of 400 steps per mode in place of the random-action stand-in. `--change` also trains GRPO (section 4). Each mode ends with its `report()` call.

Write a one-line annotation above each of the four blocks. Run `python scripts/49_ppo_clipping.py --smoke` once, then the baseline. If this block runs over, the change step absorbs it: it is one plan row and one run, so the break still finishes by 0:40.

```
$ python scripts/49_ppo_clipping.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: no clip, `clip_eps = float("inf")`, still 10 epochs per batch. The change row of your plan already says this; nothing else moves. It prints the change against your baseline run at the same seed, so run `--baseline` first. P2 is logged above.

Why: the clip is the only thing that separates PPO from the importance-weighted policy gradient reused for 10 epochs (notes eq. 21.17 against 21.19).

Record only: after the P2 lines, `--change` trains GRPO, the way language-model training uses it. Each batch is 8 episodes from one shared start state. Every step of episode i gets the same advantage, (R_i - mean R) / std R over its group of 8 returns. No value net. Clip 0.2, the same 10 epochs, minibatches and budget. No prediction rides on it; its lines go in the Record table.

```
$ python scripts/49_ppo_clipping.py --change
(paste your RESULT lines)
```

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: clip 0.2, with the new log-prob detached inside the update before it reaches `ppo_clip_loss()`. The break row of your plan says this. P3 is logged above.

Why: rollout code runs under `torch.no_grad()`, and a log-prob that comes from there into the update is an easy slip.

```
$ python scripts/49_ppo_clipping.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/49_ppo_clip_loss.py`, write the body from memory, then run `python rebuild/49_ppo_clip_loss.py`. Its `check()` uses `torch.distributions.Categorical` and torch autograd: at ratio 1 your gradient must equal the vanilla policy gradient, it must be exactly 0 where the clip is active, and with ε = infinity it must be the plain importance-weighted gradient. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: migration. The repo link moves a news feed from a formula to a learned model: shadow first, then 1% for 7 days, then 5, 25, 50 and 100%, with a permanent 1% holdout. Which part of that ramp plays the role of PPO's clip, and what would you watch at each step the way PPO watches the KL per update? Answered in 2 sentences from the repo link (§7, the Rollout bullet). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.untrained_return`, the first batch of every run (steps) | | | script |
| `P1.last50_return`, PPO with clip 0.2, mean over 32 runs (steps) | | | script |
| `baseline.run_sd`, the spread of the last-50 return across the 32 runs (steps) | | | script |
| `baseline.mean_kl`, KL per update (nats) | | | script |
| `baseline.clip_frac`, share of a batch's steps whose ratio ended outside [0.8, 1.2] | | | script |
| `baseline.updates`, updates per run | | | script |
| `P2.last50_return`, no clip (steps) | | | script |
| `change.run_sd`, `change.mean_kl`, `change.clip_frac` and `change.updates` | | | script |
| `P2.return_change`, P2 minus P1 at the same seed (steps) | | | script |
| `change.kl_ratio`, the KL per update without the clip divided by P1's | | | script |
| `change.grpo_last50_return`, `change.grpo_run_sd` and `change.grpo_mean_kl`, GRPO (record only) | | | script |
| `break.untrained_return` (steps) | | | script |
| `P3.last50_return`, the new log-prob detached (steps) | | | script |
| `break.run_sd`, `break.mean_kl`, `break.clip_frac` and `break.updates` | | | script |
| `P3.outcome`: below_untrained (a), near_untrained (b), above_p1 (c), about_p1 (d) or below_p1 (e). It prints after a `--baseline` run with the same seed | | | script |
| `<mode>.seconds`, wall time of each mode | | | script |
