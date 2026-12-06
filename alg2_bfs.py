"""Phase 2b: Algorithm 2 (brute-force BFS over all 4^n states).

bfs_solve(n, start)     - the report's algorithm: BFS from `start` with parent links,
                          returns the shortest list of moves to the goal.
build_distance_table(n) - one BFS from the GOAL (moves are reversible, so distances are
                          symmetric). Gives the true distance of every state, so hints
                          for any position cost O(12) afterwards. Use for n <= 8 or 9.
"""
from collections import deque

from engine import legal_moves, apply_move, start_state, goal_state


def _bfs(n, start=None):
    """Core BFS. Returns (path, discovered) where discovered = states seen before stopping."""
    start = start_state(n) if start is None else start
    goal = goal_state(n)
    if start == goal:
        return [], 1
    parent = {start: None}                 # state -> (previous state, move)
    q = deque([start])
    while q:
        s = q.popleft()
        for m in legal_moves(s):
            t = apply_move(s, m)
            if t not in parent:
                parent[t] = (s, m)
                if t == goal:              # first time goal appears = fewest moves
                    path = []
                    while parent[t] is not None:
                        s2, m2 = parent[t]
                        path.append(m2)
                        t = s2
                    return path[::-1], len(parent)
                q.append(t)
    return None, len(parent)


def bfs_solve(n, start=None):
    return _bfs(n, start)[0]


def bfs_solve_stats(n, start=None):
    """Same as bfs_solve but also returns how many states BFS discovered."""
    return _bfs(n, start)


def build_distance_table(n):
    goal = goal_state(n)
    dist = {goal: 0}
    q = deque([goal])
    while q:
        s = q.popleft()
        for m in legal_moves(s):
            t = apply_move(s, m)
            if t not in dist:
                dist[t] = dist[s] + 1
                q.append(t)
    return dist


def optimal_moves(dist, state):
    """Fewest moves still needed from `state`."""
    return dist[state]


def best_hint(dist, state):
    """A legal move from `state` that gets one step closer to the goal."""
    d = dist[state]
    for m in legal_moves(state):
        if dist[apply_move(state, m)] == d - 1:
            return m
    return None
