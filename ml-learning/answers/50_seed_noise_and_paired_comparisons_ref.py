"""50. Seed noise and paired comparisons. Reference for the level B lab (the learner starts the script from the spec).

A small MLP on 10,000 Fashion-MNIST images, trained hundreds of times. The baseline measures the
run-to-run spread at one config. The change compares a small real change paired (same weights and
batch order for both arms) and unpaired (independent seeds). The break decides a tiny change from one
run of each arm, 100 times, and counts the verdicts that disagree with a truth set on held-out seeds.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
Run from the module folder: python ../answers/50_seed_noise_and_paired_comparisons_ref.py --baseline
"""
import io
import statistics
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it sets cache defaults
import numpy as np
import torch
import torch.nn.functional as F
from scipy import stats

args = labkit.start(lab=50, device="cpu")
torch.set_num_threads(1)  # the model is tiny: one thread is fastest, and every run is the same on any Mac
ROOT = labkit.DATA / "fashion_mnist"  # shared with lab 36
HF = "https://huggingface.co/datasets/zalando-datasets/fashion_mnist/resolve/main/fashion_mnist/"
PARQUET = [("train-00000-of-00001.parquet", 30_931_277), ("test-00000-of-00001.parquet", 5_175_617)]
N_TRAIN, WIDTH, BATCH, EPOCHS = 10_000, 128, 64, 2
LR_A, LR_B, LR_C = 0.05, 0.0625, 0.0525  # A: the config; B: x 1.25, the small change; C: x 1.05, the tiny change
N_SEEDS, N_PAIRS, N_COMPARE = 8, 48, 100  # baseline seeds, change pairs, break comparisons
UNPAIRED, BREAK_A, BREAK_C, BREAK_AA, HELD_OUT = 100, 200, 400, 600, 800  # seed offsets: each set of runs has its own seeds


def download():
    for name, size in PARQUET:
        labkit.fetch(HF + name, ROOT / name, size=size)


def load_data(n_train, n_test):
    """The first n_train training rows and n_test test rows: x is (n, 784), standardized with the training mean and std."""
    if not all((ROOT / name).exists() for name, _ in PARQUET):
        sys.exit("Fashion-MNIST not found: run this script with --download first")
    import pandas as pd
    from PIL import Image
    out = []
    for (name, _), n in zip(PARQUET, (n_train, n_test)):
        df = pd.read_parquet(ROOT / name)[:n]
        im = np.stack([np.array(Image.open(io.BytesIO(b["bytes"]))) for b in df["image"]])
        out.append((torch.from_numpy(im.reshape(n, 784) / np.float32(255)), torch.from_numpy(df["label"].to_numpy().astype(np.int64))))
    (x, y), (x_test, y_test) = out
    return (x - x.mean()) / x.std(), y, (x_test - x.mean()) / x.std(), y_test


def train_once(init_seed, order_seed, lr, data):
    """One run. init_seed draws the weights, order_seed draws each epoch's batch order. Returns (test loss, test accuracy %)."""
    x, y, x_test, y_test = data
    g = torch.Generator().manual_seed(init_seed)
    w1 = (torch.randn(784, WIDTH, generator=g) * (2 / 784) ** 0.5).requires_grad_()
    w2 = (torch.randn(WIDTH, 10, generator=g) * (1 / WIDTH) ** 0.5).requires_grad_()
    b1, b2 = torch.zeros(WIDTH, requires_grad=True), torch.zeros(10, requires_grad=True)
    params = [w1, b1, w2, b2]
    order = torch.Generator().manual_seed(order_seed)
    steps, t = EPOCHS * -(-len(x) // BATCH), 0
    for _ in range(EPOCHS):
        for idx in torch.randperm(len(x), generator=order).split(BATCH):
            loss = F.cross_entropy(F.relu(x[idx] @ w1 + b1) @ w2 + b2, y[idx])
            grads = torch.autograd.grad(loss, params)
            with torch.no_grad():
                for p, gr in zip(params, grads):
                    p -= lr * (1 - t / steps) * gr  # plain SGD; the rate falls linearly, to lr / steps at the last step
            t += 1
    with torch.no_grad():
        logits = F.relu(x_test @ w1 + b1) @ w2 + b2
        return F.cross_entropy(logits, y_test).item(), 100 * (logits.argmax(1) == y_test).float().mean().item()


def runs(lr, seeds, data):
    """Train once per (init_seed, order_seed) pair. Returns arrays of test losses and accuracies."""
    out = np.array([train_once(i, o, lr, data) for i, o in seeds])
    return out[:, 0], out[:, 1]


def sd(v):
    return float(np.std(v, ddof=1))


args_seed = args.seed
r = 1000 * args_seed  # every run seed at --seed S starts from 1000 * S
smoke = labkit.smoke()
if args.mode == "download":
    sys.exit(download())
data = load_data(1000 if smoke else N_TRAIN, 1000 if smoke else 10_000)
n_seeds, n_pairs, n_compare = (3, 3, 4) if smoke else (N_SEEDS, N_PAIRS, N_COMPARE)

if args.mode in ("baseline", "smoke"):  # P1: the spread of one config over 8 seeds
    same = [(r + k, r + k) for k in range(n_seeds)]
    t0 = labkit.clock()
    loss, acc = runs(LR_A, same, data)
    sec = (labkit.clock() - t0) / n_seeds
    labkit.result("P1.loss_std", sd(loss), unit="nats", n=n_seeds)
    labkit.result("baseline.loss_mean", loss.mean(), unit="nats")
    labkit.result("baseline.acc_std", sd(acc), unit="points", n=n_seeds)
    labkit.result("baseline.acc_mean", acc.mean(), unit="percent")
    labkit.result("baseline.loss_std_init_only", sd(runs(LR_A, [(r + k, r) for k in range(n_seeds)], data)[0]), unit="nats")
    labkit.result("baseline.loss_std_order_only", sd(runs(LR_A, [(r, r + k) for k in range(n_seeds)], data)[0]), unit="nats")
    labkit.result("baseline.sec_per_run", sec, unit="s", device="cpu", n=n_seeds, stat="mean")

if args.mode in ("change", "smoke"):  # P2: the same small change, paired and unpaired
    paired = [(r + k, r + k) for k in range(n_pairs)]
    loss_a, acc_a = runs(LR_A, paired, data)
    loss_b, acc_b = runs(LR_B, paired, data)  # paired: the same weights and batch order as A's run k
    loss_u, acc_u = runs(LR_B, [(r + UNPAIRED + k, r + UNPAIRED + k) for k in range(n_pairs)], data)
    d_pair, d_unpair = loss_b - loss_a, loss_u - loss_a
    labkit.result("P2.std_ratio", sd(d_unpair) / sd(d_pair), n=n_pairs)
    labkit.result("change.paired_diff_mean", d_pair.mean(), unit="nats")
    labkit.result("change.paired_diff_std", sd(d_pair), unit="nats")
    labkit.result("change.unpaired_diff_std", sd(d_unpair), unit="nats")
    t = stats.ttest_rel(loss_b, loss_a)
    labkit.result("change.paired_t", t.statistic)
    labkit.result("change.paired_p", t.pvalue)
    labkit.result("change.welch_p", stats.ttest_ind(loss_u, loss_a, equal_var=False).pvalue)
    labkit.result("change.acc_paired_diff_mean", (acc_b - acc_a).mean(), unit="points")
    labkit.result("change.acc_std_ratio", sd(acc_u - acc_a) / sd(acc_b - acc_a))

if args.mode in ("break", "smoke"):  # P3: one run per arm, 100 times, for a tiny change
    a_seeds = [(r + BREAK_A + k, r + BREAK_A + k) for k in range(n_compare)]
    loss_a, acc_a = runs(LR_A, a_seeds, data)
    loss_p, acc_p = runs(LR_C, a_seeds, data)  # paired with A
    loss_u, acc_u = runs(LR_C, [(r + BREAK_C + k, r + BREAK_C + k) for k in range(n_compare)], data)
    loss_aa, _ = runs(LR_A, [(r + BREAK_AA + k, r + BREAK_AA + k) for k in range(n_compare)], data)
    held = [(r + HELD_OUT + k, r + HELD_OUT + k) for k in range(n_compare)]  # seeds no scored comparison uses
    held_a, held_acc_a = runs(LR_A, held, data)
    held_c, held_acc_c = runs(LR_C, held, data)
    truth = (held_c - held_a).mean()  # the held-out paired mean: the true direction, independent of every verdict
    better = np.sign(truth)  # -1: C has the lower loss

    def wrong(diff):
        """Share of comparisons whose one-run verdict is not the true winner (a tie counts as wrong)."""
        return float(np.mean(np.sign(diff) != better))

    labkit.result("P3.wrong_unpaired", wrong(loss_u - loss_a), unit="fraction", n=n_compare)
    labkit.result("break.wrong_paired", wrong(loss_p - loss_a), unit="fraction", n=n_compare)
    labkit.result("break.true_diff", truth, unit="nats", held_out=n_compare)
    labkit.result("break.true_diff_se", sd(held_c - held_a) / np.sqrt(n_compare), unit="nats")
    labkit.result("break.aa_gap_p95", np.quantile(np.abs(loss_aa - loss_a), 0.95), unit="nats")
    acc_better = np.sign((held_acc_c - held_acc_a).mean())  # the accuracy truth, from the same held-out runs
    labkit.result("break.acc_wrong_unpaired", float(np.mean(np.sign(acc_u - acc_a) != acc_better)), unit="fraction")
    labkit.result("break.acc_true_diff", (held_acc_c - held_acc_a).mean(), unit="points")
