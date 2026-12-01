"""49. PPO clipping. Reuse each batch of synthetic CartPole episodes for 10 epochs: PPO with the clipped ratio, the same without the clip, then a ratio bug. Plus a record-only GRPO run.

Starter (level S): the environment, load_data() and report() are given. The lab file says what you write first.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it seeds their generators
import numpy as np
import torch
from torch import nn

args = labkit.start(lab=49, device="cpu")
torch.set_num_threads(1)  # tiny networks: one thread is fastest, and the numbers match on any Mac
GAMMA, LR, EPISODES_PER_BATCH, EPOCHS, MINIBATCH = 0.99, 3e-3, 8, 10, 256  # PPO: 10 passes over each batch
CLIP, BUDGET, RUNS = 0.2, 50_000, 32  # clip epsilon; environment steps per run; independent runs per seed
V_LR, V_STEPS, V_SCALE = 1e-2, 20, 100.0  # value net: Adam, 20 steps per batch, predicts G / 100


class CartPole:
    """Barto, Sutton and Anderson (1983), with the constants of Gymnasium's CartPole-v1, for n episodes at once.
    The same environment as lab 48: see its docstring for the equations. reset(start) starts every episode
    from one given state (GRPO's group); reset() draws each start uniformly from [-0.05, 0.05]."""
    G, M_CART, M_POLE, L, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02
    THETA_MAX, X_MAX, CAP = 12 * 2 * math.pi / 360, 2.4, 500

    def __init__(self, n, rng):
        self.n, self.rng = n, rng

    def reset(self, start=None):
        self.s = self.rng.uniform(-0.05, 0.05, (self.n, 4)) if start is None else np.tile(start, (self.n, 1))
        self.t, self.done = np.zeros(self.n, int), np.zeros(self.n, bool)
        return self.s.copy()

    def step(self, action):
        x, x_dot, th, th_dot = self.s.T
        force = np.where(action == 1, self.FORCE, -self.FORCE)
        cos, sin, total = np.cos(th), np.sin(th), self.M_CART + self.M_POLE
        temp = (force + self.M_POLE * self.L * th_dot ** 2 * sin) / total
        th_acc = (self.G * sin - cos * temp) / (self.L * (4 / 3 - self.M_POLE * cos ** 2 / total))
        x_acc = temp - self.M_POLE * self.L * th_acc * cos / total
        new = np.stack([x + self.TAU * x_dot, x_dot + self.TAU * x_acc, th + self.TAU * th_dot, th_dot + self.TAU * th_acc], 1)
        live = ~self.done
        self.s[live], self.t[live] = new[live], self.t[live] + 1  # finished episodes stay frozen
        reward = live.astype(np.float64)
        fell = (np.abs(self.s[:, 0]) > self.X_MAX) | (np.abs(self.s[:, 2]) > self.THETA_MAX)
        self.done = self.done | fell | (self.t >= self.CAP)
        return self.s.copy(), reward


def policy_net():
    return nn.Sequential(nn.Linear(4, 32), nn.Tanh(), nn.Linear(32, 2))  # 4 state numbers to 2 action scores


def value_net():
    return nn.Sequential(nn.Linear(4, 64), nn.Tanh(), nn.Linear(64, 1))


def load_data():
    """The synthetic environment and the two network shapes the reference uses: (CartPole, policy_net, value_net)."""
    return CartPole, policy_net, value_net


def report(mode, runs, grpo=None):
    """Print this mode's RESULT lines.

    runs (and grpo, --change only): one dict per independent run, with
      "returns": every episode's return, in order (np.ndarray),
      "kl": KL(pi_old || pi_new) after each update, averaged over the batch's states (np.ndarray),
      "clip_frac": after each update, the share of the batch's steps whose ratio is outside [1 - CLIP, 1 + CLIP].
    """
    last = float(np.mean([r["returns"][-50:].mean() for r in runs]))
    first = float(np.mean([r["returns"][:EPISODES_PER_BATCH].mean() for r in runs]))  # the untrained policy's batch
    kl = float(np.mean([r["kl"].mean() for r in runs]))
    step = {"baseline": "P1", "change": "P2", "break": "P3"}[mode]
    if mode != "change":
        labkit.result(f"{mode}.untrained_return", first, unit="steps", runs=len(runs))
    labkit.result(f"{step}.last50_return", last, unit="steps", runs=len(runs), budget=BUDGET)
    labkit.result(f"{mode}.run_sd", float(np.std([r["returns"][-50:].mean() for r in runs])), unit="steps")
    labkit.result(f"{mode}.mean_kl", kl, unit="nats")
    labkit.result(f"{mode}.clip_frac", float(np.mean([r["clip_frac"].mean() for r in runs])), unit="fraction")
    labkit.result(f"{mode}.updates", float(np.mean([len(r["kl"]) for r in runs])))
    p1, kl1 = (None, None) if labkit.smoke() else (labkit.prior("P1.last50_return"), labkit.prior("baseline.mean_kl"))
    if mode == "change":
        if p1 is None and not labkit.smoke():
            print("NOTE run --baseline with this seed first to get P2.return_change and change.kl_ratio", flush=True)
        else:
            labkit.result("P2.return_change", last - (p1 or 0.0), unit="steps")
            labkit.result("change.kl_ratio", kl / (kl1 or 1.0), unit="x")
        if grpo is not None:
            labkit.result("change.grpo_last50_return", float(np.mean([r["returns"][-50:].mean() for r in grpo])), unit="steps", runs=len(grpo))
            labkit.result("change.grpo_run_sd", float(np.std([r["returns"][-50:].mean() for r in grpo])), unit="steps")
            labkit.result("change.grpo_mean_kl", float(np.mean([r["kl"].mean() for r in grpo])), unit="nats")
    if mode == "break":  # the untrained bands first, then the bands around P1, exactly as the lab file's P3 lists them
        if last < 0.8 * first:
            outcome = "below_untrained"
        elif last <= 1.25 * first:
            outcome = "near_untrained"
        elif p1 is None:
            outcome = None
        elif last > 1.1 * p1:
            outcome = "above_p1"
        elif last >= 0.9 * p1:
            outcome = "about_p1"
        else:
            outcome = "below_p1"
        if outcome is None and not labkit.smoke():
            print("NOTE run --baseline with this seed first to get P3.outcome", flush=True)
        else:
            labkit.result("P3.outcome", outcome or "smoke")


def stand_in(n_runs=2, episodes=16):
    """Smoke only: random actions, no training, shaped like the harness's runs, so report() can be checked."""
    rng, runs = np.random.default_rng(args.seed), []
    for _ in range(n_runs):
        env = CartPole(episodes, rng)
        env.reset()
        total = np.zeros(episodes)
        while not env.done.all():
            total += env.step(rng.integers(0, 2, episodes))[1]
        runs.append({"returns": total, "kl": np.zeros(2), "clip_frac": np.zeros(2)})
    return runs


if args.mode == "download":
    sys.exit(print("NOTHING to fetch: CartPole is synthetic, simulated in numpy at run time"))
elif args.mode == "smoke":  # smoke checks the plumbing only: random actions stand in for your harness
    report("baseline", stand_in())
    report("change", stand_in(), grpo=stand_in())
    report("break", stand_in())
else:
    raise NotImplementedError("write the harness: see the lab file")
