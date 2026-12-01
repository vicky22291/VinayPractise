"""Lab 47 rebuild: value iteration, written from memory.

Write the body of value_iteration() (about 10 lines), then run: python rebuild/47_value_iteration.py
check() solves the Bellman equation of your greedy policy exactly with numpy.linalg.solve and compares,
then checks that no random policy beats yours. It never uses the lab's results.
"""
import numpy as np


def value_iteration(P, R, gamma, tol=1e-10, max_sweeps=100_000):
    """The optimal values of a finite MDP (Markov decision process), by Bellman optimality sweeps.

    P: (S, A, S) array, P[s, a, s2] is the chance that action a in state s lands in s2 (each P[s, a] sums to 1).
    R: (S, A) array, the expected reward of action a in state s. gamma: the discount, below 1.
    Start from V = 0. Each sweep updates every state at once:
        V(s) := max over a of [ R[s, a] + gamma * sum over s2 of P[s, a, s2] * V(s2) ]
    Stop after the first sweep in which no value moved by more than tol.
    Return (V, pi, sweeps): V of shape (S,), pi of shape (S,) the greedy action in each state (an int array),
    and the number of sweeps run, the last one included.
    """
    V = np.zeros(P.shape[0])
    for sweep in range(1, max_sweeps + 1):
        q = R + gamma * P @ V
        new = q.max(axis=1)
        change = np.abs(new - V).max()
        V = new
        if change < tol:
            break
    return V, q.argmax(axis=1), sweep


def exact_values(P, R, gamma, pi):
    """V of a fixed deterministic policy pi, exactly: solve (I - gamma * P_pi) v = R_pi with numpy.linalg.solve."""
    states = np.arange(P.shape[0])
    return np.linalg.solve(np.eye(P.shape[0]) - gamma * P[states, pi], R[states, pi])


def random_mdp(rng, S, A):
    P = rng.random((S, A, S)) ** 4  # uneven rows, so actions differ
    return P / P.sum(axis=2, keepdims=True), rng.normal(size=(S, A))


def check():
    rng = np.random.default_rng(47)
    for trial, (S, A, gamma) in enumerate([(5, 2, 0.5), (20, 3, 0.9), (30, 4, 0.95), (12, 2, 0.99)]):
        P, R = random_mdp(rng, S, A)
        V, pi, sweeps = value_iteration(P, R, gamma)
        V, pi = np.asarray(V, dtype=float), np.asarray(pi)
        assert V.shape == (S,) and pi.shape == (S,), f"trial {trial}: V shape {V.shape} and pi shape {pi.shape}, expected ({S},)"
        assert 1 < int(sweeps) < 100_000, f"trial {trial}: {sweeps} sweeps"
        exact = exact_values(P, R, gamma, pi)
        gap = np.abs(V - exact).max()
        assert gap < 1e-6, f"trial {trial}: V is {gap:.2e} away from numpy.linalg.solve for your greedy policy"
        for _ in range(50):  # no deterministic policy may do better anywhere
            other = exact_values(P, R, gamma, rng.integers(0, A, S))
            assert (other <= exact + 1e-8).all(), f"trial {trial}: a random policy beats your greedy policy"
        one_step = R + gamma * P @ exact  # pi must be greedy with respect to its own values
        assert np.allclose(one_step.max(axis=1), exact, atol=1e-6), f"trial {trial}: pi is not greedy for its own V"
    print("check: PASS")


if __name__ == "__main__":
    check()
