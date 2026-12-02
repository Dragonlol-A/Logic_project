# Detailed explanation of `template.py`

This document explains the SAT-based Sudoku solver and puzzle generators in
[`template.py`](./template.py). The program accepts Sudoku grids from files,
encodes their rules as Boolean satisfiability (SAT) constraints, and supports
several command-line operations.

## 1. Imports and grid representation

```python
import sys
import subprocess
import random as rand
from pysat.solvers import Glucose3
```

- `sys` provides command-line arguments and standard output.
- `rand` is Python's random module, used to vary generated grids and clue
  removal order.
- `Glucose3` is the SAT solver used to find assignments satisfying the Sudoku
  constraints.
- `subprocess` is imported by the template but is not used by the current
  implementation.

The program represents a Sudoku as a list of rows, each containing integer
values. A `0` represents an empty cell. Supported solving sizes are 4, 9, 16,
and 25; generation is restricted to sizes 4 and 9.

For example, a 4 x 4 grid could be represented in Python as:

```python
[
    [1, 0, 0, 4],
    [0, 4, 1, 0],
    [0, 1, 4, 0],
    [4, 0, 0, 1],
]
```

## 2. Reading a Sudoku file

[`sudoku_read(filename)`](./template.py#L14) reads the pipe-separated format
used by the assignment. For example:

```text
|1| | |4|
| |4|1| |
| |1|4| |
|4| | |1|
```

The function:

1. Opens the file and reads it line by line.
2. Trims surrounding whitespace and skips empty lines.
3. Removes spaces, then splits each row at `|`.
4. Checks that rows start and end with `|`, all rows have the same number of
   cells, and the grid size is supported.
5. Converts empty cells to `0` and other cells to integers.
6. Checks that each value is between `0` and the grid size and that the number
   of rows equals the grid size.

The returned value is a list of lists. It does not check whether the clues
conflict with Sudoku rules; the SAT solver detects contradictory clues later.

## 3. Printing a Sudoku

[`sudoku_print(myfile, sudoku)`](./template.py#L49) writes a grid in the same
pipe-separated format. The caller supplies the destination; the command-line
operations pass `sys.stdout`, so results appear in the terminal.

Empty cells are printed as spaces. For grids larger than 9 x 9, the function
adds a leading space before single-digit values to keep the columns aligned.
If the supplied grid is empty, it writes `impossible sudoku`.

## 4. SAT variables

[`sudoku_solutions(sudoku, max_solutions, randomized=False)`](./template.py#L66)
encodes and solves a puzzle.

A SAT solver works with Boolean variables, so the code creates one variable
for every possible cell/value pair. A variable represents a statement such as:

> Cell 5 contains the value 2.

The nested `variable(cell, value)` function assigns each such statement a
unique positive integer ID. There are `N * N * N` variables for an `N x N`
grid: `N * N` cells, each with `N` possible values. Positive and negative
forms of an ID are used as SAT literals: a positive ID means the statement is
true, and a negative ID means it is false.

When `randomized=True`, the function shuffles the cell and value order before
assigning IDs. This changes the solver's variable ordering without changing
the Sudoku rules.

## 5. Encoding “exactly one”

Inside [`sudoku_solutions`](./template.py#L66), the nested
`add_exactly_one(literals)` helper adds clauses requiring exactly one supplied
literal to be true.

For literals `a`, `b`, and `c`, it adds:

```text
[a, b, c]       at least one must be true
[-a, -b]        a and b cannot both be true
[-a, -c]        a and c cannot both be true
[-b, -c]        b and c cannot both be true
```

The first clause means “at least one.” The pairwise clauses mean “at most
one.” Together they mean “exactly one.”

### Exactly one value in every cell

The first loop in the solver calls `add_exactly_one` for each cell's possible
values. This ensures that every cell receives one value, not zero or several.

### Exactly one occurrence of every value in every unit

The `units` list contains groups of cell indexes:

- one group for each row;
- one group for each column;
- one group for each square box.

Cell coordinates are converted to flat indexes with:

```text
cell_index = row * size + column
```

For example, indexes in a 4 x 4 grid are arranged as:

```text
 0  1  2  3
 4  5  6  7
 8  9 10 11
12 13 14 15
```

The row and column comprehensions build their groups from these indexes. The
box loops use `box_size` to select each box and the row/column offsets within
that box. For the top-left 2 x 2 box in a 4 x 4 grid, the resulting group is:

```text
[0, 1, 4, 5]
```

After building `units`, the solver applies an exactly-one constraint for every
value in every unit. Thus, each value appears once in each row, column, and
box.

### Applying the clues

For every nonzero input cell, the solver adds a clause containing just the
variable for that cell and its given value. A one-literal clause forces that
statement to be true, preserving the clue.

## 6. Finding and decoding solutions

The solver repeatedly calls `solver.solve()` until it finds no more solutions
or reaches `max_solutions`.

For each satisfying model:

1. `solver.get_model()` returns the SAT variable assignments.
2. The code checks each cell's possible value variables.
3. The value whose variable is true is placed into a new list-of-lists grid.
4. A blocking clause is added to prevent the same completed grid from being
   returned again.

The blocking clause negates the selected value variable for every cell. Since
each cell must have exactly one value, this clause rules out that complete
grid while allowing other solutions.

The function returns a list containing up to `max_solutions` grids. A
`finally` block calls `solver.delete()` so solver resources are released on
success, failure, or exception.

## 7. Puzzle generation

All generation functions use the SAT solver to create a completed valid grid
and, where required, check that the resulting puzzle has a unique solution.
They accept sizes 4 and 9 only.

### Standard and sparse puzzles

[`generate_unique_sudoku(size, randomized=False, sparse=False)`](./template.py#L158)
starts by solving an empty grid. It then tries replacing filled cells with
zeroes:

- If the puzzle still has exactly one solution, the clue stays removed.
- If it has multiple solutions, the clue is restored.

For standard generation, clue removal stops around a target of 45% of the
cells, with at least `size` clues. This produces a unique puzzle, but does not
try to remove every possible clue.

For sparse generation, `sparse=True` disables that target and tries every
position. At the end, removing any retained clue would make the puzzle
non-unique, so each clue is necessary for uniqueness.

When `randomized=True`, the solver's variable order and the order in which
clues are considered are shuffled. The randomization adds variety; it does not
promise a statistically uniform distribution over all possible puzzles.

### Puzzle with `size - 1` distinct clue values

[`generate_missing_value_sudoku(size)`](./template.py#L188) generates a
completed grid and chooses one value to omit everywhere. The clues therefore
use exactly `size - 1` distinct values.

The puzzle remains uniquely solvable: in the completed grid, each row
contains the omitted value once. After removing that value, each row has
exactly one blank, which must be filled with the omitted value.

### Hard puzzles

[`has_no_local_singles(sudoku)`](./template.py#L205) checks every empty cell.
It starts with all possible values and removes values already present in that
cell's row, column, or box. If an empty cell has fewer than two remaining
candidates, the puzzle has a value that can be deduced from those clues alone.

[`generate_hard_sudoku(size)`](./template.py#L231) repeatedly generates
random sparse, uniquely solvable 9 x 9 puzzles and accepts one only if it has
at least one empty cell and no locally forced empty cells. It tries at most
100 candidates, then raises an error if none meets the condition.

The function rejects size 4 because, under the requirement that the puzzle
remain uniquely solvable, a 4 x 4 puzzle cannot meet the no-local-singles
condition.

## 8. Command-line interface

The [`Mode` enum](./template.py#L250) gives each operation a descriptive
name. The [`OPTIONS` dictionary](./template.py#L259) translates the text flag
typed by the user into one of those names:

```python
OPTIONS = {
    "-s": Mode.SOLVE,
    "-u": Mode.UNIQUE,
    "-c": Mode.CREATE,
    "-cm": Mode.CREATEMIN,
    "-cf": Mode.CREATEFAIR,
    "-cs": Mode.CREATESPARSE,
    "-ch": Mode.CREATEHARD,
}
```

The dictionary does not call any function itself. The script first checks
that it received exactly two arguments after its name and that the first
argument is a known flag. Then it evaluates:

```python
mode = OPTIONS[sys.argv[1]]
```

Here, `sys.argv[1]` is the operation flag and `sys.argv[2]` is its argument.
For example, for `python template.py -cs 9`, the lookup returns
`Mode.CREATESPARSE`. The command-line dispatch then checks `mode` and runs the
matching function. This keeps command-line strings separate from the
implementation branches.

### What each operation runs

- **`-s` / `Mode.SOLVE`:** Treats the second argument as an input filename,
  reads it with [`sudoku_read`](./template.py#L14), and asks
  [`sudoku_solutions`](./template.py#L66) for at most one solution. It prints
  that grid, or `impossible sudoku` if there is no solution.
- **`-u` / `Mode.UNIQUE`:** Reads the file in the same way, but asks for at
  most two solutions. No solutions means the puzzle is impossible; one means
  it is unique; two means it is not unique, and both are printed.
- **`-c` / `Mode.CREATE`:** Converts the second argument to a size and calls
  [`generate_unique_sudoku`](./template.py#L158) with its default options. It
  creates a completed grid, then removes clues while preserving uniqueness,
  stopping near the target clue count.
- **`-cm` / `Mode.CREATEMIN`:** Calls
  [`generate_missing_value_sudoku`](./template.py#L188). It starts with a
  randomized completed grid and removes every occurrence of one value, so
  exactly `size - 1` distinct values remain among the clues.
- **`-cf` / `Mode.CREATEFAIR`:** Calls `generate_unique_sudoku` with
  `randomized=True`. This shuffles variable ordering and clue-removal order
  to add variety while maintaining a unique solution.
- **`-cs` / `Mode.CREATESPARSE`:** Calls `generate_unique_sudoku` with both
  `randomized=True` and `sparse=True`. It attempts to remove every clue while
  preserving uniqueness, making each remaining clue necessary.
- **`-ch` / `Mode.CREATEHARD`:** Calls
  [`generate_hard_sudoku`](./template.py#L231), which searches for a unique
  9 x 9 puzzle with no empty cell that has only one candidate based on its
  row, column, and box. It reports an error for size 4 because that condition
  cannot be met together with unique solvability.

For generation operations, the second argument must be a size; for `-s` and
`-u`, it must be a filename. The dispatch prints generated or solved grids to
standard output using [`sudoku_print`](./template.py#L49).

### Command examples

| Command | Behavior |
| --- | --- |
| `python template.py -s puzzle.txt` | Solve the puzzle and print one solution. |
| `python template.py -u puzzle.txt` | Check uniqueness; if there are multiple solutions, print two. |
| `python template.py -c 9` | Generate a uniquely solvable puzzle. |
| `python template.py -cm 4` | Generate a puzzle with exactly three distinct clue values. |
| `python template.py -cf 9` | Generate a randomized uniquely solvable puzzle. |
| `python template.py -cs 9` | Generate a sparse uniquely solvable puzzle. |
| `python template.py -ch 9` | Generate a unique puzzle with no locally forced empty cells. |

Solving accepts sizes 4, 9, 16, and 25. Generation accepts sizes 4 and 9,
except that `-ch 4` reports the incompatibility described above. All grids and
messages are written to standard output.

The command-line dispatch runs at module level rather than inside an
`if __name__ == "__main__"` guard, so this file is intended to be run as a
script rather than imported as a library.
