"""41. Linear regression three ways. One least-squares problem, California housing, solved by the normal equations, by batch gradient descent and by Newton's method; then on raw, unscaled features; then with one feature copied and fit by lstsq.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy: it seeds numpy's generator and sets cache defaults
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

args = labkit.start(lab=41, device="cpu")
DATA_ID, TARGET, UNIT = 537, "median_house_value", 1e5  # OpenML "houses": California housing; predict the value in $100,000
TOL, CAP = 0.01, 100_000  # gradient descent counts steps until its training MSE is within 1% of the closed form; at most CAP steps
CHECKPOINTS = (1_000, 10_000, 100_000)  # --change also records the raw run's training MSE at these steps
NEWTON_TOL, NEWTON_CAP = 1e-10, 50  # Newton stops when the gradient norm, relative to the one at theta = 0, is below NEWTON_TOL
COPY = "median_income"  # --break appends an exact copy of this standardized column
HUGE, RIDGE = 1000, 1.0  # --break: "huge" means a coefficient above 1,000 x the largest one without the copy; ridge adds 1.0


def download():
    print(f"OPENML {DATA_ID} {len(labkit.openml(DATA_ID))} rows cached in {labkit.DATA / 'openml'}")


def load_data(seed, smoke=False):
    """The 8 raw features and the median house value in $100,000, split 80/20 at random_state = seed."""
    frame = labkit.openml(DATA_ID)
    y = frame[TARGET].to_numpy(np.float64) / UNIT
    features = frame.drop(columns=TARGET)
    X_tr, X_te, y_tr, y_te = train_test_split(features.to_numpy(np.float64), y, test_size=0.2, random_state=seed)
    if smoke:  # tiny data, the same code path
        X_tr, y_tr, X_te, y_te = X_tr[:2000], y_tr[:2000], X_te[:500], y_te[:500]
    return X_tr, y_tr, X_te, y_te, list(features.columns)


def design(X, mean=None, std=None):
    """A column of ones (the intercept) and the features; with mean and std, each feature is standardized first."""
    if mean is not None:
        X = (X - mean) / std
    return np.column_stack([np.ones(len(X)), X])


def mse(X, y, theta):
    return float(np.mean((X @ theta - y) ** 2))


def condition_number(X):
    """lambda_max / lambda_min of the Hessian X^T X / n of J = MSE / 2."""
    eig = np.linalg.eigvalsh(X.T @ X / len(X))
    return eig[-1] / eig[0]


def normal_equations(X, y, ridge=0.0):
    """Closed-form least squares: solve (X^T X + ridge I') theta = X^T y, where I' is the identity with 0 for the intercept."""
    penalty = ridge * np.eye(X.shape[1])
    penalty[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + penalty, X.T @ y)  # Q: what must be true of the columns of X for this to have exactly one answer?


def gradient_descent(X, y, steps, stop_at=None):
    """Batch gradient descent on J = MSE / 2 from theta = 0, learning rate 1 / lambda_max of the Hessian X^T X / n.

    Returns theta and the training MSE after every step. With stop_at, it stops at the first step whose MSE is at most stop_at.
    """
    n = len(y)
    lr = 1.0 / np.linalg.eigvalsh(X.T @ X / n)[-1]  # half of 2 / lambda_max, the edge where the steepest direction diverges
    theta, curve = np.zeros(X.shape[1]), []
    for _ in range(steps):
        theta -= lr * X.T @ (X @ theta - y) / n  # Q: along an eigenvector of the Hessian with eigenvalue lambda, by what factor does the error shrink per step?
        curve.append(mse(X, y, theta))
        if stop_at is not None and curve[-1] <= stop_at:
            break
    return theta, np.array(curve)


def newton(X, y, logistic=False):
    """Newton's method from theta = 0: theta := theta - H^-1 g, for least squares (J = MSE / 2) or for logistic regression
    (the mean log-loss). Stops when |g| is below NEWTON_TOL x |g at theta = 0|. Returns theta and the number of steps."""
    n, theta = len(y), np.zeros(X.shape[1])

    def grad_hess(theta):
        if not logistic:
            return X.T @ (X @ theta - y) / n, X.T @ X / n
        p = 1 / (1 + np.exp(-X @ theta))
        return X.T @ (p - y) / n, (X * (p * (1 - p))[:, None]).T @ X / n

    g0 = np.linalg.norm(grad_hess(theta)[0])
    for step in range(1, NEWTON_CAP + 1):
        g, H = grad_hess(theta)
        theta = theta - np.linalg.solve(H, g)  # Q: for least squares H does not depend on theta. After one step from theta = 0, where are you?
        if np.linalg.norm(grad_hess(theta)[0]) < NEWTON_TOL * g0:
            return theta, step
    return theta, None


def lstsq_outcome(theta, j, original, base_max):
    """Label what lstsq gave the copied column j and its copy (the last column), against the original coefficient.

    huge: a coefficient above HUGE x base_max. split_evenly: both copies within TOL x |original| of original / 2.
    one_takes_all: one copy within TOL x |original| of original, the other within TOL x |original| of 0. Else other.
    """
    a, b, tol = theta[j], theta[-1], TOL * abs(original)
    if not np.all(np.isfinite(theta)) or np.abs(theta).max() > HUGE * base_max:
        return "huge"
    if abs(a - original / 2) <= tol and abs(b - original / 2) <= tol:
        return "split_evenly"
    if min(abs(a - original) + abs(b), abs(b - original) + abs(a)) <= tol:
        return "one_takes_all"
    return "other"


def solve_outcome(A, y, A_test, y_test, base_max, base_test):
    """Record only: solve the normal equations on A. Returns (label, theta or None): error, or huge or normal
    coefficients crossed with a test MSE within 1% of base_test either way or off by more. Which label comes out
    depends on the BLAS and LAPACK build numpy uses, not on the data alone."""
    try:
        theta = normal_equations(A, y)
    except np.linalg.LinAlgError:
        return "error", None
    big = not np.all(np.isfinite(theta)) or np.abs(theta).max() > HUGE * base_max
    near = abs(mse(A_test, y_test, theta) / base_test - 1) <= TOL
    return ("huge" if big else "normal") + ("_within_1pct" if near else "_off_by_more"), theta


if args.mode == "download":
    sys.exit(download())

X_tr, y_tr, X_te, y_te, names = load_data(args.seed, smoke=labkit.smoke())
mean, std = X_tr.mean(axis=0), X_tr.std(axis=0)  # from the training rows only
A, A_test = design(X_tr, mean, std), design(X_te, mean, std)  # standardized features
cap = 2000 if labkit.smoke() else CAP

if args.mode in ("baseline", "smoke"):  # P1: standardized features, three solvers
    theta = normal_equations(A, y_tr)
    best = mse(A, y_tr, theta)
    labkit.result("baseline.train_mse", best, unit="($100k)^2")
    labkit.result("baseline.test_mse", mse(A_test, y_te, theta), unit="($100k)^2")
    labkit.result("baseline.condition_number", condition_number(A))
    _, curve = gradient_descent(A, y_tr, cap, stop_at=(1 + TOL) * best)
    labkit.result("P1.gd_steps", len(curve) if curve[-1] <= (1 + TOL) * best else "none", unit="steps", cap=cap)
    theta_n, steps = newton(A, y_tr)
    labkit.result("baseline.newton_steps_least_squares", steps if steps is not None else "none", unit="steps")
    labkit.result("baseline.newton_vs_closed_form", np.abs(theta_n - theta).max())  # largest coefficient gap
    y_bin = (y_tr > np.median(y_tr)).astype(np.float64)  # 1 = above the training median house value
    theta_l, steps = newton(A, y_bin, logistic=True)
    labkit.result("baseline.newton_steps_logistic", steps if steps is not None else "none", unit="steps")
    sk = LogisticRegression(C=np.inf, tol=1e-12, max_iter=10_000).fit(A[:, 1:], y_bin)  # no penalty, scikit-learn's lbfgs
    labkit.result("baseline.newton_vs_sklearn_logistic", np.abs(np.r_[sk.intercept_, sk.coef_[0]] - theta_l).max())
    acc = np.mean(((A_test @ theta_l) > 0) == (y_te > np.median(y_tr)))
    labkit.result("baseline.logistic_test_acc", acc, unit="fraction")

if args.mode in ("change", "smoke"):  # P2: the same gradient descent on raw, unscaled features
    t0 = labkit.clock()
    best = mse(A, y_tr, normal_equations(A, y_tr))
    _, curve = gradient_descent(A, y_tr, cap, stop_at=(1 + TOL) * best)  # P1's step count, recomputed at this seed
    budget = len(curve)
    labkit.result("change.budget_steps", budget, unit="steps")
    R, R_test = design(X_tr), design(X_te)  # raw features, the same intercept column
    theta_raw = normal_equations(R, y_tr)
    best_raw = mse(R, y_tr, theta_raw)
    labkit.result("change.condition_number", condition_number(R))
    labkit.result("change.closed_form_train_mse", best_raw, unit="($100k)^2")
    labkit.result("change.closed_form_test_mse", mse(R_test, y_te, theta_raw), unit="($100k)^2")
    _, raw_curve = gradient_descent(R, y_tr, cap)
    labkit.result("P2.mse_ratio", raw_curve[budget - 1] / best_raw, unit="x", steps=budget)
    for k in CHECKPOINTS:
        if k <= len(raw_curve):
            labkit.result(f"change.mse_ratio_at_{k}", raw_curve[k - 1] / best_raw, unit="x")
    within = np.flatnonzero(raw_curve <= (1 + TOL) * best_raw)
    labkit.result("change.gd_steps", int(within[0]) + 1 if len(within) else "none", unit="steps", cap=cap)
    theta_n, steps = newton(R, y_tr)
    labkit.result("change.newton_steps_least_squares", steps if steps is not None else "none", unit="steps")
    labkit.result("change.newton_mse_ratio", mse(R, y_tr, theta_n) / best_raw, unit="x")
    labkit.result("change.seconds", labkit.clock() - t0, smoke_ok=True, unit="s", device="cpu")

if args.mode in ("break", "smoke"):  # P3: an exact copy of one standardized feature, then lstsq; solve and ridge as record lines
    theta = normal_equations(A, y_tr)
    base_max, base_test = np.abs(theta).max(), mse(A_test, y_te, theta)
    j = 1 + names.index(COPY)  # column 0 is the intercept
    A2, A2_test = np.column_stack([A, A[:, j]]), np.column_stack([A_test, A_test[:, j]])
    labkit.result("break.rank_without_copy", int(np.linalg.matrix_rank(A)), columns=A.shape[1])
    labkit.result("break.rank_with_copy", int(np.linalg.matrix_rank(A2)), columns=A2.shape[1])
    cond = np.linalg.cond(A2.T @ A2)
    labkit.result("break.log10_cond_xtx", f"{np.log10(cond):.4g}" if np.isfinite(cond) else "inf")
    try:
        lst = np.linalg.lstsq(A2, y_tr, rcond=None)[0]  # minimum-norm least squares, by SVD
    except np.linalg.LinAlgError:
        labkit.result("P3.outcome", "error", copied=COPY)
    else:
        labkit.result("break.original_coef", theta[j], copied=COPY)
        labkit.result("break.lstsq_copy_coefs", f"{lst[j]:.6g},{lst[-1]:.6g}")
        labkit.result("break.lstsq_test_mse_ratio", mse(A2_test, y_te, lst) / base_test, unit="x")
        labkit.result("P3.outcome", lstsq_outcome(lst, j, theta[j], base_max), copied=COPY)
    label, theta2 = solve_outcome(A2, y_tr, A2_test, y_te, base_max, base_test)  # record only: depends on the BLAS/LAPACK build
    labkit.result("break.solve_outcome", label, copied=COPY)
    if theta2 is not None:
        labkit.result("break.solve_max_abs_coef", np.abs(theta2).max())
    counts = {}
    for k in range(1, A.shape[1]):  # the same solve for each of the 8 features in turn
        out, _ = solve_outcome(np.column_stack([A, A[:, k]]), y_tr, np.column_stack([A_test, A_test[:, k]]), y_te, base_max, base_test)
        counts[out.split("_")[0]] = counts.get(out.split("_")[0], 0) + 1
    for kind in ("error", "huge", "normal"):
        labkit.result(f"break.solve_copies_{kind}", counts.get(kind, 0), of=A.shape[1] - 1)
    fixed = normal_equations(A2, y_tr, ridge=RIDGE)  # X^T X + 1.0 I' is invertible
    labkit.result("break.ridge_copy_coefs", f"{fixed[j]:.6g},{fixed[-1]:.6g}", ridge=RIDGE)
    labkit.result("break.ridge_test_mse_ratio", mse(A2_test, y_te, fixed) / base_test, unit="x")
