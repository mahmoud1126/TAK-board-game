import random
from board import Board
from rules import check_winner

# use Team B's modules if merged; otherwise use gui's full fallback
try:
    from moves import generate_moves, apply_move
except ImportError:
    from gui import generate_moves, apply_move

try:
    from players import random_player, human_player, make_ai_player
except ImportError:
    from gui import compute_ai_move

    def random_player(board: Board):
        return random.choice(generate_moves(board))

    def human_player(board: Board):
        moves = generate_moves(board)
        for i in range(len(moves)):
            print(f"{i}: {moves[i]}")
        while True:
            choice = input("Pick move number: ")
            if choice.isdigit() and 0 <= int(choice) < len(moves):
                return moves[int(choice)]
            print("Invalid choice, try again.")

    def make_ai_player(depth = 2, use_alphabeta = True, use_ordering = True):
        return lambda b: compute_ai_move(b, depth)


def play_game(white_player, black_player, size=5, verbose=True, max_plies=300):
    from moves import apply_move

    board = Board(size)
    for _ in range(max_plies):
        if verbose:
            print(f"{board.turn} to move")
            board.show()

        current_player = (
            white_player if board.turn == "W" else black_player
        )
        move = current_player(board)
        apply_move(board, move)

        board.turn = "B" if board.turn == "W" else "W"
        board.ply += 1

        winner = check_winner(board)
        if winner is not None:
            if verbose:
                board.show()
                print(f"Result: {winner}")
            return winner

    if verbose:
        print(f"Result: draw after {max_plies} plies")
    return "draw"


def main():
    while True:
        print("\nTak")
        print("1) Human vs AI (CLI)")
        print("2) Launch Visual GUI")
        print("3) AI vs Random")
        print("4) AI vs AI")
        print("Q) Quit")

        choice = input("Choose an option: ").strip().lower()
        if choice == "q":
            return
        elif choice == "1":
            play_game(human_player, ai_player)
        elif choice == "2":
            from gui import launch_gui
            launch_gui()
        elif choice == "3":
            play_game(ai_player, random_player)
        elif choice == "4":
            play_game(ai_player, ai_player)
        else:
            print("Choose 1, 2, 3, 4, or Q.")


if __name__ == "__main__":
    main()
