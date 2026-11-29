class Board: 
    def __init__(self, size = 5) -> None: 
        stone_counts = {5:21, 6:30}

        n = stone_counts[size]
        # m is capstone count
        m = 1 

        self.size = size
        self.turn = 'W'
        # turn number, first turn = 0, second turn = 1 and so on
        self.ply = 0
        self.grid = [[[]for j in range(size)] for i in range(size)]
        self.stones = {'W' : n, 'B' : n}
        self.caps = {'W': m, 'B' : m}

    # class methods are like overloading constructors
    # cls refers to the board 
    @classmethod
    def from_tps(cls, tps_str) -> "Board":
        parts = tps_str.strip().split()
        rows_part, turn_part, move_part = parts[0], parts[1], parts[2]
        
        row_strings = rows_part.split('/')
        size = len(row_strings)
        board = cls(size = size)

        board.turn = 'W' if turn_part == '1' else 'B'
        move_num = int(move_part)
        board.ply = (move_num - 1) * 2 + (0 if board.turn == 'W' else 1)

        return board

    
    def top(self, row, col):
        if len(self.grid[row][col][-1]) == 0:
            return self.grid[row][col][-1]
        else:
            return None

    def copy(self):
        new_board = Board(self.size)
        new_board.grid = [[stack[:] for stack in row] for row in self.grid]
        new_board.stones = self.stones.copy()
        new_board.caps = self.caps.copy()
        new_board.ply = self.ply.copy()
        new_board.turn = self.turn.copy()
        return new_board

        

    
    