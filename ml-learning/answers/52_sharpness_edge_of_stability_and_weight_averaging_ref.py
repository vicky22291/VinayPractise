"""52. Sharpness, the edge of stability and weight averaging. Reference for the level S lab.

A 2-hidden-layer tanh MLP on 2,000 Fashion-MNIST images, trained by full-batch gradient descent on the squared
error. Sharpness, the largest eigenvalue of the training loss's Hessian, is tracked by power iteration on
Hessian-vector products. The break averages the weights of two nets two ways.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
Run from the module folder: python ../answers/52_sharpness_edge_of_stability_and_weight_averaging_ref.py --baseline
"""
import copy
import io
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it sets cache defaults
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

ROOT = labkit.DATA / "fashion_mnist"  # shared with labs 36 and 50
HF = "https://huggingface.co/datasets/zalando-datasets/fashion_mnist/resolve/main/fashion_mnist/"
PARQUET = [("train-00000-of-00001.parquet", 30_931_277), ("test-00000-of-00001.parquet", 5_175_617)]
N_TRAIN, N_FT, N_TEST = 2000, 2000, 2000  # training rows; rows per fine-tune set (2); test rows
LR, STEPS, FT_STEPS = 0.05, 2000, 500  # the baseline's step size and steps; the fine-tunes' steps
SHARP_EVERY, SHARP_ITERS, FINAL_K = 100, 20, 5  # sharpness every 100 steps, 20 power steps each; final = mean of the last 5
NEAR_ENDPOINTS, NEAR_CHANCE = 3.0, 20.0  # pick bins for P3, in accuracy points
torch.set_num_threads(4)


def download():
    for name, size in PARQUET:
        labkit.fetch(HF + name, ROOT / name, size=size)


def load_data(smoke=False):
    """Fashion-MNIST as standardized (n, 784) float tensors: the training rows, two fine-tune sets, the test rows.

    Training rows 0 to 1,999 train every net. Rows 2,000 to 3,999 and 4,000 to 5,999 are the two fine-tune sets
    (break only). Test rows 0 to 1,999 score accuracy. One mean and one std, from the 2,000 training images, scale all.
    """
    if not all((ROOT / name).exists() for name, _ in PARQUET):
        sys.exit("Fashion-MNIST not found: run this script with --download first")
    import pandas as pd
    from PIL import Image
    n_tr, n_ft, n_te = (200, 200, 200) if smoke else (N_TRAIN, N_FT, N_TEST)
    split = []
    for (name, _), n in zip(PARQUET, (n_tr + 2 * n_ft, n_te)):
        df = pd.read_parquet(ROOT / name)[:n]
        im = np.stack([np.array(Image.open(io.BytesIO(b["bytes"]))) for b in df["image"]])
        split.append((torch.from_numpy(im.reshape(n, 784) / np.float32(255)), torch.from_numpy(df["label"].to_numpy().astype(np.int64))))
    (x, y), (x_test, y_test) = split
    mean, std = x[:n_tr].mean(), x[:n_tr].std()
    x, x_test = (x - mean) / std, (x_test - mean) / std
    return dict(train=(x[:n_tr], y[:n_tr]), ft1=(x[n_tr:n_tr + n_ft], y[n_tr:n_tr + n_ft]),
                ft2=(x[n_tr + n_ft:], y[n_tr + n_ft:]), test=(x_test, y_test))


def bin_of(acc_avg, acc_ends):
    """P3's pick: where the averaged net's test accuracy lands."""
    if acc_avg >= np.mean(acc_ends) - NEAR_ENDPOINTS:
        return "near_endpoints"
    return "near_chance" if acc_avg < NEAR_CHANCE else "between"


def report(mode, v):
    """Print one mode's RESULT lines from a dict v (keys in the lab file's RESULT contract)."""
    if mode in ("baseline", "change"):
        lr, by_step = v["lr"], v["sharpness_by_step"]
        final = float(np.mean(by_step[-FINAL_K:]))
        labkit.result(f"{mode}.sharpness_by_step", ",".join(f"{s:.2f}" for s in by_step), every=SHARP_EVERY, lr=lr)
        labkit.result(f"{mode}.sharpness_step0", by_step[0])
        labkit.result(f"{mode}.sharpness_min", min(by_step))
        labkit.result(f"{mode}.sharpness_final", final, last=FINAL_K)
        labkit.result(f"{mode}.two_over_lr", 2 / lr)
        if mode == "baseline":
            labkit.result("P1.sharpness_x_lr", final * lr, lr=lr)
        else:
            labkit.result("change.sharpness_x_lr", final * lr, lr=lr)
            base = labkit.prior("baseline.sharpness_final") if not labkit.smoke() else final
            if base is not None:
                labkit.result("P2.sharpness_ratio", final / base)
        labkit.result(f"{mode}.train_loss", v["train_loss"], unit="mse")
        labkit.result(f"{mode}.test_acc", v["test_acc"], unit="percent")
        labkit.result(f"{mode}.max_train_loss", v["max_train_loss"], unit="mse")
        return
    labkit.result("P3.avg_seeds", bin_of(v["acc_avg_seeds"], (v["acc_a"], v["acc_b"])))
    labkit.result("P3.avg_finetunes", bin_of(v["acc_avg_ft"], (v["acc_ft1"], v["acc_ft2"])))
    for key, unit in (("acc_a", "percent"), ("acc_b", "percent"), ("acc_avg_seeds", "percent"), ("acc_ens_seeds", "percent"),
                      ("acc_ft1", "percent"), ("acc_ft2", "percent"), ("acc_avg_ft", "percent"), ("acc_ens_ft", "percent"),
                      ("barrier_seeds", "mse"), ("barrier_ft", "mse")):
        labkit.result(f"break.{key}", v[key], unit=unit)


# --- the learner writes this from the lab file's formula ---
def sharpness(loss_fn, params, iters=SHARP_ITERS, v=None, gen=None):
    """The largest (most positive) Hessian eigenvalue of loss_fn() w.r.t. params, by power iteration on Hessian-vector products.

    Power iteration finds the eigenvalue of largest size. If its estimate is negative, the same iteration runs on
    H + c I with c = |estimate|, from a fresh draw, and c is subtracted. v: a list of tensors shaped like params to
    start from (warm start), else a draw from torch.randn with gen. Returns (eigenvalue, unit vector as a list of tensors).
    """
    grads = torch.autograd.grad(loss_fn(), params, create_graph=True)

    def power(v, shift):
        norm = torch.sqrt(sum((t * t).sum() for t in v))
        v = [t / norm for t in v]
        lam = 0.0
        for _ in range(iters):
            hv = torch.autograd.grad(grads, params, grad_outputs=v, retain_graph=True)  # H v, by the double-backward trick
            hv = [h + shift * t for h, t in zip(hv, v)]  # (H + shift I) v
            lam = sum((a * b).sum() for a, b in zip(hv, v)).item()  # the Rayleigh quotient, with |v| = 1
            norm = torch.sqrt(sum((t * t).sum() for t in hv))
            v = [t / norm for t in hv]
        return lam, v

    lam, v = power(v if v is not None else [torch.randn(p.shape, generator=gen) for p in params], 0.0)
    if lam < 0:  # the largest in size is negative: shift it to 0 and look again
        shift = -lam
        lam, v = power([torch.randn(p.shape, generator=gen) for p in params], shift)
        lam -= shift
    return lam, [t.detach() for t in v]


# --- the harness (the AI writes this from the learner's spec) ---
def make_net(seed):
    torch.manual_seed(seed)  # PyTorch's default nn.Linear init, drawn after this seed
    return nn.Sequential(nn.Linear(784, 100), nn.Tanh(), nn.Linear(100, 100), nn.Tanh(), nn.Linear(100, 10))


def mse(net, x, y):
    """Squared error: half the sum over the 10 outputs of (output - one-hot target)^2, averaged over the rows."""
    return 0.5 * ((net(x) - F.one_hot(y, 10).float()) ** 2).sum(1).mean()


@torch.no_grad()
def accuracy(net, data):
    x, y = data["test"]
    return 100 * (net(x).argmax(1) == y).float().mean().item()


def train(net, x, y, lr, steps, track=False, seed=0, every=SHARP_EVERY):
    """Full-batch gradient descent. With track, sharpness at step 0 and every `every` steps, warm-started."""
    params = list(net.parameters())
    by_step, losses, v, gen = [], [], None, torch.Generator().manual_seed(seed)
    for step in range(steps + 1):
        if track and step % every == 0:
            lam, v = sharpness(lambda: mse(net, x, y), params, v=v, gen=gen)
            by_step.append(lam)
        if step == steps:
            break
        loss = mse(net, x, y)
        grads = torch.autograd.grad(loss, params)
        with torch.no_grad():
            for p, g in zip(params, grads):
                p -= lr * g
        losses.append(loss.item())
    return by_step, losses


def tracked_run(lr, data, steps, every):
    x, y = data["train"]
    net = make_net(args.seed)
    by_step, losses = train(net, x, y, lr, steps, track=True, seed=args.seed, every=every)
    return dict(lr=lr, sharpness_by_step=by_step, train_loss=mse(net, x, y).item(), test_acc=accuracy(net, data),
                max_train_loss=max(losses))


def averaged(a, b):
    """A net whose every weight is the mean of a's and b's."""
    c = copy.deepcopy(a)
    with torch.no_grad():
        for pc, pa, pb in zip(c.parameters(), a.parameters(), b.parameters()):
            pc.copy_((pa + pb) / 2)
    return c


@torch.no_grad()
def ensemble_acc(a, b, data):
    x, y = data["test"]
    return 100 * (((a(x) + b(x)) / 2).argmax(1) == y).float().mean().item()


def break_run(data, steps, ft_steps):
    x, y = data["train"]
    a, b = make_net(args.seed), make_net(args.seed + 1)  # two seeds, the same data and recipe
    train(a, x, y, LR, steps)
    train(b, x, y, LR, steps)
    ft1, ft2 = copy.deepcopy(a), copy.deepcopy(a)  # two fine-tunes of net a, each on its own new images
    train(ft1, *data["ft1"], LR, ft_steps)
    train(ft2, *data["ft2"], LR, ft_steps)
    avg_ab, avg_ft = averaged(a, b), averaged(ft1, ft2)
    with torch.no_grad():
        barrier_ab = mse(avg_ab, x, y).item() - (mse(a, x, y).item() + mse(b, x, y).item()) / 2
        x1 = torch.cat([data["ft1"][0], data["ft2"][0]])
        y1 = torch.cat([data["ft1"][1], data["ft2"][1]])
        barrier_ft = mse(avg_ft, x1, y1).item() - (mse(ft1, x1, y1).item() + mse(ft2, x1, y1).item()) / 2
    return dict(acc_a=accuracy(a, data), acc_b=accuracy(b, data), acc_avg_seeds=accuracy(avg_ab, data),
                acc_ens_seeds=ensemble_acc(a, b, data), acc_ft1=accuracy(ft1, data), acc_ft2=accuracy(ft2, data),
                acc_avg_ft=accuracy(avg_ft, data), acc_ens_ft=ensemble_acc(ft1, ft2, data),
                barrier_seeds=barrier_ab, barrier_ft=barrier_ft)


args = labkit.start(lab=52, device="cpu")
if args.mode == "download":
    sys.exit(download())
data = load_data(smoke=labkit.smoke())
steps, ft_steps, every = (20, 5, 5) if labkit.smoke() else (STEPS, FT_STEPS, SHARP_EVERY)
if args.mode in ("baseline", "smoke"):  # P1: sharpness at LR
    report("baseline", tracked_run(LR, data, steps, every))
if args.mode in ("change", "smoke"):  # P2: the same run at twice the step size
    report("change", tracked_run(2 * LR, data, steps, every))
if args.mode in ("break", "smoke"):  # P3: average two seeds, then two fine-tunes of one parent
    report("break", break_run(data, steps, ft_steps))
