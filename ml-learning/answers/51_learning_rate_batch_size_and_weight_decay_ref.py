"""51. Learning rate, batch size and weight decay. A 4-layer character transformer on TinyShakespeare, AdamW on MPS.

The baseline sweeps 5 peak learning rates at batch 32 (warmup plus cosine), then runs WSD at the best one.
The change sweeps the same 5 rates at batch 128 with the same number of training tokens.
The break swaps AdamW's decoupled weight decay for an L2 penalty inside Adam, and drops the warmup at the top rate.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3), --check.
"""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it sets cache defaults
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

args = labkit.start(lab=51, device=labkit.pick_device(), extra_modes=("check",))
DEVICE = args.device
TEXT = labkit.DATA / "nanoGPT" / "data" / "shakespeare_char" / "input.txt"  # the file lab 39 uses
URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
CTX, WIDTH, LAYERS, HEADS = 64, 128, 4, 4  # context length, embedding width, transformer blocks, attention heads
TOKENS = 2_000_000  # training tokens per run, at every batch size (compute-matched)
LRS = (0.0005, 0.0015, 0.0045, 0.0135, 0.0405)  # the 5-point sweep: x 3 per step
BATCH, BIG_BATCH = 32, 128
WARMUP_FRAC, WSD_DECAY_FRAC, MIN_RATIO = 0.1, 0.2, 0.1
WEIGHT_DECAY, BETAS, CLIP = 0.1, (0.9, 0.95), 1.0
EVAL_WINDOWS = 512  # fixed, evenly spaced validation windows: every run is scored on the same characters


def download():
    labkit.fetch(URL, TEXT, size=1_115_394)


# --- CONCEPT start ---
def lr_at(step, total_steps, peak, warmup_steps, schedule="cosine", decay_steps=0, min_ratio=MIN_RATIO):
    """The learning rate at optimizer step `step` (0-based) of a run with `total_steps` steps.

    floor = min_ratio * peak. Both schedules warm up first: for step < warmup_steps, peak * (step + 1) / warmup_steps,
    so the last warmup step reaches peak.
    "cosine": then with j = step - warmup_steps and n = total_steps - warmup_steps - 1,
        floor + (peak - floor) * (1 + cos(pi * j / n)) / 2, which is peak at j = 0 and floor at the last step.
    "wsd" (warmup-stable-decay): peak until the last decay_steps steps, then a straight line from peak at the
        first of them to floor at the last: peak - (peak - floor) * j / (decay_steps - 1), j counted from 0.
    Needs warmup_steps >= 1, total_steps > warmup_steps + 1, and 2 <= decay_steps <= total_steps - warmup_steps for "wsd".
    """
    floor = min_ratio * peak
    if step < warmup_steps:
        return peak * (step + 1) / warmup_steps
    if schedule == "cosine":
        j, n = step - warmup_steps, total_steps - warmup_steps - 1
        return floor + (peak - floor) * (1 + math.cos(math.pi * j / n)) / 2
    j = step - (total_steps - decay_steps)
    return peak if j < 0 else peak - (peak - floor) * j / (decay_steps - 1)


# --- CONCEPT end ---

def library_lrs(total_steps, peak, warmup_steps, schedule="cosine", decay_steps=0, min_ratio=MIN_RATIO):
    """The same schedule from torch.optim.lr_scheduler (LinearLR, ConstantLR, CosineAnnealingLR, SequentialLR), one rate per step."""
    from torch.optim.lr_scheduler import ConstantLR, CosineAnnealingLR, LinearLR, SequentialLR
    opt = torch.optim.SGD([nn.Parameter(torch.zeros(1))], lr=peak)
    warm = LinearLR(opt, start_factor=1 / warmup_steps, end_factor=1.0, total_iters=warmup_steps - 1)
    if schedule == "cosine":
        sched = SequentialLR(opt, [warm, CosineAnnealingLR(opt, T_max=total_steps - warmup_steps - 1, eta_min=min_ratio * peak)],
                             milestones=[warmup_steps])
    else:
        stable = total_steps - warmup_steps - decay_steps
        sched = SequentialLR(opt, [warm, ConstantLR(opt, factor=1.0, total_iters=stable),
                                   LinearLR(opt, start_factor=1.0, end_factor=min_ratio, total_iters=decay_steps - 1)],
                             milestones=[warmup_steps, warmup_steps + stable])
    rates = []
    for _ in range(total_steps):
        rates.append(opt.param_groups[0]["lr"])
        opt.step()
        sched.step()
    return rates


def check():
    """Fixtures: lr_at() at every step must match torch's schedulers for cosine and WSD, on 6 shapes of run."""
    for total, warm, decay in ((20, 1, 2), (20, 4, 5), (37, 5, 7), (100, 10, 20), (250, 25, 50), (976, 97, 195)):
        for schedule in ("cosine", "wsd"):
            ref = library_lrs(total, 3e-3, warm, schedule, decay)
            mine = [lr_at(s, total, 3e-3, warm, schedule, decay) for s in range(total)]
            bad = [s for s, (a, b) in enumerate(zip(mine, ref)) if not math.isclose(a, b, rel_tol=1e-9)]
            assert len(mine) == total and not bad, f"{schedule}, {total} steps, warmup {warm}, decay {decay}: steps {bad[:5]} differ from torch"
    print("check: PASS")


class Block(nn.Module):
    """A pre-norm transformer block: causal self-attention, then a 4x GELU MLP, each with a residual."""

    def __init__(self):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(WIDTH), nn.LayerNorm(WIDTH)
        self.qkv, self.proj = nn.Linear(WIDTH, 3 * WIDTH, bias=False), nn.Linear(WIDTH, WIDTH, bias=False)
        self.fc, self.out = nn.Linear(WIDTH, 4 * WIDTH, bias=False), nn.Linear(4 * WIDTH, WIDTH, bias=False)

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, HEADS, C // HEADS).transpose(1, 2) for t in self.qkv(self.ln1(x)).split(C, dim=2))
        x = x + self.proj(F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(B, T, C))
        return x + self.out(F.gelu(self.fc(self.ln2(x))))


class CharGPT(nn.Module):
    """Token and position embeddings, LAYERS blocks, a final LayerNorm and a linear head, with PyTorch's default init."""

    def __init__(self, vocab):
        super().__init__()
        self.tok, self.pos = nn.Embedding(vocab, WIDTH), nn.Embedding(CTX, WIDTH)
        self.blocks = nn.Sequential(*[Block() for _ in range(LAYERS)])
        self.ln, self.head = nn.LayerNorm(WIDTH), nn.Linear(WIDTH, vocab, bias=False)

    def forward(self, idx):
        h = self.tok(idx) + self.pos(torch.arange(idx.shape[1], device=idx.device))
        return self.head(self.ln(self.blocks(h)))


def load_data():
    """nanoGPT's character split: the first 90% of the file trains, the last 10% validates."""
    if not TEXT.exists():
        sys.exit("TinyShakespeare not found: run this script with --download first")
    text = TEXT.read_text()
    chars = sorted(set(text))  # the 65-character vocabulary
    stoi = {c: i for i, c in enumerate(chars)}
    ids = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    n = int(0.9 * len(ids))
    return len(chars), ids[:n], ids[n:]


def train_run(peak, batch, seed, data, total_tokens=TOKENS, schedule="cosine", optimizer="adamw", warmup=True, lr_fn=None):
    """One run: returns the final validation loss in nats (inf if the loss stops being finite)."""
    vocab, train, val = data
    lr_fn = lr_fn or lr_at
    steps = total_tokens // (batch * CTX)
    warm = max(1, int(WARMUP_FRAC * steps)) if warmup else 1  # one warmup step is no warmup: step 0 runs at the peak
    torch.manual_seed(seed)
    model = CharGPT(vocab).to(DEVICE)
    matrices = [p for p in model.parameters() if p.dim() >= 2]  # nanoGPT decays every 2-D tensor, not gains or biases
    others = [p for p in model.parameters() if p.dim() < 2]
    groups = [{"params": matrices, "weight_decay": WEIGHT_DECAY}, {"params": others, "weight_decay": 0.0}]
    opt_cls = torch.optim.AdamW if optimizer == "adamw" else torch.optim.Adam  # Adam adds weight_decay * w to the gradient: L2
    opt = opt_cls(groups, lr=peak, betas=BETAS)
    rates = lr_fn(steps, peak, warm, schedule, int(WSD_DECAY_FRAC * steps)) if lr_fn is library_lrs else None
    windows = train.to(DEVICE).unfold(0, CTX + 1, 1)  # every training window of CTX + 1 characters, as a view
    gen = torch.Generator().manual_seed(seed)  # the batch draws: the same sequence for every rate at one seed and batch
    for step in range(steps):
        lr = rates[step] if rates else lr_fn(step, steps, peak, warm, schedule, int(WSD_DECAY_FRAC * steps))
        for g in opt.param_groups:
            g["lr"] = lr
        rows = windows[torch.randint(len(windows), (batch,), generator=gen).to(DEVICE)]
        loss = F.cross_entropy(model(rows[:, :-1]).flatten(0, 1), rows[:, 1:].flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
        opt.step()
    return evaluate(model, val)


@torch.no_grad()
def evaluate(model, val):
    """Mean cross-entropy over EVAL_WINDOWS evenly spaced validation windows of CTX characters."""
    model.eval()
    starts = torch.linspace(0, len(val) - CTX - 1, EVAL_WINDOWS).long()
    rows = torch.stack([val[s:s + CTX + 1] for s in starts.tolist()]).to(DEVICE)
    losses = [F.cross_entropy(model(r[:, :-1]).flatten(0, 1), r[:, 1:].flatten()).item() for r in rows.split(128)]
    loss = float(np.mean(losses))
    return loss if math.isfinite(loss) else float("inf")


def fitted_best(lrs, losses):
    """The vertex of a parabola in log10(lr) through the grid's best point and its two neighbours (the edge three at an edge)."""
    k = int(np.argmin(losses))
    k = min(max(k, 1), len(lrs) - 2)
    x, y = np.log10(lrs[k - 1:k + 2]), np.array(losses[k - 1:k + 2])
    if not np.all(np.isfinite(y)):
        return float(lrs[int(np.argmin(losses))]), True
    a, b, _ = np.polyfit(x, y, 2)
    if a <= 0:  # no bowl: fall back to the grid's best
        return float(lrs[int(np.argmin(losses))]), True
    vertex = -b / (2 * a)
    return float(10 ** vertex), not (x[0] <= vertex <= x[-1])


def sweep(batch, data, step_name, size):
    """Train once per rate in the grid at one batch size, print one RESULT line per rate, return the losses."""
    losses = []
    for lr in size["lrs"]:
        t0 = labkit.clock(DEVICE)
        loss = train_run(lr, batch, args.seed, data, size["tokens"], lr_fn=size["lr_fn"])
        sec = labkit.clock(DEVICE) - t0
        losses.append(loss)
        labkit.result(f"{step_name}.val_loss_lr_{lr:g}", loss, unit="nats", batch=batch)
        labkit.result(f"{step_name}.sec_lr_{lr:g}", sec, unit="s", device=DEVICE, batch=batch, n=1)
    return losses


if args.mode in ("download", "check"):
    sys.exit(download() if args.mode == "download" else check())
data = load_data()
size = (dict(lrs=LRS[1:3], tokens=40_000, lr_fn=library_lrs) if labkit.smoke()  # smoke: torch's schedulers stand in for the TODO
        else dict(lrs=LRS, tokens=TOKENS, lr_fn=lr_at))

if args.mode in ("baseline", "smoke"):  # P1: the 5-point sweep at batch 32, then WSD at the best rate
    losses = sweep(BATCH, data, "baseline", size)
    best = size["lrs"][int(np.argmin(losses))]
    fit, edge = fitted_best(size["lrs"], losses) if len(losses) >= 3 else (best, True)
    labkit.result("P1.best_lr", best, batch=BATCH)
    labkit.result("baseline.best_val_loss", min(losses), unit="nats")
    labkit.result("baseline.fitted_best_lr", fit, fit_outside_grid=edge)
    labkit.result("baseline.wsd_val_loss", train_run(best, BATCH, args.seed, data, size["tokens"], "wsd", lr_fn=size["lr_fn"]),
                  unit="nats", lr=best, decay_frac=WSD_DECAY_FRAC)

if args.mode in ("change", "smoke"):  # P2: 4x the batch, the same tokens, the same 5 rates
    losses = sweep(BIG_BATCH, data, "change", size)
    best = size["lrs"][int(np.argmin(losses))]
    fit, edge = fitted_best(size["lrs"], losses) if len(losses) >= 3 else (best, True)
    labkit.result("change.best_lr", best, batch=BIG_BATCH)
    labkit.result("change.best_val_loss", min(losses), unit="nats")
    labkit.result("change.fitted_best_lr", fit, fit_outside_grid=edge)
    base_fit, base_best = labkit.prior("baseline.fitted_best_lr"), labkit.prior("P1.best_lr")
    if labkit.smoke():
        base_fit, base_best = fit, best
    if base_fit is None:
        sys.exit(f"no baseline at seed {args.seed}: run python scripts/51_learning_rate_batch_size_and_weight_decay.py --baseline --seed {args.seed} first")
    labkit.result("P2.lr_factor", fit / base_fit, batch_ratio=BIG_BATCH // BATCH)
    labkit.result("change.grid_factor", best / base_best)

if args.mode in ("break", "smoke"):  # P3: Adam with an L2 penalty instead of AdamW, at the baseline's best rate
    best, top = (labkit.prior("P1.best_lr"), LRS[-1]) if not labkit.smoke() else (size["lrs"][0], size["lrs"][-1])
    if best is None:
        sys.exit(f"no baseline at seed {args.seed}: run python scripts/51_learning_rate_batch_size_and_weight_decay.py --baseline --seed {args.seed} first")
    adamw = train_run(best, BATCH, args.seed, data, size["tokens"], lr_fn=size["lr_fn"])
    l2 = train_run(best, BATCH, args.seed, data, size["tokens"], optimizer="adam", lr_fn=size["lr_fn"])
    gap = l2 - adamw
    labkit.result("break.adamw_val_loss", adamw, unit="nats", lr=best)
    labkit.result("break.l2_val_loss", l2, unit="nats", lr=best)
    labkit.result("P3.l2_minus_adamw", gap, unit="nats")
    pick = ("better" if gap < -0.02 else "within_0.02" if gap <= 0.02 else "worse_0.02_to_0.3" if gap <= 0.3 else "worse_over_0.3")
    labkit.result("P3.outcome", pick)
    no_warm = train_run(top, BATCH, args.seed, data, size["tokens"], warmup=False, lr_fn=size["lr_fn"])
    labkit.result("break.no_warmup_val_loss_top_lr", no_warm, unit="nats", lr=top)
    with_warm = labkit.prior(f"baseline.val_loss_lr_{top:g}") if not labkit.smoke() else no_warm
    if with_warm is not None:
        labkit.result("break.no_warmup_minus_warmup_top_lr", no_warm - with_warm, unit="nats")
