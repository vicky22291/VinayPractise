"""47. MDPs and value iteration. Plan in a synthetic slippery cliff world: the Bellman optimality update, sweeps to converge at two discounts, an exact check, a simulated check, and a reward with the wrong sign.

Modes: --download, --smoke, --baseline (P1), --change (P2), --break (P3).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "labkit.py").exists())))
import labkit  # before numpy: it seeds numpy's generator
import numpy as np

args = labkit.start(lab=47, device="cpu")
ROWS, COLS = 4, 12  # Sutton and Barto's cliff walk, Example 6.6: 48 cells
START, GOAL = (3, 0), (3, 11)  # bottom-left and bottom-right corners
CLIFF = {(3, c) for c in range(1, COLS - 1)}  # the 10 bottom cells between them
MOVES = ((-1, 0), (0, 1), (1, 0), (0, -1))  # actions 0 to 3: up, right, down, left
SLIP = 0.1  # with this probability the move you chose is replaced by one of the 4 moves, drawn uniformly
STEP, FALL = -1.0, -100.0  # reward for every move; reward for a move into the cliff, which also puts you back on START
TOL, CAP = 1e-6, 10_000  # stop when no value moved more than TOL in a sweep; give up after CAP sweeps
EPISODES, MAX_STEPS = 10_000, 1000  # the simulated check: episodes of the greedy policy, each cut off after MAX_STEPS moves
N = ROWS * COLS


def cell(s):
    return divmod(s, COLS)


def tables(step):
    """NEXT[s, m] and REW[s, m]: the cell you land in and the reward you get when move m actually happens in cell s."""
    nxt, rew = np.zeros((N, 4), int), np.zeros((N, 4))
    for s in range(N):
        r, c = cell(s)
        for m, (dr, dc) in enumerate(MOVES):
            if (r, c) == GOAL or (r, c) in CLIFF:  # the goal is absorbing: you stay, and nothing more is paid
                nxt[s, m], rew[s, m] = s, 0.0  # cliff cells are never occupied (a fall puts you on START), so they stay at V = 0
                continue
            nr, nc = min(max(r + dr, 0), ROWS - 1), min(max(c + dc, 0), COLS - 1)  # a wall keeps you where you are
            if (nr, nc) in CLIFF:
                nxt[s, m], rew[s, m] = START[0] * COLS + START[1], FALL
            else:
                nxt[s, m], rew[s, m] = nr * COLS + nc, step
    return nxt, rew


def mdp(slip=SLIP, step=STEP):
    """P[s, a, s'] and R[s, a]: the transition probabilities and the expected reward of action a in cell s."""
    nxt, rew = tables(step)
    P, R = np.zeros((N, 4, N)), np.zeros((N, 4))
    for a in range(4):
        for m in range(4):
            p = (1 - slip) * (m == a) + slip / 4  # Q: with SLIP = 0.1, what is the chance that a move right along row 2 ends in the cliff?
            P[np.arange(N), a, nxt[:, m]] += p
            R[:, a] += p * rew[:, m]
    return P, R


def value_iteration(P, R, gamma):
    """Bellman optimality sweeps from V = 0. Returns V, the greedy policy and the sweep count (None if CAP was hit)."""
    V = np.zeros(N)
    for sweep in range(1, CAP + 1):
        q = R + gamma * P @ V  # Q: in words, what does q[s, a] hold? And what is V at START after the first sweep?
        new = q.max(axis=1)
        change = np.abs(new - V).max()
        V = new
        if change < TOL:  # Q: when this is true, how far can V still be from the optimal V*, at gamma 0.9?
            return V, q.argmax(axis=1), sweep
    return V, q.argmax(axis=1), None


def exact_gap(P, R, gamma, V, pi):
    """The largest gap between V and the exact value of the greedy policy: solve (I - gamma P_pi) v = R_pi."""
    idx = np.arange(N)
    v = np.linalg.solve(np.eye(N) - gamma * P[idx, pi], R[idx, pi])
    return np.abs(V - v).max()


def route(pi):
    """Follow the greedy actions from START as if nothing ever slipped, for at most 2 x 48 moves.
    Returns the cells visited, whether it reached GOAL, and whether one of its moves went into the cliff."""
    nxt, rew = tables(STEP)
    s, cells, fell = START[0] * COLS + START[1], [], False
    for _ in range(2 * N):
        cells.append(cell(s))
        if cell(s) == GOAL:
            return cells, True, fell
        fell |= rew[s, pi[s]] == FALL
        s = nxt[s, pi[s]]
    return cells, False, fell


def route_gap(cells):
    """Rows between the route and the cliff, at its closest point over columns 1 to 10 (1 means it walks along the edge)."""
    return min(ROWS - 1 - r for r, c in cells if 1 <= c <= COLS - 2)


def simulate(pi, gamma, step, episodes, rng):
    """Run the greedy policy in the slippery world. Returns the mean discounted return, the share of episodes
    that fell at least once, the share that reached GOAL, and the mean moves to GOAL among those that did."""
    nxt, rew = tables(step)
    s = np.full(episodes, START[0] * COLS + START[1])
    ret, fell, steps = np.zeros(episodes), np.zeros(episodes, bool), np.zeros(episodes)
    done = np.zeros(episodes, bool)
    for t in range(MAX_STEPS):
        slipped = rng.random(episodes) < SLIP
        m = np.where(slipped, rng.integers(0, 4, episodes), pi[s])  # the move that actually happens
        r = rew[s, m]
        ret += np.where(done, 0.0, gamma ** t * r)
        fell |= ~done & (r == FALL)
        steps += ~done
        s = nxt[s, m]
        done |= s == GOAL[0] * COLS + GOAL[1]
        if done.all():
            break
    reached = steps[done].mean() if done.any() else float("nan")
    return ret.mean(), fell.mean(), done.mean(), reached


def report(mode, P, R, gamma, step, rng, sweeps_name):
    """Solve the world, print the sweep count under sweeps_name, then the checks. Returns pi, the sweep count and the greedy route."""
    V, pi, sweeps = value_iteration(P, R, gamma)
    labkit.result(sweeps_name, sweeps if sweeps is not None else "none", unit="sweeps", gamma=gamma)
    labkit.result(f"{mode}.v_start", V[START[0] * COLS + START[1]], gamma=gamma)
    if sweeps is not None:
        labkit.result(f"{mode}.exact_gap", exact_gap(P, R, gamma, V, pi))  # value iteration vs numpy.linalg.solve
    cells, reached, fell_route = route(pi)
    labkit.result(f"{mode}.route_reaches_goal", reached)
    if reached and not fell_route:
        labkit.result(f"{mode}.route_gap", route_gap(cells), unit="rows")
        labkit.result(f"{mode}.route_moves", len(cells) - 1, unit="moves")
    episodes = 100 if labkit.smoke() else EPISODES
    mc, fell, goal, moves = simulate(pi, gamma, step, episodes, rng)
    labkit.result(f"{mode}.sim_return", mc, n=episodes, gamma=gamma)  # compare with v_start
    labkit.result(f"{mode}.sim_fall_share", fell, unit="fraction")
    labkit.result(f"{mode}.sim_goal_share", goal, unit="fraction", max_steps=MAX_STEPS)
    labkit.result(f"{mode}.sim_moves_to_goal", moves, unit="moves")
    return pi, sweeps, (cells, reached, fell_route)


if args.mode == "download":
    sys.exit(print("NOTHING to fetch: the cliff world is synthetic, built at run time from the constants at the top"))

rng = np.random.default_rng(args.seed)  # only the simulated check is random; value iteration is not
p1 = None

if args.mode in ("baseline", "smoke"):  # P1: gamma 0.9 in the slippery world; first the same world with no slip
    _, pi0, sweeps0 = value_iteration(*mdp(slip=0.0), 0.9)
    labkit.result("baseline.det_sweeps", sweeps0, unit="sweeps", gamma=0.9, slip=0.0)
    labkit.result("baseline.det_route_gap", route_gap(route(pi0)[0]), unit="rows", slip=0.0)
    _, p1, _ = report("baseline", *mdp(), 0.9, STEP, rng, "P1.sweeps")

if args.mode in ("change", "smoke"):  # P2: gamma 0.99, the same world
    _, sweeps, _ = report("change", *mdp(), 0.99, STEP, rng, "P2.sweeps")
    p1 = p1 if labkit.smoke() else labkit.prior("P1.sweeps")  # from your --baseline run with the same seed
    if p1 is None:
        print("NOTE run --baseline with this seed first to get P2.sweeps_ratio", flush=True)
    else:
        labkit.result("P2.sweeps_ratio", sweeps / p1, unit="x")

if args.mode in ("break", "smoke"):  # P3: +1 per move instead of -1, gamma 0.99; then the same at gamma 1
    pi, _, (cells, reached, fell) = report("break", *mdp(step=+1.0), 0.99, +1.0, rng, "break.sweeps")
    if fell:  # P3 reads the greedy route with no slips, the same route the route_* lines describe
        verdict = "cliff"
    elif reached:
        verdict = "same_route" if cells == route(value_iteration(*mdp(), 0.99)[1])[0] else "different_route"
    else:
        verdict = "never_enters_goal"
    labkit.result("P3.behaviour", verdict)
    V1, _, sweeps1 = value_iteration(*mdp(step=+1.0), 1.0)  # no discount at all
    labkit.result("break.gamma1_sweeps", sweeps1 if sweeps1 is not None else "none", unit="sweeps", cap=CAP)
    labkit.result("break.gamma1_v_start", V1[START[0] * COLS + START[1]], sweeps=CAP if sweeps1 is None else sweeps1)
