"""Phase 2a: Algorithm 1 (decrease-and-conquer), straight from the Part I report.

Hanoi4(n): move top k = floor(n/2) disks to spare1 (4 pegs), move the other n-k
disks to dst (3 pegs), move the k disks from spare1 onto dst (4 pegs).
Both functions return a list of moves (disk, from_peg, to_peg) instead of printing.
"""


def hanoi3(n, src, dst, spare, base=0, out=None):
    """Classic 3-peg Hanoi for disks base+1 .. base+n (disk base+n is the biggest)."""
    if out is None:
        out = []
    if n == 0:
        return out
    hanoi3(n - 1, src, spare, dst, base, out)
    out.append((base + n, src, dst))
    hanoi3(n - 1, spare, dst, src, base, out)
    return out


def hanoi4(n, src, dst, spare1, spare2, out=None):
    """4-peg Reve's puzzle for disks 1..n using k = floor(n/2)."""
    if out is None:
        out = []
    if n == 0:
        return out
    if n == 1:
        out.append((1, src, dst))
        return out
    k = n // 2
    hanoi4(k, src, spare1, dst, spare2, out)             # Step 1 (4 pegs)
    hanoi3(n - k, src, dst, spare2, base=k, out=out)     # Step 2 (3 pegs, spare1 blocked)
    hanoi4(k, spare1, dst, src, spare2, out)             # Step 3 (4 pegs)
    return out


def solve_alg1(n):
    """Full solution from peg 1 to peg 4. Starts with Hanoi4(n, 1, 4, 2, 3)."""
    return hanoi4(n, 1, 4, 2, 3)
