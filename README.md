# SAT Sudoku solver

This document describes [`sudoku_sat.py`](./sudoku_sat.py), a small Python
module for solving Sudoku grids and generating completed Sudoku grids with
PySAT's Glucose 3 solver.

## Sudoku rules and supported grids

The module supports square grids of sizes 4, 9, 16, and 25. A size `N` grid
must have `N` rows and `N` columns, and `N` must be a perfect square so that it
can be divided into square subgrids:

| Grid size | Subgrid size |
| --- | --- |
| 4 x 4 | 2 x 2 |
| 9 x 9 | 3 x 3 |
| 16 x 16 | 4 x 4 |
| 25 x 25 | 5 x 5 |

Each cell contains either `0` (blank) or a value from `1` through `N`. A
completed grid has each value exactly once in every row, column, and subgrid.

Grids are represented as lists of rows, with each row represented as a list of
integers. For example:

```python
puzzle = [
    [1, 0, 0, 4],
    [0, 4, 1, 0],
    [0, 1, 4, 0],
    [4, 0, 0, 1],
]
```

## Installation

The module depends on the `python-sat` package, which is listed in
[`requirements.txt`](./requirements.txt). Install it with:

```shell
python -m pip install -r requirements.txt
```

## Public functions

### `solve_sudoku(grid)`

Solves the supplied puzzle and returns one completed grid in the same
list-of-rows format. The supplied non-zero hints are preserved. If no solution
exists, it returns `None`.

The function validates that the grid has a supported size, has exactly `N`
rows of `N` cells, and that every cell value is between `0` and `N`. Invalid
dimensions, unsupported sizes, and out-of-range or non-integer values raise
`ValueError`. Contradictory hints are treated as an unsatisfiable puzzle and
therefore result in `None`.

If a puzzle has multiple solutions, only one is returned; the function does
not check whether a puzzle is unique and does not enumerate its other
solutions.

Example:

```python
from sudoku_sat import solve_sudoku

solution = solve_sudoku(puzzle)
if solution is None:
    print("The puzzle has no solution.")
else:
    for row in solution:
        print(row)
```

### `create_sudoku(size)`

Creates and returns a completed Sudoku grid of the requested supported size.
The function starts with an empty grid and asks Glucose 3 to find a satisfying
assignment. It shuffles the cell and value ordering before solving, which can
produce different valid completed grids on different calls.

The result is a full solution grid, not a puzzle with blanks: this function
does not remove clues, target a difficulty, or check puzzle uniqueness. An
unsupported size raises `ValueError`.

Example:

```python
from sudoku_sat import create_sudoku

grid = create_sudoku(9)
for row in grid:
    print(row)
```

## How the SAT encoding works

The solver represents each possible assignment with a Boolean variable:

> `X(cell, value)` is true when that cell contains that value.

There are `N * N * N` such variables for an `N x N` grid. For each cell, the
encoding adds:

1. An **at-least-one** clause requiring the cell to contain some value from
   `1` through `N`.
2. **At-most-one** clauses for every pair of different values, preventing the
   cell from containing two values at once.

For each row, each column, and each square subgrid, and for each value from
`1` through `N`, it adds the same at-least-one and pairwise at-most-one
constraints across the cells in that unit. Together, these clauses require
each value to occur exactly once in every unit.

Every non-zero puzzle hint is added as a unit clause that forces its
cell/value variable to be true. Glucose 3 then determines whether the clauses
can all be satisfied. If they can, the satisfying model is translated back
into the returned grid. The SAT solver instance is released after each solve,
including when the puzzle is unsatisfiable.

The pairwise at-most-one encoding is straightforward and correct, but it
creates multiple clauses for each group of possible values. The module favors
clarity over specialized encoding optimizations.

## Running the file directly

Running `sudoku_sat.py` directly solves the example 9 x 9 puzzle included at
the bottom of the file and prints the resulting rows. It does not read a
puzzle from a file or provide command-line options; use the two public
functions from another Python file to solve or generate other grids.
