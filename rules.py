from board import Board

def is_road_square(b : Board, r, c, color : str):
    stack = b.grid[r][c]
    if b.top() == 0:
        return False
    pieces = stack[-1]

    # to check whether the current element contributes to the road or not
    # it has to be the same color and the top piece of the stack should be a flat/capstone
    if pieces[0] == color and pieces[1] in ('F', 'C'):
        return True
    else:
        return False

def count_flats(board) :
    counter = {"W" : 0 , "B" : 0}
    for row in range(board.size) :
        for col in range(board.size) :
            x = board.top(row, col) 
            if x == None :
                continue
            colour , kind = x 
            if kind == "F" :
                counter[colour] +=1 
    return counter

if __name__ == "__main__":
    b = Board.from_tps("x5/x2,1,2S,x/x,12C,x3/x5/2,x4 1 7")
    # b.show()
    print(is_road_square(b, 4, 0, 'B'))
