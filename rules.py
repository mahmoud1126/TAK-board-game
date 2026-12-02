from collections import deque
from board import Board

def is_road_square(b : Board, r, c, color : str):
    pieces = b.top(r,c)
    if pieces is None:
        return False

    # to check whether the current element contributes to the road or not
    # it has to be the same color and the top piece of the stack should be a flat/capstone
    if pieces[0] == color and pieces[1] in ('F', 'C'):
        return True
    else:
        return False

def has_road(b: Board, color: str) -> bool:

    # left-to-right bfs to check horizontal roads
    q = deque()
    visited = set()
    for r in range(b.size):
        if is_road_square(b, r, 0, color):
            q.append((r,0))
            visited.add((r, 0))
    while q:
        r, c = q.popleft()

        # this is our base case, when we reach the final column of the row 
        # we return true, otherwise we don't have a road yet
        if c == b.size-1:
            return True
        
        neighbors = [(r-1, c), (r+1, c), (r, c+1), (r, c-1)]
        for nr, nc in neighbors:
            if 0 <= nr < b.size and 0 <= nc < b.size:
                if (nr, nc) not in visited and is_road_square(b, nr, nc, color):
                    visited.add((nr, nc))
                    q.append((nr, nc))

    # top-to-bottom to check vertical roads
    q = deque()
    visited = set()

    for c in range(b.size):
        if is_road_square(b, 0, c, color):
            q.append((0, c))
            visited.add((0, c))

    while q:
        r, c = q.popleft()

        if r == b.size-1:
            return True
        
        neighbors = [(r+1, c), (r-1, c), (r, c+1), (r, c-1)]
        for (nr, nc) in neighbors:
            if 0 <= nr < b.size and 0 <= nc < b.size:
                if (nr, nc) not in visited and is_road_square(b, nr, nc, color):
                    q.append((nr, nc))
                    visited.add((nr, nc))
    return False

def count_flats(board: Board) -> dict[str, int]:
    counts = {"W": 0, "B": 0}
    for row in board.grid:
      for stack in row:
        if stack:
          colour, kind = stack[-1]
          if kind == "F":
              counts[colour] += 1

    return counts

def check_winner(board: Board) -> str | None:
    white_road = has_road(board, "W")
    black_road = has_road(board, "B")

    if white_road and black_road:
        return "B" if board.turn == "W" else "W"

    if white_road:
        return "W"
    if black_road:
        return "B"

    board_full = all(
        stack
        for row in board.grid
        for stack in row
    )
    a_player_has_no_pieces = any(
        board.stones[colour] == 0 and board.caps[colour] == 0
        for colour in ("W", "B")
    )

    if board_full or a_player_has_no_pieces:
        flats = count_flats(board)

        if flats["W"] > flats["B"]:
            return "W"
        if flats["B"] > flats["W"]:
            return "B"
        return "draw"

    return None


if __name__ == "__main__":
    tests = [
        ("Straight W row", "x5/x5/1,1,1,1,1/x5/x5 2 3", "W", True),
        ("Wall breaks road", "x5/x5/1,1,1S,1,1/x5/x5 2 3", "W", False),
        ("Capstone counts", "x5/x5/1,1,21C,1,1/x5/x5 2 4", "W", True),
        ("Bending B road", "x,2,x3/x,2,2,2,x/x3,2,x/x2,2,2,x/x2,2C,x2 1 6", "B", True),
        ("Diagonal trap", "1,x4/x,1,x3/x2,1,x2/x3,1,x/x4,1 2 3", "W", False),
    ]
    for name, tps, col, expected in tests:
        b = Board.from_tps(tps)
        got = has_road(b, col)
        print(f"{name}: got={got}, expected={expected} -> {'PASS' if got == expected else 'FAIL'}")

    # quick check_winner tests
    double_road = Board.from_tps("1,1,1,1,1/2,2,2,2,2/x5/x5/x5 1 6")
    mid_game = Board.from_tps("x5/x2,1,2S,x/x,12C,x3/x5/2,x4 1 7")
    print("Double road (turn='W' means B just moved):", check_winner(double_road))
    print("Mid-game winner:", check_winner(mid_game))

