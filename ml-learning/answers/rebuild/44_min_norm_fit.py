"""Lab 44 rebuild: minimum-norm least squares by SVD, with an optional ridge penalty, written from memory.

Write the body of min_norm_fit() (about 7 lines), then run: python rebuild/44_min_norm_fit.py
check() compares with numpy.linalg.pinv (rtol=None), numpy.linalg.lstsq and scikit-learn's Ridge, including a matrix with
singular values just above and just below the cutoff, never with the lab's results.
"""
import numpy as np
from sklearn.linear_model import Ridge


def min_norm_fit(F, Y, ridge=0.0):
    """Least squares B (p, k) for F (n, p) and Y (n, k), by the thin SVD F = U diag(s) V^T. No pinv, no lstsq.

    ridge = 0: B = V diag(1 / s) U^T Y over the singular values above max(n, p) x machine epsilon x the largest one;
    the others count as 0. That is the minimum-norm solution: it fits as well as any other, with the smallest |B|.
    ridge > 0: B = V diag(s / (s^2 + ridge)) U^T Y over every singular value.
    """
    U, s, Vt = np.linalg.svd(F, full_matrices=False)
    if ridge > 0:
        d = s / (s ** 2 + ridge)
    else:
        keep = s > max(F.shape) * np.finfo(F.dtype).eps * s[0]
        d = np.where(keep, 1 / np.where(keep, s, 1.0), 0.0)
    return Vt.T @ (d[:, None] * (U.T @ Y))


def near_cutoff(rng, n, p):
    """An n x p matrix with chosen singular values: 1 down to 1e-3, then one at 3 x and one at 0.3 x the cutoff
    max(n, p) x machine epsilon x the largest singular value. A fit must keep the first and drop the second."""
    k = min(n, p)
    U, V = np.linalg.qr(rng.standard_normal((n, k)))[0], np.linalg.qr(rng.standard_normal((p, k)))[0]
    cut = max(n, p) * np.finfo(np.float64).eps
    return (U * np.r_[np.geomspace(1.0, 1e-3, k - 2), 3 * cut, 0.3 * cut]) @ V.T


def check():
    rng = np.random.default_rng(44)
    for n, p in ((40, 10), (40, 40), (40, 120)):
        F, Y = rng.standard_normal((n, p)), rng.standard_normal((n, 3))
        B = min_norm_fit(F, Y)
        assert np.shape(B) == (p, 3), f"{n} x {p}: B has shape {np.shape(B)}, expected ({p}, 3)"
        assert np.allclose(B, np.linalg.pinv(F, rtol=None) @ Y, atol=1e-8), f"{n} x {p}, ridge 0: differs from numpy.linalg.pinv"
        assert np.allclose(B, np.linalg.lstsq(F, Y, rcond=None)[0], atol=1e-8), f"{n} x {p}, ridge 0: differs from numpy.linalg.lstsq"
        for ridge in (0.1, 10.0):
            ref = Ridge(alpha=ridge, fit_intercept=False, solver="svd").fit(F, Y).coef_.T
            assert np.allclose(min_norm_fit(F, Y, ridge), ref, atol=1e-8), f"{n} x {p}, ridge {ridge}: differs from Ridge"
    F = rng.standard_normal((40, 10))
    F = np.column_stack([F, F[:, :3]])  # three copied columns: rank 10, not 13
    Y = rng.standard_normal((40, 2))
    B = min_norm_fit(F, Y)
    assert np.allclose(B, np.linalg.pinv(F, rtol=None) @ Y, atol=1e-8), "copied columns, ridge 0: differs from numpy.linalg.pinv"
    assert np.allclose(B[:3], B[10:], atol=1e-8), "copied columns, ridge 0: the minimum-norm fit splits each weight evenly between copies"
    for n, p in ((40, 60), (60, 40)):  # one singular value just above the cutoff, one just below
        F, Y = near_cutoff(rng, n, p), rng.standard_normal((n, 2))
        ref = np.linalg.pinv(F, rtol=None) @ Y  # rtol=None: the max(n, p) x epsilon cutoff, as lstsq(rcond=None)
        assert np.linalg.lstsq(F, Y, rcond=None)[2] == min(n, p) - 1, "fixture: lstsq should drop exactly one singular value"
        assert np.linalg.norm(np.linalg.pinv(F) @ Y - ref) > np.linalg.norm(ref), "fixture: pinv's legacy 1e-15 default should keep it"
        gap = np.linalg.norm(min_norm_fit(F, Y) - ref) / np.linalg.norm(ref)
        assert gap < 1e-8, f"{n} x {p}, singular values next to the cutoff: differs from pinv(rtol=None); check which ones you keep"
    print("check: PASS")


if __name__ == "__main__":
    check()
