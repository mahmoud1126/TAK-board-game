import heapq 
from board import Board
from rules import check_winner
from rules import count_flats
from moves import generate_moves
from moves import apply_move 

#we used Dijkstra because we have different cost for each square 

def road_distance (board , colour) : 
    
    def step_c(row,col): 
        piece = board.top(row,col) 
        if piece == None :
            return 1
        
        cl , t = piece
        if cl == colour and t in ("F" , "C"):
            return 0 
        elif cl!= colour and t=="F" :
            return 2
        else : return board.size + 1  


    size = board.size
    #this function help me to check the frontier of the squar that I stand in and I use it to add the new values to frontier 
    def neighbors(row , col):
        cond = [(row-1,col),(row+1,col) , (row, col-1) , (row , col+1) ]
        result = [] 
        for r ,c in cond :
            if 0<=r<size and 0<=c<size :
                result.append((r,c)) 
        return result 

    frontier = [] 
    expl_cost = {} 

    for row in range(size):
        cost = step_c(row,0)
        expl_cost[(row,0)] = cost 
        heapq.heappush(frontier,(cost ,row ,0)) 

    lr_cost = float("inf")
    while len(frontier)>0:
        cost , row , col = heapq.heappop(frontier)

        if cost > expl_cost[row,col] :
            continue
        if col == size-1 :
            lr_cost = cost
            break

        for n_row, n_col in neighbors(row ,col): 
            new_cost = cost + step_c(n_row, n_col)
            if (n_row, n_col) not in expl_cost or new_cost<expl_cost[n_row, n_col] :
                expl_cost[n_row,n_col] = new_cost 
                heapq.heappush(frontier,(new_cost,n_row,n_col)) 
   
    frontier_tb= []
    expl_cost_tb = {}
    for col in range (size):
        cost = step_c(0,col)
        expl_cost_tb[(0,col)] = cost
        heapq.heappush(frontier_tb,(cost , 0 , col))

    tb_cost = float("inf") 
    while len(frontier_tb)>0:
        cost , row , col = heapq.heappop(frontier_tb) 
        if cost > expl_cost_tb[row , col ]:
            continue
        if row == size-1:
            tb_cost = cost
            break
        for n_row , n_col in neighbors(row , col):
            new_cost=cost + step_c(n_row , n_col)
            if (n_row, n_col) not in expl_cost_tb or new_cost<expl_cost_tb[n_row, n_col]:
                expl_cost_tb[n_row, n_col] = new_cost
                heapq.heappush(frontier_tb,(new_cost,n_row,n_col))

    return min(tb_cost,lr_cost) 


def evaluate(board , me ):
    flats = count_flats(board)
    if me == "W" :
        opp = "B"
    else : opp = "W" 
# we *10 road_distance and *2 flats to make blocking roads more important than collecting flats.
# like if opp has 4 F in a row and he needs one more to win 
# if i used flat opp can step on it (1 * 10 = 10) + 1 flat for me (1 * 2 = 2) -> score +12
# if i used Wall opp must walk around it (2  * 10 = 20) + 0 flats -> score +20 
# (to be able to rotate over the wall he needs 3 flats 
# and already has one that he needs to continue the route before I add the wall so now I will only need to add 2 )
# 20 > 12 so ai will chooses the wall 
    score = 10* (road_distance(board , opp) - road_distance(board , me))
    score += 2* (flats[me]-flats[opp])
    return score 


def evaluate_1 (board , me ):

    PIECE_WEIGHTS = {"F": 3, "C": 5, "S": 1}
    size = board.size
    score = 0 

    for r in range(size):
        for c in range(size):
            stack = board.grid[r][c] 
            if len(stack) == 0:
                continue 

            t_color, t_kind = stack[-1] 
            sq_score = PIECE_WEIGHTS[t_kind] 

            if t_kind in ("F" , "C"):
                sq_score+= min(r, size - 1 - r) + min(c, size - 1 - c)

            for nt_color , nt_kind in stack [:-1]  : 
                if nt_color == t_color:
                    sq_score+=2 
                else: sq_score-=1

            if t_color==me:
                score+=sq_score
            else: score-=sq_score
    return score 


NODES_VISITED = 0
LAST_SCORE = 0

def run_heuristic(board, me, heuristic=1):
    if heuristic == 1:
        return evaluate(board, me)
    else:
        return evaluate_1(board, me)

def minimax(board, depth, me, heuristic=1):
    global NODES_VISITED
    NODES_VISITED += 1

    opp = "B" if me == "W" else "W"
    winner = check_winner(board)

    if winner == me:
        return 10000 + depth
    elif winner == opp:
        return -(10000 + depth)
    elif winner == "draw":
        return 0

    if depth ==0 :
        return run_heuristic(board, me, heuristic)

    moves = generate_moves(board) 

    if not moves:
        return run_heuristic(board, me, heuristic)

    if board.turn == me :
        best = -float("inf")
        for mv in moves :
            nxt = apply_move(board ,mv)
            score = minimax(nxt,depth -1,me,heuristic)
            if score >best :
                best = score
        return best
    
    else :
        best = float("inf")
        for mv in moves :
            nxt = apply_move(board,mv)
            score = minimax (nxt , depth -1,me,heuristic)
            if score < best :
                best = score
        return best



def alphabeta(board, depth, alpha, beta, me, heuristic=1):
    global NODES_VISITED
    NODES_VISITED += 1

    opp = "B" if me == "W" else "W"
    winner = check_winner(board)

    if winner == me:
        return 10000 + depth
    elif winner == opp:
        return -(10000 + depth)
    elif winner == "draw":
        return 0

    if depth ==0 :
        return run_heuristic(board, me, heuristic)

    moves = generate_moves(board) 

    if not moves:
        return run_heuristic(board, me, heuristic)

    if board.turn == me :
        best = -float("inf")
        for mv in moves :
            nxt = apply_move(board ,mv)
            score = alphabeta(nxt ,depth -1 ,alpha ,beta ,me,heuristic)

            if score >best :
                best = score

            alpha =max(alpha,best)
            if alpha >= beta:
                break  

        return best
    
    
    else :
        best = float("inf")
        for mv in moves :
            nxt = apply_move(board,mv)
            score = alphabeta (nxt , depth -1,alpha,beta,me,heuristic)

            if score < best :
                best = score

            beta = min(beta,best)
            if alpha >= beta:
                break

        return best



def best_move(board, depth, use_alphabeta=True, heuristic=1):
    global LAST_SCORE

    me = board.turn
    moves = generate_moves(board)

    best_score = -float("inf")
    chosen = moves[0]
    alpha,beta = -float("inf"),float("inf")

    for mv in moves :
        nxt = apply_move(board ,mv)

        if use_alphabeta :
            score = alphabeta(nxt ,depth -1 ,alpha ,beta ,me, heuristic)
            if score >alpha :
                alpha = score

        else:
            score = minimax(nxt, depth - 1, me, heuristic) 
        if score > best_score :
            best_score = score 
            chosen = mv 

    LAST_SCORE = best_score
    return chosen 
