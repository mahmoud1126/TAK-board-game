
BENCHMARK_POSITIONS = [
    # Early-game fixtures (5)
    ("opening_01", "x5/x5/x5/x5/2,x4 1 2"),
    ("opening_02", "x5/x5/x5/x5/2,1,x3 2 2"),
    ("opening_03", "x5/x5/x5/x5/2,1,2,x2 1 3"),
    ("opening_04", "x5/x5/x5/x5/2,1,2,1,x 2 3"),
    ("opening_05", "x5/x5/x5/x5/2,1,2,1,2 1 4"),

    # Mid-game stack fixtures (10)
    ("midgame_01", "x5/x5/x5/x,12,x3/x5 1 8"),
    ("midgame_02", "x5/x5/2S,x4/x,12,x3/x5 2 9"),
    ("midgame_03", "x5/x,21,x3/x,12,x3/x5 1 10"),
    ("midgame_04", "x5/x,22S,x3/x,11,x3/x5 2 11"),
    ("midgame_05", "x5/x,121,x3/x,212,x3/x5 1 12"),
    ("midgame_06", "x5/x,1121C,x3/x,221S,x3/x5 2 13"),
    ("midgame_07", "x5/x,21S,x3/x,12C,x3/x5 1 14"),
    ("midgame_08", "x5/x,212,x3/x,121,x3/x5 2 15"),
    ("midgame_09", "x5/x,2221,x3/x,1112,x3/x5 1 16"),
    ("midgame_10", "x5/x,21S,x3/x,12,2,x2/x5 2 17"),

    # Tactical-style fixtures (5)
    ("tactical_01", "x5/x5/1,1,1,1,x/x5/x5 1 8"),
    ("tactical_02", "x5/x5/2,2,2,2,x/x5/x5 2 8"),
    ("tactical_03", "x5/x5/1,1,1,1,2S/x5/x5 1 9"),
    ("tactical_04", "x5/x5/2,2,2,2,1S/x5/x5 2 9"),
    ("tactical_05", "x5/x5/1,1,1,1,1C/x5/x5 1 10"),
]


def self_test():

    try:
        from board import Board
        from moves import generate_moves
    except ImportError as exc:
        raise ImportError(
            "Failed to import required modules for self-test. Ensure that 'board.py' and 'moves.py' are present in the same directory." 
        ) from exc

    if len(BENCHMARK_POSITIONS) != 20:
        raise AssertionError(
            f"Expected 20 benchmark positions, found {len(BENCHMARK_POSITIONS)}"
        )

    errors = []
    for name, tps in BENCHMARK_POSITIONS:
        try:
            board = Board.from_tps(tps)
            legal_moves = generate_moves(board)
            if not legal_moves:
                errors.append(f"{name}: no legal moves")
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__}: {exc}")

    if errors:
        raise AssertionError("Dataset self-test failed:\n" + "\n".join(errors))

    print(f"Dataset self-test passed: {len(BENCHMARK_POSITIONS)} positions.")


if __name__ == "__main__":
    self_test()
