# Precise explanation of `sudoku_sat.py`

This file explains every important part of
[`sudoku_sat.py`](./sudoku_sat.py), a Python module that solves and generates
Sudoku grids using PySAT's Glucose 3 SAT solver.

## 1. Module documentation and imports

```python
"""Solve and generate Sudoku grids with the Glucose 3 SAT solver."""
```

This is the module documentation string. It briefly describes what the file
does.

```python
import math
import random
```

- `math` provides `math.isqrt()`, which calculates the integer square root
  used to determine the size of each Sudoku subgrid.
- `random` provides `random.shuffle()`, which changes the internal variable
  ordering when a completed grid is generated.

```python
from pysat.solvers import Glucose3
```

This imports the Glucose 3 implementation provided by the `python-sat`
package.

Glucose 3 is a SAT solver. It determines whether there is an assignment of
`True` or `False` values that satisfies every clause supplied to it.

## 2. Supported Sudoku sizes

```python
SUPPORTED_SIZES = {4, 9, 16, 25}
```

This set contains the only board sizes accepted by the module:

| Grid size | Subgrid size |
| --- | --- |
| 4 x 4 | 2 x 2 |
| 9 x 9 | 3 x 3 |
| 16 x 16 | 4 x 4 |
| 25 x 25 | 5 x 5 |

These numbers are perfect squares, so the board can be divided into square
subgrids.

## 3. `_validate_grid(grid)`

This private helper validates a puzzle before it is encoded into SAT
constraints.

```python
size = len(grid)
```

The number of rows is interpreted as the board size.

```python
if size not in SUPPORTED_SIZES:
    raise ValueError("grid size must be 4, 9, 16, or 25")
```

The board must contain 4, 9, 16, or 25 rows.

```python
if any(len(row) != size for row in grid):
    raise ValueError(f"grid must contain {size} rows of {size} cells")
```

This is a nested-dimension check. A board whose size is `9` must have nine
rows and every row must have nine cells.

```python
for row_index, row in enumerate(grid):
    for column_index, value in enumerate(row):
```

This loops through every cell and records its row and column indices.

```python
if not isinstance(value, int) or not 0 <= value <= size:
```

Every cell must:

- be a Python integer;
- be at least `0`;
- be no greater than the board size.

In this module, `0` means that a cell is blank.

```python
raise ValueError(
    f"cell ({row_index}, {column_index}) must be an integer "
    f"between 0 and {size}"
)
```

An invalid cell raises a `ValueError` naming the exact row and column.

```python
return size
```

After successful validation, `_validate_grid` returns the board size.

## 4. `_solve(grid, randomized)`

This private function contains the shared implementation for solving puzzles
and generating completed grids.

```python
size = _validate_grid(grid)
```

First, it validates the supplied grid and stores its size.

```python
box_size = math.isqrt(size)
```

This calculates the width and height of each square subgrid.

For example:

- `4` produces a box size of `2`;
- `9` produces a box size of `3`;
- `16` produces a box size of `4`;
- `25` produces a box size of `5`.

```python
cells = list(range(size * size))
values = list(range(1, size + 1))
```

- `cells` contains every flat cell index from `0` through `size * size - 1`.
- `values` contains every allowed value from `1` through `size`.

For a 9 x 9 board, for example, `cells` contains `0` through `80`, while
`values` contains `1` through `9`.

### Randomized variable ordering

```python
if randomized:
    random.shuffle(cells)
    random.shuffle(values)
```

This is enabled for `create_sudoku` and disabled for `solve_sudoku`.

The shuffles do not change Sudoku rules. They change the internal ordering of
SAT variables, allowing the solver to find different valid grids across
separate calls.

```python
cell_slots = {cell: slot for slot, cell in enumerate(cells)}
value_slots = {value: slot for slot, value in enumerate(values)}
```

These dictionaries assign each logical cell and value an internal slot.

For example, a cell may receive a slot based on its shuffled position rather
than on its original flat index.

```python
def variable(cell, value):
    return cell_slots[cell] * size + value_slots[value] + 1
```

This function creates a unique positive integer for every possible proposition:

> The cell `cell` contains `value`.

For an `N x N` board, the SAT solver uses `N * N * N` Boolean variables:

- `N * N` cells;
- each cell has `N` possible values.

The `+ 1` is necessary because PySAT variable numbers begin at `1`; variable
number `0` is not used.

## 5. Creating the SAT solver

```python
solver = Glucose3()
try:
```

This creates a Glucose 3 solver instance.

The `try/finally` structure guarantees that solver resources are released
afterward, even if solving fails or an exception occurs.

## 6. `add_exactly_one(literals)`

```python
def add_exactly_one(literals):
```

This nested helper encodes the statement that exactly one of the supplied
literals is true.

```python
solver.add_clause(literals)
```

This adds an at-least-one clause. If the literals are `[a, b, c]`, this means:

```text
a OR b OR c
```

At least one of the literals must be true.

```python
for index, first in enumerate(literals):
    for second in literals[index + 1 :]:
        solver.add_clause([-first, -second])
```

For every pair of literals, this adds a clause saying:

```text
NOT first OR NOT second
```

This is an at-most-one constraint. If `first` is true, `second` must be false,
and vice versa.

Together, the at-least-one clause and all pairwise at-most-one clauses mean
that exactly one of the literals is true.

## 7. Exactly one value per cell

```python
for cell in range(size * size):
```

This loops over every flat cell index.

```python
add_exactly_one(
    [variable(cell, value) for value in range(1, size + 1)]
)
```

For a 9 x 9 board, this creates propositions such as:

```text
cell 0 contains 1
cell 0 contains 2
...
cell 0 contains 9
```

The helper requires exactly one of those propositions to be true. Therefore,
every Sudoku cell gets exactly one value.

## 8. Building rows

```python
units = []
```

The code will collect three kinds of Sudoku units:

1. rows;
2. columns;
3. square subgrids.

Every unit must contain exactly one of every value.

```python
units.extend(
    [[row * size + column for column in range(size)] for row in range(size)]
)
```

This builds one list of cell indices for each row.

For row `2` of a 9 x 9 board, the resulting list is:

```text
[18, 19, 20, 21, 22, 23, 24, 25, 26]
```

The formula `row * size + column` converts a row and column pair into a
single flat cell index.

## 9. Building columns

```python
units.extend(
    [[row * size + column for row in range(size)] for column in range(size)]
)
```

This builds one list of cell indices for each column.

For column `2` of a 9 x 9 board, the result is:

```text
[2, 11, 20, 29, 38, 47, 56, 65, 74]
```

## 10. Building subgrids

```python
for box_row in range(box_size):
    for box_column in range(box_size):
```

These loops identify each subgrid by its row and column position within the
board of subgrids.

For a 9 x 9 board, `box_row` and `box_column` each range over `0`, `1`, and
`2`.

```python
units.append(
    [
        (box_row * box_size + row) * size
        + box_column * box_size
        + column
        for row in range(box_size)
        for column in range(box_size)
    ]
)
```

For one subgrid, this loops over all of its local row and column positions.
The expression converts each local position into a flat board index.

For the top-left 3 x 3 subgrid of a 9 x 9 board, the result is:

```text
[0, 1, 2, 9, 10, 11, 18, 19, 20]
```

For a 4 x 4 board, `box_size` is `2`. `box_row` and `box_column` choose which
2 x 2 subgrid to build, while the inner `row` and `column` loops choose a cell
within that subgrid. For the top-left box, the formula produces:

```text
[0, 1, 4, 5]
```

After these loops, `units` contains groups of **cell indices**, not SAT
variable IDs or constraints. A 4 x 4 board has 12 groups (4 rows, 4 columns,
and 4 boxes), each containing 4 indices. In general, an `N x N` board has
`3 * N` groups of `N` indices each.

## 11. Exactly one occurrence of each value in every unit

```python
for unit in units:
    for value in range(1, size + 1):
        add_exactly_one([variable(cell, value) for cell in unit])
```

This is where those cell-index groups become SAT constraints: for each unit
and each value, `variable(cell, value)` gets the SAT variable for that
cell-value possibility.

For every row, column, and subgrid, and for every possible value, this
requires exactly one occurrence.

For a specific row and value `1`, the helper receives variables for all cells
in that row:

```text
X(row cell 0, 1)
X(row cell 1, 1)
X(row cell 2, 1)
...
```

Exactly one of these variables can be true.

This is repeated for values `2`, `3`, and every later value. It applies to
every unit, which guarantees the standard Sudoku uniqueness rules:

- no value is missing from a row;
- no value is duplicated within a row;
- no value is missing or duplicated in a column;
- no value is missing or duplicated in a subgrid.

## 12. Adding puzzle clues

```python
for row in range(size):
    for column in range(size):
```

This loops through every position in the supplied puzzle.

```python
clue = grid[row][column]
```

It retrieves the value stored at that position.

```python
if clue:
```

Zero means a blank, so blank cells receive no clue constraint. Nonzero values
represent fixed clues.

```python
solver.add_clause([variable(row * size + column, clue)])
```

This adds a unit clause containing only one variable.

A unit clause:

```text
[X]
```

requires `X` to be true.

For example, if the clue at row 0, column 0 is `5`, the code forces:

```text
cell (0, 0) contains 5
```

It does not need to explicitly forbid every other value because the per-cell
exactly-one constraint already allows only one value in that cell.

## 13. Asking the solver for a solution

```python
if not solver.solve():
    return None
```

This asks Glucose 3 to find one assignment that satisfies all clauses.

- `True` means a satisfying assignment exists.
- `False` means the constraints are contradictory.

The function returns `None` for an unsatisfiable puzzle.

Contradictory clues can make the formula unsatisfiable even if each individual
clue is valid.

## 14. Reading the satisfying model

```python
model = set(solver.get_model())
```

After a successful solve, this retrieves the solver's complete Boolean
assignment.

For example, a model might contain:

```text
17
-18
-19
```

- positive number `17` means variable `17` is true;
- negative number `-18` means variable `18` is false.

Converting the result to a set makes membership checks efficient.

```python
solution = [[0] * size for _ in range(size)]
```

This initializes an empty output grid of the correct size.

```python
for row in range(size):
    for column in range(size):
```

The code visits every output position.

```python
cell = row * size + column
```

This converts row and column coordinates into the flat cell index used during
SAT encoding.

```python
for value in range(1, size + 1):
```

This tests every possible value for the current cell.

```python
if variable(cell, value) in model:
```

The variable is in the model only if the solver assigned it `True`.

```python
solution[row][column] = value
break
```

This stores the true value in the output grid and stops searching for further
values in the current cell. The exactly-one-per-cell constraint guarantees
that the search should find one true value.

```python
return solution
```

The solved grid is returned as a list of rows.

## 15. Releasing the solver

```python
finally:
    solver.delete()
```

This executes no matter how `_solve` exits:

- successful solution;
- unsatisfiable puzzle;
- internal exception.

It releases resources associated with the Glucose 3 instance.

## 16. `solve_sudoku(grid)`

```python
def solve_sudoku(grid):
    """Return one completed grid, or None if the clues have no solution."""
    return _solve(grid, randomized=False)
```

This is the public solving function.

It calls `_solve` with randomized variable ordering disabled.

If there are multiple valid solutions, this function returns only one. It does
not check whether the puzzle is uniquely solvable and does not enumerate other
solutions.

## 17. `create_sudoku(size)`

```python
def create_sudoku(size):
    """Return a randomly generated, completed Sudoku grid of the given size."""
```

This is the public grid-generation function.

```python
if size not in SUPPORTED_SIZES:
    raise ValueError("grid size must be 4, 9, 16, or 25")
```

It validates the requested size.

```python
return _solve([[0] * size for _ in range(size)], randomized=True)
```

It creates an entirely blank grid:

```text
[
    [0, 0, 0, ...],
    [0, 0, 0, ...],
    ...
]
```

It then asks the solver for a complete assignment satisfying every Sudoku
constraint.

The function:

- returns a fully completed valid grid;
- does not remove clues to create a puzzle;
- does not select a difficulty;
- does not verify puzzle uniqueness.

The random shuffling can make separate calls return different valid grids.

## 18. Direct script execution

```python
if __name__ == "__main__":
```

This block runs only when `sudoku_sat.py` is executed directly:

```shell
python sudoku_sat.py
```

It does not execute when the file is imported.

```python
puzzle = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]
```

This defines a standard 9 x 9 example puzzle. Every `0` is a blank.

```python
for row in solve_sudoku(puzzle) or []:
    print(row)
```

This solves the example puzzle.

- `solve_sudoku(puzzle)` returns a solution grid.
- If the puzzle is unsatisfiable, it returns `None`.
- `or []` makes the `for` loop do nothing if the result is `None`.
- Otherwise, it prints each solved row as a Python list.

## Complete conceptual summary

The SAT encoding represents:

```text
X(cell, value)
```

as the Boolean proposition:

> The given Sudoku cell contains the given value.

The code adds constraints requiring:

1. exactly one value in every cell;
2. exactly one occurrence of every value in every row;
3. exactly one occurrence of every value in every column;
4. exactly one occurrence of every value in every subgrid;
5. every nonzero puzzle clue to be true.

Glucose 3 finds a Boolean assignment satisfying all of those constraints. The
code then translates the true `X(cell, value)` variables back into an
`N x N` Python list of rows.
