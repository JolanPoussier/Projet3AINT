"""
Sommet – node in the MCTS game tree.

Value semantics: node.value accumulates results for the player who
MOVED to reach this node (parent's current_player at the time of expansion).
Backpropagation flips the result at each level so UCT always maximises
"how good is this child for the player who is choosing".

rollout_fn (BONUS):
  Optional callable with signature  f(game, valid_moves) -> int
  If provided, it replaces the default random move selection during rollout.
  This allows plugging in the greedy policy from GreedyBot (see mcts.py).
"""
from __future__ import annotations

import math
import random
from typing import Callable

from awale import Awale

# Type alias for a rollout policy function.
RolloutFn = Callable[[Awale, list[int]], int]


class Sommet:
    __slots__ = (
        "game", "parent", "move", "player_moved",
        "children", "visits", "value", "untried_moves",
        "rollout_fn",          # BONUS: pluggable rollout policy
    )

    def __init__(
        self,
        game:          Awale,
        parent:        Sommet | None    = None,
        move:          int    | None    = None,
        player_moved:  int    | None    = None,
        rollout_fn:    RolloutFn | None = None,
    ) -> None:
        self.game:          Awale            = game.copy()
        self.parent:        Sommet | None    = parent
        self.move:          int    | None    = move           # move that led here
        self.player_moved:  int    | None    = player_moved   # player who played it
        self.children:      list[Sommet]     = []
        self.visits:        int              = 0
        self.value:         float            = 0.0
        self.untried_moves: list[int]        = game.get_valid_moves()[:]
        self.rollout_fn:    RolloutFn | None = rollout_fn     # None → random policy

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def is_terminal(self) -> bool:
        return self.game.game_over

    @property
    def is_fully_expanded(self) -> bool:
        return len(self.untried_moves) == 0

    # ── Tree operations ───────────────────────────────────────────────────────

    def uct_score(self, temperature: float) -> float:
        """Upper Confidence Bound applied to Trees (UCT) score."""
        if self.visits == 0:
            return math.inf
        exploit = self.value / self.visits
        explore = temperature * math.sqrt(math.log(self.parent.visits) / self.visits)
        return exploit + explore

    def best_child(self, temperature: float) -> Sommet:
        """Return the child with the highest UCT score."""
        return max(self.children, key=lambda c: c.uct_score(temperature))

    def expand(self) -> Sommet:
        """Pop one untried move, create child node, return it.

        The rollout_fn is propagated so every descendant uses the same policy.
        """
        move       = self.untried_moves.pop()
        mover      = self.game.current_player
        child_game = self.game.copy()
        child_game.make_move(move)
        child = Sommet(
            child_game,
            parent=self,
            move=move,
            player_moved=mover,
            rollout_fn=self.rollout_fn,
        )
        self.children.append(child)
        return child

    def rollout(self) -> float:
        """Playout from this node using the configured policy.

        Policy selection:
          rollout_fn is None  → random move at each step  (default)
          rollout_fn provided → greedy/custom move selection (BONUS)

        Returns 1.0 if player_moved wins, 0.5 for draw, 0.0 for loss.
        (Root node with player_moved=None returns 0.5.)
        """
        if self.player_moved is None:
            return 0.5

        sim = self.game.copy()
        while not sim.game_over:
            valid = sim.get_valid_moves()
            if not valid:
                break
            move = (self.rollout_fn(sim, valid)
                    if self.rollout_fn is not None
                    else random.choice(valid))
            sim.make_move(move)

        if sim.winner == self.player_moved:
            return 1.0
        if sim.winner == -1:
            return 0.5
        return 0.0

    def backpropagate(self, result: float) -> None:
        """Propagate *result* up the tree, flipping at each level.

        The flip is necessary because each level represents the opposing player,
        so a win for the child is a loss for its parent.
        """
        self.visits += 1
        self.value  += result
        if self.parent is not None:
            self.parent.backpropagate(1.0 - result)
