"""Lab 42 rebuild: multinomial Naive Bayes with Laplace smoothing, in log space, written from memory.

Write the bodies of nb_fit() and nb_joint_log() (about 6 lines in all), then run: python rebuild/42_naive_bayes.py
check() compares with scikit-learn's MultinomialNB, never with the lab's results.
"""
import warnings

import numpy as np
from scipy import sparse
from sklearn.naive_bayes import MultinomialNB


def nb_fit(X, y, alpha):
    """Fit multinomial Naive Bayes with Laplace smoothing. X: (n, V) scipy.sparse word counts. y: (n,) labels 0 to k - 1.

    Return (log_prior, log_lik): log_prior (k,) is the log of each class's share of the documents, and log_lik (k, V) is
        log p(word v | class c) = log( (count of v in class c + alpha) / (all words in class c + alpha * V) ).
    With alpha = 0, an unseen word gives -inf: return it, do not raise.
    """
    k = int(y.max()) + 1
    counts = np.vstack([np.asarray(X[y == c].sum(axis=0)).ravel() for c in range(k)])
    with np.errstate(divide="ignore"):
        log_lik = np.log(counts + alpha) - np.log(counts.sum(axis=1, keepdims=True) + alpha * X.shape[1])
    return np.log(np.bincount(y, minlength=k) / len(y)), log_lik


def nb_joint_log(X, log_prior, log_lik):
    """(n, k) joint log-likelihoods log p(c) + sum over v of X[i, v] log p(v | c). X sparse: only present words count."""
    return np.asarray(X @ log_lik.T) + log_prior


def check():
    rng = np.random.default_rng(42)
    for n, V, k in ((30, 15, 2), (60, 40, 3), (25, 200, 2)):
        X = sparse.csr_matrix(rng.poisson(0.7, (n + 10, V)) * (rng.random((n + 10, V)) < 0.4))
        y = rng.permutation(np.arange(n) % k)  # every class present, unequal shares when k does not divide n
        for alpha in (1.0, 0.1, 0.0):
            prior, lik = nb_fit(X[:n], y, alpha)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # alpha = 0: log(0)
                ref = MultinomialNB(alpha=alpha, force_alpha=True).fit(X[:n], y)
                ref_joint = ref.predict_joint_log_proba(X[n:])
            where = f"{n} documents, {V} words, {k} classes, alpha {alpha}"
            assert np.allclose(prior, ref.class_log_prior_), f"{where}: log_prior differs from MultinomialNB.class_log_prior_"
            assert np.shape(lik) == (k, V) and np.allclose(lik, ref.feature_log_prob_), f"{where}: log_lik differs from MultinomialNB.feature_log_prob_"
            joint = np.asarray(nb_joint_log(X[n:], prior, lik))
            assert not np.isnan(joint).any(), f"{where}: NaN in the joint log-likelihood (a word a document lacks must add nothing)"
            assert np.allclose(joint, ref_joint), f"{where}: the joint log-likelihood differs from MultinomialNB.predict_joint_log_proba"
    print("check: PASS")


if __name__ == "__main__":
    check()
