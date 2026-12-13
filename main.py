from board import Board
from rules import check_winner
from moves import apply_move
from players import random_player, human_player, make_ai_player


def play_game(white_player, black_player, size=5, verbose=True, max_plies=300):
    board = Board(size)
    for _ in range(max_plies):
        if verbose:
            print(f"{board.turn} to move")
            board.show()

        current_player = (
            white_player if board.turn == "W" else black_player
        )
        move = current_player(board)
        board = apply_move(board, move)

        winner = check_winner(board)
        if winner is not None:
            if verbose:
                board.show()
                print(f"Result: {winner}")
            return winner

    if verbose:
        print(f"Result: draw after {max_plies} plies")
    return "draw"


def prompt_ai_config():
    algo = input("Algorithm  [1] Alpha-Beta Pruning (default), [2] Minimax: ").strip()
    use_ab = algo != "2"
    heur = input("Heuristic  [1] H1 Road Distance (default), [2] H2 Piece/Stack: ").strip()
    h_num = 2 if heur == "2" else 1
    d_raw = input("Search Depth  [1 / 2 / 3] (default 2): ").strip()
    depth = int(d_raw) if d_raw in ("1", "2", "3") else 2
    return make_ai_player(depth=depth, use_alphabeta=use_ab, heuristic=h_num)


def main():
    while True:
        print("\nTak")
        print("1) Human vs AI (CLI)")
        print("2) Launch Visual GUI")
        print("3) AI vs Random")
        print("4) AI (H1) vs AI (H2)")
        print("Q) Quit")

        choice = input("Choose an option: ").strip().lower()
        if choice == "q":
            return
        elif choice == "1":
            ai_player = prompt_ai_config()
            play_game(human_player, ai_player)
        elif choice == "2":
            from gui import launch_gui
            launch_gui()
        elif choice == "3":
            ai_player = prompt_ai_config()
            play_game(ai_player, random_player)
        elif choice == "4":
            ai_h1 = make_ai_player(depth=2, use_alphabeta=True, heuristic=1)
            ai_h2 = make_ai_player(depth=2, use_alphabeta=True, heuristic=2)
            play_game(ai_h1, ai_h2)
        else:
            print("Choose 1, 2, 3, 4, or Q.")


if __name__ == "__main__":
    main()
