"""
GreedyBot – tactical player that evaluates the CURRENT position only
(no lookahead), using a greedy weighted scoring of each candidate move.

Evaluation of a move (single-ply simulation):
  +10  per seed immediately captured
  - 2  per seed on OUR side after move that the opponent can capture (2-3 holes)
  + 0.5 per valid move we gain (mobility)
  - 0.5 per valid move opponent keeps
  + 0.1 per seed remaining on our side (board presence)
"""
from __future__ import annotations

from awale import Awale


class GreedyBot:
    is_human: bool = False

    def __init__(self) -> None:
        self.awale: Awale = Awale()

    def get_move(self, player: int) -> int | None:
        """Return the highest-scoring move for *player*, or None if none exist."""
        valid = self.awale.get_valid_moves(player)
        if not valid:
            return None

        best_move  = valid[0]
        best_score = float("-inf")

        for hole in valid:
            score = self._evaluate(hole, player)
            if score > best_score:
                best_score = score
                best_move  = hole

        return best_move

    # ── Evaluation ────────────────────────────────────────────────────────────

    def _evaluate(self, hole: int, player: int) -> float:
        """Score *hole* for *player* via a single-ply simulation."""
        opp      = 1 - player
        sim      = self.awale.copy()
        captures = sim.make_move(hole)

        score = captures * 10.0

        # Penalise holes on our side that the opponent can capture next turn
        my_side_threat = sum(
            sim.board[h] for h in Awale.holes_of(player)
            if sim.board[h] in (2, 3)
        )
        score -= my_side_threat * 2.0

        # Mobility difference
        my_moves  = len(sim.get_valid_moves(player))
        opp_moves = len(sim.get_valid_moves(opp))
        score += (my_moves - opp_moves) * 0.5

        # Board presence
        my_seeds = sum(sim.board[h] for h in Awale.holes_of(player))
        score += my_seeds * 0.1

        return score
