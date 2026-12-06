"""Run: python test_engine.py   (checks Phase 1 + 2 against the Part I report tables)"""
import time

from engine import (Game, start_state, goal_state, apply_move, is_goal,
                    legal_moves, peg_stacks)
from alg1_decrease_conquer import solve_alg1
from alg2_bfs import bfs_solve, build_distance_table, best_hint

ALG1 = {1: 1, 2: 3, 3: 5, 4: 9, 5: 13, 6: 17, 7: 25, 8: 33, 9: 49, 10: 57}
BFS = {1: 1, 2: 3, 3: 5, 4: 9, 5: 13, 6: 17, 7: 25, 8: 33, 9: 41}


def replay(n, moves):
    s = start_state(n)
    for m in moves:
        s = apply_move(s, m)          # raises if any move is illegal
    return s


def test_engine():
    s = start_state(3)
    assert len(legal_moves(s)) == 3                      # disk 1 to pegs 2, 3, 4
    g = Game(3)
    assert g.move(1, 2) and g.moves_made == 1
    assert not g.move(1, 2)                              # disk 2 onto smaller disk 1
    assert g.undo() and g.state == start_state(3)
    assert peg_stacks(start_state(3))[1] == [3, 2, 1]


def test_alg1():
    for n, expected in ALG1.items():
        moves = solve_alg1(n)
        assert len(moves) == expected, (n, len(moves))
        assert is_goal(replay(n, moves)), n
    # dry run from the report (n = 3)
    assert solve_alg1(3) == [(1, 1, 2), (2, 1, 3), (3, 1, 4), (2, 3, 4), (1, 2, 4)]


def test_bfs():
    for n, expected in BFS.items():
        t = time.time()
        moves = bfs_solve(n)
        assert len(moves) == expected, (n, len(moves))
        assert is_goal(replay(n, moves)), n
        print(f"  BFS n={n}: {len(moves)} moves, {time.time() - t:.2f}s")


def test_distance_table_and_hints():
    n = 6
    dist = build_distance_table(n)
    assert len(dist) == 4 ** n
    assert dist[start_state(n)] == 17
    s = start_state(n)
    for _ in range(17):                                  # follow hints to the goal
        s = apply_move(s, best_hint(dist, s))
    assert s == goal_state(n)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
