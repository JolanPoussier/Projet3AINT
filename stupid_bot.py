"""StupidBot – chooses a random valid move."""
from __future__ import annotations

import random

from awale import Awale


class StupidBot:
    is_human: bool = False

    def __init__(self) -> None:
        self.awale: Awale = Awale()

    def get_move(self, player: int) -> int | None:
        """Return a uniformly random valid move, or None if none exist."""
        valid = self.awale.get_valid_moves(player)
        if not valid:
            return None
        return random.choice(valid)
