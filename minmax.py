"""MinMax player with alpha-beta pruning and four heuristics."""
from __future__ import annotations

import math
from typing import Callable

from awale import Awale


# ── Heuristics ────────────────────────────────────────────────────────────────

def heuristic_score(game: Awale, player: int) -> float:
    """
    Heuristic 0 – pure score difference.
    Fast and straightforward: captured seeds are the only metric.
    Simple baseline, good for quick comparisons.
    """
    return float(game.scores[player] - game.scores[1 - player])


def heuristic_advanced(game: Awale, player: int) -> float:
    """
    Heuristic 1 – score + mobility + board control.

    Components:
      score_diff  : captured seeds advantage                  (weight 10)
      mobility    : difference in number of valid moves       (weight  1)
      opp_threat  : seeds on OUR side capturable by opponent  (weight -2)
      territory   : seeds on own side vs opponent's side      (weight 0.3)
    """
    opp = 1 - player

    score_diff = game.scores[player] - game.scores[opp]
    mobility   = len(game.get_valid_moves(player)) - len(game.get_valid_moves(opp))

    # Holes on our side that have 2 or 3 seeds (capture bait for opponent)
    opp_threat = sum(
        game.board[h] for h in Awale.holes_of(player)
        if game.board[h] in (2, 3)
    )

    my_seeds  = sum(game.board[h] for h in Awale.holes_of(player))
    opp_seeds = sum(game.board[h] for h in Awale.holes_of(opp))

    return (score_diff * 10
            + mobility * 1
            - opp_threat * 2
            + (my_seeds - opp_seeds) * 0.3)


def heuristic_capture_pressure(game: Awale, player: int) -> float:
    """
    Heuristic 2 – tactical capture pressure (BONUS).

    Focuses on immediate capture threats in both directions:
      capturable_now : seeds we can capture right now          (weight +4)
      threatened_now : seeds opponent can capture from us      (weight -3)
      empty_penalty  : each empty hole on our side = lost space(weight -0.5)
      score_diff     : score advantage                         (weight 10)

    Differs from H1: ignores global mobility/territory, concentrates
    entirely on the tactical 2-3-seed pattern that drives all captures.
    """
    opp = 1 - player

    score_diff = game.scores[player] - game.scores[opp]

    # Opponent holes with 2-3 seeds = we can likely capture them
    capturable_now = sum(
        game.board[h] for h in Awale.holes_of(opp)
        if game.board[h] in (2, 3)
    )

    # Our holes with 2-3 seeds = opponent can capture them
    threatened_now = sum(
        game.board[h] for h in Awale.holes_of(player)
        if game.board[h] in (2, 3)
    )

    # Empty holes = we're losing board presence
    my_empty = sum(1 for h in Awale.holes_of(player) if game.board[h] == 0)

    return (score_diff * 10
            + capturable_now * 4
            - threatened_now * 3
            - my_empty * 0.5)


def heuristic_endgame(game: Awale, player: int) -> float:
    """
    Heuristic 3 – phase-adaptive strategy (BONUS).

    Dynamically switches strategy based on seeds remaining on the board:

    Early/mid game (board seeds > 24):
      Prioritise mobility and territory control to build a positional
      advantage before the endgame scramble.
        score_diff   (weight  8)
        mobility     (weight  2)
        territory    (weight  0.4)

    Late game (board seeds ≤ 24):
      Focus on closing the gap to 25 as fast as possible.
        score_diff        (weight 15)
        urgency           (weight  3)  – opponent needs more seeds to win
        capturable_now    (weight  5)  – immediate harvest opportunities

    Fundamentally different from H0–H2: it is the only heuristic that
    reads the total seeds on board to alter its own weights at run-time.
    """
    opp            = 1 - player
    total_on_board = sum(game.board)
    score_diff     = game.scores[player] - game.scores[opp]

    if total_on_board > 24:                          # ── early / mid game ──
        mobility  = (len(game.get_valid_moves(player))
                     - len(game.get_valid_moves(opp)))
        my_seeds  = sum(game.board[h] for h in Awale.holes_of(player))
        opp_seeds = sum(game.board[h] for h in Awale.holes_of(opp))
        return (score_diff * 8
                + mobility * 2
                + (my_seeds - opp_seeds) * 0.4)

    else:                                            # ── endgame ──
        to_win_us  = max(0, 25 - game.scores[player])
        to_win_opp = max(0, 25 - game.scores[opp])
        capturable = sum(
            game.board[h] for h in Awale.holes_of(opp)
            if game.board[h] in (2, 3)
        )
        return (score_diff * 15
                + (to_win_opp - to_win_us) * 3
                + capturable * 5)


# ── MinMax class ──────────────────────────────────────────────────────────────

# Type alias for a heuristic function.
Heuristic = Callable[[Awale, int], float]


class MinMax:
    """
    MinMax player with alpha-beta pruning.

    heuristic_id: 0 → heuristic_score            (pure score diff)
                  1 → heuristic_advanced          (score + mobility + territory)
                  2 → heuristic_capture_pressure  (tactical 2-3 pattern) [BONUS]
                  3 → heuristic_endgame           (phase-adaptive)        [BONUS]
    """

    is_human: bool = False

    _HEURISTICS: list[Heuristic] = [
        heuristic_score,
        heuristic_advanced,
        heuristic_capture_pressure,   # BONUS
        heuristic_endgame,            # BONUS
    ]

    def __init__(self, depth: int = 6, heuristic_id: int = 0) -> None:
        if not 0 <= heuristic_id < len(self._HEURISTICS):
            raise ValueError(
                f"heuristic_id must be 0–{len(self._HEURISTICS) - 1}, got {heuristic_id}"
            )
        self.awale:      Awale     = Awale()
        self.depth:      int       = depth
        self._heuristic: Heuristic = self._HEURISTICS[heuristic_id]

    def get_move(self, player: int) -> int | None:
        valid = self.awale.get_valid_moves(player)
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]

        best_move = valid[0]
        best_val  = -math.inf

        for move in valid:
            child = self.awale.copy()
            child.make_move(move)
            val = self._minmax(child, self.depth - 1, -math.inf, math.inf,
                               False, player)
            if val > best_val:
                best_val  = val
                best_move = move

        return best_move

    # ── Alpha-beta ────────────────────────────────────────────────────────────

    def _minmax(
        self,
        game:       Awale,
        depth:      int,
        alpha:      float,
        beta:       float,
        maximising: bool,
        player:     int,
    ) -> float:

        if game.game_over or depth == 0:
            return self._heuristic(game, player)

        valid = game.get_valid_moves(game.current_player)
        if not valid:
            return self._heuristic(game, player)

        if maximising:
            value = -math.inf
            for move in valid:
                child = game.copy()
                child.make_move(move)
                value = max(value,
                            self._minmax(child, depth - 1, alpha, beta,
                                         False, player))
                alpha = max(alpha, value)
                if beta <= alpha:
                    break
            return value
        else:
            value = math.inf
            for move in valid:
                child = game.copy()
                child.make_move(move)
                value = min(value,
                            self._minmax(child, depth - 1, alpha, beta,
                                         True, player))
                beta = min(beta, value)
                if beta <= alpha:
                    break
            return value
