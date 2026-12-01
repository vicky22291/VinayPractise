"""49. PPO clipping. Reuse each batch of synthetic CartPole episodes for 10 epochs: PPO with the clipped ratio, the same without the clip, then a ratio with no gradient. Plus a record-only GRPO run.

Reference (level S): the starter keeps the environment, load_data(), report() and the mode parsing; everything else here is the harness.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it seeds their generators
import numpy as np
import torch
import torch.nn.functional as F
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


# ---- the harness: everything below this line is what the AI writes from the learner's prompt ----

def ppo_clip_loss(new_logp, old_logp, advantage, clip_eps):
    """PPO's clipped surrogate, as a loss to minimize: -mean(min(r A, clip(r, 1 - eps, 1 + eps) A)), r = exp(new - old).
    clip_eps = inf turns the clip off: then it is the importance-weighted surrogate -mean(r A)."""
    ratio = torch.exp(new_logp - old_logp)
    return -torch.min(ratio * advantage, torch.clamp(ratio, 1 - clip_eps, 1 + clip_eps) * advantage).mean()


def check_loss():
    """Start-up check of ppo_clip_loss() against torch.distributions, as rebuild/49_ppo_clip_loss.py does."""
    g = torch.Generator().manual_seed(49)
    logits = torch.randn(20, 2, generator=g, requires_grad=True)
    actions, adv = torch.randint(0, 2, (20,), generator=g), torch.randn(20, generator=g)
    logp = lambda: torch.distributions.Categorical(logits=logits).log_prob(actions)  # a fresh graph per use
    mine, = torch.autograd.grad(ppo_clip_loss(logp(), logp().detach(), adv, CLIP), logits)
    vanilla, = torch.autograd.grad(-(logp() * adv).mean(), logits)
    assert torch.allclose(mine, vanilla, atol=1e-6), "ppo_clip_loss(): at ratio 1 the gradient must equal the vanilla policy gradient"
    old = logp().detach()
    shifted = (old + torch.where(adv > 0, 0.5, -0.5)).requires_grad_()  # ratio exp(0.5) where A > 0, exp(-0.5) where A < 0
    grad, = torch.autograd.grad(ppo_clip_loss(shifted, old, adv, CLIP), shifted)
    assert torch.allclose(grad, torch.zeros_like(grad)), "ppo_clip_loss(): the gradient must be 0 where the clip is active"


def rollout(policy, n, rng, start=None):
    """n episodes with actions sampled from the policy (run in numpy, the same layers as policy_net()).
    Returns states (n, T, 4), actions (n, T), rewards (n, T) and the mask of steps taken (n, T)."""
    (w1, b1), (w2, b2) = [(m.weight.detach().double().numpy(), m.bias.detach().double().numpy()) for m in (policy[0], policy[2])]
    env = CartPole(n, rng)
    s, states, actions, rewards, mask = env.reset(start), [], [], [], []
    while not env.done.all():
        logits = np.tanh(s @ w1.T + b1) @ w2.T + b2
        p_right = 1 / (1 + np.exp(logits[:, 0] - logits[:, 1]))
        a = (rng.random(n) < p_right).astype(np.int64)
        states.append(s)
        actions.append(a)
        mask.append(~env.done)
        s, r = env.step(a)
        rewards.append(r)
    stack = lambda xs, dtype: torch.as_tensor(np.stack(xs, 1), dtype=dtype)
    return stack(states, torch.float32), stack(actions, torch.int64), stack(rewards, torch.float32), stack(mask, torch.bool)


def reward_to_go(rewards, mask, gamma):
    G, running = torch.zeros_like(rewards), torch.zeros(rewards.shape[0])
    for t in reversed(range(rewards.shape[1])):
        running = (rewards[:, t] + gamma * running) * mask[:, t]
        G[:, t] = running
    return G


def train(run_seed, clip_eps, variant="ppo"):
    """One run until BUDGET environment steps. variant: "ppo" (value baseline, standardized advantages),
    "detach" (the same, with the new log-prob detached), or "grpo" (one start state per batch, every step of
    episode i gets (R_i - mean R) / std R of its group, no value net)."""
    torch.manual_seed(run_seed)
    rng = np.random.default_rng(run_seed)
    policy, values = policy_net(), value_net()
    opt, v_opt = torch.optim.Adam(policy.parameters(), lr=LR), torch.optim.Adam(values.parameters(), lr=V_LR)
    steps, returns, kls, clip_fracs = 0, [], [], []
    while steps < BUDGET:
        start = rng.uniform(-0.05, 0.05, 4) if variant == "grpo" else None
        states, actions, rewards, mask = rollout(policy, EPISODES_PER_BATCH, rng, start)
        steps += int(mask.sum())
        returns += rewards.sum(1).tolist()
        s, a = states[mask], actions[mask]  # every step of the batch, flattened
        G = reward_to_go(rewards, mask, GAMMA)[mask]
        with torch.no_grad():
            old_logp_all = F.log_softmax(policy(s), dim=-1)
            old_logp = old_logp_all.gather(1, a[:, None]).squeeze(1)
            if variant == "grpo":  # the group mean is the baseline: a function of the start state only
                R = rewards.sum(1)
                adv = ((R - R.mean()) / (R.std() + 1e-8))[:, None].expand_as(rewards)[mask]
            else:
                adv = G - V_SCALE * values(s).squeeze(-1)
                adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        for _ in range(EPOCHS):
            for idx in torch.randperm(len(a)).split(MINIBATCH):
                new_logp = F.log_softmax(policy(s[idx]), dim=-1).gather(1, a[idx, None]).squeeze(1)
                if variant == "detach":
                    new_logp = new_logp.detach()  # the P3 bug
                loss = ppo_clip_loss(new_logp, old_logp[idx], adv[idx], clip_eps)
                opt.zero_grad()
                if loss.requires_grad:
                    loss.backward()
                opt.step()
        with torch.no_grad():
            new_all = F.log_softmax(policy(s), dim=-1)
            kls.append((old_logp_all.exp() * (old_logp_all - new_all)).sum(1).mean().item())
            ratio = torch.exp(new_all.gather(1, a[:, None]).squeeze(1) - old_logp)
            clip_fracs.append(((ratio < 1 - CLIP) | (ratio > 1 + CLIP)).float().mean().item())
        if variant != "grpo":  # fit the baseline to this batch, after the policy update
            for _ in range(V_STEPS):
                v_loss = ((values(s).squeeze(-1) - G / V_SCALE) ** 2).mean()
                v_opt.zero_grad()
                v_loss.backward()
                v_opt.step()
    return {"returns": np.array(returns), "kl": np.array(kls), "clip_frac": np.array(clip_fracs)}


def many_runs(clip_eps, variant="ppo"):
    """RUNS independent runs; run k uses seed 1000 * seed + k."""
    return [train(1000 * args.seed + k, clip_eps, variant) for k in range(RUNS)]


if args.mode == "download":
    sys.exit(print("NOTHING to fetch: CartPole is synthetic, simulated in numpy at run time"))
check_loss()
if labkit.smoke():  # tiny runs, every step once, the same code path
    RUNS, BUDGET = 2, 400
t0 = labkit.clock()
if args.mode in ("baseline", "smoke"):  # P1: PPO, clip 0.2
    report("baseline", many_runs(CLIP))
if args.mode in ("change", "smoke"):  # P2: no clip, the same 10 epochs; then GRPO, record only
    report("change", many_runs(float("inf")), grpo=many_runs(CLIP, "grpo"))
if args.mode in ("break", "smoke"):  # P3: PPO with the new log-prob detached
    report("break", many_runs(CLIP, "detach"))
labkit.result(f"{args.mode}.seconds", labkit.clock() - t0, smoke_ok=True, unit="s", device="cpu")
