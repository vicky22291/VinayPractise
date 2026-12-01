"""48. REINFORCE with a baseline. A softmax policy learns to balance a synthetic CartPole written in numpy: no baseline, then a learned value baseline, then the loss with its sign flipped.

Modes: --download, --smoke, --check, --baseline (P1), --change (P2), --break (P3).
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

args = labkit.start(lab=48, device="cpu", extra_modes=("check",))
torch.set_num_threads(1)  # tiny networks: one thread is fastest, and the numbers match on any Mac
GAMMA, LR, BATCH, EPISODES, RUNS = 0.99, 0.03, 10, 500, 32  # each run: 50 Adam updates of 10 episodes each
HIDDEN = 32  # policy: 4 state numbers to 32 tanh units to 2 action scores
V_HIDDEN, V_LR, V_STEPS, V_SCALE = 64, 1e-2, 20, 100.0  # value net: Adam, 20 steps per batch, predicts G / 100
VAR_POLICIES, VAR_BATCHES = 8, 200  # the gradient-variance measurement: 8 untrained policies, 200 batches of 10 episodes each


class CartPole:
    """Barto, Sutton and Anderson (1983), with the constants of Gymnasium's CartPole-v1, for n episodes at once.

    State (x, x_dot, theta, theta_dot): cart position (m) and velocity, pole angle from upright (rad) and its rate.
    Action 0 pushes the cart left with 10 N, action 1 pushes right. One step is TAU = 0.02 s of Euler integration:
        temp      = (F + m_p l theta_dot^2 sin(theta)) / (m_c + m_p)
        theta_acc = (g sin(theta) - cos(theta) temp) / (l (4/3 - m_p cos(theta)^2 / (m_c + m_p)))
        x_acc     = temp - m_p l theta_acc cos(theta) / (m_c + m_p)
    with g = 9.8, cart mass m_c = 1.0 kg, pole mass m_p = 0.1 kg, l = 0.5 m (half the pole's length).
    Reward 1 for every step, the last one included. The episode ends when |theta| > 12 degrees or |x| > 2.4 m,
    or after 500 steps. Each episode starts with all four numbers drawn uniformly from [-0.05, 0.05].
    """
    G, M_CART, M_POLE, L, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02
    THETA_MAX, X_MAX, CAP = 12 * 2 * math.pi / 360, 2.4, 500

    def __init__(self, n, rng):
        self.n, self.rng = n, rng

    def reset(self):
        self.s = self.rng.uniform(-0.05, 0.05, (self.n, 4))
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
    return nn.Sequential(nn.Linear(4, HIDDEN), nn.Tanh(), nn.Linear(HIDDEN, 2))


def value_net():
    return nn.Sequential(nn.Linear(4, V_HIDDEN), nn.Tanh(), nn.Linear(V_HIDDEN, 1))


def rollout(policy, n, rng):
    """n episodes with actions sampled from the policy. Returns states (n, T, 4), actions (n, T), rewards (n, T)
    and a mask (n, T) that is True on the steps an episode actually took; T is the longest episode.
    The policy runs in numpy here, the same two layers as policy_net(): 10 times faster than torch for 10 rows."""
    (w1, b1), (w2, b2) = [(m.weight.detach().double().numpy(), m.bias.detach().double().numpy()) for m in (policy[0], policy[2])]
    env = CartPole(n, rng)
    s, states, actions, rewards, mask = env.reset(), [], [], [], []
    while not env.done.all():
        logits = np.tanh(s @ w1.T + b1) @ w2.T + b2
        p_right = 1 / (1 + np.exp(logits[:, 0] - logits[:, 1]))  # softmax over two actions
        a = (rng.random(n) < p_right).astype(np.int64)
        states.append(s)
        actions.append(a)
        mask.append(~env.done)
        s, r = env.step(a)
        rewards.append(r)
    stack = lambda xs, dtype: torch.as_tensor(np.stack(xs, 1), dtype=dtype)
    return stack(states, torch.float32), stack(actions, torch.int64), stack(rewards, torch.float32), stack(mask, torch.bool)


# --- CONCEPT start ---
def reward_to_go(rewards, mask, gamma):
    """G[i, t] = sum over j >= t of gamma^(j - t) * rewards[i, j], within episode i only, and 0 where mask is False.

    rewards and mask are (n, T): n episodes padded to T steps, mask True on the steps each episode took.
    Loop backwards over t; no Python loop over episodes.
    """
    G = torch.zeros_like(rewards)
    running = torch.zeros(rewards.shape[0])
    for t in reversed(range(rewards.shape[1])):
        running = (rewards[:, t] + gamma * running) * mask[:, t]
        G[:, t] = running
    return G


def reinforce_loss(logits, actions, rewards, mask, gamma, baseline=None):
    """The REINFORCE surrogate loss for a batch of n episodes padded to T steps.

    logits (n, T, 2): the policy's action scores at every step. actions (n, T): the actions taken.
    rewards and mask (n, T) as in reward_to_go(). baseline: None, or (n, T) values b(s_t), treated as a
    constant: no gradient may flow into it. The advantage is A = G - baseline (A = G with no baseline),
    with G = reward_to_go(rewards, mask, gamma). Return the scalar
        -(1 / N) * sum over the masked steps of log pi(a_t | s_t) * A_t,
    where N is the number of masked steps and log pi comes from log_softmax of the logits.
    """
    G = reward_to_go(rewards, mask, gamma)
    advantage = G if baseline is None else G - baseline.detach()
    logp = F.log_softmax(logits, dim=-1).gather(-1, actions.unsqueeze(-1)).squeeze(-1)
    return -(logp * advantage * mask).sum() / mask.sum()


# --- CONCEPT end ---

def train(run_seed, use_baseline, flip_sign=False):
    """One run: EPISODES episodes in batches of BATCH, one Adam step on the policy per batch.
    With use_baseline, a value net is refit to the reward-to-go after every batch (V_STEPS Adam steps).
    Returns the return of every episode, in order."""
    torch.manual_seed(run_seed)
    rng = np.random.default_rng(run_seed)
    policy, values = policy_net(), value_net()
    opt, v_opt = torch.optim.Adam(policy.parameters(), lr=LR), torch.optim.Adam(values.parameters(), lr=V_LR)
    returns = []
    for _ in range(EPISODES // BATCH):
        states, actions, rewards, mask = rollout(policy, BATCH, rng)
        returns += rewards.sum(1).tolist()
        baseline = V_SCALE * values(states).squeeze(-1) if use_baseline else None
        loss = reinforce_loss(policy(states), actions, rewards, mask, GAMMA, baseline)
        if flip_sign:
            loss = -loss
        opt.zero_grad()
        loss.backward()
        opt.step()
        if use_baseline:  # fit the baseline to this batch, after the policy step
            target = reward_to_go(rewards, mask, GAMMA) / V_SCALE
            for _ in range(V_STEPS):
                v_loss = (((values(states).squeeze(-1) - target) ** 2) * mask).sum() / mask.sum()
                v_opt.zero_grad()
                v_loss.backward()
                v_opt.step()
    return np.array(returns)


def many_runs(use_baseline, flip_sign=False):
    """RUNS independent runs; run k uses seed 1000 * seed + k. Returns (RUNS, EPISODES) episode returns."""
    return np.stack([train(1000 * args.seed + k, use_baseline, flip_sign) for k in range(RUNS)])


def grad_variance():
    """The variance of the gradient estimate at fixed policies, without and with a baseline.

    For each of the initial policies of runs 0 to VAR_POLICIES - 1 (untrained): fit a value net to 100 episodes of
    that policy, then draw VAR_BATCHES fresh batches of BATCH episodes. Each batch gives one gradient of
    reinforce_loss() without and one with the baseline, on the same episodes. Returns the variance summed over
    all policy weights, averaged over the policies: (without, with)."""
    total = np.zeros(2)
    for k in range(VAR_POLICIES):
        torch.manual_seed(1000 * args.seed + k)  # the same initial weights as run k
        rng = np.random.default_rng(10_000 + 1000 * args.seed + k)
        policy, values = policy_net(), value_net()
        v_opt = torch.optim.Adam(values.parameters(), lr=V_LR)
        states, _, rewards, mask = rollout(policy, 100, rng)
        target = reward_to_go(rewards, mask, GAMMA) / V_SCALE
        for _ in range(500):
            v_loss = (((values(states).squeeze(-1) - target) ** 2) * mask).sum() / mask.sum()
            v_opt.zero_grad()
            v_loss.backward()
            v_opt.step()
        grads = {False: [], True: []}
        for _ in range(VAR_BATCHES):
            states, actions, rewards, mask = rollout(policy, BATCH, rng)
            for use in (False, True):
                baseline = V_SCALE * values(states).squeeze(-1) if use else None
                g = torch.autograd.grad(reinforce_loss(policy(states), actions, rewards, mask, GAMMA, baseline), list(policy.parameters()))
                grads[use].append(torch.cat([x.flatten() for x in g]))
        total += [torch.stack(grads[use]).var(dim=0).sum().item() for use in (False, True)]
    return total / VAR_POLICIES


def library_reward_to_go(rewards, mask, gamma):
    """reward_to_go() written as a plain loop over episodes and steps: the reference for --check, and smoke's stand-in."""
    G = torch.zeros_like(rewards)
    for i in range(rewards.shape[0]):
        steps = int(mask[i].sum())
        for t in range(steps):
            G[i, t] = sum(gamma ** (j - t) * rewards[i, j] for j in range(t, steps))
    return G


def library_reinforce_loss(logits, actions, rewards, mask, gamma, baseline=None):
    """reinforce_loss() from torch.distributions.Categorical: the reference for --check, and smoke's stand-in."""
    G = library_reward_to_go(rewards, mask, gamma)
    advantage = G if baseline is None else G - baseline.detach()
    return -(torch.distributions.Categorical(logits=logits).log_prob(actions) * advantage)[mask].mean()


def check():
    """A 4-episode fixture: reward_to_go() against a plain loop, reinforce_loss() and its gradient against
    torch.distributions.Categorical, and no gradient into the baseline."""
    g = torch.Generator().manual_seed(0)
    lengths = torch.tensor([5, 2, 4, 1])
    mask = torch.arange(5)[None, :] < lengths[:, None]
    rewards = torch.rand(4, 5, generator=g) * mask
    logits = torch.randn(4, 5, 2, generator=g, requires_grad=True)
    actions = torch.randint(0, 2, (4, 5), generator=g)
    baseline = torch.randn(4, 5, generator=g, requires_grad=True)
    gamma = 0.9
    G_ref = library_reward_to_go(rewards, mask, gamma)
    G = reward_to_go(rewards, mask, gamma)
    assert G.shape == (4, 5) and torch.allclose(G, G_ref, atol=1e-6), "reward_to_go() differs from the plain loop over each episode"
    for b in (None, baseline):
        ref = library_reinforce_loss(logits, actions, rewards, mask, gamma, b)
        mine = reinforce_loss(logits, actions, rewards, mask, gamma, b)
        what = "with the baseline" if b is not None else "with no baseline"
        assert mine.shape == () and torch.allclose(mine, ref, atol=1e-6), f"reinforce_loss() {what}: the value differs from torch.distributions.Categorical"
        g_mine, = torch.autograd.grad(mine, logits)
        g_ref, = torch.autograd.grad(ref, logits)
        assert torch.allclose(g_mine, g_ref, atol=1e-6), f"reinforce_loss() {what}: the gradient wrt the logits differs"
    reinforce_loss(logits, actions, rewards, mask, gamma, baseline).backward()
    assert baseline.grad is None or not baseline.grad.any(), "reinforce_loss(): gradient flowed into the baseline; it must be a constant"
    print("check: PASS")


if args.mode in ("download", "check"):
    sys.exit(print("NOTHING to fetch: CartPole is synthetic, simulated in numpy at run time") if args.mode == "download" else check())

if labkit.smoke():  # tiny runs, every step once; the library versions stand in, so smoke passes with the TODO open
    RUNS, EPISODES, VAR_POLICIES, VAR_BATCHES = 2, 20, 2, 4
    reward_to_go, reinforce_loss = library_reward_to_go, library_reinforce_loss

if args.mode in ("baseline", "smoke"):  # P1: no baseline
    t0 = labkit.clock()
    returns = many_runs(False)
    labkit.result("baseline.untrained_return", returns[:, :BATCH].mean(), unit="steps", runs=RUNS)  # the first batch of every run
    labkit.result("P1.last50_return", returns[:, -50:].mean(), unit="steps", runs=RUNS, episodes=EPISODES)
    labkit.result("baseline.run_sd", returns[:, -50:].mean(1).std(), unit="steps")
    labkit.result("baseline.seconds", labkit.clock() - t0, smoke_ok=True, unit="s", device="cpu")

if args.mode in ("change", "smoke"):  # P2: a learned value baseline; then the gradient variance at 8 untrained policies
    t0 = labkit.clock()
    returns = many_runs(True)
    last = returns[:, -50:].mean()
    labkit.result("P2.last50_return", last, unit="steps", runs=RUNS, episodes=EPISODES)
    labkit.result("change.run_sd", returns[:, -50:].mean(1).std(), unit="steps")
    p1 = None if labkit.smoke() else labkit.prior("P1.last50_return")
    if p1 is None and not labkit.smoke():
        print("NOTE run --baseline with this seed first to get P2.return_change", flush=True)
    else:
        labkit.result("P2.return_change", last - (p1 or 0.0), unit="steps")
    var_none, var_base = grad_variance()
    labkit.result("change.grad_var_none", var_none, policies=VAR_POLICIES)
    labkit.result("change.grad_var_baseline", var_base, policies=VAR_POLICIES)
    labkit.result("P2.grad_var_ratio", var_none / var_base, unit="x")
    labkit.result("change.seconds", labkit.clock() - t0, smoke_ok=True, unit="s", device="cpu")

if args.mode in ("break", "smoke"):  # P3: the value baseline, with the loss's sign flipped before backward()
    t0 = labkit.clock()
    returns = many_runs(True, flip_sign=True)
    untrained, last = returns[:, :BATCH].mean(), returns[:, -50:].mean()
    labkit.result("break.untrained_return", untrained, unit="steps", runs=RUNS)
    labkit.result("P3.last50_return", last, unit="steps", runs=RUNS, episodes=EPISODES)
    p2 = None if labkit.smoke() else labkit.prior("P2.last50_return")
    if last < 0.8 * untrained:  # the untrained bands first, then the bands around P2, exactly as the lab file's P3 lists them
        outcome = "below_untrained"
    elif last <= 1.25 * untrained:
        outcome = "near_untrained"
    elif p2 is None:
        outcome = None
    elif last > 1.1 * p2:
        outcome = "above_p2"
    elif last >= 0.9 * p2:
        outcome = "about_p2"
    else:
        outcome = "below_p2"
    if outcome is None and not labkit.smoke():
        print("NOTE run --change with this seed first to get P3.outcome", flush=True)
    else:
        labkit.result("P3.outcome", outcome or "smoke")
    labkit.result("break.seconds", labkit.clock() - t0, smoke_ok=True, unit="s", device="cpu")
