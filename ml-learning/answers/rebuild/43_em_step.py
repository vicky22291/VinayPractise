"""Lab 43 rebuild: one EM iteration for a full-covariance Gaussian mixture, written from memory.

Write the body of em_step() (about 8 lines; log_gaussian() is given), then run: python rebuild/43_em_step.py
check() compares with scikit-learn's GaussianMixture run for one iteration from the same parameters, never with the lab's results.
"""
import warnings

import numpy as np
from scipy.special import logsumexp
from sklearn.exceptions import ConvergenceWarning
from sklearn.mixture import GaussianMixture


def log_gaussian(X, mean, cov):
    """Given: log N(x; mean, cov) for every row of X, through the Cholesky factor of cov."""
    L = np.linalg.cholesky(cov)
    z = np.linalg.solve(L, (X - mean).T)
    return -0.5 * (z ** 2).sum(axis=0) - np.log(np.diag(L)).sum() - 0.5 * X.shape[1] * np.log(2 * np.pi)


def em_step(X, weights, means, covs, floor=1e-6):
    """One EM iteration. X: (n, d). weights (k,), means (k, d), covs (k, d, d): the parameters you are given.

    E-step: resp[i, j] = p(z_i = j | x_i), from log weights[j] + log_gaussian(...) and a logsumexp over j.
    M-step, with n_j = sum over i of resp[i, j]: weights n_j / n; means the resp-weighted mean of X;
    covs the resp-weighted covariance around the new means, divided by n_j, plus floor on the diagonal.
    Return (weights, means, covs, resp, loglik), loglik the mean over i of log p(x_i) under the given parameters.
    """
    log_p = np.stack([np.log(w) + log_gaussian(X, m, c) for w, m, c in zip(weights, means, covs)], axis=1)
    log_px = logsumexp(log_p, axis=1)
    resp = np.exp(log_p - log_px[:, None])
    n_j = resp.sum(axis=0)
    new_means = resp.T @ X / n_j[:, None]
    new_covs = np.stack([(resp[:, j, None] * (X - new_means[j])).T @ (X - new_means[j]) / n_j[j] + floor * np.eye(X.shape[1])
                         for j in range(len(weights))])
    return n_j / len(X), new_means, new_covs, resp, float(log_px.mean())


def check():
    rng = np.random.default_rng(43)
    for n, d, k, floor in ((50, 2, 3, 1e-6), (80, 4, 2, 0.05), (40, 3, 4, 1e-3)):
        X = rng.standard_normal((n, d)) @ rng.standard_normal((d, d)) + rng.uniform(-5, 5, d)
        weights = rng.dirichlet(np.ones(k) * 2)
        means = X[rng.choice(n, k, replace=False)]
        A = rng.standard_normal((k, d, d))
        covs = A @ A.transpose(0, 2, 1) + 0.3 * np.eye(d)
        w2, m2, c2, resp, loglik = em_step(X, weights, means, covs, floor)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            gm = GaussianMixture(k, covariance_type="full", reg_covar=floor, max_iter=1, tol=0.0, weights_init=weights,
                                 means_init=means, precisions_init=np.linalg.inv(covs)).fit(X)
        where = f"{n} points in {d}-D, k = {k}, floor {floor}"
        for name, mine, ref in (("weights", w2, gm.weights_), ("means", m2, gm.means_), ("covs", c2, gm.covariances_)):
            assert np.shape(mine) == ref.shape and np.allclose(mine, ref, rtol=1e-7, atol=1e-9), f"{where}: {name} differ from GaussianMixture's"
        assert np.isclose(loglik, gm.lower_bound_), f"{where}: loglik should be the mean log p(x) under the given parameters"
        assert np.allclose(np.asarray(resp).sum(axis=1), 1), f"{where}: each row of resp must sum to 1"
        lls = []
        for _ in range(30):  # with no floor, each M-step maximizes exactly, so EM never lowers the likelihood
            w2, m2, c2, _, ll = em_step(X, w2, m2, c2, 0.0)
            lls.append(ll)
        assert np.all(np.diff(lls) > -1e-9), f"{where}: the log-likelihood fell during EM with floor 0"
    print("check: PASS")


if __name__ == "__main__":
    check()
