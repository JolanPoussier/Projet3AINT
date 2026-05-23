# Awalé – Abapa Variant with AI Players

Implementation of the Awalé board game (Abapa rules) in Python, featuring multiple AI strategies and a graphical interface.

## Rules (Abapa)

- 12 holes (6 per player), 4 seeds each at start — 48 total.
- Players sow seeds counter-clockwise. A seed count ≥ 12 skips the origin hole.
- **Capture**: if the last seed lands on an opponent hole containing 2 or 3 seeds, those seeds are captured (and continue backwards while the condition holds).
- **Starvation rule**: you must feed the opponent if their side is empty.
- **Grand-slam rule**: you cannot leave the opponent with 0 seeds unless there is no other move.
- **Win**: first player to capture ≥ 25 seeds wins (24–24 = draw).
- **Forfeit**: no valid moves or 50 consecutive turns without capture → remaining seeds collected by each side.

## Project Structure

| File | Role |
|---|---|
| [awale.py](awale.py) | Core game logic (board, sowing, capture, terminal detection) |
| [game_controller.py](game_controller.py) | Orchestrates a single game between two players |
| [tournament.py](tournament.py) | Runs N headless games and prints win/draw statistics |
| [gui.py](gui.py) | Pygame graphical interface |
| [main.py](main.py) | Entry point — console menu |
| [human.py](human.py) | Human player (click-based via GUI) |
| [stupid_bot.py](stupid_bot.py) | Random bot |
| [greedy.py](greedy.py) | Greedy bot (single-ply evaluation) |
| [minmax.py](minmax.py) | MinMax with alpha-beta pruning (2 heuristics) |
| [mcts.py](mcts.py) | Monte Carlo Tree Search |
| [sommet.py](sommet.py) | MCTS tree node (UCT, expansion, rollout, backpropagation) |

## AI Players

### StupidBot
Picks a random valid move.

### GreedyBot
Single-ply evaluation with no lookahead. Scores each move by:
- `+10` per seed immediately captured
- `-2` per seed on own side vulnerable to opponent capture (2–3 seeds)
- `±0.5` per net mobility gain
- `+0.1` per seed remaining on own side

### MinMax (alpha-beta pruning)
Depth-6 search with two selectable heuristics:

- **H1 – Score diff**: `score[player] - score[opponent]`
- **H2 – Advanced**: score diff (×10) + mobility (×1) − opponent threat (×2) + territory (×0.3)

### MCTS (Monte Carlo Tree Search)
UCT-based tree search with random rollout policy.

- Default: 800 iterations, exploration constant √2 ≈ 1.414
- Selects the most-visited child after the budget is exhausted (robust criterion)
- Supports time-based budget via `time_limit` parameter

## Requirements

```
python >= 3.10
pygame
```

Install dependencies:

```bash
pip install pygame
```

## Running the Game

```bash
python main.py
```

Menu options:
1. **Graphical game** – choose any combination of players (Human, bots, AI)
2. **Custom tournament** – pick two AI agents and run N games headlessly
3. **Full benchmark** – run all matchups defined in the spec (100 games each)

## Tournament Matchups (spec)

| Matchup | Description |
|---|---|
| MinMax-H1 vs BotAléatoire | Baseline sanity check |
| BotAléatoire vs Glouton | Random vs greedy |
| MCTS vs MinMax-H2 | Search strategies compared |
| MinMax-H1 vs MinMax-H2 | Heuristic comparison |
| Glouton vs MCTS | Greedy vs probabilistic |
| MinMax-H2 vs Glouton | Advanced heuristic vs greedy |

## Board Layout

```
North (player 1): [11][10][ 9][ 8][ 7][ 6]
South (player 0): [ 0][ 1][ 2][ 3][ 4][ 5]
```

Sowing direction: counter-clockwise → `(pos + 1) % 12`
