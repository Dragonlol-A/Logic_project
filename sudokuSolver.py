#!/usr/bin/env python3
"""Solve, analyze, and generate standard square-box Sudoku puzzles."""

import argparse
import math
import random
import re
import sys
from pathlib import Path


SUPPORTED_SIZES = {4, 9, 16, 25}
GENERATION_SIZES = {4, 9}
EMPTY_MARKERS = {"", "0", ".", "-", "_", "*"}


def parse_value(token):
    token = token.strip().upper()
    if token in EMPTY_MARKERS:
        return 0
    if token.isdigit():
        return int(token)
    if len(token) == 1 and "A" <= token <= "Z":
        return ord(token) - ord("A") + 10
    raise ValueError(f"invalid cell value: {token!r}")


def parse_grid(text):
    """Parse pipe-separated, whitespace-separated, or compact rows."""
    rows = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        if "|" in line:
            tokens = [part.strip() for part in line.split("|")]
            if tokens and tokens[0] == "":
                tokens.pop(0)
            if tokens and tokens[-1] == "":
                tokens.pop()
            if not tokens:
                continue
        elif re.search(r"[\s,;]", line):
            tokens = [token for token in re.split(r"[\s,;]+", line) if token]
        else:
            if all(char in "-+=:" for char in line):
                continue
            tokens = list(line)

        try:
            row = [parse_value(token) for token in tokens]
        except ValueError as exc:
            raise ValueError(f"could not parse row {len(rows) + 1}: {exc}") from exc
        rows.append(row)

    if not rows:
        raise ValueError("the input file contains no Sudoku rows")
    size = len(rows)
    if size not in SUPPORTED_SIZES:
        raise ValueError(
            f"unsupported Sudoku size {size}; expected 4, 9, 16, or 25 rows"
        )
    if any(len(row) != size for row in rows):
        raise ValueError(f"expected {size} cells in every row")
    for row_number, row in enumerate(rows, start=1):
        for column_number, value in enumerate(row, start=1):
            if value < 0 or value > size:
                raise ValueError(
                    f"value {value} at row {row_number}, column {column_number} "
                    f"is outside the range 1..{size}"
                )
    return [value for row in rows for value in row]


def format_grid(board, size):
    return "\n".join(
        "|" + "|".join(str(value) if value else " " for value in board[start : start + size]) + "|"
        for start in range(0, size * size, size)
    )


class SudokuSolver:
    def __init__(self, size):
        self.size = size
        self.box_size = math.isqrt(size)
        if self.box_size * self.box_size != size:
            raise ValueError("the Sudoku size must have square subgrids")
        self.full_mask = (1 << size) - 1
        self.units = []
        self.units.extend(
            [[row * size + column for column in range(size)] for row in range(size)]
        )
        self.units.extend(
            [[row * size + column for row in range(size)] for column in range(size)]
        )
        for box_row in range(self.box_size):
            for box_column in range(self.box_size):
                self.units.append(
                    [
                        (box_row * self.box_size + row) * size
                        + box_column * self.box_size
                        + column
                        for row in range(self.box_size)
                        for column in range(self.box_size)
                    ]
                )

    def solve(self, board, limit=2, randomized=False):
        """Return up to `limit` solutions, using MRV and single propagation."""
        sys.setrecursionlimit(max(sys.getrecursionlimit(), self.size * self.size * 4 + 100))
        rows = [0] * self.size
        columns = [0] * self.size
        boxes = [0] * self.size

        for index, value in enumerate(board):
            if value == 0:
                continue
            bit = 1 << (value - 1)
            row, column = divmod(index, self.size)
            box = (row // self.box_size) * self.box_size + column // self.box_size
            if rows[row] & bit or columns[column] & bit or boxes[box] & bit:
                raise ValueError("the input grid contains conflicting clues")
            rows[row] |= bit
            columns[column] |= bit
            boxes[box] |= bit

        solutions = []

        def place(index, bit, grid, row_masks, column_masks, box_masks):
            row, column = divmod(index, self.size)
            box = (row // self.box_size) * self.box_size + column // self.box_size
            grid[index] = bit.bit_length()
            row_masks[row] |= bit
            column_masks[column] |= bit
            box_masks[box] |= bit

        def search(grid, row_masks, column_masks, box_masks):
            if len(solutions) >= limit:
                return

            while True:
                candidates = [0] * (self.size * self.size)
                best_index = -1
                best_mask = 0
                forced = None

                for index, value in enumerate(grid):
                    if value:
                        continue
                    row, column = divmod(index, self.size)
                    box = (row // self.box_size) * self.box_size + column // self.box_size
                    mask = self.full_mask & ~(
                        row_masks[row] | column_masks[column] | box_masks[box]
                    )
                    if mask == 0:
                        return
                    candidates[index] = mask
                    count = mask.bit_count()
                    if count == 1:
                        forced = (index, mask)
                        break
                    if best_index == -1 or count < best_mask.bit_count():
                        best_index, best_mask = index, mask

                if forced is None:
                    for unit in self.units:
                        used = 0
                        for index in unit:
                            if grid[index]:
                                used |= 1 << (grid[index] - 1)
                        missing = self.full_mask & ~used
                        while missing:
                            bit = missing & -missing
                            missing -= bit
                            possible = [
                                index
                                for index in unit
                                if not grid[index] and candidates[index] & bit
                            ]
                            if not possible:
                                return
                            if len(possible) == 1:
                                forced = (possible[0], bit)
                                break
                        if forced is not None:
                            break

                if forced is None:
                    break
                place(
                    forced[0],
                    forced[1],
                    grid,
                    row_masks,
                    column_masks,
                    box_masks,
                )

            if best_index == -1:
                solutions.append(grid[:])
                return

            choices = []
            mask = best_mask
            while mask:
                bit = mask & -mask
                mask -= bit
                choices.append(bit)
            if randomized:
                random.shuffle(choices)

            for bit in choices:
                next_grid = grid[:]
                next_rows = row_masks[:]
                next_columns = column_masks[:]
                next_boxes = box_masks[:]
                place(
                    best_index,
                    bit,
                    next_grid,
                    next_rows,
                    next_columns,
                    next_boxes,
                )
                search(next_grid, next_rows, next_columns, next_boxes)
                if len(solutions) >= limit:
                    return

        search(board[:], rows, columns, boxes)
        return solutions


def has_no_local_singles(board, size):
    box_size = math.isqrt(size)
    for index, value in enumerate(board):
        if value:
            continue
        row, column = divmod(index, size)
        box_row = row // box_size
        box_column = column // box_size
        candidates = set(range(1, size + 1))
        for other_column in range(size):
            candidates.discard(board[row * size + other_column])
        for other_row in range(size):
            candidates.discard(board[other_row * size + column])
        for other_row in range(box_row * box_size, (box_row + 1) * box_size):
            for other_column in range(box_column * box_size, (box_column + 1) * box_size):
                candidates.discard(board[other_row * size + other_column])
        if len(candidates) < 2:
            return False
    return True


def generate_puzzle(size, *, randomized=False, target_clues=None, sparse=False):
    solver = SudokuSolver(size)
    empty = [0] * (size * size)
    solution = solver.solve(empty, limit=1, randomized=randomized)[0]
    puzzle = solution[:]
    indices = list(range(size * size))
    if randomized or sparse:
        random.shuffle(indices)

    remaining = size * size
    if target_clues is None and not sparse:
        target_clues = max(size, round(size * size * 0.45))
    for index in indices:
        if target_clues is not None and remaining <= target_clues:
            break
        clue = puzzle[index]
        puzzle[index] = 0
        if len(solver.solve(puzzle, limit=2)) == 1:
            remaining -= 1
        else:
            puzzle[index] = clue
    return puzzle


def generate_missing_symbol_puzzle(size, *, randomized=False):
    solver = SudokuSolver(size)
    solution = solver.solve(
        [0] * (size * size), limit=1, randomized=randomized
    )[0]
    puzzle = [0 if value == size else value for value in solution]
    indices = list(range(size * size))
    if randomized:
        random.shuffle(indices)
    remaining = sum(bool(value) for value in puzzle)
    target_clues = max(size, round(size * size * 0.45))

    for index in indices:
        clue = puzzle[index]
        if not clue or remaining <= target_clues:
            continue
        if sum(value == clue for value in puzzle) <= 1:
            continue
        puzzle[index] = 0
        if len(solver.solve(puzzle, limit=2)) == 1:
            remaining -= 1
        else:
            puzzle[index] = clue

    if len({value for value in puzzle if value}) != size - 1:
        raise RuntimeError("could not generate a puzzle with exactly size-1 clue values")
    return puzzle


def generate_hard_puzzle(size):
    if size == 4:
        raise RuntimeError(
            "a unique non-empty 4x4 puzzle cannot meet the no-local-single condition"
        )
    for _ in range(500):
        puzzle = generate_puzzle(size, randomized=True, sparse=True)
        if any(value == 0 for value in puzzle) and has_no_local_singles(puzzle, size):
            return puzzle
    raise RuntimeError(
        "could not find a unique puzzle with no locally forced empty cells; try again"
    )


def read_puzzle(filename):
    try:
        return parse_grid(Path(filename).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read {filename!r}: {exc}") from exc


def print_grid(board, size):
    print(format_grid(board, size))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Solve, analyze, and generate Sudoku puzzles."
    )
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("-s", metavar="INPUT", help="solve a Sudoku from a text file")
    modes.add_argument(
        "-u", metavar="INPUT", help="check whether a Sudoku has a unique solution"
    )
    modes.add_argument("-c", metavar="SIZE", type=int, help="create a Sudoku")
    modes.add_argument(
        "-cm", metavar="SIZE", type=int, help="create a Sudoku with size-1 clue values"
    )
    modes.add_argument(
        "-cf", metavar="SIZE", type=int, help="fairly create a randomized Sudoku"
    )
    modes.add_argument(
        "-cs", metavar="SIZE", type=int, help="create a sparse Sudoku"
    )
    modes.add_argument(
        "-ch", metavar="SIZE", type=int, help="create a Sudoku with no local singles"
    )
    args = parser.parse_args(argv)

    try:
        if args.s or args.u:
            board = read_puzzle(args.s or args.u)
            size = math.isqrt(len(board))
            solutions = SudokuSolver(size).solve(board, limit=2 if args.u else 1)
            if not solutions:
                print("The Sudoku has no solution.")
                return 1
            if args.u:
                if len(solutions) == 1:
                    print("The Sudoku has a unique solution:")
                    print_grid(solutions[0], size)
                else:
                    print("The Sudoku does not have a unique solution.")
                    print("First solution:")
                    print_grid(solutions[0], size)
                    print("Second solution:")
                    print_grid(solutions[1], size)
            else:
                print_grid(solutions[0], size)
            return 0

        size = args.c or args.cm or args.cf or args.cs or args.ch
        if size not in GENERATION_SIZES:
            raise ValueError("Sudoku generation supports only sizes 4 and 9")
        if args.cm:
            puzzle = generate_missing_symbol_puzzle(size)
        elif args.cs:
            puzzle = generate_puzzle(size, randomized=True, sparse=True)
        elif args.ch:
            puzzle = generate_hard_puzzle(size)
        else:
            puzzle = generate_puzzle(size, randomized=bool(args.cf))
        print_grid(puzzle, size)
        return 0
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
