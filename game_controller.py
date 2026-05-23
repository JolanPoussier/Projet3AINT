"""
GameController – orchestrates a single game between two player instances.

Players must expose:
  .awale      : reference to the shared Awale game (set by controller)
  .is_human   : bool (True → GUI interaction; False → AI computation)
  .get_move(player_id) → int | None
  .set_gui(gui)        (optional, called only for human players)
"""
from __future__ import annotations

from typing import Any, TYPE_CHECKING

import pygame

from awale import Awale

if TYPE_CHECKING:
    # Imported only for type-checking to avoid a potential circular import.
    from gui import AwalegUI


class GameController:
    """Runs one complete game and returns the winner.

    Parameters
    ----------
    player0, player1  : Any player-compatible objects (Human, MinMax, MCTS, …).
    display           : Whether to render via Pygame.
    ai_delay          : Pause in seconds after each AI move (visual pacing).
    gui               : Existing AwalegUI to reuse (tournament / App mode).
                        When None and display=True, a new window is created.
    result_wait_ms    : Milliseconds to display the end-of-game overlay.
                        Pass 0 to skip (tournament mode handles it manually).
    """

    def __init__(
        self,
        player0:        Any,
        player1:        Any,
        display:        bool         = True,
        ai_delay:       float        = 0.4,
        gui:            AwalegUI | None = None,
        result_wait_ms: int          = 4000,
    ) -> None:
        self.game           = Awale()
        self.players        = [player0, player1]
        self.display        = display
        self.ai_delay       = int(ai_delay * 1000)   # convert to milliseconds
        self.result_wait_ms = result_wait_ms

        if display:
            from gui import AwalegUI as _UI
            self.gui: AwalegUI | None = gui if gui is not None else _UI()
        else:
            self.gui = None

        # Give both players the shared game reference.
        for player in self.players:
            player.awale = self.game
            if hasattr(player, "set_gui"):
                player.set_gui(self.gui)

    def run(self) -> int | None:
        """Play one full game.

        Returns
        -------
        int | None
            0 if player 0 wins, 1 if player 1 wins, -1 for a draw.
        """
        last_move: int | None = None

        while not self.game.game_over:
            pid   = self.game.current_player
            valid = self.game.get_valid_moves(pid)

            if not valid:
                break

            if self.display:
                human_valid = valid if self.players[pid].is_human else None
                self.gui.draw(
                    self.game,
                    valid_moves=human_valid,
                    last_move=last_move,
                    message="" if self.players[pid].is_human else "Calcul en cours…",
                )
                self.gui.pump()

            move = self.players[pid].get_move(pid)
            if move is None:
                break

            last_move = move
            self.game.make_move(move)

            if self.display and not self.players[pid].is_human:
                pygame.time.wait(self.ai_delay)

        if self.display:
            self.gui.draw(self.game, last_move=last_move)
            if self.result_wait_ms > 0:
                self.gui.show_result(self.game, wait_ms=self.result_wait_ms)

        return self.game.winner
