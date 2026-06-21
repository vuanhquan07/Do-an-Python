"""
tetromino.py
------------
Defines the seven standard Tetris pieces (I, O, T, S, Z, J, L), their
rotation states (simplified rotation system), and a Tetromino class
encapsulating position/movement, plus a fair 7-bag randomizer.
"""

import random
from config import PIECE_COLORS

# Each shape is defined as a list of rotation states.
# Each rotation state is a list of (row, col) offsets occupied by the piece,
# relative to a bounding box.

SHAPES = {
    "I": [
        [(1, 0), (1, 1), (1, 2), (1, 3)],
        [(0, 2), (1, 2), (2, 2), (3, 2)],
        [(2, 0), (2, 1), (2, 2), (2, 3)],
        [(0, 1), (1, 1), (2, 1), (3, 1)],
    ],
    "O": [
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (1, 2)],
    ],
    "T": [
        [(0, 1), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (1, 2), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 1)],
        [(0, 1), (1, 0), (1, 1), (2, 1)],
    ],
    "S": [
        [(0, 1), (0, 2), (1, 0), (1, 1)],
        [(0, 1), (1, 1), (1, 2), (2, 2)],
        [(1, 1), (1, 2), (2, 0), (2, 1)],
        [(0, 0), (1, 0), (1, 1), (2, 1)],
    ],
    "Z": [
        [(0, 0), (0, 1), (1, 1), (1, 2)],
        [(0, 2), (1, 1), (1, 2), (2, 1)],
        [(1, 0), (1, 1), (2, 1), (2, 2)],
        [(0, 1), (1, 0), (1, 1), (2, 0)],
    ],
    "J": [
        [(0, 0), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (0, 2), (1, 1), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 2)],
        [(0, 1), (1, 1), (2, 0), (2, 1)],
    ],
    "L": [
        [(0, 2), (1, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (2, 1), (2, 2)],
        [(1, 0), (1, 1), (1, 2), (2, 0)],
        [(0, 0), (0, 1), (1, 1), (2, 1)],
    ],
}

# Bounding box size for each shape (used for spawn centering / next-piece preview)
SHAPE_BOX_SIZE = {
    "I": 4,
    "O": 4,
    "T": 3,
    "S": 3,
    "Z": 3,
    "J": 3,
    "L": 3,
}

PIECE_KEYS = list(SHAPES.keys())


class Tetromino:
    """Represents an active falling tetromino piece."""

    def __init__(self, kind=None, col_offset=3):
        self.kind = kind if kind else random.choice(PIECE_KEYS)
        self.rotation = 0
        self.color = PIECE_COLORS[self.kind]
        # Spawn position: row -1 (just above the visible board), centered
        self.row = -1
        self.col = col_offset

    def get_cells(self, rotation=None, row=None, col=None):
        """Return absolute (row, col) grid cells occupied by this piece."""
        rotation = self.rotation if rotation is None else rotation
        row = self.row if row is None else row
        col = self.col if col is None else col
        offsets = SHAPES[self.kind][rotation % 4]
        return [(row + r, col + c) for r, c in offsets]

    def rotated(self, direction=1):
        """Return the rotation index after rotating by +1 (CW) or -1 (CCW)."""
        return (self.rotation + direction) % 4

    def clone(self):
        new_piece = Tetromino(self.kind, self.col)
        new_piece.rotation = self.rotation
        new_piece.row = self.row
        return new_piece


class PieceBag:
    """
    Implements the classic '7-bag' randomizer: each bag contains one of
    every piece in random order, guaranteeing fair piece distribution
    (no long droughts of a particular piece).
    """

    def __init__(self):
        self._bag = []

    def _refill(self):
        self._bag = PIECE_KEYS.copy()
        random.shuffle(self._bag)

    def next(self):
        if not self._bag:
            self._refill()
        return self._bag.pop()
