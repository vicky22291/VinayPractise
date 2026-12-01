"""Lab 46 rebuild: the closed-form forward process of a DDPM, q(x_t | x_0), written from memory.

Write both bodies (about 5 lines in all), then run: python rebuild/46_forward_noising.py
check() runs the one-step forward process in torch, x_t = sqrt(1 - beta_t) x_(t-1) + sqrt(beta_t) eps_t, t times,
and compares it with your one jump: exactly with the noise switched off, and by mean and covariance over
200,000 noisy samples. It never uses this lab's results.
"""
import math

import torch


def alpha_bar(betas):
    """The running product of (1 - beta): a tensor whose entry t - 1 is (1 - beta_1)(1 - beta_2)...(1 - beta_t).

    betas: a (T,) tensor of noise levels, step 1 first. Return a (T,) tensor of the same dtype.
    """
    return torch.cumprod(1 - betas, dim=0)


def q_sample(x0, t, betas, noise):
    """Jump from clean points straight to step t of the forward process, with no loop over steps.

    x0: (n, d) clean points. t: an int from 1 to T, or an (n,) long tensor with one step per row.
    noise: (n, d) standard normal draws. Return sqrt(alpha_bar_t) * x0 + sqrt(1 - alpha_bar_t) * noise,
    with alpha_bar_t from alpha_bar(betas) at index t - 1.
    """
    ab = alpha_bar(betas)[torch.as_tensor(t) - 1]
    if ab.dim() == 1:  # one step per row
        ab = ab[:, None]
    return ab.sqrt() * x0 + (1 - ab).sqrt() * noise


def iterate(x0, t, betas, g=None):
    """The reference: the one-step forward process, run t times (CS229 notes eq. 14.3). g=None switches the noise off."""
    x = x0
    for s in range(t):
        eps = torch.zeros_like(x) if g is None else torch.randn(x.shape, generator=g, dtype=x.dtype)
        x = (1 - betas[s]).sqrt() * x + betas[s].sqrt() * eps
    return x


def schedules(T=50):
    """Three noise schedules in float64: linear, cosine (Nichol and Dhariwal 2021) and random."""
    f = torch.cos((torch.arange(T + 1, dtype=torch.float64) / T + 0.008) / 1.008 * math.pi / 2) ** 2
    cosine = (1 - f[1:] / f[:-1]).clamp(max=0.999)
    rand = torch.rand(T, generator=torch.Generator().manual_seed(7), dtype=torch.float64) * 0.1
    return {"linear": torch.linspace(1e-3, 0.2, T, dtype=torch.float64), "cosine": cosine, "random": rand}


def check():
    g, n = torch.Generator().manual_seed(46), 200_000
    for name, betas in schedules().items():
        ab = alpha_bar(betas)
        assert ab.shape == betas.shape, f"{name}: alpha_bar shape {tuple(ab.shape)}, expected {tuple(betas.shape)}"
        x0 = torch.tensor([[1.5, -0.5]], dtype=torch.float64).repeat(n, 1)
        for t in (1, 10, 50):
            where = f"{name} schedule, t = {t}"
            exact = iterate(x0[:4], t, betas)  # noise off: the chain only shrinks x0
            mine = q_sample(x0[:4], t, betas, torch.zeros(4, 2, dtype=torch.float64))
            assert torch.allclose(mine, exact, rtol=1e-10, atol=1e-12), f"{where}: with zero noise, q_sample differs from the chain"
            chain = iterate(x0, t, betas, g)
            jump = q_sample(x0, t, betas, torch.randn(n, 2, generator=g, dtype=torch.float64))
            se = math.sqrt(2 / n)  # the standard error scale of a mean or variance difference, for variances up to 1
            gap = (chain.mean(0) - jump.mean(0)).abs().max().item()
            assert gap < 6 * se, f"{where}: the means of the chain and the jump differ by {gap:.4f}"
            cov_chain, cov_jump = torch.cov(chain.T), torch.cov(jump.T)
            gap = (cov_chain - cov_jump).abs().max().item()
            assert gap < 6 * se * max(cov_chain.diagonal().max().item(), 0.05), f"{where}: the covariances differ by {gap:.4f}"
        rows = torch.tensor([1, 5, 20, 50] * 2)  # a different step for each row
        mine = q_sample(x0[:8], rows, betas, torch.zeros(8, 2, dtype=torch.float64))
        exact = torch.cat([iterate(x0[k:k + 1], int(rows[k]), betas) for k in range(8)])
        assert torch.allclose(mine, exact, rtol=1e-10, atol=1e-12), f"{name}: q_sample with one step per row differs from the chain"
    print("check: PASS")


if __name__ == "__main__":
    check()
