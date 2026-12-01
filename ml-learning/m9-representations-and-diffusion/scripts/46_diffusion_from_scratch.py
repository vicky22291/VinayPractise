"""46. Diffusion from scratch. A DDPM (denoising diffusion probabilistic model) learns 8 synthetic Gaussians on a ring:
noise the points with a fixed schedule, train a small MLP (multi-layer perceptron) to predict the noise, then sample by
running the chain backwards.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it seeds their generators
import torch
import torch.nn.functional as F
from torch import nn

args = labkit.start(lab=46, device="cpu")
torch.set_num_threads(4)
T, BETA_MIN, BETA_MAX = 100, 1e-3, 0.2  # Ho et al. 2020 used 1e-4 to 0.02 over T = 1,000; the same schedule rescaled to T = 100
RADIUS, MODE_STD, N_MODES = 2.0, 0.1, 8  # the synthetic data: 8 Gaussians, std 0.1, centred on a circle of radius 2
NEAR = 3 * MODE_STD  # a sample is "near a mode" within 0.3 of its centre
HIT = 0.01  # a mode counts as hit when at least 1% of the samples land near it
STEPS, BATCH, LR, WIDTH = 10_000, 512, 1e-3, 128  # Adam, fresh synthetic points every step
N_SAMPLES, N_MMD = 5000, 2000  # samples scored per sampler; points per side in the MMD
SLIP = 1000  # --break: every beta divided by this
CENTRES = torch.tensor([[RADIUS * math.cos(2 * math.pi * k / N_MODES), RADIUS * math.sin(2 * math.pi * k / N_MODES)]
                        for k in range(N_MODES)])
if labkit.smoke():  # tiny run, every step once, the same code path
    STEPS, N_SAMPLES, N_MMD = 200, 500, 200


def gen(k):
    """A generator for one job (training data, or one sampler), so each mode draws the same numbers for it."""
    return torch.Generator().manual_seed(1000 * args.seed + k)


def ring(n, g):
    """n synthetic points: pick one of the 8 centres uniformly, add N(0, MODE_STD^2) noise in each coordinate."""
    k = torch.randint(0, N_MODES, (n,), generator=g)
    return CENTRES[k] + MODE_STD * torch.randn(n, 2, generator=g)


def schedule(beta_min=BETA_MIN, beta_max=BETA_MAX):
    """The forward process: betas rise linearly over the T steps; alpha_bar[t - 1] is the product of (1 - beta) up to t."""
    betas = torch.linspace(beta_min, beta_max, T, dtype=torch.float64)
    alpha_bar = torch.cumprod(1 - betas, 0)  # Q: with BETA_MIN 1e-3 and BETA_MAX 0.2 over T = 100, about what is alpha_bar_T? Use log(1 - b) ≈ -b.
    return betas.float(), alpha_bar.float()


class Denoiser(nn.Module):
    """eps_theta(x_t, t): the noisy point plus a sinusoidal embedding of t, three hidden layers of 128, the predicted noise."""

    def __init__(self):
        super().__init__()
        self.register_buffer("freqs", torch.exp(-math.log(1000.0) * torch.arange(8) / 8))  # periods from 1 to about 1,000 steps
        self.net = nn.Sequential(nn.Linear(2 + 16, WIDTH), nn.SiLU(), nn.Linear(WIDTH, WIDTH), nn.SiLU(),
                                 nn.Linear(WIDTH, WIDTH), nn.SiLU(), nn.Linear(WIDTH, 2))

    def forward(self, x, t):
        angle = t.float()[:, None] * self.freqs[None]
        return self.net(torch.cat([x, angle.sin(), angle.cos()], dim=1))


def train(alpha_bar):
    """Ho et al.'s Algorithm 1: a clean point, a random step t, fresh noise, one jump to x_t, regress the noise."""
    torch.manual_seed(args.seed)
    net = Denoiser()
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    g, losses = gen(0), []
    for _ in range(STEPS):
        x0 = ring(BATCH, g)
        t = torch.randint(1, T + 1, (BATCH,), generator=g)  # t = 1 .. T, uniform
        eps = torch.randn(BATCH, 2, generator=g)
        ab = alpha_bar[t - 1][:, None]
        xt = ab.sqrt() * x0 + (1 - ab).sqrt() * eps  # the closed form of q(x_t | x_0): no loop over steps
        loss = F.mse_loss(net(xt, t), eps)  # Q: what does the net output, and what would this loss be if it always output zeros?
        opt.zero_grad()
        loss.backward()
        opt.step()
        losses.append(loss.item())
    return net, sum(losses[-500:]) / len(losses[-500:])


@torch.no_grad()
def sample(net, alpha_bar, steps, g, n=N_SAMPLES):
    """Ancestral sampling from x_T ~ N(0, I) over `steps` evenly spaced steps from T down to 0 (all T when steps == T).

    With fewer steps, each jump from t to the next kept step t' uses the beta that keeps alpha_bar at the kept steps
    unchanged (the respacing of Nichol and Dhariwal 2021). The posterior variance is beta_tilde, as in the CS229 notes.
    """
    x = torch.randn(n, 2, generator=g)
    ts = torch.linspace(T, 0, steps + 1).round().long().tolist()  # for example 100, 90, ..., 10, 0 when steps == 10
    for t, t_next in zip(ts[:-1], ts[1:]):
        ab, ab_next = alpha_bar[t - 1], (alpha_bar[t_next - 1] if t_next > 0 else torch.tensor(1.0))
        b = 1 - ab / ab_next  # Q: why recompute b from alpha_bar here, instead of reusing the schedule's own beta for step t?
        eps = net(x, torch.full((n,), t))
        mean = (x - b / (1 - ab).sqrt() * eps) / (1 - b).sqrt()  # notes eq. 14.23
        if t_next > 0:
            x = mean + ((1 - ab_next) / (1 - ab) * b).sqrt() * torch.randn(n, 2, generator=g)
        else:
            x = mean  # the last step adds no noise
    return x


@torch.no_grad()
def sample_ddim(net, alpha_bar, steps, g, n=N_SAMPLES):
    """DDIM (denoising diffusion implicit models, Song et al. 2021) with eta 0: the same net, no noise after the start."""
    x = torch.randn(n, 2, generator=g)
    ts = torch.linspace(T, 0, steps + 1).round().long().tolist()
    for t, t_next in zip(ts[:-1], ts[1:]):
        ab, ab_next = alpha_bar[t - 1], (alpha_bar[t_next - 1] if t_next > 0 else torch.tensor(1.0))
        eps = net(x, torch.full((n,), t))
        x0 = (x - (1 - ab).sqrt() * eps) / ab.sqrt()  # the net's guess of the clean point
        x = ab_next.sqrt() * x0 + (1 - ab_next).sqrt() * eps
    return x


def score(x):
    """Share of samples within NEAR of a centre, modes hit (out of 8), and the std of the near samples around their centre."""
    dist, which = torch.cdist(x, CENTRES).min(dim=1)
    near = dist < NEAR
    per_mode = torch.bincount(which[near], minlength=N_MODES)
    std = (dist[near] ** 2).mean().div(2).sqrt().item() if near.any() else float("nan")  # per coordinate
    return near.float().mean().item(), int((per_mode >= HIT * len(x)).sum()), std


def mmd(x, y, bandwidths=(0.05, 0.2, 1.0)):
    """Unbiased estimate of the squared MMD (maximum mean discrepancy) with a sum of Gaussian kernels.

    The population value is 0 exactly when the two distributions match. This estimate leaves out each point's kernel
    with itself (the diagonals), so for two samples of one distribution it scatters around 0 and can dip below it.
    """
    off_x, off_y = ~torch.eye(len(x), dtype=torch.bool), ~torch.eye(len(y), dtype=torch.bool)
    d_xx, d_yy, d_xy = torch.cdist(x, x) ** 2, torch.cdist(y, y) ** 2, torch.cdist(x, y) ** 2
    return sum((torch.exp(-d_xx / (2 * h * h))[off_x].mean() + torch.exp(-d_yy / (2 * h * h))[off_y].mean()
                - 2 * torch.exp(-d_xy / (2 * h * h)).mean()).item() for h in bandwidths)


def report(prefix, x, step=None):
    """RESULT lines for one sampler's points. step names the predicted line, for example 'P1.near_frac'."""
    near, hit, std = score(x)
    labkit.result(step or f"{prefix}.near_frac", near, unit="fraction", n=len(x))
    labkit.result(f"{prefix}.modes_hit", hit, of=N_MODES)
    labkit.result(f"{prefix}.within_mode_std", std)
    labkit.result(f"{prefix}.mmd", mmd(x[:N_MMD], ring(N_MMD, gen(99))))
    return near


if args.mode == "download":
    sys.exit(print("NOTHING to fetch: the 8-Gaussian ring is synthetic, drawn at run time"))

if args.mode in ("baseline", "smoke"):  # P1: train on the standard schedule, sample with all T steps
    betas, alpha_bar = schedule()
    t0 = labkit.clock()
    net, final_loss = train(alpha_bar)
    labkit.result("baseline.alpha_bar_T", alpha_bar[-1].item())
    labkit.result("baseline.params", sum(p.numel() for p in net.parameters()))
    labkit.result("baseline.final_loss", final_loss, unit="mse", last=500)
    labkit.result("baseline.train_seconds", labkit.clock() - t0, smoke_ok=True, unit="s", steps=STEPS)
    report("baseline", sample(net, alpha_bar, T, gen(1)), step="P1.near_frac")
    true = ring(N_SAMPLES, gen(2))  # fresh data scored the same way: a reference draw from the target distribution
    labkit.result("baseline.true_near_frac", score(true)[0], unit="fraction")
    labkit.result("baseline.true_within_mode_std", score(true)[2])
    labkit.result("baseline.true_mmd", mmd(true[:N_MMD], ring(N_MMD, gen(99))))

if args.mode in ("change", "smoke"):  # P2: the same trained net, 10 sampling steps instead of 100
    betas, alpha_bar = schedule()
    net, _ = train(alpha_bar)  # the same seed and data as --baseline, so the same weights
    near = report("change", sample(net, alpha_bar, 10, gen(1)), step="P2.near_frac_10_steps")
    p1 = labkit.prior("P1.near_frac")
    if p1 is None and not labkit.smoke():
        print("NOTE run --baseline with this seed first to get P2.change_points", flush=True)
    else:
        labkit.result("P2.change_points", 100 * (near - (p1 or near)), unit="points")
    for steps in (50, 20, 5):  # record only: the rest of the curve
        labkit.result(f"change.near_frac_{steps}_steps", score(sample(net, alpha_bar, steps, gen(1)))[0], unit="fraction")
    labkit.result("change.ddim_near_frac_10_steps", score(sample_ddim(net, alpha_bar, 10, gen(1)))[0], unit="fraction")

if args.mode in ("break", "smoke"):  # P3: every beta 1,000x too small, then sample from pure N(0, I) anyway
    noise = score(torch.randn(N_SAMPLES, 2, generator=gen(3)))[0]  # pure noise scored the same way: the pure-noise level
    labkit.result("break.noise_near_frac", noise, unit="fraction")
    betas, alpha_bar = schedule(BETA_MIN / SLIP, BETA_MAX / SLIP)
    net, final_loss = train(alpha_bar)
    labkit.result("break.alpha_bar_T", alpha_bar[-1].item())
    labkit.result("break.final_loss", final_loss, unit="mse", last=500)
    x = sample(net, alpha_bar, T, gen(1))
    near = report("break", x, step="P3.near_frac")
    labkit.result("break.mean_radius", x.norm(dim=1).mean().item())
    p1 = labkit.prior("P1.near_frac") if not labkit.smoke() else near
    if p1 is None:
        print("NOTE run --baseline with this seed first to get P3.outcome", flush=True)
    else:  # the four choices of P3, from P3.near_frac
        if near >= p1 - 0.10:
            outcome = "close_to_p1"  # no more than 10 points below P1 (or above it)
        elif near >= 0.5:
            outcome = "below_p1"  # more than 10 points below P1, but half or more of the samples near a mode
        elif near >= 1.5 * noise:
            outcome = "most_miss"  # under half near a mode, but at least 1.5 x the pure-noise level
        else:
            outcome = "like_noise"  # under 1.5 x the pure-noise level
        labkit.result("P3.outcome", outcome)
    betas, alpha_bar = schedule(BETA_MIN / 100, BETA_MAX / 100)  # record only: betas 100x too small
    net, _ = train(alpha_bar)
    labkit.result("break.div100_alpha_bar_T", alpha_bar[-1].item())
    near, hit, _ = score(sample(net, alpha_bar, T, gen(1)))
    labkit.result("break.div100_near_frac", near, unit="fraction")
    labkit.result("break.div100_modes_hit", hit, of=N_MODES)
