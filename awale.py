"""
Awalé (Abapa variant) – core game logic.

Board layout (holes 0-11, CCW sowing = (pos+1)%12):
  North player (1): [11][10][ 9][ 8][ 7][ 6]
  South player (0): [ 0][ 1][ 2][ 3][ 4][ 5]
"""
from __future__ import annotations


class Awale:
    NO_CAPTURE_LIMIT: int = 50

    def __init__(self) -> None:
        self.board:            list[int]  = [4] * 12
        self.scores:           list[int]  = [0, 0]
        self.current_player:   int        = 0
        self.no_capture_count: int        = 0
        self.game_over:        bool       = False
        self.winner:           int | None = None  # 0, 1, or -1 (draw)

    # ── Public API ────────────────────────────────────────────────────────────

    def copy(self) -> Awale:
        """Return a fast shallow-copy of the game state (no __init__ overhead)."""
        g = Awale.__new__(Awale)
        g.board             = self.board[:]
        g.scores            = self.scores[:]
        g.current_player    = self.current_player
        g.no_capture_count  = self.no_capture_count
        g.game_over         = self.game_over
        g.winner            = self.winner
        return g

    @staticmethod
    def holes_of(player: int) -> list[int]:
        """Return the six hole indices belonging to *player*."""
        return list(range(6)) if player == 0 else list(range(6, 12))

    @staticmethod
    def opp_holes_of(player: int) -> list[int]:
        """Return the six hole indices belonging to the opponent of *player*."""
        return list(range(6, 12)) if player == 0 else list(range(6))

    def get_valid_moves(self, player: int | None = None) -> list[int]:
        """Return all legal moves for *player* (defaults to current player)."""
        if player is None:
            player = self.current_player
        if self.game_over:
            return []

        my_holes  = self.holes_of(player)
        opp_holes = self.opp_holes_of(player)

        candidates = [h for h in my_holes if self.board[h] > 0]
        if not candidates:
            return []

        opp_seeds = sum(self.board[h] for h in opp_holes)

        # Starvation rule: must feed the opponent when their side is empty.
        if opp_seeds == 0:
            feeding = [h for h in candidates if self._will_reach_opp(h, player)]
            return feeding  # empty list → terminal state

        # Grand-slam filter: cannot leave opponent with 0 seeds (unless forced).
        non_slam = [h for h in candidates if not self._is_grand_slam(h, player)]
        return non_slam if non_slam else candidates

    def make_move(self, hole: int) -> int:
        """Execute *hole* in place and advance the turn.

        Returns the number of seeds captured.
        Raises RuntimeError if the game is already over.
        """
        if self.game_over:
            raise RuntimeError("make_move called on a finished game")

        player   = self.current_player
        last_pos = self._sow(hole)
        captures = self._capture(last_pos, player)

        self.no_capture_count = 0 if captures > 0 else self.no_capture_count + 1
        self.current_player   = 1 - player
        self._check_terminal()
        return captures

    # ── Shared low-level primitives ───────────────────────────────────────────

    @staticmethod
    def _simulate_sow(board: list[int], hole: int) -> int:
        """Sow seeds from *hole* in-place on *board*.

        Skips the source hole when a full lap would revisit it (≥ 12 seeds).
        Returns the index of the last hole that received a seed.

        This is the single canonical sow implementation reused by every
        helper that needs a simulated (non-mutating) move.
        """
        seeds       = board[hole]
        board[hole] = 0
        skip        = hole if seeds >= 12 else -1
        pos, rem    = hole, seeds
        while rem > 0:
            pos = (pos + 1) % 12
            if pos == skip:
                continue
            board[pos] += 1
            rem -= 1
        return pos

    @staticmethod
    def _apply_capture(board: list[int], last_pos: int, opp_set: set[int]) -> int:
        """Remove 2-or-3-seed chains from *board* starting backwards at *last_pos*.

        Walks backwards (CCW) while the current position is in the opponent's
        territory and holds exactly 2 or 3 seeds.
        Returns the total number of seeds captured.
        """
        captured, pos = 0, last_pos
        while pos in opp_set and board[pos] in (2, 3):
            captured  += board[pos]
            board[pos] = 0
            pos        = (pos - 1) % 12
        return captured

    # ── Private helpers ───────────────────────────────────────────────────────

    def _sow(self, hole: int) -> int:
        """Sow directly on the live board; return last position."""
        return self._simulate_sow(self.board, hole)

    def _capture(self, last_pos: int, player: int) -> int:
        """Apply capture on the live board and update the player's score."""
        opp_set  = set(self.opp_holes_of(player))
        captured = self._apply_capture(self.board, last_pos, opp_set)
        self.scores[player] += captured
        return captured

    def _will_reach_opp(self, hole: int, player: int) -> bool:
        """Return True if sowing from *hole* places ≥ 1 seed on the opponent's side."""
        board     = self.board[:]
        opp_holes = self.opp_holes_of(player)
        before    = [board[h] for h in opp_holes]
        self._simulate_sow(board, hole)
        return any(board[h] > before[i] for i, h in enumerate(opp_holes))

    def _sim_captures(self, hole: int, player: int) -> int:
        """Simulate sow + capture on a board copy; return the capture count."""
        board    = self.board[:]
        last_pos = self._simulate_sow(board, hole)
        opp_set  = set(self.opp_holes_of(player))
        return self._apply_capture(board, last_pos, opp_set)

    def _is_grand_slam(self, hole: int, player: int) -> bool:
        """Return True if this move would empty every hole on the opponent's side."""
        board    = self.board[:]
        last_pos = self._simulate_sow(board, hole)
        opp_set  = set(self.opp_holes_of(player))
        self._apply_capture(board, last_pos, opp_set)
        return all(board[h] == 0 for h in opp_set)

    def _check_terminal(self) -> None:
        for p in (0, 1):
            if self.scores[p] >= 25:
                self.game_over = True
                self.winner    = p
                return
        if self.scores[0] == 24 and self.scores[1] == 24:
            self.game_over = True
            self.winner    = -1
            return
        if (not self.get_valid_moves(self.current_player)
                or self.no_capture_count >= self.NO_CAPTURE_LIMIT):
            self._collect_remaining()

    def _collect_remaining(self) -> None:
        for h in range(6):
            self.scores[0] += self.board[h]
            self.board[h]   = 0
        for h in range(6, 12):
            self.scores[1] += self.board[h]
            self.board[h]   = 0
        self.game_over = True
        if self.scores[0] > self.scores[1]:
            self.winner = 0
        elif self.scores[1] > self.scores[0]:
            self.winner = 1
        else:
            self.winner = -1

    def __str__(self) -> str:
        north = [self.board[i] for i in range(11, 5, -1)]
        south = self.board[:6]
        turn  = "Nord" if self.current_player == 1 else "Sud"
        return (f"Nord[{self.scores[1]:2d}]: {north}\n"
                f"Sud [{self.scores[0]:2d}]: {south}\n"
                f"Tour: {turn}")
