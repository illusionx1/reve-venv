"""Phase 1: core game engine for Reve's Puzzle (4-peg Tower of Hanoi).

State = tuple P of length n, where P[i] is the peg (1..4) holding disk i+1.
Disk 1 is the smallest, disk n the biggest. Start = all on peg 1, goal = all on peg 4.
A move is a tuple (disk, from_peg, to_peg).
"""

PEGS = (1, 2, 3, 4)
START_PEG = 1
GOAL_PEG = 4


def start_state(n):
    return (START_PEG,) * n


def goal_state(n):
    return (GOAL_PEG,) * n


def is_goal(state):
    return all(p == GOAL_PEG for p in state)


def tops(state):
    """Return {peg: smallest disk number on that peg} (pegs with no disk are absent)."""
    top = {}
    for i, peg in enumerate(state):
        if peg not in top:          # disks scanned smallest first
            top[peg] = i + 1
    return top


def legal_moves(state):
    """All legal moves from a state as (disk, from_peg, to_peg)."""
    top = tops(state)
    moves = []
    for a, d in top.items():
        for b in PEGS:
            if b != a and (b not in top or top[b] > d):
                moves.append((d, a, b))
    return moves


def is_legal(state, move):
    return move in legal_moves(state)


def apply_move(state, move):
    """Return the new state after a move. Raises ValueError if illegal."""
    if not is_legal(state, move):
        raise ValueError(f"Illegal move {move} from {state}")
    d, _, b = move
    s = list(state)
    s[d - 1] = b
    return tuple(s)


def undo_move(state, move):
    """Return the state before `move` was applied."""
    d, a, _ = move
    s = list(state)
    s[d - 1] = a
    return tuple(s)


def peg_stacks(state):
    """Peg -> list of disks bottom-to-top (biggest first). Handy for drawing."""
    stacks = {p: [] for p in PEGS}
    for i in range(len(state) - 1, -1, -1):
        stacks[state[i]].append(i + 1)
    return stacks


class Game:
    """Playable game session with move counter, undo and reset."""

    def __init__(self, n):
        self.n = n
        self.reset()

    def reset(self):
        self.state = start_state(self.n)
        self.history = []

    @property
    def moves_made(self):
        return len(self.history)

    @property
    def solved(self):
        return is_goal(self.state)

    def move(self, from_peg, to_peg):
        """Move the top disk of from_peg to to_peg. Returns True if the move was legal."""
        d = tops(self.state).get(from_peg)
        if d is None:
            return False
        m = (d, from_peg, to_peg)
        if not is_legal(self.state, m):
            return False
        self.state = apply_move(self.state, m)
        self.history.append(m)
        return True

    def undo(self):
        if not self.history:
            return False
        self.state = undo_move(self.state, self.history.pop())
        return True
