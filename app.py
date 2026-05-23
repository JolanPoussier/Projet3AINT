"""
app.py – Application Pygame tout-en-un pour Awalé.

Chaque interaction (menu, sélection, partie, tournoi) se déroule
entièrement dans la fenêtre Pygame ; aucune saisie console n'est requise.

Architecture
────────────
  PlayerDef        – descripteur immuable d'un joueur (nom + factories)
  Button           – bouton arrondi avec état survol
  PlayerCard       – carte de joueur sélectionnable (idle / survol / sélectionné)
  Spinner          – sélecteur numérique avec label intégré
  _SelectionConfig – résultat de l'écran de sélection
  App              – contrôleur principal qui enchaîne les écrans
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Callable

import pygame

from gui import (
    AwalegUI, W, H,
    BG,
    PANEL_BG, PANEL_EDGE, PANEL_ACTIVE,
    TEXT_PRIMARY, TEXT_MUTED, TEXT_ACCENT, TEXT_DIM,
    PLAYER_S_CLR, PLAYER_N_CLR,
    SEED_DOT,
    STATUS_BG, STATUS_EDGE,
)
from game_controller import GameController
from tournament import Tournament
from human import Human
from stupid_bot import StupidBot
from minmax import MinMax
from mcts import MCTS
from greedy import GreedyBot

# ── Type alias ────────────────────────────────────────────────────────────────

Factory = Callable[[], object]
"""Callable that returns a fresh, independent player instance."""

# ── Player registry ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PlayerDef:
    """Immutable descriptor for a single AI / human player type.

    Attributes
    ----------
    name         : Display name shown in every UI screen.
    factory      : Full-strength factory (depth 6 / 800 iterations).
                   Used for single games and headless tournaments.
    vis_factory  : Lightweight factory (depth 4 / 300 iterations).
                   Used for visual tournaments where speed matters.
    """

    name:        str
    factory:     Factory
    vis_factory: Factory


ALL_PLAYERS: tuple[PlayerDef, ...] = (
    PlayerDef("Humain",
              lambda: Human(),          lambda: Human()),
    PlayerDef("BotAléatoire",
              lambda: StupidBot(),      lambda: StupidBot()),
    PlayerDef("Glouton",
              lambda: GreedyBot(),      lambda: GreedyBot()),
    PlayerDef("MinMax-H1",
              lambda: MinMax(depth=6, heuristic_id=0),
              lambda: MinMax(depth=4, heuristic_id=0)),
    PlayerDef("MinMax-H2",
              lambda: MinMax(depth=6, heuristic_id=1),
              lambda: MinMax(depth=4, heuristic_id=1)),
    PlayerDef("MinMax-Pression",
              lambda: MinMax(depth=6, heuristic_id=2),
              lambda: MinMax(depth=4, heuristic_id=2)),
    PlayerDef("MinMax-Phases",
              lambda: MinMax(depth=6, heuristic_id=3),
              lambda: MinMax(depth=4, heuristic_id=3)),
    PlayerDef("MCTS-Aléatoire",
              lambda: MCTS(800, policy="random"),
              lambda: MCTS(300, policy="random")),
    PlayerDef("MCTS-Glouton",
              lambda: MCTS(800, policy="greedy"),
              lambda: MCTS(300, policy="greedy")),
)

# Human excluded from tournament selection screens.
BOT_PLAYERS: tuple[PlayerDef, ...] = tuple(
    p for p in ALL_PLAYERS if p.name != "Humain"
)

# Fast reverse-lookup by name.
_REGISTRY: dict[str, PlayerDef] = {p.name: p for p in ALL_PLAYERS}


def get_player(name: str) -> PlayerDef:
    """Return the PlayerDef for *name*, raising KeyError if unknown."""
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(f"Joueur inconnu : {name!r}") from None


# ── Predefined tournament matchups ────────────────────────────────────────────

Matchup = tuple[str, str]
"""(name_player0, name_player1)"""

SPEC_MATCHUPS: tuple[Matchup, ...] = (
    ("MinMax-H1",      "BotAléatoire"),
    ("BotAléatoire",   "Glouton"),
    ("MCTS-Aléatoire", "MinMax-H2"),
    ("MinMax-H1",      "MinMax-H2"),
    ("Glouton",        "MCTS-Aléatoire"),
    ("MinMax-H2",      "Glouton"),
)

BONUS_MATCHUPS: tuple[Matchup, ...] = (
    ("MinMax-Pression", "MinMax-H1"),
    ("MinMax-Pression", "MinMax-H2"),
    ("MinMax-Phases",   "MinMax-H1"),
    ("MinMax-Phases",   "MinMax-H2"),
    ("MinMax-Phases",   "MinMax-Pression"),
    ("MCTS-Glouton",    "MCTS-Aléatoire"),
    ("MCTS-Glouton",    "MinMax-H2"),
    ("MCTS-Glouton",    "Glouton"),
)

# ── Grid layout constants (player-selection screen) ───────────────────────────

_GRID_COLS    = 5
_CARD_W       = (W - 140 - (_GRID_COLS - 1) * 10) // _GRID_COLS  # ≈ 188 px
_CARD_H       = 48
_CARD_GAP_X   = 10   # horizontal gap between cards
_CARD_GAP_Y   = 7    # vertical gap between card rows
_GRID_X0      = 70   # left margin of the card grid
_SECTION_Y0   = 105  # y-start of the SUD section
_LABEL_H      = 28   # height reserved for the section label above each grid

# ── Widgets ───────────────────────────────────────────────────────────────────

class Button:
    """Rounded-rectangle button with hover highlight.

    Parameters
    ----------
    label     : Text displayed inside the button.
    rect      : Position and size as (x, y, w, h) or pygame.Rect.
    accent    : Highlight / border color on hover. Defaults to TEXT_ACCENT.
    font_size : Font size in points.
    bold      : Whether to render the label in bold.
    """

    _font_cache: dict[tuple[int, bool], pygame.font.Font] = {}

    def __init__(
        self,
        label: str,
        rect: tuple | pygame.Rect,
        accent: tuple[int, int, int] | None = None,
        font_size: int = 18,
        bold: bool = True,
    ) -> None:
        self.label      = label
        self.rect       = pygame.Rect(rect)
        self.accent     = accent or TEXT_ACCENT
        self._is_hovered = False
        self._font      = self._get_font(font_size, bold)

    @classmethod
    def _get_font(cls, size: int, bold: bool) -> pygame.font.Font:
        key = (size, bold)
        if key not in cls._font_cache:
            cls._font_cache[key] = pygame.font.SysFont("Segoe UI", size, bold=bold)
        return cls._font_cache[key]

    def contains(self, pos: tuple[int, int]) -> bool:
        """Return True if *pos* lies within the button area."""
        return self.rect.collidepoint(pos)

    def update(self, mouse_pos: tuple[int, int]) -> None:
        """Refresh the internal hover state from the current mouse position."""
        self._is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        bg_color     = PANEL_ACTIVE if self._is_hovered else PANEL_BG
        border_color = self.accent  if self._is_hovered else PANEL_EDGE
        text_color   = self.accent  if self._is_hovered else TEXT_PRIMARY

        pygame.draw.rect(surface, bg_color,     self.rect, border_radius=12)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=12)

        label_surf = self._font.render(self.label, True, text_color)
        surface.blit(
            label_surf,
            (
                self.rect.centerx - label_surf.get_width()  // 2,
                self.rect.centery - label_surf.get_height() // 2,
            ),
        )


class PlayerCard:
    """Selectable tile for a single player type.

    Visual states
    -------------
    idle      – dark background, muted text
    hovered   – tinted background, primary text
    selected  – vivid tinted background, bright border, accent text

    Parameters
    ----------
    name       : Player display name.
    rect       : Position and size as (x, y, w, h) or pygame.Rect.
    side_color : Team accent color (orange for SUD, blue for NORD).
    """

    _font_name:  pygame.font.Font | None = None
    _font_label: pygame.font.Font | None = None

    def __init__(
        self,
        name: str,
        rect: tuple | pygame.Rect,
        side_color: tuple[int, int, int] | None = None,
    ) -> None:
        self.name        = name
        self.rect        = pygame.Rect(rect)
        self.side_color  = side_color or TEXT_ACCENT
        self.selected    = False
        self._is_hovered = False

        if PlayerCard._font_name is None:
            PlayerCard._font_name  = pygame.font.SysFont("Segoe UI", 13, bold=True)
            PlayerCard._font_label = pygame.font.SysFont("Segoe UI", 11)

    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def update(self, mouse_pos: tuple[int, int]) -> None:
        self._is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        r, g, b = self.side_color

        if self.selected:
            self._blit_tinted_bg(surface, r, g, b, alpha=45)
            pygame.draw.rect(surface, self.side_color, self.rect, 2, border_radius=10)
        elif self._is_hovered:
            self._blit_tinted_bg(surface, r, g, b, alpha=20)
            pygame.draw.rect(surface, PANEL_EDGE, self.rect, 1, border_radius=10)
        else:
            pygame.draw.rect(surface, PANEL_BG,   self.rect, border_radius=10)
            pygame.draw.rect(surface, PANEL_EDGE, self.rect, 1, border_radius=10)

        text_color = (
            self.side_color if self.selected
            else (TEXT_PRIMARY if self._is_hovered else TEXT_MUTED)
        )
        label = self._font_name.render(self.name, True, text_color)
        surface.blit(
            label,
            (
                self.rect.centerx - label.get_width()  // 2,
                self.rect.centery - label.get_height() // 2,
            ),
        )

    def _blit_tinted_bg(
        self,
        surface: pygame.Surface,
        r: int,
        g: int,
        b: int,
        alpha: int,
    ) -> None:
        tint = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        pygame.draw.rect(tint, (r, g, b, alpha),
                         (0, 0, self.rect.w, self.rect.h), border_radius=10)
        surface.blit(tint, (self.rect.x, self.rect.y))


class Spinner:
    """Numeric selector rendered as:  [label]  [−]  [value]  [+]

    The optional *label* is drawn immediately to the left of the decrement
    button.  The whole widget is horizontally centered on (*cx*, *cy*).
    Holding Shift while clicking steps by 10 instead of 1.

    Parameters
    ----------
    cx, cy : Center of the full widget (label + controls).
    value  : Initial value.
    lo, hi : Inclusive valid range.
    label  : Optional text label rendered to the left of the buttons.
    """

    # Widget sizing constants
    _BTN_W     = 44
    _BTN_H     = 44
    _VAL_W     = 100
    _BTN_GAP   = 12   # gap between adjacent controls
    _LABEL_GAP = 16   # extra gap between label and the minus button

    _font_value: pygame.font.Font | None = None
    _font_label: pygame.font.Font | None = None

    def __init__(
        self,
        cx: int,
        cy: int,
        value: int = 20,
        lo: int = 2,
        hi: int = 500,
        label: str = "",
    ) -> None:
        self.value       = value
        self.lo          = lo
        self.hi          = hi
        self._label_text = label

        self._init_fonts()

        bw, bh = self._BTN_W, self._BTN_H
        gap    = self._BTN_GAP

        if label:
            lw          = self._font_label.size(label)[0]
            controls_w  = bw + gap + self._VAL_W + gap + bw
            total_w     = lw + self._LABEL_GAP + controls_w
            x_minus     = cx - total_w // 2 + lw + self._LABEL_GAP
            self._label_x: int | None = cx - total_w // 2
        else:
            x_minus      = cx - bw - gap - 60
            self._label_x = None

        self._rect_minus = pygame.Rect(x_minus,                              cy - bh // 2, bw, bh)
        self._rect_value = pygame.Rect(x_minus + bw + gap,                   cy - bh // 2, self._VAL_W, bh)
        self._rect_plus  = pygame.Rect(x_minus + bw + gap + self._VAL_W + gap, cy - bh // 2, bw, bh)

    @classmethod
    def _init_fonts(cls) -> None:
        if cls._font_value is None:
            cls._font_value = pygame.font.SysFont("Segoe UI", 20, bold=True)
        if cls._font_label is None:
            cls._font_label = pygame.font.SysFont("Segoe UI", 16, bold=True)

    def handle_click(self, pos: tuple[int, int]) -> None:
        """Adjust the value on a click event.  Shift held → ±10 step."""
        step = 10 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1
        if self._rect_minus.collidepoint(pos):
            self.value = max(self.lo, self.value - step)
        elif self._rect_plus.collidepoint(pos):
            self.value = min(self.hi, self.value + step)

    def draw(self, surface: pygame.Surface) -> None:
        mouse_pos = pygame.mouse.get_pos()

        # Label
        if self._label_text and self._label_x is not None:
            lbl = self._font_label.render(self._label_text, True, TEXT_MUTED)
            cy  = self._rect_minus.centery
            surface.blit(lbl, (self._label_x, cy - lbl.get_height() // 2))

        # Decrement / increment buttons
        for rect, symbol in ((self._rect_minus, "−"), (self._rect_plus, "+")):
            hovered = rect.collidepoint(mouse_pos)
            pygame.draw.rect(surface, PANEL_ACTIVE if hovered else PANEL_BG,   rect, border_radius=8)
            pygame.draw.rect(surface, TEXT_ACCENT  if hovered else PANEL_EDGE, rect, 2, border_radius=8)
            sym = self._font_value.render(symbol, True, TEXT_ACCENT if hovered else TEXT_PRIMARY)
            surface.blit(sym, (rect.centerx - sym.get_width() // 2,
                               rect.centery - sym.get_height() // 2))

        # Current value
        val = self._font_value.render(str(self.value), True, TEXT_ACCENT)
        surface.blit(
            val,
            (
                self._rect_value.centerx - val.get_width()  // 2,
                self._rect_value.centery - val.get_height() // 2,
            ),
        )


# ── Selection result ──────────────────────────────────────────────────────────

@dataclass
class _SelectionConfig:
    """Carries the result of the player-selection screen to the launcher."""

    name0:        str
    name1:        str
    factory0:     Factory
    factory1:     Factory
    vis_factory0: Factory
    vis_factory1: Factory
    n_games:      int   = 20
    ai_delay:     float = 0.05


# ── Application ───────────────────────────────────────────────────────────────

class App:
    """Top-level controller that drives all screens inside a single Pygame window.

    A single AwalegUI instance is created at startup and passed by reference
    to GameController and Tournament so the window is never closed and
    re-opened between screens.
    """

    # ── Shared layout constants ───────────────────────────────────────────

    _HEADER_TITLE_Y    = 8
    _HEADER_SUBTITLE_Y = 58
    _HEADER_DIVIDER_Y  = 82
    _STATUS_BAR_H      = 38

    def __init__(self) -> None:
        # AwalegUI initialises Pygame and opens the window.
        self.ui     = AwalegUI()
        self.screen = self.ui.screen
        self.clock  = self.ui.clock

        # Typography – loaded once, reused everywhere.
        self._font_title   = pygame.font.SysFont("Segoe UI", 42, bold=True)
        self._font_sub     = pygame.font.SysFont("Segoe UI", 15)
        self._font_label   = pygame.font.SysFont("Segoe UI", 13)
        self._font_section = pygame.font.SysFont("Segoe UI", 16, bold=True)
        self._font_body    = pygame.font.SysFont("Segoe UI", 14)
        self._font_matchup = pygame.font.SysFont("Segoe UI", 18, bold=True)

    # ═══════════════════════════════════════════════════════════════════════════
    # Public entry point
    # ═══════════════════════════════════════════════════════════════════════════

    def run(self) -> None:
        """Main loop: show the menu and dispatch to the chosen screen."""
        while True:
            self._dispatch(self._show_menu())

    # ═══════════════════════════════════════════════════════════════════════════
    # Routing
    # ═══════════════════════════════════════════════════════════════════════════

    def _dispatch(self, choice: str) -> None:
        """Route a menu selection to the corresponding screen or action."""
        if choice == "game":
            cfg = self._show_player_select(
                players=ALL_PLAYERS,
                title="NOUVELLE PARTIE",
                show_tournament_options=False,
            )
            if cfg:
                self._run_single_game(cfg)

        elif choice == "tournament_visual":
            cfg = self._show_player_select(
                players=BOT_PLAYERS,
                title="TOURNOI GRAPHIQUE",
                show_tournament_options=True,
            )
            if cfg:
                self._run_visual_tournament(cfg)

        elif choice == "spec_tournaments":
            self._run_predefined_series(SPEC_MATCHUPS, "TOURNOIS DU CAHIER DES CHARGES")

        elif choice == "bonus_tournaments":
            self._run_predefined_series(BONUS_MATCHUPS, "TOURNOIS BONUS")

        elif choice == "quit":
            pygame.quit()
            sys.exit()

    # ═══════════════════════════════════════════════════════════════════════════
    # Screen: main menu
    # ═══════════════════════════════════════════════════════════════════════════

    def _show_menu(self) -> str:
        """Render the main menu and return the key of the chosen entry."""
        entries: list[tuple[str, str, tuple]] = [
            ("Nouvelle Partie",                "game",              TEXT_ACCENT),
            ("Tournoi Graphique",              "tournament_visual", PLAYER_S_CLR),
            ("Tournois du Cahier des Charges", "spec_tournaments",  PLAYER_N_CLR),
            ("Tournois Bonus",                 "bonus_tournaments", SEED_DOT),
            ("Quitter",                        "quit",              TEXT_MUTED),
        ]

        btn_w, btn_h, btn_gap = 600, 58, 13
        total_h  = len(entries) * btn_h + (len(entries) - 1) * btn_gap
        start_y  = (H - total_h) // 2 + 18
        center_x = W // 2

        buttons: list[tuple[Button, str]] = [
            (
                Button(label, (center_x - btn_w // 2, start_y + i * (btn_h + btn_gap), btn_w, btn_h),
                       accent=color, font_size=19),
                key,
            )
            for i, (label, key, color) in enumerate(entries)
        ]

        while True:
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    for btn, key in buttons:
                        if btn.contains(event.pos):
                            return key

            self.screen.fill(BG)
            self._draw_main_header()
            self._draw_status_bar()
            for btn, _ in buttons:
                btn.update(mouse_pos)
                btn.draw(self.screen)
            pygame.display.flip()
            self.clock.tick(60)

    # ═══════════════════════════════════════════════════════════════════════════
    # Screen: player selection
    # ═══════════════════════════════════════════════════════════════════════════

    def _show_player_select(
        self,
        players: tuple[PlayerDef, ...],
        title: str,
        show_tournament_options: bool,
    ) -> _SelectionConfig | None:
        """Render the two-sided player-selection screen.

        Returns a populated _SelectionConfig on confirmation,
        or None if the user navigated back.
        """
        names    = [p.name for p in players]
        by_name  = {p.name: p for p in players}
        selected = [names[0], names[min(1, len(names) - 1)]]

        # ── Vertical layout ─────────────────────────────────────────────
        rows      = (len(names) + _GRID_COLS - 1) // _GRID_COLS
        section_h = _LABEL_H + rows * (_CARD_H + _CARD_GAP_Y) - _CARD_GAP_Y

        y_sud     = _SECTION_Y0
        y_nord    = y_sud  + section_h + 14
        y_options = y_nord + section_h + 10

        # ── Tournament options (spinner + speed buttons) ─────────────────
        spinner:       Spinner | None     = None
        speed_buttons: list[Button]       = []
        speeds = [("Rapide (0.05 s)", 0.05), ("Moyen  (0.20 s)", 0.20), ("Lent   (0.50 s)", 0.50)]
        speed_index    = 0
        bsx = bsy      = 0  # initialised only when show_tournament_options is True

        if show_tournament_options:
            spinner    = Spinner(W // 2, y_options + 22, value=20, label="Nombre de parties :")
            sw, sh     = 196, 36
            bsx        = W // 2 - (len(speeds) * sw + (len(speeds) - 1) * 10) // 2
            bsy        = y_options + 74
            speed_buttons = [
                Button(label, (bsx + i * (sw + 10), bsy, sw, sh), accent=TEXT_ACCENT, font_size=13)
                for i, (label, _) in enumerate(speeds)
            ]
            y_launch = bsy + sh + 14
        else:
            y_launch = y_nord + section_h + 14

        btn_launch = Button("Lancer",    (W // 2 - 160, y_launch, 320, 52), accent=TEXT_ACCENT, font_size=19)
        btn_back   = Button("← Retour",  (28, 56, 114, 34),                  accent=TEXT_MUTED,  font_size=14)

        cards = [
            self._build_player_cards(names, y_sud  + _LABEL_H, PLAYER_S_CLR, selected, side=0),
            self._build_player_cards(names, y_nord + _LABEL_H, PLAYER_N_CLR, selected, side=1),
        ]

        while True:
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.MOUSEBUTTONDOWN:
                    if btn_back.contains(event.pos):
                        return None

                    if btn_launch.contains(event.pos):
                        cfg = self._build_config(by_name, selected, speeds, speed_index,
                                                 spinner, show_tournament_options)
                        return cfg

                    if spinner:
                        spinner.handle_click(event.pos)

                    for i, sb in enumerate(speed_buttons):
                        if sb.contains(event.pos):
                            speed_index = i

                    for side in (0, 1):
                        for card in cards[side]:
                            if card.contains(event.pos):
                                selected[side] = card.name
                                for c in cards[side]:
                                    c.selected = (c.name == selected[side])

            # ── Render ──────────────────────────────────────────────────
            self.screen.fill(BG)
            self._draw_section_header(title)
            self._draw_status_bar()

            for label_text, color, y_sec, side in (
                ("Joueur SUD",  PLAYER_S_CLR, y_sud,  0),
                ("Joueur NORD", PLAYER_N_CLR, y_nord, 1),
            ):
                lbl   = self._font_section.render(label_text, True, color)
                badge = self._font_label.render(f"→  {selected[side]}", True, color)
                self.screen.blit(lbl,   (_GRID_X0, y_sec))
                self.screen.blit(badge, (_GRID_X0 + lbl.get_width() + 14, y_sec + 5))

            for side in (0, 1):
                for card in cards[side]:
                    card.update(mouse_pos)
                    card.draw(self.screen)

            if show_tournament_options and spinner:
                spinner.draw(self.screen)
                speed_lbl = self._font_section.render("Vitesse :", True, TEXT_MUTED)
                self.screen.blit(speed_lbl, (bsx - speed_lbl.get_width() - 10, bsy + 8))
                for i, sb in enumerate(speed_buttons):
                    sb._is_hovered = (i == speed_index) or sb.rect.collidepoint(mouse_pos)
                    sb.draw(self.screen)

            btn_launch.update(mouse_pos)
            btn_launch.draw(self.screen)
            btn_back.update(mouse_pos)
            btn_back.draw(self.screen)

            pygame.display.flip()
            self.clock.tick(60)

    @staticmethod
    def _build_player_cards(
        names:    list[str],
        base_y:   int,
        color:    tuple[int, int, int],
        selected: list[str],
        side:     int,
    ) -> list[PlayerCard]:
        """Construct the card grid for one player side."""
        cards: list[PlayerCard] = []
        for idx, name in enumerate(names):
            col  = idx % _GRID_COLS
            row  = idx // _GRID_COLS
            x    = _GRID_X0 + col * (_CARD_W + _CARD_GAP_X)
            y    = base_y   + row * (_CARD_H  + _CARD_GAP_Y)
            card = PlayerCard(name, (x, y, _CARD_W, _CARD_H), side_color=color)
            card.selected = (name == selected[side])
            cards.append(card)
        return cards

    @staticmethod
    def _build_config(
        by_name:                dict[str, PlayerDef],
        selected:               list[str],
        speeds:                 list[tuple[str, float]],
        speed_index:            int,
        spinner:                Spinner | None,
        show_tournament_options: bool,
    ) -> _SelectionConfig:
        """Assemble a _SelectionConfig from the current screen state."""
        p0  = by_name[selected[0]]
        p1  = by_name[selected[1]]
        cfg = _SelectionConfig(
            name0=p0.name,         name1=p1.name,
            factory0=p0.factory,   factory1=p1.factory,
            vis_factory0=p0.vis_factory, vis_factory1=p1.vis_factory,
        )
        if show_tournament_options and spinner:
            cfg.n_games  = spinner.value
            cfg.ai_delay = speeds[speed_index][1]
        return cfg

    # ═══════════════════════════════════════════════════════════════════════════
    # Screen: predefined visual tournament series
    # ═══════════════════════════════════════════════════════════════════════════

    def _run_predefined_series(
        self,
        matchups:  tuple[Matchup, ...],
        title:     str,
        n_games:   int   = 20,
        ai_delay:  float = 0.05,
    ) -> None:
        """Play each matchup visually, one after the other.

        A 2-second intro slide separates consecutive matchups.
        show_tournament_final (called inside run_visual) blocks up to 8 s.
        """
        for index, (name0, name1) in enumerate(matchups):
            self._show_matchup_intro(title, index, len(matchups), name0, name1)
            t = Tournament(get_player(name0).vis_factory, get_player(name1).vis_factory,
                           n_games=n_games)
            t.run_visual(name0, name1, ai_delay=ai_delay, result_wait_ms=600, gui=self.ui)

        pygame.display.set_caption("Awalé – Abapa")

    def _show_matchup_intro(
        self,
        title:  str,
        index:  int,
        total:  int,
        name0:  str,
        name1:  str,
    ) -> None:
        """Display an intro slide and block for 2 s or until user input."""
        self.screen.fill(BG)
        self._draw_section_header(title)
        self._blit_centered(
            self._font_matchup.render(f"Matchup {index + 1} / {total}  —  {name0}  vs  {name1}",
                                      True, TEXT_ACCENT),
            H // 2 - 18,
        )
        self._blit_centered(
            self._font_body.render("Cliquez ou attendez pour lancer…", True, TEXT_DIM),
            H // 2 + 18,
        )
        pygame.display.flip()
        self._wait_for_input(timeout_ms=2000)

    # ═══════════════════════════════════════════════════════════════════════════
    # Game / tournament launchers
    # ═══════════════════════════════════════════════════════════════════════════

    def _run_single_game(self, cfg: _SelectionConfig) -> None:
        """Start one game using the shared AwalegUI window."""
        p0 = cfg.factory0()
        p1 = cfg.factory1()
        GameController(p0, p1,
                       display=True,
                       ai_delay=0.5,
                       gui=self.ui,
                       result_wait_ms=4000).run()
        pygame.display.set_caption("Awalé – Abapa")

    def _run_visual_tournament(self, cfg: _SelectionConfig) -> None:
        """Start a user-configured visual tournament using the shared window."""
        t = Tournament(cfg.vis_factory0, cfg.vis_factory1, n_games=cfg.n_games)
        t.run_visual(cfg.name0, cfg.name1,
                     ai_delay=cfg.ai_delay,
                     result_wait_ms=600,
                     gui=self.ui)
        pygame.display.set_caption("Awalé – Abapa")

    # ═══════════════════════════════════════════════════════════════════════════
    # Drawing helpers
    # ═══════════════════════════════════════════════════════════════════════════

    def _draw_main_header(self) -> None:
        """Decorative title block used on the main menu."""
        self._blit_centered(self._font_title.render("AWALÉ", True, TEXT_ACCENT), self._HEADER_TITLE_Y)
        self._blit_centered(
            self._font_sub.render("Abapa  ·  Jeu de plateau africain", True, TEXT_MUTED), 64
        )
        cx = W // 2
        pygame.draw.line(self.screen, PANEL_EDGE, (cx - 220, 90), (cx - 28, 90), 1)
        pygame.draw.line(self.screen, PANEL_EDGE, (cx + 28,  90), (cx + 220, 90), 1)
        self._blit_centered(self._font_label.render("◆", True, TEXT_ACCENT), 83)

    def _draw_section_header(self, subtitle: str) -> None:
        """Compact title + subtitle block used on every sub-screen."""
        self._blit_centered(self._font_title.render("AWALÉ", True, TEXT_ACCENT), self._HEADER_TITLE_Y)
        self._blit_centered(self._font_sub.render(subtitle, True, TEXT_MUTED),   self._HEADER_SUBTITLE_Y)
        pygame.draw.line(self.screen, PANEL_EDGE,
                         (60, self._HEADER_DIVIDER_Y), (W - 60, self._HEADER_DIVIDER_Y), 1)

    def _draw_status_bar(self) -> None:
        """Persistent hint bar anchored to the bottom of every menu screen."""
        bar = pygame.Rect(0, H - self._STATUS_BAR_H, W, self._STATUS_BAR_H)
        pygame.draw.rect(self.screen, STATUS_BG, bar)
        pygame.draw.line(self.screen, STATUS_EDGE,
                         (0, H - self._STATUS_BAR_H), (W, H - self._STATUS_BAR_H), 1)
        hint = self._font_body.render("Cliquez pour naviguer  ·  Awalé – Abapa", True, TEXT_DIM)
        self._blit_centered(hint, H - 26)

    def _blit_centered(self, surface: pygame.Surface, y: int) -> None:
        """Blit *surface* horizontally centered on the screen at row *y*."""
        self.screen.blit(surface, (W // 2 - surface.get_width() // 2, y))

    # ═══════════════════════════════════════════════════════════════════════════
    # Input helpers
    # ═══════════════════════════════════════════════════════════════════════════

    def _wait_for_input(self, timeout_ms: int) -> None:
        """Block until the user clicks / presses a key or the timeout elapses."""
        deadline = pygame.time.get_ticks() + timeout_ms
        while pygame.time.get_ticks() < deadline:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    return
