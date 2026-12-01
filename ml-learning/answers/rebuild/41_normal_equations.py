"""Lab 41 rebuild: closed-form least squares with an optional ridge penalty, written from memory.

Write the body of normal_equations() (about 6 lines), then run: python rebuild/41_normal_equations.py
check() compares with scikit-learn's LinearRegression and Ridge, never with the lab's results.
"""
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge


def normal_equations(X, y, ridge=0.0):
    """Least squares with an intercept, in closed form. X: (n, d) features, no column of ones. y: (n,).

    Centre first: subtract the column means of X and the mean of y. Then solve
        (Xc^T Xc + ridge * I) w = Xc^T yc
    with np.linalg.solve (no matrix inverse). The intercept is mean(y) - mean(X) . w, so the penalty never
    touches it, as in scikit-learn's Ridge. Return (intercept, w), a float and a (d,) array.
    """
    x_mean, y_mean = X.mean(axis=0), y.mean()
    Xc, yc = X - x_mean, y - y_mean
    w = np.linalg.solve(Xc.T @ Xc + ridge * np.eye(X.shape[1]), Xc.T @ yc)
    return float(y_mean - x_mean @ w), w


def check():
    rng = np.random.default_rng(41)
    for n, d in ((50, 3), (200, 8), (40, 12)):
        X = rng.standard_normal((n, d)) * rng.uniform(0.1, 100, d) + rng.uniform(-50, 50, d)  # mixed scales and offsets
        y = X @ rng.standard_normal(d) + 3.0 + rng.standard_normal(n)
        b, w = normal_equations(X, y)
        lr = LinearRegression().fit(X, y)
        assert np.allclose(w, lr.coef_, rtol=1e-6, atol=1e-8), f"{n} x {d}, ridge 0: coefficients differ from LinearRegression"
        assert np.isclose(b, lr.intercept_, rtol=1e-6, atol=1e-6), f"{n} x {d}, ridge 0: intercept differs from LinearRegression"
        for ridge in (0.5, 50.0):
            b, w = normal_equations(X, y, ridge)
            rr = Ridge(alpha=ridge).fit(X, y)
            assert np.allclose(w, rr.coef_, rtol=1e-6, atol=1e-8), f"{n} x {d}, ridge {ridge}: coefficients differ from Ridge"
            assert np.isclose(b, rr.intercept_, rtol=1e-6, atol=1e-6), f"{n} x {d}, ridge {ridge}: intercept differs from Ridge"
    X2 = np.column_stack([X, X[:, 0]])  # an exact copy of one column: only the ridge version has one answer
    b, w = normal_equations(X2, y, 1.0)
    rr = Ridge(alpha=1.0).fit(X2, y)
    assert np.allclose(w, rr.coef_, rtol=1e-6, atol=1e-8) and np.isclose(b, rr.intercept_), "a copied column, ridge 1: differs from Ridge"
    assert np.isclose(w[0], w[-1]), "a copied column, ridge 1: the two copies should get the same coefficient"
    print("check: PASS")


if __name__ == "__main__":
    check()
