"""52. Sharpness, the edge of stability and weight averaging. Track the largest Hessian eigenvalue during full-batch
gradient descent, then average the weights of two nets two ways.

Starter (level S): download(), load_data() and report() are given. The lab file says what you write first.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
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


args = labkit.start(lab=52, device="cpu")
if args.mode == "download":
    download()
elif args.mode == "smoke":  # smoke checks the plumbing only: a linear least-squares stand-in, whose Hessian is known
    data = load_data(smoke=True)
    x, y = data["train"]
    xb = torch.cat([x, torch.ones(len(x), 1)], dim=1)  # inputs plus a bias column
    top = torch.linalg.eigvalsh(xb.T @ xb / len(x))[-1].item()  # the squared error's Hessian is this, once per output
    w = torch.linalg.lstsq(xb, F.one_hot(y, 10).float()).solution
    xt = torch.cat([data["test"][0], torch.ones(len(data["test"][0]), 1)], dim=1)
    acc = 100 * ((xt @ w).argmax(1) == data["test"][1]).float().mean().item()
    loss = 0.5 * ((xb @ w - F.one_hot(y, 10).float()) ** 2).sum(1).mean().item()
    for mode, lr in (("baseline", LR), ("change", 2 * LR)):
        report(mode, dict(lr=lr, sharpness_by_step=[top] * 3, train_loss=loss, test_acc=acc, max_train_loss=loss))
    report("break", dict(acc_a=acc, acc_b=acc, acc_avg_seeds=acc, acc_ens_seeds=acc, acc_ft1=acc, acc_ft2=acc,
                         acc_avg_ft=acc, acc_ens_ft=acc, barrier_seeds=0.0, barrier_ft=0.0))
else:
    raise NotImplementedError("write the harness: see the lab file")
