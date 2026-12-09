BENCHMARK_POSITIONS = [
    # Early-game / Opening positions (5)
    ("open_01_novice_guest", "x4,2/x,1,x3/x5/x,2,x3/22,x4 1 3"),
    ("open_02_scottven_1", "x4,2/x4,1/x4,2/x3,2,x/x,2,1,x2 1 3"),
    ("open_03_spak_elir", "x2,2,x,1/x5/x5/x5/x3,1,2 1 3"),
    ("open_04_taklos_elir", "x5/x5/x,2,x3/x4,1/1,x3,2 1 3"),
    ("open_05_cobble_bike_1", "x4,2/x5/x5/x4,2/1,x4 1 2"),

    # Mid-game positions (10)
    ("mid_01_novice_guest", "x,12S,x,1,2/x,1,x3/1S,x,1C,x2/22,2,2,1,12C/x5 1 9"),
    ("mid_02_scottven_1", "x2,2,x3/x,1112C,x,2,x/112C,x,1,2,2/x,1,x3/x,1,x2,2 2 10"),
    ("mid_03_scottven_2", "x2,2,x3/x,1112C,x,2,x/112C,x,1,2,2/x,1,x3/x,1,x2,2 2 10"),
    ("mid_04_spak_elir", "2,x,21,x,1/x,1,x3/2C,1C,2,x2/x,2,x3/x3,1,2 1 7"),
    ("mid_05_taklos_elir", "x5/x2,1,12S,1/2,2,x2,1/x4,1/1,x3,2 1 7"),
    ("mid_06_beginner_guest", "x,1,12,1,2/x,1,x,1,x/2C,2,x,2,1/x,2,2,2,1/x,2,x,1,2 2 12"),
    ("mid_07_beginner_taklos", "22,x4/x,1,x3/x2,112C,x2/x,1,x3/x,1,2C,x2 2 7"),
    ("mid_08_cobble_bike_1", "x4,2/x,2,x3/x2,2C,x2/x3,2,x/1,x4 1 5"),
    ("mid_09_cobble_bike_2", "x5/x3,2,x/x2,2C,2,x/x,1,2,2,x/1,x3,2 1 7"),
    ("mid_10_elir_guest", "x3,2C,2/x,1,x,2,x/x2,1,x2/x,2,2,x2/1,x3,2 1 6"),

    # Tactical / Final moves positions (5)
    ("tactical_01_beginner_guest", "12,x,1,2,2/x,1,x,1,x/2C,2,x,2,1/x,2,2,2,1/x,2,x,1,2 2 16"),
    ("tactical_02_beginner_guest", "12,x,1,2,2/x,1,x,1,x/2C,2,x,2,1/x,2,2,2,1/x,2,x,1,2 2 16"),
    ("tactical_03_cobble_bike_2", "x5/x3,2,x/x2,2C,2,x/x,1,2,2,x/1,x3,2 1 8"),
    ("tactical_04_cobble_bike_2", "x5/x3,2,x/x2,2C,2,x/x,1,2,2,x/1,x3,2 1 8"),
    ("tactical_05_elir_guest", "x3,2C,2/x,1,x,2,x/x2,1,x2/x,2,2,x2/1,x3,2 1 6"),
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