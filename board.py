
from config import COLS, ROWS, LINE_SCORES


class Board:
    """Represents the Tetris playfield as a 2D grid of cell colors."""

    def __init__(self):
        self.cols = COLS
        self.rows = ROWS
        # grid[row][col] = None (empty) or an (r, g, b) color tuple
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]

    def reset(self):
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]

    def is_valid_position(self, cells):
        """Check that every cell is within bounds and not already occupied."""
        for row, col in cells:
            if col < 0 or col >= self.cols:
                return False
            if row >= self.rows:
                return False
            if row >= 0 and self.grid[row][col] is not None:
                return False
            # rows < 0 are above the visible board and always considered valid
            # as long as the column is in range (allows spawning/rotating near top)
        return True

    def lock_piece(self, cells, color):
        """Write a piece's cells permanently into the grid."""
        for row, col in cells:
            if 0 <= row < self.rows and 0 <= col < self.cols:
                self.grid[row][col] = color

    def get_full_rows(self):
        """Return a list of row indices that are completely filled."""
        full = []
        for r in range(self.rows):
            if all(self.grid[r][c] is not None for c in range(self.cols)):
                full.append(r)
        return full

    def clear_rows(self, rows):
        """
        Remove the given full rows from the grid and shift everything
        above them down by one for each row removed. Mutates self.grid
        in place.
        """
        for r in sorted(rows):
            del self.grid[r]
            self.grid.insert(0, [None for _ in range(self.cols)])

    def is_game_over(self):
        """
        Game over check: if the topmost visible row already has any
        filled cell, the stack has reached the top of the board.
        """
        return any(cell is not None for cell in self.grid[0])

    @staticmethod
    def score_for_lines(num_lines):
        """Look up the score awarded for clearing `num_lines` at once."""
        return LINE_SCORES.get(num_lines, 0)
