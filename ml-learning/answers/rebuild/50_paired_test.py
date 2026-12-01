"""Lab 50 rebuild: the paired t-test, written from memory.

Reference body (answers only). The learner's stub is m11-training-dynamics/rebuild/50_paired_test.py.
Run, from the module folder:
    python rebuild/50_paired_test.py
check() compares with scipy.stats.ttest_rel (the statistic, the two-sided p-value and the 95% confidence
interval), never with this lab's results.
"""
import math

import numpy as np
from scipy import stats


def paired_t(a, b, confidence=0.95):
    """Paired t-test of a against b: run k of a and run k of b share their seeds.

    d = a - b, element by element, with n entries. t = mean(d) / (sd(d) / sqrt(n)), where sd divides by n - 1.
    The p-value is two-sided, from a t distribution with n - 1 degrees of freedom (use scipy.stats.t.sf).
    The interval is mean(d) +/- q * sd(d) / sqrt(n), with q the (1 + confidence) / 2 quantile of the same
    t distribution (use scipy.stats.t.ppf). Nothing else from scipy.stats.
    Return (t, p, (low, high)).
    """
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(d)
    se = d.std(ddof=1) / math.sqrt(n)
    t = d.mean() / se
    p = 2 * stats.t.sf(abs(t), n - 1)
    q = stats.t.ppf((1 + confidence) / 2, n - 1)
    return t, p, (d.mean() - q * se, d.mean() + q * se)


def check():
    rng = np.random.default_rng(0)
    for trial in range(30):
        n = int(rng.integers(3, 60))
        base = rng.normal(10.0, 3.0, n)  # a large part shared by both members of a pair
        a = base + rng.normal(0, 1.0, n)
        b = base + rng.normal(rng.choice([0.0, 0.5, -2.0]), 1.0, n)
        conf = (0.95, 0.9, 0.99)[trial % 3]
        t, p, (lo, hi) = paired_t(a, b, conf)
        ref = stats.ttest_rel(a, b)
        ci = ref.confidence_interval(conf)
        assert math.isclose(t, ref.statistic, rel_tol=1e-9), f"trial {trial}: t {t} vs ttest_rel {ref.statistic}"
        assert math.isclose(p, ref.pvalue, rel_tol=1e-7, abs_tol=1e-300), f"trial {trial}: p {p} vs ttest_rel {ref.pvalue}"
        assert math.isclose(lo, ci.low, rel_tol=1e-9) and math.isclose(hi, ci.high, rel_tol=1e-9), \
            f"trial {trial}: interval ({lo}, {hi}) vs ttest_rel ({ci.low}, {ci.high}) at {conf}"
    print("check: PASS (30 paired fixtures: t, p and the interval match scipy.stats.ttest_rel)")


if __name__ == "__main__":
    check()
