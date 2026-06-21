"""
game.py
-------
Core game engine: main loop, event/input handling (with key-repeat for
smooth movement), scoring & level progression, state management
(START, PLAYING, GAME_OVER), and all rendering (board, ghost piece,
side panel, overlays).
"""

import sys
import pygame

from config import (
    COLS, ROWS, CELL_SIZE,
    BOARD_WIDTH, BOARD_HEIGHT, BOARD_MARGIN_X, BOARD_MARGIN_Y,
    SIDE_PANEL_WIDTH, SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    INITIAL_FALL_SPEED, MIN_FALL_SPEED, SPEED_DECREASE_PER_LEVEL,
    LINES_PER_LEVEL, SOFT_DROP_MULTIPLIER, DAS_DELAY, DAS_REPEAT,
    SOFT_DROP_POINTS, HARD_DROP_POINTS,
    COLOR_BG_TOP, COLOR_BG_BOTTOM, COLOR_BOARD_BG, COLOR_BOARD_BORDER,
    COLOR_GRID_LINE, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_ACCENT, COLOR_PANEL_BG, COLOR_PANEL_BORDER,
    COLOR_GHOST_ALPHA, GAME_TITLE, FONT_NAME, lighten, darken,
)
from board import Board
from tetromino import Tetromino, PieceBag, SHAPES, SHAPE_BOX_SIZE

# ---------------------------------------------------------------------------
# Game states
# ---------------------------------------------------------------------------
STATE_START = "start"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_huge = pygame.font.Font(FONT_NAME, 56)
        self.font_large = pygame.font.Font(FONT_NAME, 32)
        self.font_medium = pygame.font.Font(FONT_NAME, 24)
        self.font_small = pygame.font.Font(FONT_NAME, 18)

        self.background = self._build_background()

        self.state = STATE_START
        self._init_game_state()

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    def _build_background(self):
        """Pre-render a vertical gradient background for a polished look."""
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        top = pygame.Color(*COLOR_BG_TOP)
        bottom = pygame.Color(*COLOR_BG_BOTTOM)
        for y in range(SCREEN_HEIGHT):
            t = y / max(1, SCREEN_HEIGHT - 1)
            r = top.r + (bottom.r - top.r) * t
            g = top.g + (bottom.g - top.g) * t
            b = top.b + (bottom.b - top.b) * t
            pygame.draw.line(surf, (int(r), int(g), int(b)), (0, y), (SCREEN_WIDTH, y))
        return surf

    def _init_game_state(self):
        """Reset all gameplay variables for a fresh game."""
        self.board = Board()
        self.bag = PieceBag()

        self.current_piece = None
        self.next_kind = self.bag.next()
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.fall_speed = INITIAL_FALL_SPEED
        self.fall_timer = 0.0
        self.game_over = False

        # Input auto-repeat tracking: {key: [held_time, repeat_timer]}
        self.key_state = {
            pygame.K_LEFT: {"held": False, "timer": 0.0},
            pygame.K_RIGHT: {"held": False, "timer": 0.0},
            pygame.K_DOWN: {"held": False, "timer": 0.0},
        }

        # Brief flash effect when lines clear (list of row indices + timer)
        self.clear_flash_rows = []
        self.clear_flash_timer = 0.0

        self._spawn_piece()

    # ------------------------------------------------------------------
    # Piece spawning / movement
    # ------------------------------------------------------------------
    def _spawn_piece(self):
        kind = self.next_kind
        self.next_kind = self.bag.next()
        box = SHAPE_BOX_SIZE[kind]
        col_offset = (COLS - box) // 2
        self.current_piece = Tetromino(kind, col_offset)

        # If the freshly spawned piece immediately overlaps existing
        # blocks, the game is over.
        if not self.board.is_valid_position(self.current_piece.get_cells()):
            self.game_over = True
            self.state = STATE_GAME_OVER

    def _try_move(self, dcol, drow):
        piece = self.current_piece
        new_cells = piece.get_cells(row=piece.row + drow, col=piece.col + dcol)
        if self.board.is_valid_position(new_cells):
            piece.row += drow
            piece.col += dcol
            return True
        return False

    def _try_rotate(self, direction=1):
        """Attempt rotation with simple wall-kick fallback offsets."""
        piece = self.current_piece
        new_rotation = piece.rotated(direction)
        # Try a small set of kick offsets: none, left, right, up
        kicks = [(0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0)]
        for dcol, drow in kicks:
            cells = piece.get_cells(rotation=new_rotation,
                                     row=piece.row + drow,
                                     col=piece.col + dcol)
            if self.board.is_valid_position(cells):
                piece.rotation = new_rotation
                piece.row += drow
                piece.col += dcol
                return True
        return False

    def _hard_drop(self):
        piece = self.current_piece
        distance = 0
        while self._try_move(0, 1):
            distance += 1
        self.score += distance * HARD_DROP_POINTS
        self._lock_current_piece()

    def _get_ghost_cells(self):
        """Compute the landing position cells for the ghost preview."""
        piece = self.current_piece
        ghost_row = piece.row
        while self.board.is_valid_position(
            piece.get_cells(row=ghost_row + 1)
        ):
            ghost_row += 1
        return piece.get_cells(row=ghost_row)

    def _lock_current_piece(self):
        piece = self.current_piece
        self.board.lock_piece(piece.get_cells(), piece.color)

        full_rows = self.board.get_full_rows()
        if full_rows:
            self.clear_flash_rows = full_rows
            self.clear_flash_timer = 0.15
            num = len(full_rows)
            self.score += Board.score_for_lines(num)
            self.lines_cleared += num
            self.board.clear_rows(full_rows)
            self._update_level()

        self._spawn_piece()

    def _update_level(self):
        new_level = (self.lines_cleared // LINES_PER_LEVEL) + 1
        if new_level != self.level:
            self.level = new_level
        self.fall_speed = max(
            MIN_FALL_SPEED,
            INITIAL_FALL_SPEED - (self.level - 1) * SPEED_DECREASE_PER_LEVEL,
        )

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self._handle_events()
            if self.state == STATE_PLAYING:
                self._update(dt)
            self._draw()
            pygame.display.flip()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

                if self.state == STATE_START:
                    if event.key == pygame.K_SPACE:
                        self._init_game_state()
                        self.state = STATE_PLAYING

                elif self.state == STATE_GAME_OVER:
                    if event.key == pygame.K_SPACE:
                        self._init_game_state()
                        self.state = STATE_PLAYING

                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_LEFT:
                        self._try_move(-1, 0)
                        self.key_state[pygame.K_LEFT]["held"] = True
                        self.key_state[pygame.K_LEFT]["timer"] = -DAS_DELAY
                    elif event.key == pygame.K_RIGHT:
                        self._try_move(1, 0)
                        self.key_state[pygame.K_RIGHT]["held"] = True
                        self.key_state[pygame.K_RIGHT]["timer"] = -DAS_DELAY
                    elif event.key == pygame.K_DOWN:
                        self.key_state[pygame.K_DOWN]["held"] = True
                        self.key_state[pygame.K_DOWN]["timer"] = 0.0
                    elif event.key == pygame.K_UP:
                        self._try_rotate(1)
                    elif event.key == pygame.K_SPACE:
                        self._hard_drop()

            if event.type == pygame.KEYUP:
                if event.key in self.key_state:
                    self.key_state[event.key]["held"] = False
                    self.key_state[event.key]["timer"] = 0.0

    def _update(self, dt):
        if self.game_over:
            return

        # Handle DAS (delayed auto-shift) for left/right movement
        for key, dcol in ((pygame.K_LEFT, -1), (pygame.K_RIGHT, 1)):
            ks = self.key_state[key]
            if ks["held"]:
                ks["timer"] += dt
                if ks["timer"] >= 0:
                    # fire repeat moves at DAS_REPEAT interval
                    while ks["timer"] >= 0:
                        self._try_move(dcol, 0)
                        ks["timer"] -= DAS_REPEAT

        # Soft drop
        soft_dropping = self.key_state[pygame.K_DOWN]["held"]

        # Gravity timer
        effective_speed = self.fall_speed
        if soft_dropping:
            effective_speed = self.fall_speed / SOFT_DROP_MULTIPLIER

        self.fall_timer += dt
        if self.fall_timer >= effective_speed:
            self.fall_timer = 0.0
            moved = self._try_move(0, 1)
            if moved and soft_dropping:
                self.score += SOFT_DROP_POINTS
            elif not moved:
                self._lock_current_piece()

        # Line-clear flash timer
        if self.clear_flash_timer > 0:
            self.clear_flash_timer -= dt
            if self.clear_flash_timer <= 0:
                self.clear_flash_rows = []

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _draw(self):
        self.screen.blit(self.background, (0, 0))

        if self.state == STATE_START:
            self._draw_start_screen()
        else:
            self._draw_board_frame()
            self._draw_grid_lines()
            self._draw_locked_blocks()
            if self.state == STATE_PLAYING:
                self._draw_ghost_piece()
                self._draw_current_piece()
            self._draw_clear_flash()
            self._draw_side_panel()

            if self.state == STATE_GAME_OVER:
                self._draw_game_over_overlay()

    def _board_to_screen(self, row, col):
        x = BOARD_MARGIN_X + col * CELL_SIZE
        y = BOARD_MARGIN_Y + row * CELL_SIZE
        return x, y

    def _draw_board_frame(self):
        frame_rect = pygame.Rect(
            BOARD_MARGIN_X - 4, BOARD_MARGIN_Y - 4,
            BOARD_WIDTH + 8, BOARD_HEIGHT + 8,
        )
        pygame.draw.rect(self.screen, COLOR_BOARD_BG,
                          (BOARD_MARGIN_X, BOARD_MARGIN_Y, BOARD_WIDTH, BOARD_HEIGHT))
        pygame.draw.rect(self.screen, COLOR_BOARD_BORDER, frame_rect, width=3, border_radius=6)

    def _draw_grid_lines(self):
        for c in range(COLS + 1):
            x = BOARD_MARGIN_X + c * CELL_SIZE
            pygame.draw.line(self.screen, COLOR_GRID_LINE,
                              (x, BOARD_MARGIN_Y), (x, BOARD_MARGIN_Y + BOARD_HEIGHT))
        for r in range(ROWS + 1):
            y = BOARD_MARGIN_Y + r * CELL_SIZE
            pygame.draw.line(self.screen, COLOR_GRID_LINE,
                              (BOARD_MARGIN_X, y), (BOARD_MARGIN_X + BOARD_WIDTH, y))

    def _draw_block(self, row, col, color, alpha=255):
        if row < 0:
            return  # don't draw blocks above the visible board
        x, y = self._board_to_screen(row, col)
        pad = 2
        rect = pygame.Rect(x + pad, y + pad, CELL_SIZE - pad * 2, CELL_SIZE - pad * 2)

        if alpha >= 255:
            pygame.draw.rect(self.screen, lighten(color, 25), rect, border_radius=5)
            pygame.draw.rect(self.screen, darken(color, 40), rect, width=2, border_radius=5)
            # subtle inner highlight for a glossy/neon feel
            highlight = pygame.Rect(rect.x + 3, rect.y + 3, rect.width - 6, max(2, rect.height // 3))
            glow = lighten(color, 70)
            s = pygame.Surface((highlight.width, highlight.height), pygame.SRCALPHA)
            s.fill((*glow, 90))
            self.screen.blit(s, (highlight.x, highlight.y))
        else:
            s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            s.fill((*color, alpha))
            pygame.draw.rect(s, (*lighten(color, 40), min(255, alpha + 60)),
                              s.get_rect(), width=2, border_radius=5)
            self.screen.blit(s, (rect.x, rect.y))

    def _draw_locked_blocks(self):
        for r in range(ROWS):
            for c in range(COLS):
                color = self.board.grid[r][c]
                if color is not None:
                    self._draw_block(r, c, color)

    def _draw_current_piece(self):
        piece = self.current_piece
        for row, col in piece.get_cells():
            self._draw_block(row, col, piece.color)

    def _draw_ghost_piece(self):
        ghost_cells = self._get_ghost_cells()
        color = self.current_piece.color
        for row, col in ghost_cells:
            self._draw_block(row, col, color, alpha=COLOR_GHOST_ALPHA)

    def _draw_clear_flash(self):
        if not self.clear_flash_rows or self.clear_flash_timer <= 0:
            return
        alpha = int(255 * (self.clear_flash_timer / 0.15))
        for r in self.clear_flash_rows:
            x = BOARD_MARGIN_X
            y = BOARD_MARGIN_Y + r * CELL_SIZE
            s = pygame.Surface((BOARD_WIDTH, CELL_SIZE), pygame.SRCALPHA)
            s.fill((255, 255, 255, max(0, alpha)))
            self.screen.blit(s, (x, y))

    # ------------------------------------------------------------------
    # Side panel
    # ------------------------------------------------------------------
    def _panel_rect(self):
        x = BOARD_MARGIN_X * 2 + BOARD_WIDTH
        return pygame.Rect(x, BOARD_MARGIN_Y, SIDE_PANEL_WIDTH, BOARD_HEIGHT)

    def _draw_side_panel(self):
        panel = self._panel_rect()
        pygame.draw.rect(self.screen, COLOR_PANEL_BG, panel, border_radius=10)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, panel, width=2, border_radius=10)

        pad = 22
        x = panel.x + pad
        y = panel.y + pad

        title_surf = self.font_large.render(GAME_TITLE, True, COLOR_TEXT_ACCENT)
        self.screen.blit(title_surf, (x, y))
        y += 50

        y = self._draw_stat(x, y, "SCORE", f"{self.score:,}")
        y = self._draw_stat(x, y, "LINES", f"{self.lines_cleared}")
        y = self._draw_stat(x, y, "LEVEL", f"{self.level}")

        y += 10
        next_label = self.font_medium.render("NEXT", True, COLOR_TEXT_SECONDARY)
        self.screen.blit(next_label, (x, y))
        y += 32

        preview_box = pygame.Rect(x, y, SIDE_PANEL_WIDTH - pad * 2, 110)
        pygame.draw.rect(self.screen, COLOR_BOARD_BG, preview_box, border_radius=8)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, preview_box, width=2, border_radius=8)
        self._draw_next_preview(preview_box)
        y += 130

        # Controls help text near the bottom of the panel
        controls = [
            "CONTROLS",
            "<- ->  Move",
            "Up      Rotate",
            "Down  Soft Drop",
            "Space  Hard Drop",
        ]
        cy = panel.bottom - pad - len(controls) * 22
        for i, line in enumerate(controls):
            color = COLOR_TEXT_ACCENT if i == 0 else COLOR_TEXT_SECONDARY
            font = self.font_small
            surf = font.render(line, True, color)
            self.screen.blit(surf, (x, cy + i * 22))

    def _draw_stat(self, x, y, label, value):
        label_surf = self.font_small.render(label, True, COLOR_TEXT_SECONDARY)
        value_surf = self.font_large.render(value, True, COLOR_TEXT_PRIMARY)
        self.screen.blit(label_surf, (x, y))
        self.screen.blit(value_surf, (x, y + 20))
        return y + 64

    def _draw_next_preview(self, box):
        kind = self.next_kind
        color = self._kind_color(kind)
        offsets = SHAPES[kind][0]
        box_size = SHAPE_BOX_SIZE[kind]
        cell = 22
        grid_w = box_size * cell
        grid_h = box_size * cell
        origin_x = box.x + (box.width - grid_w) // 2
        origin_y = box.y + (box.height - grid_h) // 2

        for r, c in offsets:
            rect = pygame.Rect(origin_x + c * cell + 2, origin_y + r * cell + 2,
                                cell - 4, cell - 4)
            pygame.draw.rect(self.screen, lighten(color, 25), rect, border_radius=4)
            pygame.draw.rect(self.screen, darken(color, 40), rect, width=2, border_radius=4)

    def _kind_color(self, kind):
        from config import PIECE_COLORS
        return PIECE_COLORS[kind]

    # ------------------------------------------------------------------
    # Overlay screens
    # ------------------------------------------------------------------
    def _draw_start_screen(self):
        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2

        title_surf = self.font_huge.render(GAME_TITLE, True, COLOR_TEXT_ACCENT)
        title_rect = title_surf.get_rect(center=(center_x, center_y - 80))
        self.screen.blit(title_surf, title_rect)

        subtitle = self.font_medium.render(
            "A modern neon take on the classic block game", True, COLOR_TEXT_SECONDARY
        )
        subtitle_rect = subtitle.get_rect(center=(center_x, center_y - 20))
        self.screen.blit(subtitle, subtitle_rect)

        # Pulse the "press space" text by varying alpha with time
        pulse = (pygame.time.get_ticks() % 1400) / 1400.0
        alpha = int(120 + 135 * abs(0.5 - pulse) * 2)
        prompt = self.font_large.render("PRESS SPACE TO START", True, COLOR_TEXT_PRIMARY)
        prompt.set_alpha(alpha)
        prompt_rect = prompt.get_rect(center=(center_x, center_y + 60))
        self.screen.blit(prompt, prompt_rect)

        controls = self.font_small.render(
            "Arrows to move/rotate   |   Space = Hard Drop   |   Esc = Quit",
            True, COLOR_TEXT_SECONDARY,
        )
        controls_rect = controls.get_rect(center=(center_x, center_y + 130))
        self.screen.blit(controls, controls_rect)

    def _draw_game_over_overlay(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 16, 190))
        self.screen.blit(overlay, (0, 0))

        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2

        title_surf = self.font_huge.render("GAME OVER", True, (255, 110, 130))
        title_rect = title_surf.get_rect(center=(center_x, center_y - 60))
        self.screen.blit(title_surf, title_rect)

        score_surf = self.font_large.render(f"Final Score: {self.score:,}", True, COLOR_TEXT_PRIMARY)
        score_rect = score_surf.get_rect(center=(center_x, center_y))
        self.screen.blit(score_surf, score_rect)

        lines_surf = self.font_medium.render(
            f"Lines Cleared: {self.lines_cleared}   |   Level Reached: {self.level}",
            True, COLOR_TEXT_SECONDARY,
        )
        lines_rect = lines_surf.get_rect(center=(center_x, center_y + 40))
        self.screen.blit(lines_surf, lines_rect)

        prompt = self.font_medium.render("PRESS SPACE TO PLAY AGAIN", True, COLOR_TEXT_ACCENT)
        prompt_rect = prompt.get_rect(center=(center_x, center_y + 100))
        self.screen.blit(prompt, prompt_rect)
