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
    '''
    "x5/x2,1,2S,x/x,12C,x3/x5/2,x4 1 7"
     x means empty, the number signifies the empty rows and columns 
     if it is not X that means that this blocks has a stack lying on it, 1 for white, 2 for black
     C -> capstone
     F -> flat
     S-> wall 
    '''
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

        for r in range(len(row_strings)):
            c = 0
            # handling empty squares
            row_str = row_strings[r]
            for token in row_str.split(','):
                if token.startswith('x'):
                    empty_count = 1 if token == 'x' else int(token[1:])
                    c += empty_count
                # handling stacks and used squares
                else:
                    if token[-1] in ('S', 'C'):
                        top_kind = token[-1]
                        digits = token[:-1]
                    else:
                        top_kind = 'F'
                        digits = token
                    for idx in range(len(digits)):
                        ch = digits[idx]
                        color = 'W' if ch == '1' else 'B'

                        kind = top_kind if idx == len(digits)-1 else 'F'
                        board.grid[r][c].append((color, kind))

                        if kind == 'C':
                            board.caps[color] -=1
                        else:
                            board.stones[color] -=1
                    c+=1
        return board

    
    def top(self, row, col):
        if len(self.grid[row][col]) != 0:
            return self.grid[row][col][-1]
        else:
            return None

    def copy(self):
        new_board = Board(self.size)
        new_board.grid = [[stack[:] for stack in row] for row in self.grid]
        new_board.stones = self.stones.copy()
        new_board.caps = self.caps.copy()
        new_board.ply = self.ply
        new_board.turn = self.turn
        return new_board

    def show(self):
        print("    ", end="")
        for c in range(self.size):
            print(f"{c:<10}", end="")
        print()

        for r in range(self.size):
            print(f"{r:<4}", end="")
            for c in range(self.size):
                stack = self.grid[r][c]
                if len(stack) == 0:
                    cell_str = '.'
                else:
                    pieces = []
                    for color, kind in stack:
                        pieces.append(color+kind)
                    cell_str = ','.join(pieces)
                print(f"{cell_str:<10}", end = "")
            print()
        print(f"Turn: {self.turn} | Ply: {self.ply} | "
                  f"Stones W:{self.stones['W']} B:{self.stones['B']} | "
                  f"Caps W:{self.caps['W']} B:{self.caps['B']}")
                
        
        

# this is just for testing (ignore)    
if __name__ == "__main__":
    b = Board.from_tps("x5/x2,1,2S,x/x,12C,x3/x5/2,x4 1 7")
    b.show()
