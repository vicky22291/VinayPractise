"""Lab 48 rebuild: the REINFORCE loss with reward-to-go and an optional baseline, written from memory.

Write the body of reinforce_loss() (about 8 lines), then run: python rebuild/48_reinforce_loss.py
check() compares with torch.distributions.Categorical, a discount matrix and torch autograd, never with the lab's results.
"""
import torch
import torch.nn.functional as F


def reinforce_loss(logits, actions, rewards, mask, gamma, baseline=None):
    """The REINFORCE surrogate loss for n episodes padded to T steps.

    logits (n, T, k): action scores at every step. actions (n, T): the actions taken (ints).
    rewards (n, T): the reward after each step. mask (n, T): True on the steps each episode took.
    baseline: None, or (n, T) values b(s_t), a constant: no gradient may flow into it.
    First the reward-to-go, within each episode: G[i, t] = sum over j >= t of gamma^(j - t) * rewards[i, j].
    Then the advantage A = G - baseline (A = G with no baseline), and return the scalar
        -(1 / N) * sum over the masked steps of log pi(a_t | s_t) * A_t,
    with N the number of masked steps.
    """
    G = torch.zeros_like(rewards)
    running = torch.zeros(rewards.shape[0])
    for t in reversed(range(rewards.shape[1])):
        running = (rewards[:, t] + gamma * running) * mask[:, t]
        G[:, t] = running
    advantage = G if baseline is None else G - baseline.detach()
    logp = F.log_softmax(logits, dim=-1).gather(-1, actions.unsqueeze(-1)).squeeze(-1)
    return -(logp * advantage * mask).sum() / mask.sum()


def fixture(seed, n=6, T=9, k=3):
    g = torch.Generator().manual_seed(seed)
    lengths = torch.randint(1, T + 1, (n,), generator=g)
    lengths[0] = T  # one episode fills the whole width
    mask = torch.arange(T)[None, :] < lengths[:, None]
    rewards = torch.randn(n, T, generator=g) * mask
    logits = torch.randn(n, T, k, generator=g, requires_grad=True)
    actions = torch.randint(0, k, (n, T), generator=g)
    baseline = torch.randn(n, T, generator=g, requires_grad=True)
    return logits, actions, rewards, mask, baseline


def check():
    for seed, gamma in ((0, 0.9), (1, 0.99), (2, 1.0), (3, 0.5)):
        logits, actions, rewards, mask, baseline = fixture(seed)
        T = rewards.shape[1]
        j, t = torch.arange(T)[None, :], torch.arange(T)[:, None]
        discount = torch.where(j >= t, gamma ** (j - t).clamp(min=0).double(), torch.zeros((), dtype=torch.float64)).float()
        G = rewards @ discount.T * mask  # G[i, t] = sum over j of discount[t, j] * rewards[i, j]
        logp = torch.distributions.Categorical(logits=logits).log_prob(actions)
        for b in (None, baseline):
            what = f"gamma {gamma}, " + ("with a baseline" if b is not None else "no baseline")
            adv = G - (0 if b is None else b.detach())
            ref = -(logp * adv)[mask].mean()
            mine = reinforce_loss(logits, actions, rewards, mask, gamma, b)
            assert torch.is_tensor(mine) and mine.shape == (), f"{what}: return one scalar tensor"
            assert torch.allclose(mine, ref, atol=1e-5), f"{what}: loss {mine.item():.6f} vs torch.distributions {ref.item():.6f}"
            g_mine, = torch.autograd.grad(mine, logits)
            probs = torch.softmax(logits, dim=-1).detach()  # d log softmax(z)[a] / dz = onehot(a) - softmax(z)
            g_formula = -(F.one_hot(actions, logits.shape[-1]) - probs) * (adv * mask / mask.sum())[..., None]
            assert torch.allclose(g_mine, g_formula, atol=1e-5), f"{what}: the gradient wrt the logits differs from -(onehot - softmax) * A / N"
        reinforce_loss(logits, actions, rewards, mask, gamma, baseline).backward()
        assert baseline.grad is None or not baseline.grad.any(), f"gamma {gamma}: gradient flowed into the baseline"
    print("check: PASS")


if __name__ == "__main__":
    check()
