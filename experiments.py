import random
import time
import ai
from board import Board
from dataset import BENCHMARK_POSITIONS
from main import play_game
from moves import apply_move
from players import make_ai_player, random_player
from rules import check_winner


def experiment_1():
    print(" Experiment 1: Minimax vs Alpha-Beta (Heuristic 1 & Heuristic 2)")
    n = len(BENCHMARK_POSITIONS)

    for h in [1, 2]:
        print(f"Heuristic {h}")
        for depth in [1, 2]:
            mm_time = 0
            mm_nodes = 0
            ab_time = 0
            ab_nodes = 0

            for name, tps in BENCHMARK_POSITIONS:
                board = Board.from_tps(tps)

                # Run Minimax
                ai.NODES_VISITED = 0
                start = time.time()
                ai.best_move(board, depth, use_alphabeta=False, heuristic=h)
                mm_time += time.time() - start
                mm_nodes += ai.NODES_VISITED

                # Run Alpha-Beta
                ai.NODES_VISITED = 0
                start = time.time()
                ai.best_move(board, depth, use_alphabeta=True, heuristic=h)
                ab_time += time.time() - start
                ab_nodes += ai.NODES_VISITED

            pruned_pct = (1 - ab_nodes / mm_nodes) * 100 if mm_nodes else 0
            print(f"Depth {depth} (average over {n} dataset positions):")
            print(f"  Minimax    -> Time: {mm_time / n:.4f}s | Nodes: {mm_nodes // n}")
            print(f"  Alpha-Beta -> Time: {ab_time / n:.4f}s | Nodes: {ab_nodes // n} ({pruned_pct:.1f}% pruned)")


def experiment_2():
    print(" Experiment 2: AI (H1 & H2) vs Random Player ")

    for h in [1, 2]:
        random.seed(42)
        print(f"\n--- Heuristic {h} vs Random ---")
        for depth in [1, 2]:
            ai_player = make_ai_player(depth=depth, use_alphabeta=True, heuristic=h)
            wins = 0
            losses = 0
            draws = 0

            for i in range(10):
                winner = play_game(ai_player, random_player, verbose=False)
                if winner == "W":
                    wins += 1
                elif winner == "draw":
                    draws += 1
                else:
                    losses += 1

            print(f"Depth {depth} -> Wins: {wins}/10 | Losses: {losses} | Draws: {draws}")


def play_from_board(start_board, white_player, black_player, max_plies=200):
    board = start_board.copy()
    for _ in range(max_plies):
        winner = check_winner(board)
        if winner is not None:
            return winner
        current = white_player if board.turn == "W" else black_player
        board = apply_move(board, current(board))
    return check_winner(board) or "draw"


def experiment_3():
    print("Experiment 3: Heuristic 1 vs Heuristic 2 (Head-to-Head) ")
    openings = BENCHMARK_POSITIONS[:5]

    for depth in [1, 2]:
        h1_ai = make_ai_player(depth=depth, use_alphabeta=True, heuristic=1)
        h2_ai = make_ai_player(depth=depth, use_alphabeta=True, heuristic=2)
        h1_wins = 0
        h2_wins = 0
        draws = 0

        for _, tps in openings:
            # Game A: H1 as White, H2 as Black
            res_a = play_from_board(Board.from_tps(tps), h1_ai, h2_ai)
            if res_a == "W":
                h1_wins += 1
            elif res_a == "B":
                h2_wins += 1
            else:
                draws += 1

            # Game B: H2 as White, H1 as Black
            res_b = play_from_board(Board.from_tps(tps), h2_ai, h1_ai)
            if res_b == "W":
                h2_wins += 1
            elif res_b == "B":
                h1_wins += 1
            else:
                draws += 1

        print(f"Depth {depth} (10 games) -> H1 Wins: {h1_wins} | H2 Wins: {h2_wins} | Draws: {draws}")


if __name__ == "__main__":
    experiment_1()
    experiment_2()
    experiment_3()
