# 64-Maze Blitz — fastest Python solver

![bounty](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)
![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/chimu1234/makefun-64-maze-blitz/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/chimu1234/makefun-64-maze-blitz/reward.svg)

Entry for the make.fun bounty
[64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
($2 pool, 3 paid places, $0 entry fee, entries close
2026-12-15 09:00 Beijing time).

## Task

`main.py` (Python 3.13, standard library only) reads the batch of
mazes in `/input/<id>.in` (via `$MAKEFUN_INPUT_DIR` when set) and
writes one answer per maze to `/output/<id>.out` (via
`$MAKEFUN_OUTPUT_DIR`): the minimum number of 4-directional steps
from `S` to `E`, or `-1` if unreachable. The first line is `T`
(1–64); each maze is `R C` (2–120 each) followed by `R` lines of
`C` characters (`.` open, `#` wall, one `S`, one `E`). A hidden
test holds at most 250,000 cells and must finish under 0.75 s.

## Algorithm

Two exact bidirectional breadth-first searches, chosen per maze:

- **Bit-parallel BFS** for open grids, rooms, caves and
  random-wall mazes. The grid is packed into one Python `int`, one
  bit per cell, with a wall column after every row so horizontal
  shifts cannot wrap. Expanding a whole BFS layer is then four
  big-int shifts and a few OR/AND/XOR operations in C. The two
  sides expand alternately, so the number of layer expansions is
  the answer itself, and a side shut in a walled pocket empties
  after a few layers and ends the search.
- **Flat bytearray BFS** for corridor mazes (serpentine, spiral,
  perfect mazes), where the answer runs to thousands of layers but
  each frontier is tiny, and when `S` and `E` start within 10
  Manhattan steps. It expands the smaller frontier cell by cell
  over a wall-padded grid, with neighbour checks unrolled and
  visited marks encoded so one comparison (`m > 35`) recognises an
  open cell.

The switch uses the mean degree of the open cells, counted from
the packed mask with `bit_count` in C: corridor mazes sit near 2,
open mazes near 3–4; below 2.25 the flat search runs. Both
searches expand one whole layer at a time and stop at the first
contact between frontiers — a contact neighbour must lie in the
other frontier, so `depth_a + 1 + depth_b` is exact.

Variants benchmarked and rejected (details in `candidates.md`):
deque BFS over `(row, col)` tuples, unidirectional flat BFS,
unidirectional bit-parallel BFS, and bit-parallel bidirectional
expanding the smaller frontier by `bit_count` (the counting costs
more than it saves). On the build machine (Python 3.12; the grader
runs 3.13) the hybrid solved the kit practice test (40 mazes,
about 212,000 cells) in about 16 ms in-process and the three kit
examples end to end, interpreter start included, in about 72 ms —
well inside the 0.75 s per-test cap. Synthetic 250,000-cell
batches: open 120×120 mazes about 32 ms, random-wall about 12 ms,
rooms about 30 ms, perfect mazes about 68 ms, and an extreme
serpentine batch (answers averaging about 6,960) about 165 ms.

## Correctness

- All 3 kit examples (brief, edge mazes, practice) reproduce the
  reference outputs exactly.
- 2,000 random small mazes and 36 random large mazes (wall
  densities 0–60%, including unreachable cases) match an
  independent `(row, col)` BFS.
- Targeted cases: adjacent `S`/`E`, diagonal-only, boxed-in
  endpoints, 2×120 and 120×2 corridors, open 120×120 (238), and a
  117×117 serpentine (6,844).
- Two consecutive runs write byte-identical output; the program
  writes only to the output directory and runs from a read-only
  copy of the repo.

## Files

- `main.py` — the solver (entrypoint)
- `test_main.py` — correctness tests
- `candidates.md` — variant benchmarks and the design choice
- `LICENSE` — MIT
- `.makefun/owner.json` — entry owner wallet
