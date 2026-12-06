"""Heavy correctness checks (no GUI). Run: python test_stress.py   (about 30 s, n = 10 BFS is the slow part)

Cross-checks the engine, Alg 1 and Alg 2 against independent implementations and against the
numbers claimed in the Part I report.
"""
import random
import time

from engine import (Game, start_state, goal_state, legal_moves, apply_move, undo_move,
                    is_goal, tops)
from alg1_decrease_conquer import solve_alg1
from alg2_bfs import bfs_solve_stats, build_distance_table, best_hint

OPT = {1: 1, 2: 3, 3: 5, 4: 9, 5: 13, 6: 17, 7: 25, 8: 33, 9: 41, 10: 49}   # Frame-Stewart / BFS
ALG1 = {1: 1, 2: 3, 3: 5, 4: 9, 5: 13, 6: 17, 7: 25, 8: 33, 9: 49, 10: 57}  # report table 5.5


def slow_legal(state):
    """Independent legality check built from explicit peg stacks (not the engine's shortcut)."""
    stacks = {p: [] for p in (1, 2, 3, 4)}
    for disk in range(len(state), 0, -1):          # biggest first -> bottom of stack
        stacks[state[disk - 1]].append(disk)
    out = set()
    for a in stacks:
        if not stacks[a]:
            continue
        d = stacks[a][-1]
        for b in stacks:
            if b != a and (not stacks[b] or stacks[b][-1] > d):
                out.add((d, a, b))
    return out


def test_engine_matches_independent_checker():
    rng = random.Random(1)
    checked = 0
    for n in (2, 3, 5, 8):
        s = start_state(n)
        for _ in range(5000):
            assert set(legal_moves(s)) == slow_legal(s), (n, s)
            m = rng.choice(legal_moves(s))
            t = apply_move(s, m)
            assert undo_move(t, m) == s
            s = t
            checked += 1
    print(f"  {checked} random states agree with the independent checker")


def test_illegal_moves_rejected():
    g = Game(4)
    assert not g.move(2, 3)                         # nothing to move from an empty peg
    assert g.move(1, 2) and g.move(1, 3)            # disk 1 -> peg 2, disk 2 -> peg 3
    snapshot = (g.state, g.moves_made)
    assert not g.move(1, 2)                         # disk 3 onto disk 1
    assert not g.move(1, 3)                         # disk 3 onto disk 2
    assert (g.state, g.moves_made) == snapshot      # rejected moves change nothing
    assert g.undo() and g.undo()
    assert g.state == start_state(4) and not g.undo()


def test_alg1_all_n_legal_and_counts():
    for n in range(1, 13):
        moves = solve_alg1(n)
        s = start_state(n)
        for m in moves:
            s = apply_move(s, m)                    # raises if illegal
        assert is_goal(s)
        if n in ALG1:
            assert len(moves) == ALG1[n], (n, len(moves))
    print("  Alg 1 legal and goal-reaching for n = 1..12")


def test_report_recurrence_and_bounds():
    R = {1: 1, 2: 3}
    for n in range(3, 61):
        k = n // 2
        R[n] = 2 * R[k] + 2 ** (n - k) - 1
    for n in range(1, 13):
        assert R[n] == len(solve_alg1(n)), n        # recurrence = what the code really does
    for n in range(1, 61):
        c = -(-n // 2)                              # ceil(n/2)
        assert 2 ** c - 1 <= R[n] <= 3 * 2 ** c, (n, R[n])
    print(f"  Report bounds 2^ceil(n/2)-1 <= R(n) <= 3*2^ceil(n/2) hold for n = 1..60; R(40) = {R[40]:,}")


def test_bfs_optimal_values():
    for n in range(1, 10):
        t = time.time()
        path, seen = bfs_solve_stats(n)
        assert len(path) == OPT[n], (n, len(path))
        s = start_state(n)
        for m in path:
            s = apply_move(s, m)
        assert is_goal(s)
        print(f"  BFS n={n}: {len(path)} moves, {seen:,}/{4 ** n:,} states seen, {time.time() - t:.2f}s")


def test_n10_confirms_report_table():
    t = time.time()
    path, _ = bfs_solve_stats(10)
    assert len(path) == OPT[10] == 49 and len(solve_alg1(10)) == 57
    print(f"  n=10: optimal 49 (BFS) vs Alg 1 57, matches report ({time.time() - t:.1f}s)")


def test_distance_table_is_consistent():
    for n in (3, 5, 6):
        dist = build_distance_table(n)
        assert len(dist) == 4 ** n and dist[goal_state(n)] == 0
        assert dist[start_state(n)] == OPT[n]
        for s, d in dist.items():                   # every neighbour differs by at most 1
            for m in legal_moves(s):
                assert abs(dist[apply_move(s, m)] - d) <= 1
            if s != goal_state(n):
                assert any(dist[apply_move(s, m)] == d - 1 for m in legal_moves(s))
    print("  distance tables consistent for n = 3, 5, 6")


def test_every_hint_reaches_goal_optimally():
    n = 5
    dist = build_distance_table(n)
    for s0 in dist:                                 # all 1024 states, not just the start
        s, steps = s0, 0
        while s != goal_state(n):
            s = apply_move(s, best_hint(dist, s))
            steps += 1
        assert steps == dist[s0]
    print(f"  hints from all {len(dist):,} states of n=5 reach the goal in exactly dist moves")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            print(name)
            fn()
            print("PASS", name)
