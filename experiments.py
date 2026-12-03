import random
import time
import ai
from board import Board
from dataset import BENCHMARK_POSITIONS
from main import play_game
from players import make_ai_player, random_player


def experiment_1():
    print("Minimax vs Alpha-Beta->")
    n = len(BENCHMARK_POSITIONS)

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
            ai.best_move(board, depth, use_alphabeta=False)
            mm_time += time.time() - start
            mm_nodes += ai.NODES_VISITED

            # Run Alpha-Beta
            ai.NODES_VISITED = 0
            start = time.time()
            ai.best_move(board, depth, use_alphabeta=True)
            ab_time += time.time() - start
            ab_nodes += ai.NODES_VISITED

        print(f"Depth {depth} (average over {n} dataset positions):")
        print(f"  Minimax    -> Time: {mm_time / n:.4f}s | Nodes: {mm_nodes // n}")
        print(f"  Alpha-Beta -> Time: {ab_time / n:.4f}s | Nodes: {ab_nodes // n}")



def experiment_2():
    print("Experiment 2: AI vs Random Player ")
    random.seed(42)

    for depth in [1, 2]:
        ai_player = make_ai_player(depth=depth, use_alphabeta=True)
        wins = 0
        losses = 0
        draws = 0


        for i in range(10):
            winner = play_game(ai_player, random_player, verbose=False)
            if winner == "B":
                wins += 1
            elif winner == "draw":
                draws += 1
            else:
                losses += 1

        print(f"Depth {depth} -> Wins: {wins}/10 | Losses: {losses} | Draws: {draws}")


if __name__ == "__main__":
    experiment_1()
    experiment_2()
