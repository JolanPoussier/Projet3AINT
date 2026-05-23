"""
Awalé – point d'entrée.

Modes disponibles :
  1. Partie graphique (Human vs IA, IA vs IA, …)
  2. Tournoi automatique (statistiques sur N parties)
"""

import sys
import pygame

from awale          import Awale
from gui            import AwalegUI
from game_controller import GameController
from tournament     import Tournament

from human      import Human
from stupid_bot import StupidBot
from minmax     import MinMax
from mcts       import MCTS
from greedy     import GreedyBot


# ── Factories ─────────────────────────────────────────────────────────────────

PLAYER_FACTORIES = {
    "human"       : lambda: Human(),
    "stupid"      : lambda: StupidBot(),
    "minmax1"     : lambda: MinMax(depth=6, heuristic_id=0),
    "minmax2"     : lambda: MinMax(depth=6, heuristic_id=1),
    "minmax3"     : lambda: MinMax(depth=6, heuristic_id=2),   # BONUS H2
    "minmax4"     : lambda: MinMax(depth=6, heuristic_id=3),   # BONUS H3
    "mcts"        : lambda: MCTS(iterations=800, temperature=1.414, policy="random"),
    "mcts_greedy" : lambda: MCTS(iterations=800, temperature=1.414, policy="greedy"),  # BONUS
    "greedy"      : lambda: GreedyBot(),
}

NAMES = {
    "human"      : "Humain",
    "stupid"     : "BotAléatoire",
    "minmax1"    : "MinMax-H1",
    "minmax2"    : "MinMax-H2",
    "minmax3"    : "MinMax-H2(Pression)",   # BONUS
    "minmax4"    : "MinMax-H3(Phases)",     # BONUS
    "mcts"       : "MCTS-Aléatoire",
    "mcts_greedy": "MCTS-Glouton",          # BONUS
    "greedy"     : "Glouton",
}


# ── Menu console ─────────────────────────────────────────────────────────────

def choose_player(label: str) -> str:
    keys = list(PLAYER_FACTORIES.keys())
    print(f"\n{label} :")
    for i, k in enumerate(keys):
        print(f"  {i+1}. {NAMES[k]}")
    while True:
        try:
            idx = int(input("Choix : ")) - 1
            if 0 <= idx < len(keys):
                return keys[idx]
        except ValueError:
            pass
        print("Entrée invalide.")


def menu_game():
    k0 = choose_player("Joueur SUD  (Player 0)")
    k1 = choose_player("Joueur NORD (Player 1)")
    p0 = PLAYER_FACTORIES[k0]()
    p1 = PLAYER_FACTORIES[k1]()
    ctrl = GameController(p0, p1, display=True, ai_delay=0.5)
    winner = ctrl.run()
    if ctrl.gui:
        ctrl.gui.quit()
    return winner


def menu_tournament():
    print("\n-- Tournoi --")
    k0 = choose_player("Joueur 0")
    k1 = choose_player("Joueur 1")
    try:
        n = int(input("Nombre de parties [100] : ") or "100")
    except ValueError:
        n = 100

    print(f"\nLancement de {n} parties {NAMES[k0]} vs {NAMES[k1]} …")
    t = Tournament(PLAYER_FACTORIES[k0], PLAYER_FACTORIES[k1], n_games=n)
    t.run()
    t.report(NAMES[k0], NAMES[k1])


# ── Visual tournament factories (depth=4 / MCTS 300 iter for display speed) ──

VISUAL_FACTORIES = {
    "stupid"      : lambda: StupidBot(),
    "minmax1"     : lambda: MinMax(depth=4, heuristic_id=0),
    "minmax2"     : lambda: MinMax(depth=4, heuristic_id=1),
    "minmax3"     : lambda: MinMax(depth=4, heuristic_id=2),
    "minmax4"     : lambda: MinMax(depth=4, heuristic_id=3),
    "mcts"        : lambda: MCTS(iterations=300, temperature=1.414, policy="random"),
    "mcts_greedy" : lambda: MCTS(iterations=300, temperature=1.414, policy="greedy"),
    "greedy"      : lambda: GreedyBot(),
}

VISUAL_NAMES = {
    "stupid"      : "BotAléatoire",
    "minmax1"     : "MinMax-H1",
    "minmax2"     : "MinMax-H2(Avancé)",
    "minmax3"     : "MinMax-H2(Pression)",
    "minmax4"     : "MinMax-H3(Phases)",
    "mcts"        : "MCTS-Aléatoire",
    "mcts_greedy" : "MCTS-Glouton",
    "greedy"      : "Glouton",
}


def choose_visual_player(label: str) -> str:
    keys = list(VISUAL_FACTORIES.keys())
    print(f"\n{label} :")
    for i, k in enumerate(keys):
        print(f"  {i+1}. {VISUAL_NAMES[k]}")
    while True:
        try:
            idx = int(input("Choix : ")) - 1
            if 0 <= idx < len(keys):
                return keys[idx]
        except ValueError:
            pass
        print("Entrée invalide.")


def menu_tournament_visual():
    """Watch a tournament in the graphical window with live stats."""
    print("\n-- Tournoi graphique --")
    print("(Profondeur MinMax = 4, MCTS = 300 iterations pour la fluidité)\n")

    k0 = choose_visual_player("Joueur SUD  (Player 0)")
    k1 = choose_visual_player("Joueur NORD (Player 1)")

    try:
        n = int(input("Nombre de parties [20] : ") or "20")
    except ValueError:
        n = 20

    try:
        delay = float(input("Délai entre coups en secondes [0.05] : ") or "0.05")
    except ValueError:
        delay = 0.05

    print(f"\nLancement du tournoi graphique : "
          f"{VISUAL_NAMES[k0]} vs {VISUAL_NAMES[k1]} — {n} parties …")

    t = Tournament(VISUAL_FACTORIES[k0], VISUAL_FACTORIES[k1], n_games=n)
    t.run_visual(VISUAL_NAMES[k0], VISUAL_NAMES[k1],
                 ai_delay=delay, result_wait_ms=600)
    t.report(VISUAL_NAMES[k0], VISUAL_NAMES[k1])


def run_all_tournaments():
    """Matchups requested by the spec (100 games each)."""
    matchups = [
        ("minmax1", "stupid",  "MinMax-H1 vs BotAléatoire"),
        ("stupid",  "greedy",  "BotAléatoire vs Glouton"),
        ("mcts",    "minmax2", "MCTS vs MinMax-H2"),
        ("minmax1", "minmax2", "MinMax-H1 vs MinMax-H2"),
        ("greedy",  "mcts",    "Glouton vs MCTS"),
        ("minmax2", "greedy",  "MinMax-H2 vs Glouton"),
    ]
    for k0, k1, desc in matchups:
        print(f"\n{desc} – 100 parties …")
        t = Tournament(PLAYER_FACTORIES[k0], PLAYER_FACTORIES[k1], n_games=100)
        t.run()
        t.report(NAMES[k0], NAMES[k1])


def run_bonus_tournaments():
    """
    BONUS – Additional matchups showcasing the new heuristics and MCTS-Greedy.

    Covers:
      • H2 (Pression de capture) vs H1 et H0
      • H3 (Phases)              vs H1 et H0
      • MCTS-Glouton             vs MCTS-Aléatoire
      • MCTS-Glouton             vs MinMax-H2
    """
    print("\n" + "=" * 52)
    print("  BONUS – Tournois heuristiques supplémentaires")
    print("=" * 52)

    matchups = [
        # Nouvelles heuristiques MinMax
        ("minmax3", "minmax1", "MinMax-H2(Pression) vs MinMax-H1"),
        ("minmax3", "minmax2", "MinMax-H2(Pression) vs MinMax-H2(Avancé)"),
        ("minmax4", "minmax1", "MinMax-H3(Phases)   vs MinMax-H1"),
        ("minmax4", "minmax2", "MinMax-H3(Phases)   vs MinMax-H2(Avancé)"),
        ("minmax4", "minmax3", "MinMax-H3(Phases)   vs MinMax-H2(Pression)"),
        # MCTS politique gloutonne
        ("mcts_greedy", "mcts",    "MCTS-Glouton vs MCTS-Aléatoire"),
        ("mcts_greedy", "minmax2", "MCTS-Glouton vs MinMax-H2(Avancé)"),
        ("mcts_greedy", "greedy",  "MCTS-Glouton vs Glouton"),
    ]
    for k0, k1, desc in matchups:
        print(f"\n{desc} – 100 parties …")
        t = Tournament(PLAYER_FACTORIES[k0], PLAYER_FACTORIES[k1], n_games=100)
        t.run()
        t.report(NAMES[k0], NAMES[k1])


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    """Lance l'interface graphique complète."""
    from app import App
    App().run()


if __name__ == "__main__":
    main()
