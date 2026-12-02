"""Solve and generate Sudoku grids with the Glucose 3 SAT solver."""

import math
import random

from pysat.solvers import Glucose3


SUPPORTED_SIZES = {4, 9, 16, 25}


def _validate_grid(grid):
    size = len(grid)
    if size not in SUPPORTED_SIZES:
        raise ValueError("grid size must be 4, 9, 16, or 25")
    if any(len(row) != size for row in grid):
        raise ValueError(f"grid must contain {size} rows of {size} cells")
    for row_index, row in enumerate(grid):
        for column_index, value in enumerate(row):
            if not isinstance(value, int) or not 0 <= value <= size:
                raise ValueError(
                    f"cell ({row_index}, {column_index}) must be an integer "
                    f"between 0 and {size}"
                )
    return size


def _solve(grid, randomized):
    size = _validate_grid(grid)
    box_size = math.isqrt(size)
    cells = list(range(size * size))
    values = list(range(1, size + 1))
    if randomized:
        random.shuffle(cells)
        random.shuffle(values)

    cell_slots = {cell: slot for slot, cell in enumerate(cells)}
    value_slots = {value: slot for slot, value in enumerate(values)}

    def variable(cell, value):
        return cell_slots[cell] * size + value_slots[value] + 1

    solver = Glucose3()
    try:
        def add_exactly_one(literals):
            solver.add_clause(literals)
            for index, first in enumerate(literals):
                for second in literals[index + 1 :]:
                    solver.add_clause([-first, -second])

        for cell in range(size * size):
            add_exactly_one(
                [variable(cell, value) for value in range(1, size + 1)]
            )

        units = [] 
        units.extend( # creates a list of all the groups of cells that must contain each value exactly once.
            [[row * size + column for column in range(size)] for row in range(size)]
        )
        units.extend( #creates a list of all the groups of cells that must contain each value exactly once.
            [[row * size + column for row in range(size)] for column in range(size)]
        )
        for box_row in range(box_size):     # creates a list of all the groups of cells that must contain each value exactly once.(squares of the grid)
            for box_column in range(box_size):
                units.append(
                    [
                        (box_row * box_size + row) * size
                        + box_column * box_size
                        + column
                        for row in range(box_size)
                        for column in range(box_size)
                    ]
                )

        for unit in units: #For every group in units and every possible value, 
            for value in range(1, size + 1): #it requires that exactly one cell in that group contains that value. 
                add_exactly_one([variable(cell, value) for cell in unit]) #For example, in a row, exactly one cell must contain 2.

        for row in range(size): #it visits every cell in the grid.
            for column in range(size):
                clue = grid[row][column] #If the cell is empty (0), it adds no rule for that cell, so the solver can determine its value.
                if clue:   #If a cell has a clue, it tells the solver: “This cell must have this number.”
                    solver.add_clause([variable(row * size + column, clue)])

        if not solver.solve():
            return None

        model = set(solver.get_model())
        solution = [[0] * size for _ in range(size)]
        for row in range(size):    #builds the solution grid by checking which variables are true in the model returned by the solver.
            for column in range(size): 
                cell = row * size + column
                for value in range(1, size + 1):
                    if variable(cell, value) in model:
                        solution[row][column] = value
                        break
        return solution
    finally:
        solver.delete()


def solve_sudoku(grid):
    """Return one completed grid, or None if the clues have no solution."""
    return _solve(grid, randomized=False)


def create_sudoku(size):
    """Return a randomly generated, completed Sudoku grid of the given size."""
    if size not in SUPPORTED_SIZES:
        raise ValueError("grid size must be 4, 9, 16, or 25")
    return _solve([[0] * size for _ in range(size)], randomized=True)


if __name__ == "__main__":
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
    for row in solve_sudoku(puzzle) or []:
        print(row)
