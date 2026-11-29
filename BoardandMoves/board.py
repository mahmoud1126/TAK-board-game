class Board: 
    def __init__(self, size = 5) -> None: 
        stone_counts = {5:21, 6:30}

        n = stone_counts[size]
        m = 1 

        self.size = size
        self.turn = 'W'
        self.ply = 0
        self.grid = [[[]for j in range(size)] for i in range(size)]
        self.stones = {'W' : n, 'B' : n}
        self.caps = {'W': m, 'B' : m}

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

    @classmethod
    def from_tps(cls, tps_str = "str") -> "Board":
        ...
        

    
    