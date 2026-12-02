import random
from moves import generate_moves
DIRECTION_NAMES = {(-1, 0): "up", (1, 0): "down", (0, -1): "left", (0, 1): "right"}
KIND_NAMES = {"F": "flat", "S": "wall", "C": "capstone"}


def format_move(move):
    if (move[0] == "place"):
        _, r, c, kind = move
        return f"place {KIND_NAMES[kind]} at ({r}, {c})"
    _, r, c, (dr, dc), drops = move
    return f"move stack at ({r}, {c}) {DIRECTION_NAMES[(dr, dc)]}, drops {drops}"


def random_player(board):
    return random.choice(generate_moves(board))


def human_player(board):
    moves = generate_moves(board)
    for i in range(len(moves)):
        print(f"{i}: {format_move(moves[i])}")
    while True:
        choice = input(f"Pick move number (0-{len(moves) - 1}): ").strip()
        if (choice.isdigit() and int(choice) < len(moves)):
            return moves[int(choice)]
        print("Invalid choice, try again.")


def make_ai_player(depth=2, use_alphabeta=True, use_ordering=True):
    try:
        from ai import best_move
    except ImportError:
        print("Warning: ai.py (Team C) not found - AI player falls back to random moves.")
        return random_player

    def player(board):
        return best_move(board, depth, use_alphabeta, use_ordering)

    return player