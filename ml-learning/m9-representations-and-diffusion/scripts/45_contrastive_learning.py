"""45. Contrastive learning. Train a small CNN (convolutional neural network) encoder on unlabelled Fashion-MNIST with the
InfoNCE (noise-contrastive estimation) loss of SimCLR (a simple framework for contrastive learning), then score its
frozen features with a linear probe and nearest-neighbour retrieval.

Starter (level S): download(), load_data() and report() are given. The lab file says what you write first.
Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import io
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy and torch: it seeds their generators
import numpy as np
import torch

ROOT = labkit.DATA / "fashion_mnist"  # shared with labs 36, 50 and 52
HF = "https://huggingface.co/datasets/zalando-datasets/fashion_mnist/resolve/main/fashion_mnist/"
PARQUET = [("train-00000-of-00001.parquet", 30_931_277), ("test-00000-of-00001.parquet", 5_175_617)]
N_PROBE = 10_000  # labelled training images for the probe and the retrieval gallery
NEAR = 1.0  # P3's bins, in points of recall@1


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


args = labkit.start(lab=45, device="mps")
if args.mode == "download":
    download()
elif args.mode == "smoke":  # smoke checks the plumbing only: a probe on raw pixels stands in for your encoder
    from sklearn.linear_model import LogisticRegression
    data = load_data(smoke=True)
    (xp, yp), (xt, yt) = data["probe"], data["test"]
    flat = lambda im: ((im - data["mean"]) / data["std"]).flatten(1).numpy()
    acc = LogisticRegression(max_iter=2000).fit(flat(xp), yp.numpy()).score(flat(xt), yt.numpy())
    v = dict(probe_acc=acc, recall1_h=acc, recall1_z=acc, final_loss=0.0, pos_cos=0.0, neg_cos=0.0, train_seconds=0.0,
             random_probe_acc=acc, random_recall1_h=acc, pixels_probe_acc=acc, pixels_recall1=acc)
    for mode in ("baseline", "change", "break"):
        report(mode, v)
else:
    raise NotImplementedError("write the harness: see the lab file")
