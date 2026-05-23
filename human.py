"""Human player – moves selected via mouse click."""
from __future__ import annotations

from typing import TYPE_CHECKING

from awale import Awale

if TYPE_CHECKING:
    # Imported only for static analysis; avoids a circular dependency at runtime
    # since gui.py imports awale.py.
    from gui import AwalegUI


class Human:
    """Delegates move selection to AwalegUI.wait_click_valid().

    Requires set_gui() to be called before get_move().
    """

    is_human: bool = True

    def __init__(self) -> None:
        self.awale: Awale          = Awale()
        self._gui:  AwalegUI | None = None

    def set_gui(self, gui: AwalegUI) -> None:
        """Attach the graphical interface used to capture mouse clicks."""
        self._gui = gui

    def get_move(self, player: int) -> int | None:
        """Block until the human clicks a valid hole; return its index."""
        valid = self.awale.get_valid_moves(player)
        if not valid:
            return None
        return self._gui.wait_click_valid(self.awale, valid)
