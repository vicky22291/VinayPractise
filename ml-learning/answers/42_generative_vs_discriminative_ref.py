"""42. Generative vs discriminative. Multinomial Naive Bayes with Laplace smoothing against logistic regression on two 20 Newsgroups categories, with 50 and with all training documents per class; then no smoothing. Plus GDA against logistic regression on synthetic 2-D data.

Modes: --download, --smoke, --check, --baseline (P1), --change (P2), --break (P3).
"""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy: it seeds numpy's generator and sets cache defaults
import numpy as np
from scipy import sparse
from sklearn.datasets import load_files
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB

args = labkit.start(lab=42, device="cpu", extra_modes=("check",))
URL, SIZE = "http://qwone.com/~jason/20Newsgroups/20news-bydate.tar.gz", 14_464_277  # the "bydate" train/test split
ROOT = labkit.DATA / "20newsgroups"
CATS = ("comp.sys.ibm.pc.hardware", "comp.sys.mac.hardware")  # class 0 and class 1
SMALL, DRAWS = 50, 60  # P1: 50 training documents per class, averaged over 60 random draws
ALPHA = 1.0  # Laplace smoothing: one pseudo-count per word and class
LR_C = 1e4  # logistic regression with a negligible L2 penalty, close to the plain maximum likelihood of the CS229 notes
CURVE, CURVE_DRAWS = (10, 200), 20  # --change records the gap at these sizes too, 20 draws each
SHIFT = 0.01  # --break: a change in accuracy of more than 1 point counts as falls or rises
SIGMA, DELTA, FAR = np.array([[1.0, 0.5], [0.5, 1.0]]), np.array([1.5, -0.5]), 4.0  # synthetic GDA classes, 2-D
GDA_SIZES = ((5, 200), (2000, 5))  # (examples per class, draws): small and large training sets


def download():
    archive = labkit.fetch(URL, ROOT / "20news-bydate.tar.gz", size=SIZE)
    labkit.extract(archive, ROOT)
    for split in ("train", "test"):
        for cat in CATS:
            folder = ROOT / f"20news-bydate-{split}" / cat
            print(f"DATA {folder} {sum(1 for _ in folder.iterdir())} files")


def load_data(smoke=False):
    """Train and test (docs, labels) for the two categories. Headers are cut: everything before the first blank line."""
    if not (ROOT / "20news-bydate-train").exists():
        sys.exit("20 Newsgroups not found: run this script with --download first")
    out = []
    for split in ("train", "test"):
        b = load_files(ROOT / f"20news-bydate-{split}", categories=list(CATS), encoding="latin1")
        docs = np.array([t.partition("\n\n")[2] for t in b.data], dtype=object)
        out += [docs, b.target]  # load_files sorts the category names, so CATS[0] is class 0
    if smoke:  # tiny data, the same code path
        keep = [np.flatnonzero(out[1] == c)[:60] for c in (0, 1)]
        out[0], out[1] = out[0][np.concatenate(keep)], out[1][np.concatenate(keep)]
        out[2], out[3] = out[2][::8], out[3][::8]
    return out


# --- CONCEPT start ---
def nb_fit(X, y, alpha):
    """Multinomial Naive Bayes with Laplace smoothing, in log space.

    X: (n, V) scipy.sparse matrix of word counts. y: (n,) labels, 0 or 1. alpha: the pseudo-count added to every word.
    Return (log_prior, log_lik): log_prior (2,) is the log of each class's share of the n documents, and log_lik (2, V) is
        log p(word v | class c) = log( (count of v in class c + alpha) / (all words in class c + alpha * V) ).
    With alpha = 0, a word never seen in class c gets log(0) = -inf: return it, do not raise.
    """
    counts = np.vstack([np.asarray(X[y == c].sum(axis=0)).ravel() for c in (0, 1)])
    log_prior = np.log(np.bincount(y, minlength=2) / len(y))
    with np.errstate(divide="ignore"):  # alpha = 0: log(0) is -inf, by design
        log_lik = np.log(counts + alpha) - np.log(counts.sum(axis=1, keepdims=True) + alpha * X.shape[1])
    return log_prior, log_lik


def nb_joint_log(X, log_prior, log_lik):
    """(n, 2) joint log-likelihoods: log p(class c) + sum over words v of X[i, v] * log p(v | c).

    X is sparse, so X @ log_lik.T multiplies only the counts a document has: a word it does not contain adds nothing.
    """
    return np.asarray(X @ log_lik.T) + log_prior


# --- CONCEPT end ---

def library_nb_fit(X, y, alpha):
    """nb_fit() from scikit-learn's MultinomialNB: the reference for --check, and smoke's stand-in."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # alpha = 0 warns about log(0)
        m = MultinomialNB(alpha=alpha, force_alpha=True).fit(X, y)
    return m.class_log_prior_, m.feature_log_prob_


def library_nb_joint_log(X, log_prior, log_lik):
    m = MultinomialNB()
    m.classes_, m.class_log_prior_, m.feature_log_prob_ = np.array([0, 1]), log_prior, log_lik
    m.n_features_in_ = log_lik.shape[1]
    return m.predict_joint_log_proba(X)


def nb_accuracy(X, y, X_test, y_test, alpha=ALPHA):
    """Accuracy of your Naive Bayes; ties, including -inf against -inf, go to class 0 (numpy's argmax)."""
    joint = nb_joint_log(X_test, *nb_fit(X, y, alpha))
    return float(np.mean(joint.argmax(axis=1) == y_test)), joint


def lr_accuracy(X, y, X_test, y_test):
    return float(LogisticRegression(C=LR_C, max_iter=5000).fit(X, y).score(X_test, y_test))


def both(docs, y, docs_test, y_test, idx):
    """Fit the vocabulary on the training documents idx, then score Naive Bayes and logistic regression on the test set."""
    vec = CountVectorizer()
    X, X_test = vec.fit_transform(docs[idx]), vec.transform(docs_test)
    return nb_accuracy(X, y[idx], X_test, y_test)[0], lr_accuracy(X, y[idx], X_test, y_test), X.shape[1]


def draws(docs, y, docs_test, y_test, per_class, n_draws, rng):
    """n_draws random training sets of per_class documents per class: mean NB and LR accuracy, the gaps, the vocabulary."""
    rows = []
    for _ in range(n_draws):
        idx = np.concatenate([rng.choice(np.flatnonzero(y == c), per_class, replace=False) for c in (0, 1)])
        rows.append(both(docs, y, docs_test, y_test, idx))
    nb, lr, vocab = np.array(rows).T
    return nb.mean(), lr.mean(), nb - lr, vocab.mean()


def gda_gap(rng, per_class, n_draws, X_test, y_test, far):
    """GDA (scikit-learn's LinearDiscriminantAnalysis: shared covariance) minus logistic regression accuracy, mean of n_draws."""
    gaps = []
    for _ in range(n_draws):
        X, y = synthetic(rng, per_class, far)
        gda = LinearDiscriminantAnalysis().fit(X, y).score(X_test, y_test)
        gaps.append(gda - LogisticRegression(C=LR_C, max_iter=5000).fit(X, y).score(X_test, y_test))
    return float(np.mean(gaps))


def synthetic(rng, per_class, far):
    """Synthetic 2-D classes: Gaussians with one shared covariance SIGMA and means 0 and DELTA. With far, 20% of
    class 1 is moved a further FAR x DELTA away from class 0: deeper inside its own side, so the Gaussian shape is wrong."""
    y = np.repeat([0, 1], per_class)
    X = rng.standard_normal((2 * per_class, 2)) @ np.linalg.cholesky(SIGMA).T + np.outer(y, DELTA)
    if far:
        X[(y == 1) & (rng.random(2 * per_class) < 0.2)] += FAR * DELTA
    return X, y


def check():
    """A 20-row fixture: nb_fit() and nb_joint_log() against scikit-learn's MultinomialNB, at alpha 1, 0.5 and 0."""
    rng = np.random.default_rng(0)
    counts = rng.poisson(0.8, (25, 12)) * (rng.random((25, 12)) < 0.6)
    y = np.array([0, 1, 0, 0, 1] * 4)  # 12 documents of class 0, 8 of class 1
    counts[:20][y == 0, 3] = 0  # word 3 never appears in class 0, word 7 never in class 1: alpha = 0 must give -inf
    counts[:20][y == 1, 7] = 0
    counts[20:, [3, 7]] = 1  # every new row holds both words
    X, X_new = sparse.csr_matrix(counts[:20]), sparse.csr_matrix(counts[20:])
    for alpha in (1.0, 0.5, 0.0):
        prior, lik = nb_fit(X, y, alpha)
        ref_prior, ref_lik = library_nb_fit(X, y, alpha)
        assert np.shape(prior) == (2,) and np.allclose(prior, ref_prior), f"nb_fit(alpha={alpha}): log_prior differs from MultinomialNB.class_log_prior_"
        assert np.shape(lik) == (2, 12) and np.allclose(lik, ref_lik), f"nb_fit(alpha={alpha}): log_lik differs from MultinomialNB.feature_log_prob_"
        for what, rows in (("the 20 training rows", X), ("5 new rows", X_new)):
            mine = np.asarray(nb_joint_log(rows, prior, lik))
            ref = library_nb_joint_log(rows, ref_prior, ref_lik)
            assert mine.shape == ref.shape and not np.isnan(mine).any(), f"nb_joint_log(alpha={alpha}) on {what}: wrong shape or NaN"
            assert np.allclose(mine, ref), f"nb_joint_log(alpha={alpha}) on {what}: differs from MultinomialNB.predict_joint_log_proba"
    print("check: PASS")


if args.mode in ("download", "check"):
    sys.exit(download() if args.mode == "download" else check())

if labkit.smoke():  # tiny data, every step once; the library versions stand in, so smoke passes with the TODO open
    DRAWS, CURVE, CURVE_DRAWS, GDA_SIZES = 2, (10,), 2, ((5, 2), (50, 1))
    nb_fit, nb_joint_log = library_nb_fit, library_nb_joint_log

docs, y, docs_test, y_test = load_data(smoke=labkit.smoke())
rng = np.random.default_rng(args.seed)

if args.mode in ("baseline", "smoke"):  # P1: 50 documents per class, 60 draws
    nb, lr, gaps, vocab = draws(docs, y, docs_test, y_test, SMALL, DRAWS, rng)
    labkit.result("baseline.nb_acc", nb, unit="fraction", draws=DRAWS)
    labkit.result("baseline.lr_acc", lr, unit="fraction", draws=DRAWS)
    labkit.result("P1.gap_points", 100 * gaps.mean(), unit="points", per_class=SMALL, draws=DRAWS)
    labkit.result("baseline.gap_sd_across_draws", 100 * gaps.std(), unit="points")
    labkit.result("baseline.vocab", vocab, unit="words")

if args.mode in ("change", "smoke"):  # P2: every training document; then the gap at other sizes, then GDA (record only)
    nb, lr, vocab = both(docs, y, docs_test, y_test, np.arange(len(y)))
    labkit.result("change.nb_acc", nb, unit="fraction", docs=len(y))
    labkit.result("change.lr_acc", lr, unit="fraction", docs=len(y))
    labkit.result("P2.gap_points", 100 * (nb - lr), unit="points", docs=len(y))
    labkit.result("change.vocab", vocab, unit="words")
    for per_class in CURVE:
        _, _, gaps, _ = draws(docs, y, docs_test, y_test, per_class, CURVE_DRAWS, rng)
        labkit.result(f"change.gap_points_at_{per_class}", 100 * gaps.mean(), unit="points", draws=CURVE_DRAWS)
    for far in (False, True):
        kind = "far" if far else "gauss"
        X_test, y_test_2d = synthetic(rng, 10_000, far)
        for (per_class, n_draws), size in zip(GDA_SIZES, ("small", "large")):
            gap = gda_gap(rng, per_class, n_draws, X_test, y_test_2d, far)
            labkit.result(f"change.gda_minus_lr_{kind}_{size}", 100 * gap, unit="points", per_class=per_class, draws=n_draws)

if args.mode in ("break", "smoke"):  # P3: every training document, alpha = 0 (no smoothing)
    vec = CountVectorizer()
    X, X_test = vec.fit_transform(docs), vec.transform(docs_test)
    acc1, _ = nb_accuracy(X, y, X_test, y_test, alpha=ALPHA)
    labkit.result("break.acc_alpha1", acc1, unit="fraction")
    try:
        acc0, joint = nb_accuracy(X, y, X_test, y_test, alpha=0.0)
    except Exception as e:  # any failure counts as a crash
        print(f"CRASH {type(e).__name__}: {e}", flush=True)
        labkit.result("P3.outcome", "crash")
    else:
        dead = np.isneginf(joint)
        labkit.result("break.acc_alpha0", acc0, unit="fraction")
        labkit.result("P3.acc_change_points", 100 * (acc0 - acc1), unit="points")
        labkit.result("break.both_classes_neg_inf", dead.all(axis=1).mean(), unit="fraction")  # share of test documents
        labkit.result("break.one_class_neg_inf", (dead.sum(axis=1) == 1).mean(), unit="fraction")
        labkit.result("break.nan_scores", int(np.isnan(joint).sum()))
        labkit.result("break.class0_share_of_test", float(np.mean(y_test == 0)), unit="fraction")
        change = acc0 - acc1
        labkit.result("P3.outcome", "falls" if change < -SHIFT else ("rises" if change > SHIFT else "within_1_point"))
