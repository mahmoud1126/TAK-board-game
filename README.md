# Tak Board Game

A Python version of the **Tak** board game where you can play against an AI across different difficulty levels and board sizes (`5×5` and `6×6`).

## Learn How to Play Tak

Before you try the game, watch this short tutorial to understand stack movement, walls, capstones, and road wins:

- **Tak Rules Tutorial (YouTube):** https://www.youtube.com/watch?v=E414WFmkzps

## Setup & Installation

1. Clone the repository and switch to `develop`:
   ```bash
   git clone https://github.com/mahmoud1126/TAK-board-game.git
   cd tak-board-game
   git checkout develop
   ```

2. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```

# Commit conventions to use: 
```
1) feat(feature): 
when adding new code or a new feature.
2) fix: 
fixing a bug or an issue.
3) perf(performance): 
Use this when your code change makes the program run faster or use less memory.
4) style(formatting): 
5) chore(maintainance): 
Use this for background tasks that don't change the actual Python source code, like updating .gitignore, requirements.txt, or Docker configs.Example: chore: pin scikit-learn to version 1.4.2
formatted existing code.
```