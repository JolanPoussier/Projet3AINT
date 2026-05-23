"""
MCTS player – Monte Carlo Tree Search.

Supports two rollout policies (BONUS):
  policy="random"  – uniform random move selection during simulation (default)
  policy="greedy"  – semi-greedy: favours moves that capture the most seeds,
                     falls back to random when no capture is available.
                     Uses Awale._sim_captures() so no extra game copy is needed
                     per candidate, keeping rollout overhead low.
"""
from __future__ import annotations

import random
import time
from typing import Callable

from awale import Awale
from sommet import Sommet, RolloutFn


# ── Rollout policies ──────────────────────────────────────────────────────────

def _random_policy(game: Awale, valid_moves: list[int]) -> int:
    """Uniform random move selection."""
    return random.choice(valid_moves)


def _greedy_policy(game: Awale, valid_moves: list[int]) -> int:
    """Semi-greedy rollout policy (BONUS).

    At each simulation step, pick the move that captures the most seeds.
    If no move yields captures, fall back to random.

    Implementation detail: uses Awale._sim_captures() which works on a local
    board copy internally — no full game-state copy needed per candidate.
    This keeps the overhead of the greedy policy modest compared to a full
    GreedyBot._evaluate() call (which simulates the entire move).
    """
    player    = game.current_player
    best_move: int | None = None
    best_cap  = 0

    for hole in valid_moves:
        cap = game._sim_captures(hole, player)
        if cap > best_cap:
            best_cap  = cap
            best_move = hole

    return best_move if best_move is not None else random.choice(valid_moves)


_POLICIES: dict[str, RolloutFn] = {
    "random": _random_policy,
    "greedy": _greedy_policy,
}


# ── MCTS class ────────────────────────────────────────────────────────────────

class MCTS:
    """Monte Carlo Tree Search.

    Parameters
    ----------
    iterations  : Max number of MCTS iterations (used when time_limit is None).
    time_limit  : Max seconds per move (overrides iterations when set).
    temperature : UCT exploration constant (√2 ≈ 1.414 is standard).
    policy      : Rollout policy – "random" (default) or "greedy" (BONUS).
    """

    is_human: bool = False

    def __init__(
        self,
        iterations:  int        = 1000,
        time_limit:  float | None = None,
        temperature: float      = 1.414,
        policy:      str        = "random",
    ) -> None:
        if policy not in _POLICIES:
            raise ValueError(f"Unknown policy {policy!r}. Choose from: {list(_POLICIES)}")
        self.awale:       Awale     = Awale()
        self.iterations:  int       = iterations
        self.time_limit:  float | None = time_limit
        self.temperature: float     = temperature
        self._rollout_fn: RolloutFn = _POLICIES[policy]

    def get_move(self, player: int) -> int | None:
        """Return the best move for *player*, or None if no move is available."""
        valid = self.awale.get_valid_moves(player)
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]

        root = Sommet(self.awale, parent=None, move=None,
                      player_moved=None, rollout_fn=self._rollout_fn)

        if self.time_limit is not None:
            deadline = time.time() + self.time_limit
            while time.time() < deadline:
                self._iterate(root)
        else:
            for _ in range(self.iterations):
                self._iterate(root)

        if not root.children:
            return valid[0]

        # Choose most-visited child (robust criterion, less sensitive to outliers)
        best = max(root.children, key=lambda c: c.visits)
        return best.move

    # ── MCTS phases ───────────────────────────────────────────────────────────

    def _iterate(self, root: Sommet) -> None:
        """Run one full Select → Expand → Rollout → Backpropagate cycle."""
        node = self._select(root)

        if not node.is_terminal:
            if not node.is_fully_expanded:
                node = node.expand()        # expansion
            result = node.rollout()         # simulation
        else:
            result = node.rollout()         # terminal: direct evaluation

        node.backpropagate(result)          # backpropagation

    def _select(self, node: Sommet) -> Sommet:
        """Descend the tree via UCT until reaching a non-fully-expanded or terminal node."""
        while not node.is_terminal and node.is_fully_expanded:
            node = node.best_child(self.temperature)
        return node
