# 48. REINFORCE with a baseline on CartPole

> Goal: after this I can write the REINFORCE loss with reward-to-go and a baseline in about 8 lines, check its gradient against `torch.distributions`, and measure what a learned baseline does to the return after 500 episodes and to the variance of the gradient estimate. (No result values anywhere in this file.)

**Level:** C (see `ml-learning/CLAUDE.md`). **Output style:** Learning
**Concept link:** [`../README.md#reinforce-and-the-baseline`](../README.md#reinforce-and-the-baseline) (read after the lab)
**Borrowed from:** Stanford CS229, Spring 2026: Lecture 18, policy gradient and REINFORCE from 56:22 ([video](https://www.youtube.com/watch?v=xveNBYVTrqw)); Lecture 20, the baseline and why it lowers the variance from 15:57, the advantage from 36:25 ([video](https://www.youtube.com/watch?v=J7CossjMvEg)). The CS229 notes (Ma and Ng), chapter 21, §21.1 "REINFORCE", equations 21.8 to 21.13 and Algorithm 7 ([main_notes.pdf](https://cs229.stanford.edu/main_notes.pdf)). CS312 Deep Learning Alchemy, Assignment 7 "Exotic: Reinforcement Learning", the Preliminaries on policy gradients, baselines and the surrogate loss ([a7_exotic_rl.pdf](https://deep-learning-alchemy.github.io/assets/assignments/a7_exotic_rl.pdf)). Do it after the lab, as the second contact 1 to 3 days later.
**Dataset:** Synthetic: CartPole simulated in numpy at run time, with the equations of Barto, Sutton and Anderson (1983) and the constants of Gymnasium's CartPole-v1 (the `CartPole` docstring in the script lists them). Nothing to download, no licence.
**Runs on:** cpu. **Lane:** light. **Compute:** 3 runs x up to 3 min, at most 6 min per run. Precomputed steps: none
**Needs:** base install only
**Before the session** (from the module folder, see section 2): `--download` (it only says there is nothing to fetch), then `--smoke`, which passes with the TODO still open.
**Interview question:** Why do policy-gradient methods subtract a baseline, why does it not bias the gradient, and how would you show it helped?
**Repo link:** [`hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md`](../../../hld/payments-risk-decisioning/deep-dives/model-lifecycle-shadow-and-labels.md#3-two-exploration-slices-because-3ds-biases-one), §3 "Two exploration slices, because 3DS biases one" (3DS is 3-D Secure; item 3, weight by the logged propensity)
**Captured by the script:** every Record row, from `--baseline`, `--change` and `--break`. **Human steps:** none (you write the `reward_to_go()` and `reinforce_loss()` bodies, and `--check` grades them)
**Status:** todo

## 0. Retrieval (0:00, 5 min, closed book, no AI)

The AI asks up to three due cards from `../../quiz-bank.md`, one at a time. Do not open the bank first.

## 1. Predict (0:05, 7 min, no AI)

Level C: predict first. You write the `TODO(human)` in section 3, before the baseline runs.

Write each row here before anything runs; the AI copies it into `../../prediction-log.md` word for word. A row that asks for several numbers becomes one log row per number, each with its own range.

Every step uses the same setup. CartPole, synthetic: a pole on a cart, simulated in numpy. Each step the policy pushes the cart left or right and gets +1. The episode ends when the pole leans past 12 degrees or the cart leaves ±2.4 m, or after 500 steps, so an episode's return is its number of steps, at most 500. The policy is a small net, 4 state numbers to 32 tanh units to 2 action scores; a softmax turns the scores into probabilities and the action is sampled. One run: 500 episodes in batches of 10, one Adam step (learning rate 0.03) per batch on the REINFORCE loss, with reward-to-go at γ 0.99. Each seed trains 32 independent runs (run k uses seed 1000 x seed + k), and every number below is the mean over those 32 runs. "The untrained return" is the mean return of the first batch of every run, played by the initial policies.

| Step | Question | Kind | Prediction | 80% range or confidence |
|---|---|---|---|---|
| P1 | No baseline: the mean return of the last 50 episodes of a run, averaged over the 32 runs (seed 0), in steps | num | | |
| P2 | A learned value baseline (a 4 to 64 to 1 tanh net, refit after every batch with 20 Adam steps on the squared error to the reward-to-go), the rest unchanged. Two numbers, each its own log row: (a) the change in the last-50 return against P1 at the same seed, direction and size in steps (`P2.return_change`); (b) at untrained policies, the variance of the gradient estimate without the baseline divided by the variance with it, over 200 batches of 10 episodes per policy (`P2.grad_var_ratio`) | dir | | |
| P3 | With the value baseline on, the loss's sign is flipped before `backward()`. The last-50 return, pick one with a confidence. The untrained bands are checked first: (a) below 0.8 x the untrained return, (b) from 0.8 x to 1.25 x the untrained return. Above 1.25 x the untrained return, against P2's last-50 return at the same seed: (c) more than 10% above P2's, (d) within 10% of P2's (0.9 x to 1.1 x), (e) more than 10% below P2's. The pick is graded, with its Brier score | pick | | |

## 2. Setup (before the session)

```
$ source ~/.venvs/ml/bin/activate
$ cd m10-reinforcement-learning    # from ml-learning/, where sessions start
$ python scripts/48_reinforce_with_a_baseline.py --download
$ python scripts/48_reinforce_with_a_baseline.py --smoke
```

## 3. Baseline (0:12, 10 min)

Why: this is the plain estimator of the CS229 notes (eq. 21.10): each action's log-probability, weighted by the discounted reward that came after it. The change and the break are compared with it.

First the TODO: write the bodies of `reward_to_go()` and `reinforce_loss()` in `scripts/48_reinforce_with_a_baseline.py` (marked `TODO(human)`; their docstrings are the spec). The AI may give hints, or a draft explained line by line that you type. Then run `python scripts/48_reinforce_with_a_baseline.py --check` until it prints `check: PASS`. It feeds a 4-episode fixture (20 cells, 12 real steps) to your functions. It compares `reward_to_go()` with a plain loop, and `reinforce_loss()` and its gradient with `torch.distributions.Categorical`, with and without a baseline. It also checks that no gradient flows into the baseline. A failure names the function and what differs, never the values. Every measured mode trains with your functions.

```
$ python scripts/48_reinforce_with_a_baseline.py --baseline
(paste your RESULT lines)
```

Prediction vs actual, one sentence. The reference run is in `../../answers/`; the AI opens it only after your P1 row exists and you have pasted your own RESULT lines.

## 4. Change one thing (0:22, 10 min)

Change: a learned value baseline, `many_runs(True)` in the script. The value net is refit after each policy step, so the baseline for a batch comes from the batches before it. P2 is logged above.

Why: the CS229 notes (eq. 21.11) show that subtracting any b(s_t) leaves the expected gradient unchanged. This measures what it does to one run's learning, and to the noise in one batch's gradient.

After the training lines, `--change` measures the gradient variance at fixed, untrained policies: the initial policies of runs 0 to 7. For each one it fits a value net to 100 episodes of that policy first. Then each of 200 fresh batches of 10 episodes gives two gradients of your `reinforce_loss()` on the same episodes, one without and one with the baseline. The variance is summed over all the policy's weights, then averaged over the 8 policies.

```
$ python scripts/48_reinforce_with_a_baseline.py --change
(paste your RESULT lines)
```

`P2.return_change` prints only after a `--baseline` run with the same seed.

## 5. Break it (0:32, 10 min, AI gives hints only; the run finishes by 0:40)

Break: flip the sign of the loss before `backward()`, with the value baseline on (`many_runs(True, flip_sign=True)`). P3 is logged above.

Why: an optimizer minimizes, and the sign that turns minimizing a loss into maximizing a return lives in one character of the loss.

```
$ python scripts/48_reinforce_with_a_baseline.py --break
(paste your RESULT lines)
```

Why, in three sentences, written without AI:

## 6. Explain-back (0:42, 5 min) and rebuild (0:47, 10 min), no AI

- Five sentences for a smart engineer new to ML, written without AI. The AI names your weakest claim after the session (section 7).
- Rebuild: open `rebuild/48_reinforce_loss.py` and write the body of `reinforce_loss()` from memory, reward-to-go included, about 8 lines, without looking at your TODO. Then run `python rebuild/48_reinforce_loss.py`. Its `check()` compares with `torch.distributions.Categorical`, a discount matrix and the gradient formula -(onehot(a) - softmax) x A / N, at four discounts, and checks that no gradient flows into the baseline. It never uses this lab's results.

## 7. What I learned

After the session (about 5 minutes): the AI names the weakest claim in your five sentences and asks one question that tests it. Edit the sentences here.

## 8. Interview soundbite (one of the three cards written at 0:57)

> One or two sentences only someone who ran this would say.

Staff follow-up: failure modes. §3 of the repo link weights each explored payment by 1 / its logged propensity, and the approve slice is about 0.1% of model declines. What goes wrong with a weighted estimate when the propensities are that small, and what would play the role of this lab's baseline there? Answered in 2 sentences from the repo link (§3, items 1 and 3). Rotate: simplest design, failure modes, migration, what pages at 3 am, cost, trade-off.

## 9. Quiz cards (0:57, 3 min)

The AI drafts three cards (M, N, and T or D). Edit or replace them. Questions go to `../../quiz-bank.md`, keys to `../../answers/quiz-key.md`.

## Record

The script prints these as RESULT lines. Paste, do not type.

| Metric | Your run | Hardware (the script's HW line) | Captured by (script or learner) |
|---|---|---|---|
| `baseline.untrained_return`, the first batch of every run (steps) | | | script |
| `P1.last50_return`, no baseline, mean over 32 runs (steps) | | | script |
| `baseline.run_sd`, the spread of the last-50 return across the 32 runs (steps) | | | script |
| `baseline.seconds`, wall time of the mode | | | script |
| `P2.last50_return`, value baseline, mean over 32 runs (steps) | | | script |
| `change.run_sd` (steps) | | | script |
| `P2.return_change`, P2 minus P1 at the same seed (steps) | | | script |
| `change.grad_var_none` and `change.grad_var_baseline`, summed gradient variance, mean over 8 untrained policies | | | script |
| `P2.grad_var_ratio`, without divided by with | | | script |
| `change.seconds` | | | script |
| `break.untrained_return` (steps) | | | script |
| `P3.last50_return`, sign flipped, mean over 32 runs (steps) | | | script |
| `P3.outcome`: below_untrained (a), near_untrained (b), above_p2 (c), about_p2 (d) or below_p2 (e). It prints after a `--change` run with the same seed | | | script |
| `break.seconds` | | | script |
