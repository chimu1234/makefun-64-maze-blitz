"""Tests for main.py: kit examples, brute-force cross-checks, edges."""

import random
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from main import solve_batch, solve_one

KIT = (Path(__file__).parent / "kit"
       / "u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit")


def brute(r, c, rows):
    """Independent plain BFS over (row, col) pairs."""
    s = e = None
    for y, row in enumerate(rows):
        if b"S" in row:
            s = (y, row.index(b"S"))
        if b"E" in row:
            e = (y, row.index(b"E"))
    dist = {s: 0}
    q = deque([s])
    while q:
        y, x = q.popleft()
        if (y, x) == e:
            return dist[(y, x)]
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if (0 <= ny < r and 0 <= nx < c and rows[ny][nx] != 35
                    and (ny, nx) not in dist):
                dist[(ny, nx)] = dist[(y, x)] + 1
                q.append((ny, nx))
    return -1


def random_maze(rng, r, c, wall_p):
    cells = [bytearray(b"#" if rng.random() < wall_p else b".")
             for _ in range(r * c)]
    s, e = rng.sample(range(r * c), 2)
    cells[s] = bytearray(b"S")
    cells[e] = bytearray(b"E")
    return [bytes(b"".join(cells[y * c:(y + 1) * c])) for y in range(r)]


def test_kit_examples():
    if not KIT.exists():
        return  # kit is not shipped in the repo; other tests still run
    for name in ("ex1-brief", "ex2-edges", "p1-practice"):
        data = (KIT / "examples" / "input" / f"{name}.in").read_bytes()
        want = (KIT / "examples" / "reference" / f"{name}.out").read_text()
        got = "\n".join(solve_batch(data)) + "\n"
        assert got == want, name


def test_random_small_vs_brute():
    rng = random.Random(20261212)
    checked = 0
    for wall_p in (0.0, 0.15, 0.3, 0.45, 0.6):
        for _ in range(400):
            r = rng.randint(2, 14)
            c = rng.randint(2, 14)
            rows = random_maze(rng, r, c, wall_p)
            assert solve_one(r, c, rows) == brute(r, c, rows), rows
            checked += 1
    assert checked == 2000


def test_random_large_vs_brute():
    rng = random.Random(777)
    for wall_p in (0.1, 0.3, 0.42):
        for _ in range(12):
            r = rng.randint(40, 120)
            c = rng.randint(40, 120)
            rows = random_maze(rng, r, c, wall_p)
            assert solve_one(r, c, rows) == brute(r, c, rows)


def test_edges():
    cases = [
        ([b"SE", b".."], 1),          # adjacent
        ([b"S#", b"#E"], -1),          # diagonal only
        ([b"S.", b".E"], 2),
        ([b"E.", b"S."], 1),
        ([b"S#E", b"###", b"..."], -1),  # boxed endpoints
        ([b"S" + b"." * 118 + b"E", b"#" * 120], 119),   # 2x120
        ([b"S#"] + [b".#"] * 118 + [b"E#"], 119),        # 120x2
    ]
    for rows, want in cases:
        assert solve_one(len(rows), len(rows[0]), rows) == want, rows
    # Open 120x120 corner to corner: Manhattan distance.
    rows = [bytearray(b"." * 120) for _ in range(120)]
    rows[0][0] = 83
    rows[119][119] = 69
    assert solve_one(120, 120, [bytes(x) for x in rows]) == 238
    # Serpentine 117x117: one long corridor, exact length by brute.
    rows = []
    for y in range(117):
        if y % 2 == 0:
            rows.append(bytearray(b"." * 117))
        else:
            row = bytearray(b"#" * 117)
            row[116 if (y // 2) % 2 == 0 else 0] = 46
            rows.append(row)
    rows[0][0] = 83
    rows[116][0] = 69
    rows = [bytes(x) for x in rows]
    assert solve_one(117, 117, rows) == brute(117, 117, rows) == 6844


def test_batch_format():
    data = b"2\n4 5\nS.#..\n..#..\n.#..E\n.....\n3 3\nS#E\n###\n...\n"
    assert solve_batch(data) == ["8", "-1"]


if __name__ == "__main__":
    test_kit_examples()
    test_random_small_vs_brute()
    test_random_large_vs_brute()
    test_edges()
    test_batch_format()
    print("all tests passed")
