"""43. GMM (Gaussian mixture model), EM (expectation-maximization) and PCA (principal component analysis). Synthetic 2-D data with three stretched clusters of unequal size and spread: k-means, then EM for a full-covariance Gaussian mixture from the k-means start, then EM with every component started at one mean. PCA by SVD (singular value decomposition) as record lines.

Modes: --download, --smoke, --check, --baseline (P1), --change (P2), --break (P3).
"""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy: it seeds numpy's generator
import numpy as np
from scipy.special import logsumexp
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

args = labkit.start(lab=43, device="cpu", extra_modes=("check",))
SIZES, SPREADS = (700, 350, 150), (1.2, 0.8, 0.5)  # points per cluster, and each round blob's std before the shear
CENTERS = np.array([[-6.0, -2.0], [0.0, 4.0], [3.0, -4.0]])  # blob centres before the shear
SHEAR = np.array([[0.6, -0.6], [-0.4, 0.8]])  # the stretch in scikit-learn's k-means demo: every blob becomes an ellipse
OFFSET = np.array([40.0, 25.0])  # the data sit far from the origin, like map coordinates
K, FLOOR = 3, 1e-6  # components; the covariance floor added to every diagonal in the M-step
TOL, MAX_ITER = 1e-8, 1000  # EM stops when the mean log-likelihood rises by less than TOL in one iteration
RECOVER = 0.05  # --break: "recovers" means an ARI within 0.05 of the k-means-start EM's ARI, either way


def make_data(seed, smoke=False):
    """Synthetic: three round Gaussian blobs (SIZES points, SPREADS stds, CENTERS), then X = Z @ SHEAR + OFFSET.
    Returns X (n, 2) and the true cluster of each point."""
    rng = np.random.default_rng(seed)
    sizes = [s // 10 for s in SIZES] if smoke else SIZES
    Z = np.vstack([rng.standard_normal((n, 2)) * s + c for n, s, c in zip(sizes, SPREADS, CENTERS)])
    return Z @ SHEAR + OFFSET, np.repeat(np.arange(K), sizes)


def log_gaussian(X, mean, cov):
    """log N(x; mean, cov) for every row of X, through the Cholesky factor of cov."""
    L = np.linalg.cholesky(cov)
    z = np.linalg.solve(L, (X - mean).T)
    return -0.5 * (z ** 2).sum(axis=0) - np.log(np.diag(L)).sum() - 0.5 * X.shape[1] * np.log(2 * np.pi)


# --- CONCEPT start ---
def em_step(X, weights, means, covs, floor=FLOOR):
    """One EM iteration for a Gaussian mixture with full covariances.

    X: (n, d). weights (k,), means (k, d) and covs (k, d, d): the parameters you are given.
    E-step: resp[i, j] = p(z_i = j | x_i) = weights[j] N(x_i; means[j], covs[j]) / (the same, summed over j).
        Work in log space: log weights[j] + log_gaussian(X, means[j], covs[j]), then logsumexp over j.
    M-step, with n_j = sum over i of resp[i, j]:
        new weights[j] = n_j / n
        new means[j]   = sum over i of resp[i, j] x_i, divided by n_j
        new covs[j]    = sum over i of resp[i, j] (x_i - new means[j]) (x_i - new means[j])^T, divided by n_j,
                         plus floor on the diagonal
    Return (weights, means, covs, resp, loglik): the new parameters, resp (n, k), and loglik, the mean over i of
    log p(x_i) under the parameters you were given (the logsumexp from the E-step).
    """
    log_p = np.stack([np.log(w) + log_gaussian(X, m, c) for w, m, c in zip(weights, means, covs)], axis=1)
    log_px = logsumexp(log_p, axis=1)
    resp = np.exp(log_p - log_px[:, None])
    n_j = resp.sum(axis=0)
    new_means = resp.T @ X / n_j[:, None]
    new_covs = np.stack([(resp[:, j, None] * (X - new_means[j])).T @ (X - new_means[j]) / n_j[j] + floor * np.eye(X.shape[1])
                         for j in range(len(weights))])
    return n_j / len(X), new_means, new_covs, resp, float(log_px.mean())


# --- CONCEPT end ---

def library_em_step(X, weights, means, covs, floor=FLOOR):
    """em_step() from scikit-learn's GaussianMixture: one fit iteration from the given parameters, plus its E-step
    at the given parameters. The reference for --check, and smoke's stand-in."""
    start = GaussianMixture(len(weights), covariance_type="full", reg_covar=floor)
    start.weights_, start.means_, start.covariances_ = np.asarray(weights), np.asarray(means), np.asarray(covs)
    start.precisions_cholesky_ = np.linalg.cholesky(np.linalg.inv(covs))
    resp, loglik = start.predict_proba(X), start.score(X)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)  # one iteration never "converges"
        gm = GaussianMixture(len(weights), covariance_type="full", reg_covar=floor, max_iter=1, tol=0.0,
                             weights_init=weights, means_init=means, precisions_init=np.linalg.inv(covs)).fit(X)
    return gm.weights_, gm.means_, gm.covariances_, resp, loglik


def from_labels(X, labels):
    """Starting parameters from hard labels (k-means): each cluster's share, mean and covariance (dividing by its size), plus FLOOR."""
    groups = [X[labels == j] for j in range(K)]
    weights = np.array([len(g) / len(X) for g in groups])
    covs = np.stack([np.cov(g.T, bias=True) + FLOOR * np.eye(X.shape[1]) for g in groups])
    return weights, np.stack([g.mean(axis=0) for g in groups]), covs


def run_em(X, weights, means, covs, max_iter=MAX_ITER):
    """em_step() until the mean log-likelihood rises by less than TOL. Returns the last parameters and resp, and the log-likelihood of every iteration."""
    logliks = []
    for _ in range(max_iter):
        weights, means, covs, resp, loglik = em_step(X, weights, means, covs)
        logliks.append(loglik)
        if len(logliks) > 1 and logliks[-1] - logliks[-2] < TOL:
            break
    return weights, means, covs, resp, logliks


def kmeans(X):
    return KMeans(n_clusters=K, n_init=10, random_state=args.seed).fit(X).labels_


def check():
    """Two fixtures, 20 rows in 2-D with k = 3 and 20 rows in 3-D with k = 2 and floor 0.01: em_step() against one iteration of
    scikit-learn's GaussianMixture from the same starting parameters, and its E-step at those parameters."""
    rng = np.random.default_rng(0)
    for d, k, floor in ((2, 3, FLOOR), (3, 2, 0.01)):
        X = rng.standard_normal((20, d)) @ rng.standard_normal((d, d)) + 1.0
        weights = rng.dirichlet(np.ones(k) * 3)
        means = X[rng.choice(20, k, replace=False)] + 0.1
        A = rng.standard_normal((k, d, d))
        covs = A @ A.transpose(0, 2, 1) + 0.5 * np.eye(d)
        mine = em_step(X, weights, means, covs, floor=floor)
        ref = library_em_step(X, weights, means, covs, floor=floor)
        assert len(mine) == 5, f"em_step returns {len(mine)} things, the docstring asks for 5"
        for name, a, b in zip(("weights", "means", "covs", "resp", "loglik"), mine, ref):
            a = np.asarray(a, dtype=float)
            assert a.shape == np.shape(b), f"{d}-D, k = {k}: {name} has shape {a.shape}, GaussianMixture gives {np.shape(b)}"
            assert np.allclose(a, b, rtol=1e-7, atol=1e-9), f"{d}-D, k = {k}, floor {floor}: {name} differs from GaussianMixture's"
    print("check: PASS")


if args.mode == "download":
    sys.exit(print("NOTHING to fetch: the clusters are synthetic, drawn at run time from the constants at the top"))
if args.mode == "check":
    sys.exit(check())

if labkit.smoke():  # tiny data, every step once; scikit-learn stands in, so smoke passes with the TODO open
    em_step, MAX_ITER = library_em_step, 5

X, truth = make_data(args.seed, smoke=labkit.smoke())
ari = lambda resp: adjusted_rand_score(truth, resp.argmax(axis=1))

if args.mode in ("baseline", "smoke"):  # P1: k-means; PCA as record lines
    labkit.result("P1.kmeans_ari", adjusted_rand_score(truth, kmeans(X)), points=len(X))
    _, s_centered, vt_centered = np.linalg.svd(X - X.mean(axis=0), full_matrices=False)
    _, s_raw, vt_raw = np.linalg.svd(X, full_matrices=False)  # no centering
    angle = lambda u, v: np.degrees(np.arccos(min(1.0, abs(u @ v) / np.linalg.norm(u) / np.linalg.norm(v))))
    labkit.result("baseline.pc1_share_centered", s_centered[0] ** 2 / (s_centered ** 2).sum(), unit="fraction")
    labkit.result("baseline.pc1_share_uncentered", s_raw[0] ** 2 / (s_raw ** 2).sum(), unit="fraction")
    labkit.result("baseline.pc1_angle_centered_vs_uncentered", angle(vt_centered[0], vt_raw[0]), unit="degrees")
    labkit.result("baseline.pc1_uncentered_angle_to_mean", angle(vt_raw[0], X.mean(axis=0)), unit="degrees")
    sk = PCA(n_components=2).fit(X).explained_variance_ratio_[0]
    labkit.result("baseline.pc1_vs_sklearn_pca", abs(sk - s_centered[0] ** 2 / (s_centered ** 2).sum()))

if args.mode in ("change", "smoke"):  # P2: EM with full covariances from the k-means start
    km = kmeans(X)
    weights, means, covs, resp, logliks = run_em(X, *from_labels(X, km))
    em_ari = ari(resp)
    labkit.result("P2.em_ari", em_ari)
    labkit.result("P2.ari_change", em_ari - adjusted_rand_score(truth, km))  # EM minus k-means, the same seed
    labkit.result("change.em_iterations", len(logliks), unit="iterations")
    labkit.result("change.loglik_first_10", ",".join(f"{v:.4f}" for v in logliks[:10]), unit="nats")
    labkit.result("change.loglik_final", logliks[-1], unit="nats")
    labkit.result("change.loglik_decreases", int(np.sum(np.diff(logliks) < -1e-12)))
    labkit.result("change.weights", ",".join(f"{w:.3f}" for w in np.sort(weights)[::-1]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        gm = GaussianMixture(K, covariance_type="full", random_state=args.seed, max_iter=MAX_ITER, tol=TOL).fit(X)
    labkit.result("change.sklearn_gmm_ari", adjusted_rand_score(truth, gm.predict(X)))

if args.mode in ("break", "smoke"):  # P3: every component starts at the data's mean, with the data's covariance and equal weights
    target = ari(run_em(X, *from_labels(X, kmeans(X)))[3])  # the k-means start, as in --change
    labkit.result("break.kmeans_start_em_ari", target)
    start = (np.full(K, 1 / K), np.tile(X.mean(axis=0), (K, 1)),
             np.tile(np.cov(X.T, bias=True) + FLOOR * np.eye(2), (K, 1, 1)))
    try:
        weights, means, covs, resp, logliks = run_em(X, *start)
        ok = all(np.all(np.isfinite(a)) for a in (weights, means, covs, resp))
    except Exception as e:  # any failure counts as an error
        print(f"ERROR {type(e).__name__}: {e}", flush=True)
        ok = False
    if not ok:
        labkit.result("P3.outcome", "error")
    else:
        gap = max(np.linalg.norm(means[a] - means[b]) for a in range(K) for b in range(a + 1, K))
        labkit.result("break.em_iterations", len(logliks), unit="iterations")
        labkit.result("break.max_mean_distance", gap)
        labkit.result("break.ari", ari(resp))
        labkit.result("break.loglik_final", logliks[-1], unit="nats")
        labkit.result("break.one_gaussian_loglik", float(log_gaussian(X, start[1][0], start[2][0]).mean()), unit="nats")
        if gap < 1e-9 * X.std():
            outcome = "identical"
        else:
            outcome = "recovers" if abs(ari(resp) - target) <= RECOVER else "other_split"
        labkit.result("P3.outcome", outcome)
