# Tak Board Game & AI

A Python implementation of the abstract strategy game **Tak** (`5x5` and `6x6`), playable in the terminal or through a `tkinter` board interface against a search-based AI agent.

If you are new to Tak, this 5-minute video covers flat stones, standing walls, capstones, stack movement, and road wins:
- [How to Play Tak (YouTube)](https://www.youtube.com/watch?v=E414WFmkzps)

## Screenshots

| Default 3D View | Rotated 3D Camera View |
| :---: | :---: |
| ![Tak 3D GUI — Default View](assets/gameplay-front-view.jpg) | ![Tak 3D GUI — Rotated View](assets/gameplay-rotated-view.jpg) |

## What's Inside

- **Full `5x5` and `6x6` rule engine**: Supports the first-turn opponent flat rule (`ply < 2`), reserve tracking (21 stones + 1 capstone on `5x5`; 30 + 1 on `6x6`), stack carrying up to board size `N`, and capstone wall-flattening.
- **TPS position loader**: `Board.from_tps()` parses standard [PlayTak](https://playtak.com/) TPS strings so mid-game and tactical boards can be loaded in one line.
- **Adversarial search (`ai.py`)**: Minimax and Alpha-Beta pruning (with root `alpha` bound updates) using `±(10000 + depth)` terminal scoring so the AI prefers faster road wins and delays forced losses.
- **Dijkstra road-distance heuristic**: Evaluates non-terminal boards by running two-pass Dijkstra (`heapq`, left-to-right and top-to-bottom) over weighted square costs alongside top-flat differential.
- **Desktop GUI & CLI**: Click-by-click stack picking and dropping with live drop previews, buried-stack inspection, and a background AI worker thread so the window stays responsive during search.

## Project Structure

```text
.
├── assets/          # Gameplay screenshots for the README
├── main.py          # CLI entry point (Human vs AI, Visual GUI, AI vs Random, AI vs AI)
├── gui.py           # tkinter visual board, 3D stack bars, and threaded AI turn handler
├── board.py         # Board state, deep copy, ASCII printer, and TPS parser
├── rules.py         # Two-pass orthogonal BFS road detection and flat-count tiebreakers
├── moves.py         # Legal placements, cached stack-drop compositions, and move execution
├── ai.py            # Dijkstra road heuristic, evaluation function, Minimax, and Alpha-Beta
├── players.py       # Human CLI prompt, random baseline, and AI player wrapper
├── dataset.py       # 20 public PlayTak TPS positions (5 openings, 10 mid-game, 5 tactical)
└── experiments.py   # Minimax vs Alpha-Beta node/time benchmarks and AI vs Random trials
```

## Getting Started

The game engine and GUI only require **Python 3.10+** and the standard library (`tkinter` for the visual board; on Ubuntu/Debian, make sure `python3-tk` is installed).

```bash
git clone https://github.com/mahmoud1126/TAK-board-game.git
cd TAK-board-game
git checkout develop
```

Optional packages used for data analysis and testing (`numpy`, `pandas`, `matplotlib`, `seaborn`, `pytest`):

```bash
pip install -r requirements.txt
```

### Running the Game

Start the interactive menu:

```bash
python main.py
```

Or open the visual board directly:

```bash
python gui.py
```

**GUI stack controls:**
- Click an empty square to place your selected piece (`Flat`, `Wall`, or `Capstone`).
- Click one of your stacks to pick it up; click the origin square again before moving to leave a bottom stone behind.
- Click highlighted orthogonal squares step-by-step to drop stones along a line, or right-click anywhere to cancel the move.

### Running Tests & Benchmarks

Verify road detection edge cases, TPS dataset loading, and search benchmarks:

```bash
python rules.py        # Road win sanity checks (walls, capstones, bending roads, double-road rule)
python dataset.py      # Validates all 20 PlayTak TPS positions and legal move generation
python experiments.py  # Compares Minimax vs Alpha-Beta nodes/time and runs AI vs Random games
```

## How the AI Evaluates a Board

Tak's branching factor grows quickly once stacks form (often 70+ legal moves per turn on `5x5`), so full-game tree search is impractical. At `depth == 0`, `evaluate(board, me)` combines two signals:

1. **Weighted Road Distance (`Dijkstra`, `O(N^2 log N)`)**:
   Instead of unweighted BFS, `road_distance()` assigns each square an entry cost based on its current top piece:
   - `0` : own flat stone (`F`) or capstone (`C`)
   - `1` : empty square
   - `2` : opponent flat stone (can be covered by a stack move)
   - `size + 1` : standing wall (`S`) or opponent capstone (blocks roads)

   The minimum cost across horizontal and vertical passes measures how many steps each side needs to connect opposite edges.

2. **Evaluation Score**:
   ```python
   score = 10 * (road_distance(board, opp) - road_distance(board, me)) + 2 * (flats[me] - flats[opp])
   ```
   Weighting road distance at `10x` versus `2x` for flat count ensures the AI prioritizes blocking an opponent's 4-in-a-row threat with a standing wall (forcing them to route around it) rather than placing a greedy flat stone that the opponent could simply step onto.

## Documentation

Full design notes, algorithm complexity analysis, literature review, and benchmark methodology are available in the [Project Documentation (Google Doc)](https://docs.google.com/document/d/1OUUj4-K-3x-08TuS_OVPx5t8hBNSgjf_CGL1K88wZCQ/edit?tab=t.0#heading=h.qs2mhggj2yu6).

## Team

- Mahmoud Ibrahim
- Ahmed Khairi
- Hamza Taha
- Omar Ahmed
- Gameel Ibrahim
- Jana Arafa
