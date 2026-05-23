"""
Tournament runner – pits players against each other over many games
without graphical display and reports win/draw statistics.

Usage (from main.py or REPL):
    from tournament import Tournament
    from minmax     import MinMax
    from stupid_bot import StupidBot

    t = Tournament(lambda: MinMax(depth=5, heuristic_id=0),
                   lambda: StupidBot(),
                   n_games=100)
    t.run()
    t.report()
"""
from __future__ import annotations

from typing import Any, Callable, TYPE_CHECKING

from awale import Awale

if TYPE_CHECKING:
    from gui import AwalegUI

# Type alias for player factory callables
Factory = Callable[[], Any]


class Tournament:
    def __init__(
        self,
        factory0: Factory,
        factory1: Factory,
        n_games:  int = 100,
    ) -> None:
        """
        factory0 / factory1 : callables that return a fresh player instance.
        n_games              : total games played (half with each colour).
        """
        self.factory0: Factory    = factory0
        self.factory1: Factory    = factory1
        self.n_games:  int        = n_games
        self.results:  list[int]  = []   # mapped winner per game (-1 / 0 / 1)

    def run(self) -> Tournament:
        self.results = []
        for i in range(self.n_games):
            # Alternate who plays which side to study first-player advantage
            if i % 2 == 0:
                p0, p1  = self.factory0(), self.factory1()
                swapped = False
            else:
                p0, p1  = self.factory1(), self.factory0()
                swapped = True

            winner = self._play(p0, p1)

            # Remap to "who won from factory0's perspective"
            if winner == -1:
                self.results.append(-1)
            elif swapped:
                self.results.append(1 - winner)
            else:
                self.results.append(winner)

        return self

    def report(self, name0: str = "Joueur 0", name1: str = "Joueur 1") -> None:
        n  = len(self.results)
        w0 = self.results.count(0)
        w1 = self.results.count(1)
        dr = self.results.count(-1)
        sep = "-" * 48
        print(f"\n{sep}")
        print(f"  {name0:20s} vs {name1:20s}")
        print(f"  Parties jouees : {n}")
        print(f"  {name0:20s} : {w0:3d} victoires  ({100*w0/n:.1f}%)")
        print(f"  {name1:20s} : {w1:3d} victoires  ({100*w1/n:.1f}%)")
        print(f"  Egalites        : {dr:3d}             ({100*dr/n:.1f}%)")
        print(f"{sep}\n")

    # ── Visual mode ───────────────────────────────────────────────────────────

    def run_visual(
        self,
        name0:          str,
        name1:          str,
        ai_delay:       float          = 0.05,
        result_wait_ms: int            = 600,
        gui:            AwalegUI | None = None,
    ) -> Tournament:
        """
        Run the tournament with a live Pygame window.

        Each game is displayed on the board; a tournament header replaces the
        normal title bar showing:  matchup · progress bar · live win counters.

        Parameters
        ----------
        name0 / name1    : display names of the two players.
        ai_delay         : seconds between AI moves (default 0.05 s = fast).
        result_wait_ms   : ms to show end-of-game result (default 600 ms).
        gui              : existing AwalegUI to reuse (App mode).
                           When None, a new window is created and closed on exit.
        """
        from gui import AwalegUI
        from game_controller import GameController

        _owned = gui is None
        if _owned:
            gui = AwalegUI()
        self.results: list[int] = []
        wins0, wins1, draws = 0, 0, 0

        for i in range(self.n_games):
            # Update tournament header before drawing
            gui.set_tournament_context(i + 1, self.n_games,
                                       wins0, wins1, draws,
                                       name0, name1)

            # Alternate starting colour each game
            if i % 2 == 0:
                p0, p1  = self.factory0(), self.factory1()
                swapped = False
            else:
                p0, p1  = self.factory1(), self.factory0()
                swapped = True

            ctrl = GameController(p0, p1,
                                  display=True,
                                  ai_delay=ai_delay,
                                  gui=gui,
                                  result_wait_ms=0)   # handled below with names
            winner_raw: int | None = ctrl.run()

            # Show per-game result with the correct player name (not SUD/NORD),
            # because sides are swapped every other game.
            if result_wait_ms > 0:
                n_p0 = name1 if swapped else name0   # who is physically playing SUD
                n_p1 = name0 if swapped else name1   # who is physically playing NORD
                gui.show_result(ctrl.game,
                                wait_ms=result_wait_ms,
                                name_p0=n_p0, name_p1=n_p1)

            # Remap to factory0-relative result
            if winner_raw == -1:
                mapped = -1
                draws += 1
            elif swapped:
                mapped = 1 - winner_raw  # type: ignore[operator]
                if mapped == 0:
                    wins0 += 1
                else:
                    wins1 += 1
            else:
                mapped = winner_raw      # type: ignore[assignment]
                if mapped == 0:
                    wins0 += 1
                else:
                    wins1 += 1

            self.results.append(mapped)  # type: ignore[arg-type]

        # Final stats screen
        gui.clear_tournament_context()
        gui.show_tournament_final(wins0, wins1, draws, name0, name1,
                                  self.n_games)
        if _owned:
            gui.quit()   # only close if we created the window ourselves
        return self

    # ── Internal ──────────────────────────────────────────────────────────────

    @staticmethod
    def _play(p0: Any, p1: Any) -> int | None:
        game    = Awale()
        players = [p0, p1]
        for p in players:
            p.awale = game

        while not game.game_over:
            pid   = game.current_player
            valid = game.get_valid_moves(pid)
            if not valid:
                break
            move = players[pid].get_move(pid)
            if move is None:
                break
            game.make_move(move)

        return game.winner
