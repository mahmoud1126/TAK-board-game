from functools import lru_cache
DIRECTIONS = ((-1,0),(1,0),(0,-1),(0,1))

@lru_cache(maxsize=None) #Claude recommendation: for caching the (k,room) values so the fucntion doesn't have to recurse everytime it is called
def drop_patterns(k, room):
    if (k == 0):
        return ((),) # ragga3 tuple fadia (squares mngher stacks)
    if (room == 0): 
        return () # ragga3 tuple b zero bs el zero fl tuple b wla haga 3shan keda hya fadia
    patterns = [] 
    for first in range(1, k+1):
        for rest in drop_patterns(k-first, room-1):
            patterns.append((first,) + rest)
    return tuple(patterns) #Claude recommendation: lru_cache gives every caller the same object back. If that object is a list and any caller ever calls .append() on it, the cached answer is corrupted for the rest of the program. Return a tuple so nobody can change it.


def generate_moves(board):

    moves = []
    size = board.size #Claude : so the loops don't iterate over the whole board everytime
    grid = board.grid #Claude : so the loops don't iterate over the whole board everytime

    if (board.ply < 2): #base case
        for r in range(size):
            for c in range(size):
                if (not grid[r][c]):
                    moves.append(("place", r, c, "F"))
        return moves

    turn = board.turn #Claude : so the loops don't iterate over the whole board everytime
    has_stones = board.stones[turn] > 0 #Claude : so the loops don't iterate over the whole board everytime
    has_caps = board.caps[turn] > 0 #Claude : so the loops don't iterate over the whole board everytime

    for r in range(size):
        for c in range(size):
            if (not grid[r][c]):
                if (has_stones):
                    moves.append(("place", r, c, "F"))
                    moves.append(("place", r, c, "S"))
                if (has_caps):
                    moves.append(("place", r, c, "C"))

    for r in range(size):
        for c in range(size):
            stack = grid[r][c]
            if (not stack or stack[-1][0] != turn):
                continue
            top_piece = stack[-1]
            carry_limit = min(len(stack),size)
            for dr,dc in DIRECTIONS:
                room = 0
                blocker = "edge"
                nr, nc = r + dr, c + dc
                while(0 <= nr < size and 0 <= nc < size):
                    target = board.top(nr, nc)
                    if (target is None or target[1] == "F"):
                        room += 1
                        nr, nc = nr + dr, nc + dc
                    else:
                        blocker = target[1]
                        break

                for k in range(1, carry_limit + 1):
                    for p in drop_patterns(k, room):
                        moves.append(("move", r, c, (dr,dc), p))
                if (top_piece[1] == "C" and blocker == "S"):
                    for k in range(1, carry_limit + 1):
                        for p in drop_patterns(k-1, room):
                            if (len(p) == room):
                                moves.append(("move", r, c, (dr,dc), p + (1,)))

    return moves


def apply_move(board, move):

    nxt = board.copy() #Claude recommendation
    grid = nxt.grid #Claude recommendation

    if (nxt.turn == "W"):
        opp = "B"
    else:
        opp = "W"

    if (move[0] == "place"):
        _, r, c, kind = move
        if (nxt.ply < 2):
            owner = opp
        else:
            owner = nxt.turn
        if (kind == "C"):
            nxt.caps[owner] -= 1
        else:
            nxt.stones[owner] -= 1
        grid[r][c].append((owner, kind))
    else:
        _, r, c, (dr, dc), drops = move
        k = sum(drops)
        hand = grid[r][c][-k:]
        del grid[r][c][-k:]
        cr, cc = r, c
        for d in drops:
            cr, cc = cr + dr, cc + dc
            dropped = hand[:d]
            hand = hand[d:]
            dest = grid[cr][cc]
            if (dest and dest[-1][1] == "S"):
                wc = dest[-1][0]
                dest[-1] = (wc, "F")
            dest.extend(dropped)

    nxt.ply += 1
    nxt.turn = opp
    return nxt




