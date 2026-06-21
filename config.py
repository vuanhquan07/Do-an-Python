"""
config.py
---------
Central configuration for the Tetris game: screen/grid dimensions,
timing, color palette, and scoring rules.
"""

# ---------------------------------------------------------------------------
# Grid / Board
# ---------------------------------------------------------------------------
COLS = 10
ROWS = 20
CELL_SIZE = 32  # pixels per grid cell

BOARD_WIDTH = COLS * CELL_SIZE
BOARD_HEIGHT = ROWS * CELL_SIZE

# Margins / layout
BOARD_MARGIN_X = 40
BOARD_MARGIN_Y = 40
SIDE_PANEL_WIDTH = 260

SCREEN_WIDTH = BOARD_MARGIN_X * 3 + BOARD_WIDTH + SIDE_PANEL_WIDTH
SCREEN_HEIGHT = BOARD_MARGIN_Y * 2 + BOARD_HEIGHT

FPS = 60

# ---------------------------------------------------------------------------
# Timing / Difficulty progression
# ---------------------------------------------------------------------------
INITIAL_FALL_SPEED = 0.8       # seconds per grid-cell drop at level 1
MIN_FALL_SPEED = 0.08          # speed never gets faster than this
SPEED_DECREASE_PER_LEVEL = 0.07  # seconds shaved off per level
LINES_PER_LEVEL = 10           # lines required to advance one level

SOFT_DROP_MULTIPLIER = 18      # how much faster soft drop is vs gravity
DAS_DELAY = 0.18               # delay before key auto-repeats (move)
DAS_REPEAT = 0.045             # repeat interval once auto-repeat kicks in

# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
LINE_SCORES = {
    1: 100,
    2: 300,
    3: 500,
    4: 800,
}
SOFT_DROP_POINTS = 1   # points per cell soft-dropped
HARD_DROP_POINTS = 2   # points per cell hard-dropped

# ---------------------------------------------------------------------------
# Color Palette - dark background with neon/pastel glow accents
# ---------------------------------------------------------------------------
COLOR_BG_TOP = (14, 14, 24)
COLOR_BG_BOTTOM = (24, 18, 38)

COLOR_BOARD_BG = (18, 18, 30)
COLOR_BOARD_BORDER = (90, 90, 140)

COLOR_GRID_LINE = (45, 45, 65)

COLOR_TEXT_PRIMARY = (235, 235, 245)
COLOR_TEXT_SECONDARY = (150, 150, 175)
COLOR_TEXT_ACCENT = (110, 231, 255)

COLOR_PANEL_BG = (20, 20, 34)
COLOR_PANEL_BORDER = (70, 70, 110)

COLOR_GHOST_ALPHA = 70

# Neon/pastel tetromino colors keyed by piece letter
PIECE_COLORS = {
    "I": (96, 230, 255),   # neon cyan
    "O": (255, 224, 102),  # soft yellow
    "T": (198, 120, 255),  # neon purple
    "S": (110, 255, 160),  # mint green
    "Z": (255, 110, 130),  # coral red
    "J": (110, 150, 255),  # periwinkle blue
    "L": (255, 170, 90),   # warm orange
}

# Slightly brighter highlight version for block edges (gives a "glow" look)
def lighten(color, amount=40):
    return tuple(min(255, c + amount) for c in color)


def darken(color, amount=60):
    return tuple(max(0, c - amount) for c in color)


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
GAME_TITLE = "NEON TETRIS"
FONT_NAME = None  # None = pygame default font
