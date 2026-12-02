# SAT Sudoku solver

[`template.py`](./template.py) solves Sudoku puzzles by translating their
rules into Boolean satisfiability (SAT) constraints. It can also check whether
a puzzle has a unique solution and generate several types of puzzles.

For a detailed explanation of the implementation, see
[`template_explained.md`](./template_explained.md).

## Requirements

The solver uses the `python-sat` package and its Glucose 3 solver. Install the
dependency with:

```shell
python3 -m pip install -r requirements.txt
```

## Sudoku input format

Puzzles are read from pipe-separated text files. Use `0` or an empty cell for
a blank. For example, this is a 4 x 4 grid:

```text
|1| | |4|
| |4|1| |
| |1|4| |
|4| | |1|
```

Solving accepts sizes 4, 9, 16, and 25. Each grid must have the same number of
rows and columns, and cell values must be between `0` and the grid size.

## Command-line options

Run the program as `python3 template.py <option> <argument>`. Solved and
generated grids are printed to standard output.

| Option | Argument | Behavior |
| --- | --- | --- |
| `-s` | Input filename | Print one solution, or `impossible sudoku` if none exists. |
| `-u` | Input filename | Check uniqueness. If multiple solutions exist, print two of them. |
| `-c` | Size | Generate a uniquely solvable puzzle. |
| `-cm` | Size | Generate a puzzle whose clues contain exactly `size - 1` distinct values. |
| `-cf` | Size | Generate a randomized uniquely solvable puzzle. |
| `-cs` | Size | Generate a sparse, uniquely solvable puzzle where every clue is necessary. |
| `-ch` | Size | Generate a unique puzzle with no locally forced empty cells. |

Example commands:

```shell
python3 template.py -s puzzle.txt
python3 template.py -u puzzle.txt
python3 template.py -c 9
python3 template.py -cm 4
python3 template.py -cf 9
python3 template.py -cs 9
python3 template.py -ch 9
```

Puzzle generation accepts sizes 4 and 9. The `-ch 4` case reports an error:
with the current requirement that generated puzzles be unique, a 4 x 4 puzzle
cannot also satisfy the no-local-singles condition. For size 9, `-ch` searches
up to 100 generated candidates for one that meets the condition.

Randomized generation shuffles SAT variable ordering and clue-removal order to
produce variety; it does not promise a statistically uniform distribution
over all possible Sudoku puzzles.

## How the SAT encoding works

For each cell and each possible value, the solver creates a Boolean variable
representing “this cell contains this value.” It adds constraints requiring:

1. Exactly one value in every cell.
2. Exactly one occurrence of every value in every row, column, and box.
3. Every nonzero input clue to remain fixed.

The “exactly one” rule is encoded as an at-least-one clause plus pairwise
at-most-one clauses. To check uniqueness, the solver finds a solution, adds a
clause that excludes that exact grid, and searches for a second solution.
