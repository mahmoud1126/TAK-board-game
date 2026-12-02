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


def play_game(white_player, black_player, size = 5, verbose = True, max_plies = 300):
    b = Board(size)

    while b.ply < max_plies:
        if verbose:
            b.show()
            print()

        current_player = white_player if b.turn == 'W' else black_player
        move = current_player(b)
        b = apply_move(b, move)

        winner = check_winner(b)
        if winner is not None:
            if verbose:
                b.show()
                print(f"Game over! Winner: {winner}")
            return winner

    # cap at 300 moves so random games never hang
    if verbose:
        print("Reached max plies (300) -> draw")
    return 'draw'


def main_menu():
    print("=== TAK Board Game ===")
    print("1) Human vs AI (CLI)")
    print("2) Launch Visual GUI")
    print("3) AI vs Random")
    print("4) AI vs AI")

    choice = input("Select an option (1-4): ").strip()

    if choice == '1':
        depth = int(input("AI Depth (1-3) [default 2]: ").strip() or '2')
        play_game(human_player, make_ai_player(depth), size = 5, verbose = True)
    elif choice == '2':
        import gui
        if hasattr(gui, 'launch_gui'):
            gui.launch_gui()
        elif hasattr(gui, 'main'):
            gui.main()
        else:
            print("GUI function not created in gui.py yet.")
    elif choice == '3':
        depth = int(input("AI Depth (1-3) [default 2]: ").strip() or '2')
        play_game(make_ai_player(depth), random_player, size = 5, verbose = True)
    elif choice == '4':
        depth = int(input("AI Depth (1-3) [default 2]: ").strip() or '2')
        play_game(make_ai_player(depth), make_ai_player(depth), size = 5, verbose = True)
    else:
        print("Invalid option.")


if __name__ == "__main__":
    main_menu()
