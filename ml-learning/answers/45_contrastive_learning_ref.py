"""45. Contrastive learning. Train a small CNN (convolutional neural network) encoder on unlabelled Fashion-MNIST with the
InfoNCE (noise-contrastive estimation) loss of SimCLR (a simple framework for contrastive learning), then score its
frozen features with a linear probe and nearest-neighbour retrieval.

Reference (level S): the starter's download(), load_data() and report(), plus info_nce() and the harness.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import io
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it seeds their generators
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

ROOT = labkit.DATA / "fashion_mnist"  # shared with labs 36, 50 and 52
HF = "https://huggingface.co/datasets/zalando-datasets/fashion_mnist/resolve/main/fashion_mnist/"
PARQUET = [("train-00000-of-00001.parquet", 30_931_277), ("test-00000-of-00001.parquet", 5_175_617)]
N_PROBE = 10_000  # labelled training images for the probe and the retrieval gallery
NEAR = 1.0  # P3's bins, in points of recall@1
DEV, WIDTH, BATCH, STEPS, LR, LAST = "mps", 32, 256, 1500, 1e-3, 100  # Adam; LAST steps average into final_loss
TAU, TAU_CHANGE = 0.5, 0.1  # the temperature of --baseline and --break, and of --change
CROP_MIN, BRIGHT, NOISE = 0.6, 0.4, 0.1  # crop side 0.6 to 1 of the image; brightness x 0.6 to 1.4; pixel noise std


def download():
    for name, size in PARQUET:
        labkit.fetch(HF + name, ROOT / name, size=size)


def load_data(smoke=False):
    """Fashion-MNIST as (n, 1, 28, 28) float tensors with pixels in [0, 1], and int64 labels.

    Returns a dict:
      "unlabelled": all 60,000 training images, no labels. The only data contrastive training sees.
      "probe": (images, labels), training images 0 to 9,999: they fit the linear probe and form the retrieval gallery.
      "test": (images, labels), the 10,000 test images: they score the probe and act as retrieval queries.
      "mean", "std": the pixel mean and std of the 60,000 training images, to standardize every input.
    --smoke keeps 2,000 unlabelled images, 1,000 probe images and 500 test images.
    """
    if not all((ROOT / name).exists() for name, _ in PARQUET):
        sys.exit("Fashion-MNIST not found: run this script with --download first")
    import pandas as pd
    from PIL import Image
    split = []
    for name, _ in PARQUET:
        df = pd.read_parquet(ROOT / name)
        im = np.stack([np.array(Image.open(io.BytesIO(b["bytes"]))) for b in df["image"]])
        split.append((torch.from_numpy(im).float().div(255).unsqueeze(1), torch.from_numpy(df["label"].to_numpy().astype(np.int64))))
    (x, y), (x_test, y_test) = split
    n_un, n_pr, n_te = (2000, 1000, 500) if smoke else (len(x), N_PROBE, len(x_test))
    return {"unlabelled": x[:n_un], "probe": (x[:n_pr], y[:n_pr]), "test": (x_test[:n_te], y_test[:n_te]),
            "mean": x.mean().item(), "std": x.std().item()}


def outcome(p3, base, random_init):
    """P3's pick, from the break's recall@1 on h against the baseline's and the random-init encoder's (all fractions)."""
    if p3 >= base - NEAR / 100:
        return "close_to_baseline"  # no more than 1 point below the baseline's recall@1 on h (or above it)
    if p3 <= random_init + NEAR / 100:
        return "no_better_than_random_init"  # no more than 1 point above the random-init encoder's (or below it)
    return "between"  # more than 1 point below the baseline's, and more than 1 point above the random-init encoder's


def report(mode, v):
    """Print one mode's RESULT lines from a dict v. Accuracies and recalls are fractions of the 10,000 test images.

    Every mode passes, for the encoder that mode trained:
      probe_acc: the linear probe on the frozen features h (the encoder's 128 outputs, before the projection head),
      recall1_h, recall1_z: nearest-neighbour recall@1 on h and on the head's 64-number embedding z,
      final_loss: the mean InfoNCE loss over the last 100 training steps,
      pos_cos, neg_cos: the mean cosine of positive and of negative pairs of z, on 256 held-out test images with
        two views each, drawn with the baseline's augmentations in every mode,
      train_seconds: wall time of the training loop.
    --baseline also passes random_probe_acc and random_recall1_h (the same encoder at its initial weights, never
    trained), and pixels_probe_acc and pixels_recall1 (the 784 standardized pixels used as the features).
    --break also passes random_probe_acc and random_recall1_h (the random-init encoder again, for P3's bins).
    """
    if mode == "baseline":
        labkit.result("P1.probe_acc", v["probe_acc"], unit="fraction", n_probe=N_PROBE)
    if mode != "change":
        labkit.result(f"{mode}.recall1_z", v["recall1_z"], unit="fraction")
    labkit.result("P3.recall1_h" if mode == "break" else f"{mode}.recall1_h", v["recall1_h"], unit="fraction")
    if mode == "break":
        labkit.result("break.probe_acc", v["probe_acc"], unit="fraction", n_probe=N_PROBE)
    for key in ("final_loss", "pos_cos", "neg_cos"):
        labkit.result(f"{mode}.{key}", v[key])
    labkit.result(f"{mode}.train_seconds", v["train_seconds"], smoke_ok=True, unit="s", device="mps")
    if mode == "baseline":
        for key in ("random_probe_acc", "random_recall1_h", "pixels_probe_acc", "pixels_recall1"):
            labkit.result(f"baseline.{key}", v[key], unit="fraction")
        return
    if mode == "change":
        labkit.result("P2.recall1_z", v["recall1_z"], unit="fraction")
        labkit.result("P2.probe_acc", v["probe_acc"], unit="fraction", n_probe=N_PROBE)
    else:
        labkit.result("break.random_probe_acc", v["random_probe_acc"], unit="fraction")
        labkit.result("break.random_recall1_h", v["random_recall1_h"], unit="fraction")
    names = ("P1.probe_acc", "baseline.recall1_z", "baseline.recall1_h")
    p1, rz, rh = (v["probe_acc"], v["recall1_z"], v["recall1_h"]) if labkit.smoke() else map(labkit.prior, names)
    if None in (p1, rz, rh):
        print("NOTE run --baseline with this seed first to get the lines that compare with it", flush=True)
    elif mode == "change":
        labkit.result("P2.recall1_z_change_points", 100 * (v["recall1_z"] - rz), unit="points")
        labkit.result("P2.probe_change_points", 100 * (v["probe_acc"] - p1), unit="points")
    else:
        labkit.result("P3.recall1_h_change_points", 100 * (v["recall1_h"] - rh), unit="points")
        labkit.result("P3.outcome", outcome(v["recall1_h"], rh, v["random_recall1_h"]))


# ---------------------------------------------------------------------------------------------------------------
# Your concept function (section 3 of the lab file): the symmetric InfoNCE loss over the 2B views.
def info_nce(z1, z2, tau):
    """SimCLR's NT-Xent (normalized temperature-scaled cross-entropy) loss averaged over all 2B views: each view's positive is its partner, the other 2B - 2 views
    are its negatives, and its similarity with itself is left out. Cosine similarities divided by tau."""
    n = len(z1)
    z = F.normalize(torch.cat([z1, z2]), dim=1)  # 2B unit rows
    s = (z @ z.T / tau).masked_fill(torch.eye(2 * n, dtype=torch.bool, device=z.device), float("-inf"))
    partner = torch.cat([torch.arange(n, 2 * n), torch.arange(n)]).to(z.device)  # row i pairs with i + B, and back
    return (torch.logsumexp(s, dim=1) - s[torch.arange(2 * n, device=z.device), partner]).mean()


# The AI's block 1, the views: a random crop with a shift, a flip, a brightness change and pixel noise, per image.
def augment(x, g):
    """Two calls give two independent views of the same batch x (n, 1, 28, 28), pixels in [0, 1]. All on the device."""
    n, dev = len(x), x.device
    side = torch.empty(n, device=dev).uniform_(CROP_MIN, 1.0, generator=g)  # crop side, as a share of the image
    flip = torch.where(torch.rand(n, device=dev, generator=g) < 0.5, -1.0, 1.0)
    shift = (torch.rand(n, 2, device=dev, generator=g) * 2 - 1) * (1 - side)[:, None]  # keep the crop inside the image
    theta = torch.zeros(n, 2, 3, device=dev)
    theta[:, 0, 0], theta[:, 1, 1], theta[:, :, 2] = side * flip, side, shift
    out = F.grid_sample(x, F.affine_grid(theta, x.shape, align_corners=False), align_corners=False)  # crop, resize back
    bright = torch.empty(n, 1, 1, 1, device=dev).uniform_(1 - BRIGHT, 1 + BRIGHT, generator=g)
    return out * bright + NOISE * torch.randn(out.shape, device=dev, generator=g)


# The AI's block 2, the networks: a small CNN encoder (features h) and a projection head (embedding z).
def encoder():
    w = WIDTH
    return nn.Sequential(nn.Conv2d(1, w, 3, padding=1), nn.BatchNorm2d(w), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Conv2d(w, 2 * w, 3, padding=1), nn.BatchNorm2d(2 * w), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Conv2d(2 * w, 4 * w, 3, padding=1), nn.BatchNorm2d(4 * w), nn.ReLU(),
                         nn.AdaptiveAvgPool2d(1), nn.Flatten())  # h: 128 numbers per image


def head():
    return nn.Sequential(nn.Linear(4 * WIDTH, 128), nn.ReLU(), nn.Linear(128, 64))  # z: 64 numbers, used only by the loss


# The AI's block 3, training: B distinct unlabelled images per step, two views each, one forward pass of all 2B views.
def train(data, tau, identical=False):
    """STEPS Adam steps on info_nce. identical=True feeds the same un-augmented image as both views."""
    torch.manual_seed(args.seed)  # the encoder starts from the same weights in every mode
    enc, proj = encoder().to(DEV), head().to(DEV)
    opt = torch.optim.Adam(list(enc.parameters()) + list(proj.parameters()), lr=LR)
    g_aug, g_idx = torch.Generator(device=DEV).manual_seed(args.seed), torch.Generator().manual_seed(args.seed)
    x_all, scale = data["unlabelled"].to(DEV), lambda v: (v - data["mean"]) / data["std"]
    per_epoch = len(x_all) // BATCH  # full batches per epoch; the leftover images are dropped for that epoch
    tail = torch.zeros((), device=DEV)
    t0 = labkit.clock(DEV)
    for step in range(STEPS):
        if step % per_epoch == 0:  # a fresh random order each epoch, so no image appears twice in one batch
            order = torch.randperm(len(x_all), generator=g_idx).to(DEV)
        k = step % per_epoch
        x = x_all[order[k * BATCH:(k + 1) * BATCH]]  # no labels anywhere
        v1, v2 = (x, x) if identical else (augment(x, g_aug), augment(x, g_aug))
        z1, z2 = proj(enc(scale(torch.cat([v1, v2])))).chunk(2)
        loss = info_nce(z1, z2, tau)
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step >= STEPS - LAST:
            tail += loss.detach()
    seconds = labkit.clock(DEV) - t0
    return enc.eval(), proj.eval(), {"final_loss": (tail / LAST).item(), "train_seconds": seconds}


# The AI's block 4, scoring frozen features: the linear probe, recall@1, and the cosines of pairs.
@torch.no_grad()
def features(net, images, data):
    return torch.cat([net(((b - data["mean"]) / data["std"]).to(DEV)).cpu() for b in images.split(2000)])


def probe(f_probe, y_probe, f_test, y_test):
    """Logistic regression on standardized frozen features: fit on the 10,000 probe images, score the test images."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(f_probe.numpy())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # lbfgs may stop at max_iter on raw pixels; the score is still the score
        clf = LogisticRegression(max_iter=1000).fit(sc.transform(f_probe.numpy()), y_probe.numpy())
    return clf.score(sc.transform(f_test.numpy()), y_test.numpy())


def recall1(f_gallery, y_gallery, f_query, y_query):
    """Share of queries whose most cosine-similar gallery item has the query's class."""
    gal = F.normalize(f_gallery, dim=1)
    nearest = torch.cat([(F.normalize(q, dim=1) @ gal.T).argmax(1) for q in f_query.split(2000)])
    return (y_gallery[nearest] == y_query).float().mean().item()


@torch.no_grad()
def pair_cosines(enc, proj, data):
    """Mean cosine of positive and of negative pairs of z: 256 test images, two views each with the baseline's augmentations."""
    x = data["test"][0][:256].to(DEV)
    g = torch.Generator(device=DEV).manual_seed(1000 + args.seed)
    z1, z2 = (F.normalize(proj(enc((augment(x, g) - data["mean"]) / data["std"])), dim=1) for _ in range(2))
    cos = (z1 @ z2.T).cpu()
    off = ~torch.eye(len(cos), dtype=torch.bool)
    return cos.diagonal().mean().item(), cos[off].mean().item()


def score(enc, proj, data):
    (xp, yp), (xt, yt) = data["probe"], data["test"]
    h_p, h_t = features(enc, xp, data), features(enc, xt, data)
    z_p, z_t = features(nn.Sequential(enc, proj), xp, data), features(nn.Sequential(enc, proj), xt, data)
    pos, neg = pair_cosines(enc, proj, data)
    return {"probe_acc": probe(h_p, yp, h_t, yt), "recall1_h": recall1(h_p, yp, h_t, yt),
            "recall1_z": recall1(z_p, yp, z_t, yt), "pos_cos": pos, "neg_cos": neg}


def check_info_nce():
    """At start-up: info_nce against torch's cross_entropy on the same masked similarity matrix, as the rebuild does."""
    g = torch.Generator().manual_seed(45)
    for b, tau in ((1, 0.5), (8, 0.1), (64, 0.5)):
        z1, z2 = torch.randn(b, 16, generator=g, dtype=torch.float64), torch.randn(b, 16, generator=g, dtype=torch.float64)
        z = torch.cat([F.normalize(z1, dim=1), F.normalize(z2, dim=1)])
        sim = (z @ z.T / tau).masked_fill(torch.eye(2 * b, dtype=torch.bool), float("-inf"))
        ref = F.cross_entropy(sim, (torch.arange(2 * b) + b) % (2 * b))
        if not torch.allclose(info_nce(z1, z2, tau), ref, rtol=1e-9, atol=1e-12):
            sys.exit(f"info_nce differs from cross_entropy at B = {b}, tau = {tau}: fix it before training")


# The AI's main block: one training run per mode, then the scores report() prints.
args = labkit.start(lab=45, device="mps")
if args.mode == "download":
    sys.exit(download())
if not torch.backends.mps.is_available():
    sys.exit("MPS (Metal Performance Shaders) is not available: this lab trains on the Apple GPU (graphics processing unit)")
check_info_nce()
data = load_data(smoke=labkit.smoke())
if labkit.smoke():  # your harness on the smoke sample, every mode, a few steps
    STEPS, BATCH, LAST = 20, 64, 10
for mode in ("baseline", "change", "break") if labkit.smoke() else (args.mode,):
    enc, proj, v = train(data, TAU_CHANGE if mode == "change" else TAU, identical=(mode == "break"))
    v |= score(enc, proj, data)
    if mode in ("baseline", "break"):  # the same encoder at its initial weights, never trained
        torch.manual_seed(args.seed)
        rand = encoder().to(DEV).eval()
        (xp, yp), (xt, yt) = data["probe"], data["test"]
        h_p, h_t = features(rand, xp, data), features(rand, xt, data)
        v["random_probe_acc"] = probe(h_p, yp, h_t, yt)
        v["random_recall1_h"] = recall1(h_p, yp, h_t, yt)
    if mode == "baseline":  # the 784 standardized pixels as the features
        (xp, yp), (xt, yt) = data["probe"], data["test"]
        p_p, p_t = ((xp - data["mean"]) / data["std"]).flatten(1), ((xt - data["mean"]) / data["std"]).flatten(1)
        v["pixels_probe_acc"], v["pixels_recall1"] = probe(p_p, yp, p_t, yt), recall1(p_p, yp, p_t, yt)
    report(mode, v)
