import random
from board import Board
from rules import check_winner

# use Team B's modules if merged; otherwise temporary placement stub so you can test right now
try:
    from moves import generate_moves, apply_move
except ImportError:
    def generate_moves(board: Board):
        moves = []
        for r in range(board.size):
            for c in range(board.size):
                if len(board.grid[r][c]) == 0:
                    if board.ply < 2:
                        moves.append(('place', r, c, 'F'))
                    else:
                        if board.stones[board.turn] > 0:
                            moves.append(('place', r, c, 'F'))
                            moves.append(('place', r, c, 'S'))
                        if board.caps[board.turn] > 0:
                            moves.append(('place', r, c, 'C'))
        return moves

    def apply_move(board: Board, move):
        nxt = board.copy()
        if move[0] == 'place':
            _, r, c, kind = move
            owner = ('B' if nxt.turn == 'W' else 'W') if nxt.ply < 2 else nxt.turn
            if kind == 'C':
                nxt.caps[owner] -= 1
            else:
                nxt.stones[owner] -= 1
            nxt.grid[r][c].append((owner, kind))
        nxt.ply += 1
        nxt.turn = 'B' if nxt.turn == 'W' else 'W'
        return nxt

try:
    from players import random_player, human_player, make_ai_player
except ImportError:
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
        # falls back to random until Team C's ai.py is merged
        try:
            from ai import best_move
            return lambda b: best_move(b, depth, use_alphabeta, use_ordering)
        except ImportError:
            return random_player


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
