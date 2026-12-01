"""44. Double descent. Random ReLU features plus minimum-norm least squares on 1,000 Fashion-MNIST images, sweeping the number of features p through the number of training images n; then a small ridge penalty; then shuffled labels.

Reference (level S): the starter's download(), load_data() and report(), plus min_norm_fit() and the harness.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import gzip
import io
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy: it seeds numpy's generator and sets cache defaults
import numpy as np

args = labkit.start(lab=44, device="cpu")
ROOT = labkit.DATA / "fashion_mnist"  # shared with labs 36, 50 and 52
HF = "https://huggingface.co/datasets/zalando-datasets/fashion_mnist/resolve/main/fashion_mnist/"
PARQUET = [("train-00000-of-00001.parquet", 30_931_277), ("test-00000-of-00001.parquet", 5_175_617)]
GH = "https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/"
GZ = [("train-images-idx3-ubyte.gz", 26_421_880), ("train-labels-idx1-ubyte.gz", 29_515),
      ("t10k-images-idx3-ubyte.gz", 4_422_102), ("t10k-labels-idx1-ubyte.gz", 5_148)]
POOL, N_TRAIN, N_TEST = 10_000, 1_000, 2_000  # n = 1,000 training images drawn from the first 10,000; the first 2,000 test images
RATIOS = (0.1, 0.25, 0.5, 0.9, 1.0, 1.1, 2.0, 4.0, 8.0)  # the sweep: p = RATIOS x n random features
DRAWS = 3  # random feature draws per seed; every curve is their mean
RIDGE, NOISE = 0.1, 0.2  # --change: the ridge penalty; --break: the share of training labels shuffled


def download():
    try:
        for name, size in PARQUET:
            labkit.fetch(HF + name, ROOT / name, size=size)
    except OSError as e:
        print(f"Hugging Face download failed, fetching the GitHub gz files: {str(e).splitlines()[0]}")
        for name, size in GZ:
            labkit.fetch(GH + name, ROOT / "gz" / name, size=size)


def load_data(seed, smoke=False):
    """Fashion-MNIST: n training images drawn at seed from the first 10,000, and the first 2,000 test images.

    Returns x (n, 784), y (n,), x_test (2000, 784), y_test (2000,). Pixels are centred with the n training images'
    per-pixel mean and divided by their overall std. Smoke: 100 training and 200 test images.
    """
    n_pool, n_test = (POOL, N_TEST) if not smoke else (1_000, 200)
    if all((ROOT / name).exists() for name, _ in PARQUET):  # PNG bytes plus a label per row
        import pandas as pd
        from PIL import Image
        frames = [pd.read_parquet(ROOT / name)[:n] for (name, _), n in zip(PARQUET, (n_pool, n_test))]
        pairs = [(np.stack([np.array(Image.open(io.BytesIO(im["bytes"]))) for im in df["image"]]), df["label"].to_numpy()) for df in frames]
    elif all((ROOT / "gz" / name).exists() for name, _ in GZ):  # the GitHub copy: raw bytes after a short header
        raw = [gzip.decompress((ROOT / "gz" / name).read_bytes()) for name, _ in GZ]
        pairs = [(np.frombuffer(raw[k], np.uint8, offset=16).reshape(-1, 28, 28)[:n], np.frombuffer(raw[k + 1], np.uint8, offset=8)[:n])
                 for k, n in ((0, n_pool), (2, n_test))]
    else:
        sys.exit("Fashion-MNIST not found: run this script with --download first")
    (pool, pool_y), (x_test, y_test) = [(im.reshape(len(im), 784) / 255.0, lab.astype(np.int64)) for im, lab in pairs]
    pick = np.random.default_rng(seed).choice(len(pool), 100 if smoke else N_TRAIN, replace=False)
    x, y = pool[pick], pool_y[pick]
    mean, std = x.mean(axis=0), x.std()
    return (x - mean) / std, y, (x_test - mean) / std, y_test


def report(mode, curves):
    """Print this mode's RESULT lines. curves maps a name to one sweep, averaged over the feature draws:
    {"test_error": [...], "train_error": [...], "log10_norm": [...]}, one value per entry of RATIOS.
    --baseline passes "min_norm"; --change passes "min_norm" and "ridge"; --break passes "min_norm" and "noisy"."""
    fmt = lambda values: ",".join(f"{v:.4f}" for v in values)
    peak = lambda c: f"{RATIOS[int(np.argmax(c['test_error']))]:g}"  # the p / n of the highest test error
    base = curves["min_norm"]
    if mode == "baseline":
        labkit.result("baseline.test_error_by_p", fmt(base["test_error"]), unit="fraction", ratios=fmt(RATIOS))
        labkit.result("baseline.train_error_by_p", fmt(base["train_error"]), unit="fraction")
        labkit.result("baseline.log10_norm_by_p", fmt(base["log10_norm"]), unit="log10")
        labkit.result("P1.peak_p_over_n", peak(base))
        labkit.result("baseline.peak_test_error", max(base["test_error"]), unit="fraction")
        best = int(np.argmin(base["test_error"]))
        labkit.result("baseline.best_test_error", base["test_error"][best], unit="fraction", p_over_n=f"{RATIOS[best]:g}")
        labkit.result("baseline.far_end_test_error", base["test_error"][-1], unit="fraction", p_over_n=f"{RATIOS[-1]:g}")
    if mode == "change":
        ridge = curves["ridge"]
        labkit.result("change.test_error_by_p", fmt(ridge["test_error"]), unit="fraction", ridge=RIDGE)
        labkit.result("change.train_error_by_p", fmt(ridge["train_error"]), unit="fraction")
        labkit.result("change.log10_norm_by_p", fmt(ridge["log10_norm"]), unit="log10")
        labkit.result("P2.peak_test_error", max(ridge["test_error"]), unit="fraction", ridge=RIDGE)
        labkit.result("change.min_norm_peak_test_error", max(base["test_error"]), unit="fraction")
        labkit.result("P2.peak_change_points", 100 * (max(ridge["test_error"]) - max(base["test_error"])), unit="points")
        labkit.result("change.peak_p_over_n", peak(ridge))
    if mode == "break":
        noisy = curves["noisy"]
        labkit.result("break.test_error_by_p", fmt(noisy["test_error"]), unit="fraction", noise=NOISE)
        labkit.result("break.train_error_by_p", fmt(noisy["train_error"]), unit="fraction")
        labkit.result("break.peak_test_error", max(noisy["test_error"]), unit="fraction")
        labkit.result("break.far_end_test_error", noisy["test_error"][-1], unit="fraction", p_over_n=f"{RATIOS[-1]:g}")
        best = int(np.argmin(noisy["test_error"]))
        labkit.result("break.best_test_error", noisy["test_error"][best], unit="fraction", p_over_n=f"{RATIOS[best]:g}")
        labkit.result("break.clean_peak_p_over_n", peak(base))
        labkit.result("break.peak_p_over_n", peak(noisy))
        moved = float(peak(noisy)) - float(peak(base))
        labkit.result("P3.peak_moves", "same" if moved == 0 else ("larger" if moved > 0 else "smaller"))


def min_norm_fit(F, Y, ridge=0.0):
    """Minimum-norm least squares by SVD. F (n, p), Y (n, k). With F = U diag(s) V^T (thin SVD):
    ridge = 0: B = V diag(1 / s) U^T Y, over the singular values above max(n, p) x machine epsilon x the largest one
    (numpy's own cutoff; the rest are treated as 0). ridge > 0: B = V diag(s / (s^2 + ridge)) U^T Y, over every
    singular value. Returns B (p, k)."""
    U, s, Vt = np.linalg.svd(F, full_matrices=False)
    if ridge > 0:
        d = s / (s ** 2 + ridge)
    else:
        keep = s > max(F.shape) * np.finfo(F.dtype).eps * s[0]
        d = np.where(keep, 1 / np.where(keep, s, 1.0), 0.0)
    return Vt.T @ (d[:, None] * (U.T @ Y))


def sweep(x, y, x_test, y_test, ridge=0.0, draws=DRAWS):
    """The test error, training error and log10 of the weight norm at every p in RATIOS x n, averaged over draws.
    Draw k: W (784, p_max) with N(0, 1 / 784) entries, seeded 1000 x seed + k; p features are the first p columns."""
    n, p_max = len(y), int(round(RATIOS[-1] * len(y)))
    Y = np.eye(10)[y]  # one-hot targets
    out = {"test_error": np.zeros(len(RATIOS)), "train_error": np.zeros(len(RATIOS)), "log10_norm": np.zeros(len(RATIOS))}
    for k in range(draws):
        W = np.random.default_rng(1000 * args.seed + k).standard_normal((784, p_max)) / np.sqrt(784)
        H, H_test = np.maximum(x @ W, 0), np.maximum(x_test @ W, 0)  # random ReLU features
        for i, r in enumerate(RATIOS):
            p = int(round(r * n))
            B = min_norm_fit(H[:, :p], Y, ridge)
            out["test_error"][i] += np.mean((H_test[:, :p] @ B).argmax(axis=1) != y_test) / draws
            out["train_error"][i] += np.mean((H[:, :p] @ B).argmax(axis=1) != y) / draws
            out["log10_norm"][i] += np.log10(np.linalg.norm(B)) / draws
    return {name: v.tolist() for name, v in out.items()}


def near_cutoff(rng, n, p):
    """An n x p matrix with chosen singular values: 1 down to 1e-3, then one at 3 x and one at 0.3 x the cutoff
    max(n, p) x machine epsilon x the largest singular value. A fit must keep the first and drop the second."""
    k = min(n, p)
    U, V = np.linalg.qr(rng.standard_normal((n, k)))[0], np.linalg.qr(rng.standard_normal((p, k)))[0]
    cut = max(n, p) * np.finfo(np.float64).eps
    return (U * np.r_[np.geomspace(1.0, 1e-3, k - 2), 3 * cut, 0.3 * cut]) @ V.T


def check_fit():
    """At start-up: min_norm_fit() against numpy.linalg.pinv (rtol=None: the max(n, p) x epsilon cutoff) and lstsq at
    ridge 0, the ridge normal equations, and a matrix with singular values just above and just below the cutoff."""
    rng = np.random.default_rng(44)
    for n, p in ((30, 10), (30, 30), (30, 90)):
        F, Y = rng.standard_normal((n, p)), rng.standard_normal((n, 3))
        assert np.allclose(min_norm_fit(F, Y), np.linalg.pinv(F, rtol=None) @ Y, atol=1e-8), f"ridge 0, {n} x {p}: differs from pinv"
        assert np.allclose(min_norm_fit(F, Y), np.linalg.lstsq(F, Y, rcond=None)[0], atol=1e-8), f"ridge 0, {n} x {p}: differs from lstsq"
        ref = np.linalg.solve(F.T @ F + 0.5 * np.eye(p), F.T @ Y)
        assert np.allclose(min_norm_fit(F, Y, 0.5), ref, atol=1e-8), f"ridge 0.5, {n} x {p}: differs from the normal equations"
    for n, p in ((40, 60), (60, 40)):
        F, Y = near_cutoff(rng, n, p), rng.standard_normal((n, 3))
        ref = np.linalg.pinv(F, rtol=None) @ Y
        gap = np.linalg.norm(min_norm_fit(F, Y) - ref) / np.linalg.norm(ref)
        assert gap < 1e-8, f"{n} x {p} with singular values next to the cutoff: differs from pinv(rtol=None); check the cutoff"


smoke = labkit.smoke()
if args.mode == "download":
    sys.exit(download())
if smoke:  # tiny data and one draw, every step once
    DRAWS = 1
check_fit()
x, y, x_test, y_test = load_data(args.seed, smoke=smoke)

if args.mode in ("baseline", "smoke"):  # P1: minimum-norm least squares, the whole sweep
    report("baseline", {"min_norm": sweep(x, y, x_test, y_test)})

if args.mode in ("change", "smoke"):  # P2: the same sweep with a ridge penalty of 0.1, next to the minimum-norm one
    report("change", {"min_norm": sweep(x, y, x_test, y_test), "ridge": sweep(x, y, x_test, y_test, ridge=RIDGE)})

if args.mode in ("break", "smoke"):  # P3: 20% of the training labels, picked at random, shuffled among themselves
    rng = np.random.default_rng(args.seed + 10_000)
    noisy = y.copy()
    pick = rng.choice(len(y), int(NOISE * len(y)), replace=False)
    noisy[pick] = rng.permutation(noisy[pick])
    labkit.result("break.labels_changed", float(np.mean(noisy != y)), unit="fraction")
    report("break", {"min_norm": sweep(x, y, x_test, y_test), "noisy": sweep(x, noisy, x_test, y_test)})
