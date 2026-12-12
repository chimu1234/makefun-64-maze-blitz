"""Exact shortest-path solver for batches of grid mazes.

Reads each ``<id>.in`` file in ``$MAKEFUN_INPUT_DIR`` (default
``/input``) and writes one answer per maze to ``<id>.out`` in
``$MAKEFUN_OUTPUT_DIR`` (default ``/output``): the minimum number of
4-directional steps from ``S`` to ``E``, or ``-1`` if unreachable.
Python 3.13, standard library only.

Two exact bidirectional breadth-first searches are combined:

* A bit-parallel search packs the grid into one Python ``int`` (one
  bit per cell, wall columns between rows so shifts cannot wrap).
  Expanding a whole BFS layer is then a handful of big-int shifts
  and ORs executed in C, which is very fast on open grids, rooms,
  caves and random-wall mazes, where the answer is short compared
  with the number of cells.
* A flat bytearray search expands the smaller frontier cell by cell
  in Python.  It wins on corridor mazes (serpentine, spiral and
  perfect mazes), where the answer runs to thousands of layers but
  each frontier is tiny, and when ``S`` and ``E`` start close
  together, where building the bit mask would cost more than the
  whole search.

The choice is made per maze from the Manhattan distance and, once
the mask exists, the mean degree of the open cells: corridor mazes
have mean degree near 2, open mazes near 3-4.  Both searches expand
one whole layer at a time and stop at the first contact between the
two frontiers; a contact neighbour must lie in the other frontier
(any earlier-visited cell would already have discovered the current
frontier), so ``depth_a + 1 + depth_b`` is the exact distance.
"""

import os

# '.' -> '1', '#' -> '0', 'S' -> '1', 'E' -> '1': the grid as a
# binary string that int(..., 2) packs into one bit per cell.
_TO_BITS = bytes.maketrans(b".#SE", b"1011")


def _flat_bidir(grid, w, s, e):
    """Bidirectional BFS over a wall-padded bytearray grid.

    ``grid`` has a wall column after every row and a wall row above
    and below, so neighbour indices ``u-1, u+1, u-w, u+w`` are
    always in range and never wrap.  Visited cells are marked 1
    (from S) or 2 (from E); open cells ('.', 'S', 'E') are all
    greater than '#' (35), walls and marks are not.
    """
    g = bytearray(grid)
    g[s] = 1
    g[e] = 2
    fa = [s]
    fb = [e]
    da = db = 0
    while fa and fb:
        if len(fa) <= len(fb):
            nf = []
            ap = nf.append
            for u in fa:
                v = u + 1
                m = g[v]
                if m == 2:
                    return da + 1 + db
                if m > 35:
                    g[v] = 1
                    ap(v)
                v = u - 1
                m = g[v]
                if m == 2:
                    return da + 1 + db
                if m > 35:
                    g[v] = 1
                    ap(v)
                v = u + w
                m = g[v]
                if m == 2:
                    return da + 1 + db
                if m > 35:
                    g[v] = 1
                    ap(v)
                v = u - w
                m = g[v]
                if m == 2:
                    return da + 1 + db
                if m > 35:
                    g[v] = 1
                    ap(v)
            fa = nf
            da += 1
        else:
            nf = []
            ap = nf.append
            for u in fb:
                v = u + 1
                m = g[v]
                if m == 1:
                    return db + 1 + da
                if m > 35:
                    g[v] = 2
                    ap(v)
                v = u - 1
                m = g[v]
                if m == 1:
                    return db + 1 + da
                if m > 35:
                    g[v] = 2
                    ap(v)
                v = u + w
                m = g[v]
                if m == 1:
                    return db + 1 + da
                if m > 35:
                    g[v] = 2
                    ap(v)
                v = u - w
                m = g[v]
                if m == 1:
                    return db + 1 + da
                if m > 35:
                    g[v] = 2
                    ap(v)
            fb = nf
            db += 1
    return -1


def _bit_bidir(grid, w, s, e, open_mask):
    """Bidirectional BFS with one bit per cell in a Python int.

    Bit ``len(grid) - 1 - i`` holds cell ``i`` (``int(bits, 2)``
    reads the first row as the most significant bits), so the four
    neighbours of a frontier are its shifts by 1 and by ``w``; the
    wall column between rows absorbs the horizontal shifts at the
    edges.  ``unvisited`` holds every open cell neither side has
    reached, so a new frontier is one AND and the update one XOR.
    The sides expand alternately, so the total number of layer
    expansions is the answer itself, and a side shut in a pocket
    empties after a few layers and ends the search.
    """
    top = len(grid) - 1
    fa = 1 << (top - s)
    fb = 1 << (top - e)
    unvisited = open_mask ^ fa ^ fb
    da = db = 0
    while fa and fb:
        raw = (fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)
        if raw & fb:
            return da + 1 + db
        fa = raw & unvisited
        unvisited ^= fa
        da += 1
        if not fa:
            break
        raw = (fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)
        if raw & fa:
            return db + 1 + da
        fb = raw & unvisited
        unvisited ^= fb
        db += 1
    return -1


def solve_one(r, c, rows):
    """Exact S-to-E distance for one maze, or -1 if unreachable."""
    w = c + 1
    # Wall row above and below, wall column after each row.
    grid = b"#" * w + b"#".join(rows) + b"#" * w
    s = grid.find(83)  # 'S'
    e = grid.find(69)  # 'E'
    sr, sc = divmod(s, w)
    er, ec = divmod(e, w)
    manhattan = abs(sr - er) + abs(sc - ec)
    if manhattan == 1:
        return 1
    # A boxed-in endpoint can never be reached or left.
    if (grid[s - 1] == 35 and grid[s + 1] == 35
            and grid[s - w] == 35 and grid[s + w] == 35):
        return -1
    if (grid[e - 1] == 35 and grid[e + 1] == 35
            and grid[e - w] == 35 and grid[e + w] == 35):
        return -1
    if manhattan <= 10:
        return _flat_bidir(grid, w, s, e)
    open_mask = int(grid.translate(_TO_BITS), 2)
    # Mean open-cell degree from adjacency counts, all in C:
    # horizontal pairs plus vertical pairs, over open cells.
    pairs = ((open_mask & (open_mask << 1)).bit_count()
             + (open_mask & (open_mask << w)).bit_count())
    # Corridor mazes (mean degree below 2.25) go to the flat search;
    # everything else to the bit-parallel search.  Integer form of
    # 2 * pairs / open_cells < 2.25.
    if 8 * pairs < 9 * open_mask.bit_count():
        return _flat_bidir(grid, w, s, e)
    return _bit_bidir(grid, w, s, e, open_mask)


def solve_batch(data):
    """Answers for one input file's bytes, as a list of strings."""
    toks = data.split()
    t = int(toks[0])
    i = 1
    answers = []
    for _ in range(t):
        r = int(toks[i])
        c = int(toks[i + 1])
        i += 2
        answers.append(str(solve_one(r, c, toks[i:i + r])))
        i += r
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            answers = solve_batch(fh.read())
        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "w") as fh:
            fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
