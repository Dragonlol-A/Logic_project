import sys
import subprocess
import random as rand
from pysat.solvers import Glucose3

# reads a sudoku from file
# columns are separated by |, lines by newlines
# Example of a 4x4 sudoku:
# |1| | | |
# | | | |3|
# | | |2| |
# | |2| | |
# spaces and empty lines are ignored
def sudoku_read(filename):
    sudoku = []
    N = None
    with open(filename, 'r') as myfile:
        for raw_line in myfile:
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            line = raw_line.replace(" ", "").split("|")
            if line[0] != '':
                exit("illegal input: every line should start with |\n")
            line = line[1:]
            if not line or line.pop() != '':
                exit("illegal input\n")
            if N is None:
                N = len(line)
                if N not in (4, 9, 16, 25):
                    exit("illegal input: only size 4, 9, 16 and 25 are supported\n")
            elif N != len(line):
                exit("illegal input: number of columns not invariant\n")
            values = []
            for value in line:
                if value == '':
                    values.append(0)
                    continue
                number = int(value)
                if number < 0 or number > N:
                    exit("illegal input: cell value is outside the grid range\n")
                values.append(number)
            sudoku.append(values)
    if N is not None and len(sudoku) != N:
        exit("illegal input: number of rows does not match the grid size\n")
    return sudoku
        
#print sudoku on stdout
def sudoku_print(myfile, sudoku):
    if sudoku == []:
        myfile.write("impossible sudoku\n")
    N = len(sudoku)
    for line in sudoku:
        myfile.write("|")
        for number in line:
            if N > 9 and number < 10:
                myfile.write(" ")
            myfile.write(" " if number == 0 else str(number))
            myfile.write("|")
        myfile.write("\n")



# here you are encouraged to define your own functions !

def sudoku_solutions(sudoku, max_solutions, randomized=False):
    """Return up to max_solutions grids satisfying the Sudoku constraints."""
    size = len(sudoku)
    if size == 0 or max_solutions <= 0:
        return []

    box_size = 1
    while box_size * box_size < size:
        box_size += 1
    if box_size * box_size != size:
        raise ValueError("Sudoku size must have square boxes")

    cell_order = list(range(size * size))
    value_order = list(range(1, size + 1))
    if randomized:
        rand.shuffle(cell_order)
        rand.shuffle(value_order)
    cell_slots = {cell: slot for slot, cell in enumerate(cell_order)}
    value_slots = {value: slot for slot, value in enumerate(value_order)}

    def variable(cell, value):
        return cell_slots[cell] * size + value_slots[value] + 1

    solver = Glucose3()
    solutions = []
    try:
        def add_exactly_one(literals):
            solver.add_clause(literals)
            for index, first in enumerate(literals):
                for second in literals[index + 1:]:
                    solver.add_clause([-first, -second])

        for cell in range(size * size):
            add_exactly_one(
                [variable(cell, value) for value in range(1, size + 1)]
            )

        units = []
        units.extend(
            [[row * size + column for column in range(size)]
             for row in range(size)]
        )
        units.extend(
            [[row * size + column for row in range(size)]
             for column in range(size)]
        )
        for box_row in range(box_size):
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

        for unit in units:
            for value in range(1, size + 1):
                add_exactly_one(
                    [variable(cell, value) for cell in unit]
                )

        for row in range(size):
            for column in range(size):
                clue = sudoku[row][column]
                if clue:
                    solver.add_clause(
                        [variable(row * size + column, clue)]
                    )

        while len(solutions) < max_solutions and solver.solve():
            model = set(solver.get_model())
            solution = [[0] * size for _ in range(size)]
            blocking_clause = []
            for row in range(size):
                for column in range(size):
                    cell = row * size + column
                    for value in range(1, size + 1):
                        cell_value = variable(cell, value)
                        if cell_value in model:
                            solution[row][column] = value
                            blocking_clause.append(-cell_value)
                            break
            solutions.append(solution)
            solver.add_clause(blocking_clause)
        return solutions
    finally:
        solver.delete()


def generate_unique_sudoku(size, randomized=False, sparse=False):
    """Generate a puzzle with one solution, optionally removing every removable clue."""
    if size not in (4, 9):
        raise ValueError("Sudoku generation supports only sizes 4 and 9")

    empty_grid = [[0] * size for _ in range(size)]
    solutions = sudoku_solutions(empty_grid, 1, randomized=randomized)
    if not solutions:
        raise RuntimeError("could not generate a completed Sudoku grid")
    puzzle = [row[:] for row in solutions[0]]

    positions = list(range(size * size))
    if randomized or sparse:
        rand.shuffle(positions)

    target_clues = None if sparse else max(size, round(size * size * 0.45))
    clue_count = size * size
    for position in positions:
        if target_clues is not None and clue_count <= target_clues:
            break
        row, column = divmod(position, size)
        clue = puzzle[row][column]
        puzzle[row][column] = 0
        if len(sudoku_solutions(puzzle, 2)) == 1:
            clue_count -= 1
        else:
            puzzle[row][column] = clue
    return puzzle


def generate_missing_value_sudoku(size):
    """Generate a unique puzzle whose clues use exactly size - 1 values."""
    if size not in (4, 9):
        raise ValueError("Sudoku generation supports only sizes 4 and 9")
    solutions = sudoku_solutions(
        [[0] * size for _ in range(size)], 1, randomized=True
    )
    if not solutions:
        raise RuntimeError("could not generate a completed Sudoku grid")

    omitted_value = rand.randint(1, size)
    return [
        [0 if value == omitted_value else value for value in row]
        for row in solutions[0]
    ]


def has_no_local_singles(sudoku):
    """Return whether every empty cell has at least two clue-based candidates."""
    size = len(sudoku)
    box_size = 1
    while box_size * box_size < size:
        box_size += 1

    for row in range(size):
        for column in range(size):
            if sudoku[row][column]:
                continue
            candidates = set(range(1, size + 1))
            for other_column in range(size):
                candidates.discard(sudoku[row][other_column])
            for other_row in range(size):
                candidates.discard(sudoku[other_row][column])
            box_row = (row // box_size) * box_size
            box_column = (column // box_size) * box_size
            for other_row in range(box_row, box_row + box_size):
                for other_column in range(box_column, box_column + box_size):
                    candidates.discard(sudoku[other_row][other_column])
            if len(candidates) < 2:
                return False
    return True


def generate_hard_sudoku(size):
    """Generate a unique puzzle with no cell forced by its row, column, or box clues."""
    if size not in (4, 9):
        raise ValueError("Sudoku generation supports only sizes 4 and 9")
    if size == 4:
        raise RuntimeError(
            "a unique 4x4 Sudoku cannot satisfy the no-local-singles condition"
        )
    for _ in range(100):
        puzzle = generate_unique_sudoku(size, randomized=True, sparse=True)
        has_empty_cell = any(value == 0 for row in puzzle for value in row)
        if has_empty_cell and has_no_local_singles(puzzle):
            return puzzle
    raise RuntimeError(
        "could not find a unique Sudoku with no locally forced empty cells"
    )


from enum import Enum
class Mode(Enum):
    SOLVE = 1
    UNIQUE = 2
    CREATE = 3
    CREATEMIN = 4
    CREATEFAIR = 5
    CREATESPARSE = 6
    CREATEHARD = 7

OPTIONS = {}
OPTIONS["-s"] = Mode.SOLVE
OPTIONS["-u"] = Mode.UNIQUE
OPTIONS["-c"] = Mode.CREATE
OPTIONS["-cm"] = Mode.CREATEMIN
OPTIONS["-cf"] = Mode.CREATEFAIR
OPTIONS["-cs"] = Mode.CREATESPARSE
OPTIONS["-ch"] = Mode.CREATEHARD

if len(sys.argv) != 3 or not sys.argv[1] in OPTIONS :
    sys.stdout.write("./template.py <operation> <argument>\n")
    sys.stdout.write("     where <operation> can be -s, -u, -c, -cm, -cf, -cs, -ch\n")
    sys.stdout.write("  ./template.py -s <input>.txt: solves the Sudoku in input, whatever its size\n")
    sys.stdout.write("  ./template.py -u <input>.txt: check the uniqueness of solution for Sudoku in input, whatever its size\n")
    sys.stdout.write("  ./template.py -c <size>: creates a Sudoku with a unique solution\n")
    sys.stdout.write("  ./template.py -cm <size>: creates a Sudoku using exactly <size>-1 distinct clue values\n")
    sys.stdout.write("  ./template.py -cf <size>: creates a randomized Sudoku\n")
    sys.stdout.write("  ./template.py -cs <size>: creates a sparse Sudoku\n")
    sys.stdout.write("  ./template.py -ch <size>: creates a Sudoku with no local singles\n")
    sys.stdout.write("    <size> is either 4, 9, 16, or 25 for solving; generation supports 4 and 9\n")
    exit("Bad arguments\n")

mode = OPTIONS[sys.argv[1]]
if mode == Mode.SOLVE or mode == Mode.UNIQUE:
    filename = str(sys.argv[2])
    sudoku = sudoku_read(filename)
    max_solutions = 2 if mode == Mode.UNIQUE else 1
    solutions = sudoku_solutions(sudoku, max_solutions)
    if mode == Mode.SOLVE:
        sudoku_print(sys.stdout, solutions[0] if solutions else [])
    elif not solutions:
        sys.stdout.write("The Sudoku has no solution.\n")
    elif len(solutions) == 1:
        sys.stdout.write("The Sudoku has a unique solution:\n")
        sudoku_print(sys.stdout, solutions[0])
    else:
        sys.stdout.write("The Sudoku does not have a unique solution.\n")
        sys.stdout.write("First solution:\n")
        sudoku_print(sys.stdout, solutions[0])
        sys.stdout.write("Second solution:\n")
        sudoku_print(sys.stdout, solutions[1])
    
elif mode == Mode.CREATE:
    sudoku_print(
        sys.stdout,
        generate_unique_sudoku(int(sys.argv[2])),
    )

elif mode == Mode.CREATEMIN:
    sudoku_print(
        sys.stdout,
        generate_missing_value_sudoku(int(sys.argv[2])),
    )

elif mode == Mode.CREATEFAIR:
    sudoku_print(
        sys.stdout,
        generate_unique_sudoku(int(sys.argv[2]), randomized=True),
    )

elif mode == Mode.CREATESPARSE:
    sudoku_print(
        sys.stdout,
        generate_unique_sudoku(int(sys.argv[2]), randomized=True, sparse=True),
    )

elif mode == Mode.CREATEHARD:
    sudoku_print(
        sys.stdout,
        generate_hard_sudoku(int(sys.argv[2])),
    )
