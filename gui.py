"""Pygame graphical interface for Awalé – Professional Edition."""
from __future__ import annotations

import sys
from typing import TypedDict

import pygame

from awale import Awale

# ── Design Tokens ─────────────────────────────────────────────────────────────
# Premium African-inspired dark theme: warm wood, gold, ivory

# Backgrounds
BG            = (12,   8,   5)    # Near-black warm
BOARD_BG      = (52,  28,  12)    # Deep mahogany
BOARD_EDGE    = (110,  70,  30)   # Warm wood rim
BOARD_INNER   = (42,  22,   8)    # Inner shadow band

# Holes
HOLE_BASE     = (28,  14,   6)    # Hollow depth
HOLE_SHADOW   = (18,   9,   3)    # Inner-shadow ring
HOLE_HL_FILL  = (29,  78,  36)    # Valid-move fill (forest green)
HOLE_HL_RIM   = ( 74, 222, 128)   # Valid-move rim glow
HOLE_LAST_F   = (100,  42,   4)   # Last-move fill
HOLE_LAST_R   = (251, 146,  60)   # Last-move rim glow
HOLE_HOVER_R  = (255, 230, 100)   # Hover rim

# Typography
TEXT_PRIMARY  = (255, 245, 220)   # Warm ivory
TEXT_MUTED    = (160, 130,  85)   # Warm gray
TEXT_ACCENT   = (255, 205,  55)   # Gold
TEXT_DIM      = ( 90,  68,  40)   # Very muted

# Seeds
SEED_DOT      = (255, 215,  70)   # Bright gold
SEED_DOT_LIT  = (255, 240, 160)   # Lit seed

# Player panels
PANEL_BG      = (22,  13,   6)    # Panel fill
PANEL_EDGE    = ( 70,  44,  18)   # Panel border
PANEL_ACTIVE  = ( 90,  55,  18)   # Active player panel border
SCORE_LARGE   = (255, 210,  50)   # Large score number

# Player brand colors
PLAYER_S_CLR  = (255, 130,  50)   # SUD  – warm amber
PLAYER_N_CLR  = ( 80, 180, 255)   # NORD – cool sky blue

# Status bar
STATUS_BG     = (17,  10,   4)
STATUS_EDGE   = ( 55,  35,  12)

# Overlay
OVERLAY       = ( 0,   0,   0)

# ── Layout ────────────────────────────────────────────────────────────────────
W, H          = 1120, 580

HOLE_R        = 44
HOLE_GAP      = 118
BOARD_LEFT    = 230           # First hole center-x
NORTH_Y       = 220
SOUTH_Y       = 360

# Board rectangle (just the wooden plank area)
BOARD_RECT    = pygame.Rect(170, 158, 780, 264)

# Player panels
PANEL_W, PANEL_H = 148, 200
PANEL_S_RECT  = pygame.Rect(10,  190, PANEL_W, PANEL_H)
PANEL_N_RECT  = pygame.Rect(W - PANEL_W - 10, 190, PANEL_W, PANEL_H)

# Status bar
STATUS_RECT   = pygame.Rect(0, H - 44, W, 44)

# Seed dot layout (up to 6 dots arranged in patterns)
DOT_PATTERNS: dict[int, list[tuple[int, int]]] = {
    0: [],
    1: [(0, 0)],
    2: [(-9, 0), (9, 0)],
    3: [(-11, 0), (0, 0), (11, 0)],
    4: [(-9,-9), (9,-9), (-9, 9), (9, 9)],
    5: [(-11,-9),(11,-9),(0, 0),(-11, 9),(11, 9)],
    6: [(-11,-9),(0,-9),(11,-9),(-11, 9),(0, 9),(11, 9)],
}

# Type alias for RGB / RGBA colour tuples used throughout this module
_RGB  = tuple[int, int, int]
_RGBA = tuple[int, int, int, int]


class _TournamentCtx(TypedDict):
    """Live state injected into the GUI header during a tournament."""
    game:  int
    total: int
    w0:    int
    w1:    int
    draws: int
    name0: str
    name1: str


class AwalegUI:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Awalé – Abapa")

        # Fonts — Segoe UI is crisp on Windows
        self.f_title  = pygame.font.SysFont("Segoe UI",  42, bold=True)
        self.f_sub    = pygame.font.SysFont("Segoe UI",  15)
        self.f_score  = pygame.font.SysFont("Segoe UI",  52, bold=True)
        self.f_label  = pygame.font.SysFont("Segoe UI",  13)
        self.f_hole   = pygame.font.SysFont("Segoe UI",  26, bold=True)
        self.f_large  = pygame.font.SysFont("Segoe UI",  22, bold=True)
        self.f_status = pygame.font.SysFont("Segoe UI",  17)
        self.f_overlay= pygame.font.SysFont("Segoe UI",  46, bold=True)
        self.f_panel  = pygame.font.SysFont("Segoe UI",  14)
        self.f_pts    = pygame.font.SysFont("Segoe UI",  12)

        self.clock                        = pygame.time.Clock()
        self._centers: dict[int, tuple[int, int]] = self._build_centers()
        self._hover:   int | None         = None   # hole under cursor
        self._tournament: _TournamentCtx | None = None   # set by set_tournament_context()

    # ── Geometry ─────────────────────────────────────────────────────────────

    @staticmethod
    def _build_centers() -> dict[int, tuple[int, int]]:
        centers: dict[int, tuple[int, int]] = {}
        for i in range(6):
            centers[i]      = (BOARD_LEFT + i * HOLE_GAP, SOUTH_Y)
        for i in range(6):
            centers[11 - i] = (BOARD_LEFT + i * HOLE_GAP, NORTH_Y)
        return centers

    def hole_at(self, pos: tuple[int, int]) -> int | None:
        """Return hole index under pixel pos, or None."""
        mx, my = pos
        for idx, (cx, cy) in self._centers.items():
            if (mx - cx) ** 2 + (my - cy) ** 2 <= HOLE_R ** 2:
                return idx
        return None

    # ── Master draw ───────────────────────────────────────────────────────────

    def draw(
        self,
        game:        Awale,
        valid_moves: list[int] | None = None,
        last_move:   int | None       = None,
        message:     str              = "",
    ) -> None:
        self.screen.fill(BG)
        self._draw_title()
        self._draw_board(game, valid_moves, last_move)
        self._draw_player_panels(game)
        self._draw_status_bar(game, message)
        # Full overlay only for end-game messages
        if message and ("Victoire" in message or "galit" in message
                        or "⬥" in message):
            self._draw_message_overlay(message)
        pygame.display.flip()
        self.clock.tick(60)

    # ── Title ─────────────────────────────────────────────────────────────────

    def _draw_title(self) -> None:
        if self._tournament:
            self._draw_tournament_header()
            return
        # Main title
        t = self.f_title.render("AWALÉ", True, TEXT_ACCENT)
        tx = W // 2 - t.get_width() // 2
        self.screen.blit(t, (tx, 18))
        # Subtitle
        sub = self.f_sub.render("Abapa  ·  Jeu de plateau africain", True, TEXT_MUTED)
        self.screen.blit(sub, (W // 2 - sub.get_width() // 2, 68))
        # Decorative line
        lx = W // 2
        pygame.draw.line(self.screen, PANEL_EDGE,
                         (lx - 220, 92), (lx - 30, 92), 1)
        pygame.draw.line(self.screen, PANEL_EDGE,
                         (lx + 30,  92), (lx + 220, 92), 1)
        gem = self.f_label.render("◆", True, TEXT_ACCENT)
        self.screen.blit(gem, (lx - gem.get_width() // 2, 85))

    def _draw_tournament_header(self) -> None:
        """Replaces the title area during a tournament to show live stats."""
        t  = self._tournament
        cx = W // 2

        # ── Matchup name ──
        title = f"TOURNOI  —  {t['name0']}  vs  {t['name1']}"
        ts = self.f_large.render(title, True, TEXT_ACCENT)
        self.screen.blit(ts, (cx - ts.get_width() // 2, 8))

        # ── Progress bar ──
        bar_w, bar_h = 560, 10
        bar_x = cx - bar_w // 2
        bar_y = 38
        # Track bg
        pygame.draw.rect(self.screen, PANEL_EDGE,
                         (bar_x, bar_y, bar_w, bar_h), border_radius=5)
        # Filled portion
        filled = max(1, int(bar_w * (t['game'] - 1) / t['total']))
        pygame.draw.rect(self.screen, HOLE_HL_RIM,
                         (bar_x, bar_y, filled, bar_h), border_radius=5)
        # Progress label
        pg = self.f_pts.render(f"Partie  {t['game']} / {t['total']}", True, TEXT_MUTED)
        self.screen.blit(pg, (cx - pg.get_width() // 2, 53))

        # ── Live score badges ──
        # SUD wins
        w0s = self.f_large.render(str(t['w0']), True, PLAYER_S_CLR)
        w0l = self.f_pts.render(t['name0'], True, PLAYER_S_CLR)
        # NORD wins
        w1s = self.f_large.render(str(t['w1']), True, PLAYER_N_CLR)
        w1l = self.f_pts.render(t['name1'], True, PLAYER_N_CLR)
        # Draws
        drs = self.f_large.render(str(t['draws']), True, TEXT_MUTED)
        drl = self.f_pts.render("Égalités", True, TEXT_MUTED)

        # Positions: SUD left | Draws center | NORD right
        bx_left   = cx - 220
        bx_center = cx
        bx_right  = cx + 220
        by_num    = 65
        by_lbl    = 90

        for surf_num, surf_lbl, bx, clr in [
            (w0s, w0l, bx_left,   PLAYER_S_CLR),
            (drs, drl, bx_center, TEXT_MUTED),
            (w1s, w1l, bx_right,  PLAYER_N_CLR),
        ]:
            self.screen.blit(surf_num,
                             (bx - surf_num.get_width() // 2, by_num))
            self.screen.blit(surf_lbl,
                             (bx - surf_lbl.get_width() // 2, by_lbl))

        # Separator below header
        pygame.draw.line(self.screen, PANEL_EDGE,
                         (cx - 300, 106), (cx + 300, 106), 1)

    # ── Board ─────────────────────────────────────────────────────────────────

    def _draw_board(
        self,
        game:        Awale,
        valid_moves: list[int] | None,
        last_move:   int | None,
    ) -> None:
        # Outer shadow (dark halo)
        shadow_rect = BOARD_RECT.inflate(10, 10)
        shadow_surf = pygame.Surface((shadow_rect.width, shadow_rect.height),
                                     pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (0, 0, 0, 80),
                         (0, 0, shadow_rect.width, shadow_rect.height),
                         border_radius=28)
        self.screen.blit(shadow_surf, (shadow_rect.x, shadow_rect.y))

        # Main board body
        pygame.draw.rect(self.screen, BOARD_BG,   BOARD_RECT, border_radius=24)
        # Top-edge lighter band (light glare)
        glare_rect = pygame.Rect(BOARD_RECT.x + 12, BOARD_RECT.y + 6,
                                 BOARD_RECT.w - 24, 6)
        glare_surf = pygame.Surface((glare_rect.w, glare_rect.h), pygame.SRCALPHA)
        pygame.draw.rect(glare_surf, (255, 200, 120, 30),
                         (0, 0, glare_rect.w, glare_rect.h), border_radius=4)
        self.screen.blit(glare_surf, (glare_rect.x, glare_rect.y))
        # Outer border
        pygame.draw.rect(self.screen, BOARD_EDGE,  BOARD_RECT, 2, border_radius=24)

        # Divider line between rows
        mid_y = (NORTH_Y + SOUTH_Y) // 2
        pygame.draw.line(self.screen, BOARD_INNER,
                         (BOARD_RECT.x + 20, mid_y),
                         (BOARD_RECT.x + BOARD_RECT.w - 20, mid_y), 1)

        # Row labels
        n_lbl = self.f_label.render("NORD", True, PLAYER_N_CLR)
        s_lbl = self.f_label.render("SUD",  True, PLAYER_S_CLR)
        self.screen.blit(n_lbl, (BOARD_RECT.x + 12, NORTH_Y - n_lbl.get_height()//2))
        self.screen.blit(s_lbl, (BOARD_RECT.x + 12, SOUTH_Y - s_lbl.get_height()//2))

        # All holes
        self._draw_holes(game, valid_moves, last_move)

    def _draw_holes(
        self,
        game:        Awale,
        valid_moves: list[int] | None,
        last_move:   int | None,
    ) -> None:
        for idx, (cx, cy) in self._centers.items():
            is_valid  = bool(valid_moves and idx in valid_moves)
            is_last   = idx == last_move
            is_hover  = idx == self._hover and is_valid

            # ── Outer shadow ──
            self._draw_circle_alpha(cx, cy, HOLE_R + 4, (0, 0, 0, 60))

            # ── Hole body ──
            if is_valid:
                fill: _RGB = HOLE_HL_FILL
            elif is_last:
                fill = HOLE_LAST_F
            else:
                fill = HOLE_BASE
            pygame.draw.circle(self.screen, fill, (cx, cy), HOLE_R)

            # ── Inner shadow ring (bottom-right darker) ──
            self._draw_circle_alpha(cx + 3, cy + 3, HOLE_R - 2, (0, 0, 0, 50))

            # ── Rim glow ──
            if is_hover:
                rim_clr: _RGB = HOLE_HOVER_R
                rim_w   = 3
            elif is_valid:
                rim_clr = HOLE_HL_RIM
                rim_w   = 2
            elif is_last:
                rim_clr = HOLE_LAST_R
                rim_w   = 2
            else:
                rim_clr = BOARD_INNER
                rim_w   = 1
            pygame.draw.circle(self.screen, rim_clr, (cx, cy), HOLE_R, rim_w)

            # ── Seeds ──
            cnt = game.board[idx]
            self._draw_seeds(cx, cy, cnt, is_valid)

            # ── Hole index (subtle) ──
            label_y = cy + HOLE_R + 7 if idx < 6 else cy - HOLE_R - 18
            lbl = self.f_label.render(str(idx), True, TEXT_DIM)
            self.screen.blit(lbl, (cx - lbl.get_width() // 2, label_y))

    def _draw_seeds(self, cx: int, cy: int, count: int, lit: bool = False) -> None:
        """Draw seeds as dots (≤6) or a count badge (>6)."""
        if count == 0:
            return
        clr: _RGB = SEED_DOT_LIT if lit else SEED_DOT
        if count <= 6:
            pattern = DOT_PATTERNS[count]
            for dx, dy in pattern:
                # Tiny inner highlight
                pygame.draw.circle(self.screen, clr, (cx + dx, cy + dy), 6)
                pygame.draw.circle(self.screen, (255, 255, 220),
                                   (cx + dx - 2, cy + dy - 2), 2)
        else:
            # Count badge with background pill
            txt = self.f_hole.render(str(count), True, clr)
            pad = 8
            bw  = txt.get_width()  + pad * 2
            bh  = txt.get_height() + 4
            bg_rect = pygame.Rect(cx - bw//2, cy - bh//2, bw, bh)
            badge_surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(badge_surf, (0, 0, 0, 100),
                             (0, 0, bw, bh), border_radius=8)
            self.screen.blit(badge_surf, (bg_rect.x, bg_rect.y))
            self.screen.blit(txt, (cx - txt.get_width()//2,
                                   cy - txt.get_height()//2))

    # ── Player panels ─────────────────────────────────────────────────────────

    def _draw_player_panels(self, game: Awale) -> None:
        for player, rect, name, clr in [
            (0, PANEL_S_RECT, "SUD",  PLAYER_S_CLR),
            (1, PANEL_N_RECT, "NORD", PLAYER_N_CLR),
        ]:
            is_active = (game.current_player == player and not game.game_over)
            self._draw_panel_card(game, player, rect, name, clr, is_active)

    def _draw_panel_card(
        self,
        game:      Awale,
        player:    int,
        rect:      pygame.Rect,
        name:      str,
        clr:       _RGB,
        is_active: bool,
    ) -> None:
        # Panel shadow
        sh = rect.inflate(6, 6)
        self._draw_rect_alpha(sh.x, sh.y, sh.w, sh.h, (0, 0, 0, 60), radius=18)

        # Panel background
        pygame.draw.rect(self.screen, PANEL_BG, rect, border_radius=14)

        # Active glow border
        edge_clr: _RGB = clr if is_active else PANEL_EDGE
        edge_w         = 2   if is_active else 1
        pygame.draw.rect(self.screen, edge_clr, rect, edge_w, border_radius=14)

        # Colored header stripe
        header = pygame.Rect(rect.x, rect.y, rect.w, 40)
        head_surf = pygame.Surface((header.w, header.h), pygame.SRCALPHA)
        r, g, b = clr
        pygame.draw.rect(head_surf, (r, g, b, 55 if is_active else 30),
                         (0, 0, header.w, header.h),
                         border_radius=14)
        self.screen.blit(head_surf, (header.x, header.y))

        # Player name
        nm = self.f_large.render(name, True, clr)
        self.screen.blit(nm, (rect.x + rect.w//2 - nm.get_width()//2,
                               rect.y + 10))

        # Score value
        score_str = str(game.scores[player])
        sc = self.f_score.render(score_str, True, SCORE_LARGE)
        self.screen.blit(sc, (rect.x + rect.w//2 - sc.get_width()//2,
                               rect.y + 54))

        # "points" label
        pts = self.f_pts.render("points", True, TEXT_MUTED)
        self.screen.blit(pts, (rect.x + rect.w//2 - pts.get_width()//2,
                                rect.y + 115))

        # Divider
        pygame.draw.line(self.screen, PANEL_EDGE,
                         (rect.x + 16, rect.y + 138),
                         (rect.x + rect.w - 16, rect.y + 138), 1)

        # Seeds on side
        side_holes  = list(range(6)) if player == 0 else list(range(6, 12))
        total_seeds = sum(game.board[h] for h in side_holes)
        info_y      = rect.y + 150

        seed_lbl = self.f_panel.render("Graines", True, TEXT_MUTED)
        seed_val = self.f_panel.render(str(total_seeds), True, SEED_DOT)
        self.screen.blit(seed_lbl, (rect.x + 14,  info_y))
        self.screen.blit(seed_val, (rect.x + rect.w - seed_val.get_width() - 14, info_y))

        # Active turn badge
        if is_active:
            badge_y = rect.y + 173
            badge_r = pygame.Rect(rect.x + 20, badge_y, rect.w - 40, 20)
            badge_s = pygame.Surface((badge_r.w, badge_r.h), pygame.SRCALPHA)
            r2, g2, b2 = clr
            pygame.draw.rect(badge_s, (r2, g2, b2, 50),
                             (0, 0, badge_r.w, badge_r.h), border_radius=10)
            self.screen.blit(badge_s, (badge_r.x, badge_r.y))
            pygame.draw.rect(self.screen, clr, badge_r, 1, border_radius=10)
            t = self.f_pts.render("▶  Votre tour", True, clr)
            self.screen.blit(t, (badge_r.x + badge_r.w//2 - t.get_width()//2,
                                  badge_r.y + 4))

    # ── Status bar ────────────────────────────────────────────────────────────

    def _draw_status_bar(self, game: Awale, message: str = "") -> None:
        pygame.draw.rect(self.screen, STATUS_BG,  STATUS_RECT)
        pygame.draw.line(self.screen, STATUS_EDGE,
                         (0, STATUS_RECT.y), (W, STATUS_RECT.y), 1)

        turn_name: str  = "SUD"  if game.current_player == 0 else "NORD"
        turn_clr: _RGB  = PLAYER_S_CLR if game.current_player == 0 else PLAYER_N_CLR

        # Dot indicator
        dot_x = 24
        dot_y = STATUS_RECT.y + STATUS_RECT.h // 2
        pygame.draw.circle(self.screen, turn_clr, (dot_x, dot_y), 5)

        label = self.f_status.render(f"Tour :  {turn_name}", True, TEXT_MUTED)
        self.screen.blit(label, (38, dot_y - label.get_height() // 2))

        # Score summary right
        summary = self.f_status.render(
            f"SUD  {game.scores[0]}  -  {game.scores[1]}  NORD",
            True, TEXT_MUTED)
        self.screen.blit(summary, (W - summary.get_width() - 20,
                                   dot_y - summary.get_height() // 2))

        # Separator lines
        pygame.draw.line(self.screen, STATUS_EDGE,
                         (W//2 - 110, STATUS_RECT.y + 10),
                         (W//2 - 110, STATUS_RECT.y + STATUS_RECT.h - 10), 1)
        pygame.draw.line(self.screen, STATUS_EDGE,
                         (W//2 + 110, STATUS_RECT.y + 10),
                         (W//2 + 110, STATUS_RECT.y + STATUS_RECT.h - 10), 1)

        # Center: dynamic hint or AI-thinking indicator
        if message and "Calcul" in message:
            hint_txt = "Intelligence artificielle en train de calculer..."
            hint_clr: _RGB = TEXT_ACCENT
        else:
            hint_txt = "Cliquez sur un trou surligné en vert pour jouer"
            hint_clr = TEXT_DIM
        hint = self.f_pts.render(hint_txt, True, hint_clr)
        self.screen.blit(hint, (W//2 - hint.get_width()//2,
                                STATUS_RECT.y + STATUS_RECT.h//2 - hint.get_height()//2))

    # ── Message overlay ───────────────────────────────────────────────────────

    def _draw_message_overlay(self, msg: str) -> None:
        # Semi-transparent backdrop
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 155))
        self.screen.blit(overlay, (0, 0))

        # Message card
        card_w, card_h = 560, 110
        card_x = W // 2 - card_w // 2
        card_y = H // 2 - card_h // 2

        card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        pygame.draw.rect(card_surf, (40, 22, 8, 220),
                         (0, 0, card_w, card_h), border_radius=20)
        self.screen.blit(card_surf, (card_x, card_y))
        pygame.draw.rect(self.screen, BOARD_EDGE,
                         pygame.Rect(card_x, card_y, card_w, card_h),
                         2, border_radius=20)

        # Message text
        surf = self.f_overlay.render(msg, True, TEXT_ACCENT)
        self.screen.blit(surf, (W // 2 - surf.get_width() // 2,
                                card_y + card_h // 2 - surf.get_height() // 2))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _draw_circle_alpha(
        self, cx: int, cy: int, r: int, color_alpha: _RGBA
    ) -> None:
        surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, color_alpha, (r, r), r)
        self.screen.blit(surf, (cx - r, cy - r))

    def _draw_rect_alpha(
        self,
        x: int, y: int, w: int, h: int,
        color_alpha: _RGBA,
        radius: int = 0,
    ) -> None:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, color_alpha, (0, 0, w, h), border_radius=radius)
        self.screen.blit(surf, (x, y))

    # ── Interaction ───────────────────────────────────────────────────────────

    def wait_click_valid(
        self,
        game:        Awale,
        valid_moves: list[int],
        message:     str = "",
    ) -> int:
        """Block until the user clicks a valid hole; return its index."""
        while True:
            # Update hover
            self._hover = self.hole_at(pygame.mouse.get_pos())
            self.draw(game, valid_moves=valid_moves, message=message)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    h = self.hole_at(event.pos)
                    if h is not None and h in valid_moves:
                        self._hover = None
                        return h

    def pump(self) -> None:
        """Process quit events without blocking."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

    def show_result(
        self,
        game:     Awale,
        wait_ms:  int = 4000,
        name_p0:  str = "SUD",
        name_p1:  str = "NORD",
    ) -> None:
        """Display end-of-game result overlay and wait wait_ms milliseconds.

        name_p0 / name_p1 : names of the two physical players (p0=SUD, p1=NORD).
        Defaults to "SUD" / "NORD" for standalone games.
        """
        if game.winner == -1:
            msg = "Egalité !"
        elif game.winner == 0:
            msg = f"Victoire de {name_p0} !"
        else:
            msg = f"Victoire de {name_p1} !"
        self._hover = None
        self.draw(game, message=msg)
        pygame.time.wait(wait_ms)

    # ── Tournament context API ─────────────────────────────────────────────────

    def set_tournament_context(
        self,
        game_num: int,
        total:    int,
        w0:       int,
        w1:       int,
        draws:    int,
        name0:    str,
        name1:    str,
    ) -> None:
        """Call before each game to update the live tournament header."""
        self._tournament = _TournamentCtx(
            game=game_num, total=total,
            w0=w0, w1=w1, draws=draws,
            name0=name0, name1=name1,
        )

    def clear_tournament_context(self) -> None:
        """Remove tournament header and restore normal title."""
        self._tournament = None

    def show_tournament_final(
        self,
        w0:    int,
        w1:    int,
        draws: int,
        name0: str,
        name1: str,
        total: int,
    ) -> None:
        """Full-screen final results card shown at end of tournament."""
        self.screen.fill(BG)

        cx, cy = W // 2, H // 2

        # Dark card
        card_w, card_h = 700, 320
        self._draw_rect_alpha(cx - card_w // 2, cy - card_h // 2,
                               card_w, card_h, (30, 16, 6, 230), radius=24)
        pygame.draw.rect(self.screen, BOARD_EDGE,
                         pygame.Rect(cx - card_w//2, cy - card_h//2,
                                     card_w, card_h), 2, border_radius=24)

        # Title
        t = self.f_overlay.render("RÉSULTATS FINAUX", True, TEXT_ACCENT)
        self.screen.blit(t, (cx - t.get_width()//2, cy - card_h//2 + 18))

        # Subtitle
        sub = self.f_large.render(f"{name0}  vs  {name1}  —  {total} parties",
                                   True, TEXT_MUTED)
        self.screen.blit(sub, (cx - sub.get_width()//2, cy - card_h//2 + 72))

        pygame.draw.line(self.screen, PANEL_EDGE,
                         (cx - 260, cy - card_h//2 + 106),
                         (cx + 260, cy - card_h//2 + 106), 1)

        # Stats row
        for val, lbl, bx, clr in [
            (w0,    name0,      cx - 220, PLAYER_S_CLR),
            (draws, "Égalités", cx,       TEXT_MUTED),
            (w1,    name1,      cx + 220, PLAYER_N_CLR),
        ]:
            pct  = f"{100 * val / total:.1f}%" if total else "–"
            vs   = self.f_score.render(str(val), True, clr)
            vl   = self.f_large.render(lbl, True, clr)
            vp   = self.f_sub.render(pct, True, TEXT_MUTED)
            self.screen.blit(vs, (bx - vs.get_width()//2, cy - 30))
            self.screen.blit(vl, (bx - vl.get_width()//2, cy + 40))
            self.screen.blit(vp, (bx - vp.get_width()//2, cy + 68))

        # Winner banner
        if w0 > w1:
            winner_txt = f"Vainqueur :  {name0}"
            wclr: _RGB = PLAYER_S_CLR
        elif w1 > w0:
            winner_txt = f"Vainqueur :  {name1}"
            wclr = PLAYER_N_CLR
        else:
            winner_txt = "Tournoi à égalité !"
            wclr = TEXT_MUTED
        wsurf = self.f_large.render(winner_txt, True, wclr)
        self.screen.blit(wsurf, (cx - wsurf.get_width()//2, cy + 100))

        hint = self.f_pts.render("Appuyez sur une touche ou attendez…", True, TEXT_DIM)
        self.screen.blit(hint, (cx - hint.get_width()//2, cy + card_h//2 - 30))

        pygame.display.flip()

        # Wait up to 8 seconds or until keypress / close
        start = pygame.time.get_ticks()
        while pygame.time.get_ticks() - start < 8000:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    return

    def quit(self) -> None:
        pygame.quit()
