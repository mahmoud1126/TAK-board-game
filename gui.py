import tkinter as tk
import threading
import heapq
from board import Board
from rules import check_winner, count_flats


# --- Move generator & apply_move (uses Team B's moves.py once merged, else local fallback) ---
try:
    from moves import generate_moves, apply_move
except ImportError:
    def _drop_patterns(k, room):
        if k == 0:
            return [()]
        if room == 0:
            return []
        res = []
        for first in range(1, k + 1):
            for rest in _drop_patterns(k - first, room - 1):
                res.append((first,) + rest)
        return res

    def generate_moves(board: Board):
        moves = []
        size = board.size

        if board.ply < 2:
            for r in range(size):
                for c in range(size):
                    if len(board.grid[r][c]) == 0:
                        moves.append(('place', r, c, 'F'))
            return moves

        turn = board.turn
        for r in range(size):
            for c in range(size):
                if len(board.grid[r][c]) == 0:
                    if board.stones[turn] > 0:
                        moves.append(('place', r, c, 'F'))
                        moves.append(('place', r, c, 'S'))
                    if board.caps[turn] > 0:
                        moves.append(('place', r, c, 'C'))

        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        for r in range(size):
            for c in range(size):
                stack = board.grid[r][c]
                if len(stack) == 0 or stack[-1][0] != turn:
                    continue
                top_piece = stack[-1]
                limit = min(len(stack), size)

                for dr, dc in directions:
                    room = 0
                    blocker = None
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < size and 0 <= nc < size:
                        t = board.top(nr, nc)
                        if t is None or t[1] == 'F':
                            room += 1
                            nr += dr
                            nc += dc
                        else:
                            blocker = t[1]
                            break

                    if room > 0:
                        for k in range(1, limit + 1):
                            for p in _drop_patterns(k, room):
                                moves.append(('move', r, c, (dr, dc), p))

                    # capstone flattening a wall
                    if top_piece == (turn, 'C') and blocker == 'S':
                        for k in range(1, limit + 1):
                            for p in _drop_patterns(k - 1, room):
                                if len(p) == room:
                                    moves.append(('move', r, c, (dr, dc), p + (1,)))
        return moves

    def apply_move(board: Board, move):
        nxt = board.copy()
        if move[0] == 'place':
            _, r, c, kind = move
            owner = ('B' if nxt.turn == 'W' else 'W') if nxt.ply < 2 else nxt.turn
            if kind == 'C':
                nxt.caps[owner] -= 1
            else:
                nxt.stones[owner] -= 1
            nxt.grid[r][c].append((owner, kind))
        else:
            _, r, c, (dr, dc), drops = move
            k = sum(drops)
            stack = nxt.grid[r][c]
            hand = stack[-k:]
            del stack[-k:]

            cr, cc = r, c
            for d in drops:
                cr += dr
                cc += dc
                dropped = hand[:d]
                hand = hand[d:]
                target_stack = nxt.grid[cr][cc]
                if len(target_stack) > 0 and target_stack[-1][1] == 'S':
                    wall_color = target_stack[-1][0]
                    target_stack[-1] = (wall_color, 'F')
                target_stack.extend(dropped)

        nxt.ply += 1
        nxt.turn = 'B' if nxt.turn == 'W' else 'W'
        return nxt


# --- AI helper (calls Team C's ai.best_move; falls back cleanly if ai.py isn't integrated yet) ---
def _fallback_road_dist(board: Board, color: str):
    size = board.size
    opp = 'B' if color == 'W' else 'W'

    def cost(r, c):
        p = board.top(r, c)
        if p is None:
            return 1
        if p[0] == color and p[1] in ('F', 'C'):
            return 0
        if p[0] == opp and p[1] == 'F':
            return 2
        return 6

    # left-to-right
    dist = [[float('inf')] * size for _ in range(size)]
    pq = []
    for r in range(size):
        dist[r][0] = cost(r, 0)
        heapq.heappush(pq, (dist[r][0], r, 0))
    lr = float('inf')
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[r][c]:
            continue
        if c == size - 1:
            lr = d
            break
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < size and 0 <= nc < size:
                nd = d + cost(nr, nc)
                if nd < dist[nr][nc]:
                    dist[nr][nc] = nd
                    heapq.heappush(pq, (nd, nr, nc))

    # top-to-bottom
    dist = [[float('inf')] * size for _ in range(size)]
    pq = []
    for c in range(size):
        dist[0][c] = cost(0, c)
        heapq.heappush(pq, (dist[0][c], 0, c))
    tb = float('inf')
    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[r][c]:
            continue
        if r == size - 1:
            tb = d
            break
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < size and 0 <= nc < size:
                nd = d + cost(nr, nc)
                if nd < dist[nr][nc]:
                    dist[nr][nc] = nd
                    heapq.heappush(pq, (nd, nr, nc))

    return min(lr, tb)


def _fallback_best_move(board: Board, depth: int):
    me = board.turn
    opp = 'B' if me == 'W' else 'W'
    center = board.size // 2

    def order(moves):
        return sorted(
            moves,
            key=lambda m: 0 if m[0] == 'move' else 1 + abs(m[1] - center) + abs(m[2] - center)
        )

    def evaluate(b):
        flats = count_flats(b)
        return 10 * (_fallback_road_dist(b, opp) - _fallback_road_dist(b, me)) + 2 * (flats[me] - flats[opp])

    def alphabeta(b, d, alpha, beta):
        w = check_winner(b)
        if w == me:
            return 10000 + d
        if w == opp:
            return -(10000 + d)
        if w == 'draw':
            return 0
        if d == 0:
            return evaluate(b)

        mvs = order(generate_moves(b))
        if b.turn == me:
            best = -float('inf')
            for mv in mvs:
                sc = alphabeta(apply_move(b, mv), d - 1, alpha, beta)
                if sc > best:
                    best = sc
                alpha = max(alpha, best)
                if alpha >= beta:
                    break
            return best
        else:
            best = float('inf')
            for mv in mvs:
                sc = alphabeta(apply_move(b, mv), d - 1, alpha, beta)
                if sc < best:
                    best = sc
                beta = min(beta, best)
                if alpha >= beta:
                    break
            return best

    moves = order(generate_moves(board))
    best_sc = -float('inf')
    chosen = moves[0]
    alpha, beta = -float('inf'), float('inf')
    for mv in moves:
        sc = alphabeta(apply_move(board, mv), depth - 1, alpha, beta)
        if sc > best_sc:
            best_sc = sc
            chosen = mv
        if sc > alpha:
            alpha = sc
    return chosen


def compute_ai_move(board: Board, depth: int):
    try:
        from ai import best_move
        return best_move(board, depth)
    except Exception:
        return _fallback_best_move(board, depth)


class TakGUI:
    CANVAS_SIZE = 500

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Tak Board Game")
        self.root.resizable(False, False)

        # state variables
        self.size_var = tk.IntVar(value=5)
        self.depth_var = tk.IntVar(value=2)
        self.piece_var = tk.StringVar(value='F')

        self.board = Board(5)
        self.selected_rc = None         # (r, c) currently clicked stack
        self.valid_dirs = {}            # {(nr, nc): [list of 'move' tuples]}
        self.ai_thinking = False
        self.ai_result = None
        self.game_over = False

        self._build_layout()
        self.new_game()

    def _build_layout(self):
        # left: 500x500 board canvas
        self.canvas = tk.Canvas(
            self.root,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg='#D7B889',
            highlightthickness=1,
            highlightbackground='#5C4033'
        )
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10)
        self.canvas.bind('<Button-1>', self.on_canvas_click)

        # right: control sidebar frame
        self.sidebar = tk.Frame(self.root, width=250, padx=10, pady=10)
        self.sidebar.pack(side=tk.RIGHT, fill=tk.Y)

        # board size selector
        tk.Label(self.sidebar, text="Board Size:", font=('Arial', 10, 'bold')).pack(anchor='w')
        size_frame = tk.Frame(self.sidebar)
        size_frame.pack(anchor='w', pady=(0, 8))
        tk.Radiobutton(size_frame, text="5x5", variable=self.size_var, value=5, command=self.on_size_change).pack(side=tk.LEFT)
        tk.Radiobutton(size_frame, text="6x6", variable=self.size_var, value=6, command=self.on_size_change).pack(side=tk.LEFT)

        # AI depth selector
        tk.Label(self.sidebar, text="Difficulty:", font=('Arial', 10, 'bold')).pack(anchor='w')
        depth_frame = tk.Frame(self.sidebar)
        depth_frame.pack(anchor='w', pady=(0, 8))
        for d in (1, 2, 3):
            tk.Radiobutton(depth_frame, text=str(d), variable=self.depth_var, value=d).pack(side=tk.LEFT)

        # piece type selector
        tk.Label(self.sidebar, text="Place Piece:", font=('Arial', 10, 'bold')).pack(anchor='w')
        piece_frame = tk.Frame(self.sidebar)
        piece_frame.pack(anchor='w', pady=(0, 8))
        tk.Radiobutton(piece_frame, text="Flat", variable=self.piece_var, value='F').pack(side=tk.LEFT)
        tk.Radiobutton(piece_frame, text="Wall", variable=self.piece_var, value='S').pack(side=tk.LEFT)
        tk.Radiobutton(piece_frame, text="Capstone", variable=self.piece_var, value='C').pack(side=tk.LEFT)

        # new game button
        tk.Button(self.sidebar, text="New Game", width=22, command=self.new_game).pack(pady=(4, 10))

        # reserve counts label
        self.reserves_label = tk.Label(self.sidebar, text="", justify=tk.LEFT, font=('Arial', 9))
        self.reserves_label.pack(anchor='w', pady=(0, 8))

        # status label
        self.status_label = tk.Label(
            self.sidebar,
            text="",
            justify=tk.LEFT,
            wraplength=220,
            fg='#1E3A8A',
            font=('Arial', 10, 'bold')
        )
        self.status_label.pack(anchor='w', pady=(0, 10))

        # selected stack viewer (bottom-to-top list)
        tk.Label(self.sidebar, text="Selected Stack (bottom -> top):", font=('Arial', 9, 'bold')).pack(anchor='w')
        self.stack_listbox = tk.Listbox(self.sidebar, height=6, width=28, font=('Courier', 9))
        self.stack_listbox.pack(anchor='w', pady=(2, 10))

        # split-drop choice buttons frame (shown when multiple splits go the same direction)
        self.splits_label = tk.Label(self.sidebar, text="", font=('Arial', 9, 'bold'))
        self.splits_label.pack(anchor='w')
        self.splits_frame = tk.Frame(self.sidebar)
        self.splits_frame.pack(anchor='w', fill=tk.X)

    def on_size_change(self):
        if self.board.ply == 0 and not self.ai_thinking:
            self.new_game()

    def new_game(self):
        if self.ai_thinking:
            return
        size = self.size_var.get()
        self.board = Board(size)
        self.selected_rc = None
        self.valid_dirs = {}
        self.game_over = False
        self.clear_split_buttons()
        self.update_stack_viewer(None)
        self.redraw()

    def clear_split_buttons(self):
        self.splits_label.config(text="")
        for widget in self.splits_frame.winfo_children():
            widget.destroy()

    def show_split_buttons(self, moves_in_dir):
        self.clear_split_buttons()
        self.splits_label.config(text="Choose drop pattern:")
        for mv in moves_in_dir:
            drops = mv[4]
            btn = tk.Button(
                self.splits_frame,
                text=f"Drops: {drops}",
                anchor='w',
                command=lambda m=mv: self.apply_human_move(m)
            )
            btn.pack(fill=tk.X, pady=1)

    def update_stack_viewer(self, rc):
        self.stack_listbox.delete(0, tk.END)
        if rc is None:
            self.stack_listbox.insert(tk.END, "(click a square)")
            return
        r, c = rc
        stack = self.board.grid[r][c]
        if len(stack) == 0:
            self.stack_listbox.insert(tk.END, f"({r}, {c}) is empty")
            return
        kind_names = {'F': 'Flat', 'S': 'Wall', 'C': 'Capstone'}
        for idx, (col, kind) in enumerate(stack):
            tag = "top" if idx == len(stack) - 1 else f"#{idx + 1}"
            self.stack_listbox.insert(tk.END, f"{idx + 1}: {col} {kind_names[kind]} ({tag})")

    def redraw(self):
        self.canvas.delete('all')
        size = self.board.size
        cell = self.CANVAS_SIZE / size

        for r in range(size):
            for c in range(size):
                x1 = c * cell
                y1 = r * cell
                x2 = x1 + cell
                y2 = y1 + cell

                # alternating light wood tones
                bg = '#E6CCA0' if (r + c) % 2 == 0 else '#D2B07C'
                outline = '#5C4033'
                width = 1

                if self.selected_rc == (r, c):
                    outline = '#1D4ED8'
                    width = 3
                elif (r, c) in self.valid_dirs:
                    bg = '#BBF7D0'
                    outline = '#15803D'
                    width = 3

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline=outline, width=width)

                stack = self.board.grid[r][c]
                if len(stack) == 0:
                    continue

                # 1. draw buried pieces (stack[:-1]) as thin horizontal bars along the bottom edge
                buried = stack[:-1]
                bar_h = max(3, min(6, int(cell * 0.06)))
                bottom_y = y2 - 4
                for b_color, _ in buried:
                    fill_c = '#F8FAFC' if b_color == 'W' else '#1E293B'
                    out_c = '#334155' if b_color == 'W' else '#94A3B8'
                    self.canvas.create_rectangle(
                        x1 + 8, bottom_y - bar_h, x2 - 8, bottom_y,
                        fill=fill_c, outline=out_c, width=1
                    )
                    bottom_y -= (bar_h + 1)
                    if bottom_y < y1 + cell * 0.55:
                        break

                # 2. draw top piece in the centre of the square
                top_color, top_kind = stack[-1]
                fill_c = '#F8FAFC' if top_color == 'W' else '#1E293B'
                out_c = '#1E293B' if top_color == 'W' else '#E2E8F0'

                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2 - (6 if len(buried) > 0 else 0)

                if top_kind == 'F':
                    # square = Flat
                    half = cell * 0.26
                    self.canvas.create_rectangle(
                        cx - half, cy - half, cx + half, cy + half,
                        fill=fill_c, outline=out_c, width=2
                    )
                elif top_kind == 'S':
                    # narrow vertical rectangle = Standing Wall
                    w_half = cell * 0.10
                    h_half = cell * 0.28
                    self.canvas.create_rectangle(
                        cx - w_half, cy - h_half, cx + w_half, cy + h_half,
                        fill=fill_c, outline=out_c, width=2
                    )
                elif top_kind == 'C':
                    # circle = Capstone
                    rad = cell * 0.24
                    self.canvas.create_oval(
                        cx - rad, cy - rad, cx + rad, cy + rad,
                        fill=fill_c, outline=out_c, width=2
                    )

                # small stack height badge if stack > 1
                if len(stack) > 1:
                    self.canvas.create_text(
                        x1 + 11, y1 + 10,
                        text=str(len(stack)),
                        fill='#1E293B',
                        font=('Arial', 8, 'bold')
                    )

        # update reserves & status text
        self.reserves_label.config(
            text=(
                f"Ply: {self.board.ply}\n"
                f"White (You) -> Stones: {self.board.stones['W']} | Caps: {self.board.caps['W']}\n"
                f"Black (AI)  -> Stones: {self.board.stones['B']} | Caps: {self.board.caps['B']}"
            )
        )

        if not self.game_over and not self.ai_thinking:
            if self.board.ply < 2:
                self.status_label.config(text="Your turn (W): First turn places opponent's Flat!")
            else:
                self.status_label.config(text="Your turn (White)")

    def on_canvas_click(self, event):
        size = self.board.size
        cell = self.CANVAS_SIZE / size
        c = int(event.x // cell)
        r = int(event.y // cell)
        if not (0 <= r < size and 0 <= c < size):
            return

        # always allow inspecting a square's stack in the sidebar
        self.update_stack_viewer((r, c))

        if self.game_over or self.ai_thinking or self.board.turn != 'W':
            return

        # 1. clicked a highlighted neighbour direction for an already-selected stack
        if (r, c) in self.valid_dirs:
            moves_in_dir = self.valid_dirs[(r, c)]
            if len(moves_in_dir) == 1:
                self.apply_human_move(moves_in_dir[0])
            else:
                self.show_split_buttons(moves_in_dir)
            return

        # reset any active stack selection
        self.selected_rc = None
        self.valid_dirs = {}
        self.clear_split_buttons()

        legal_moves = generate_moves(self.board)
        stack = self.board.grid[r][c]

        # 2. clicked an empty square -> try placement
        if len(stack) == 0:
            kind = 'F' if self.board.ply < 2 else self.piece_var.get()
            candidate = ('place', r, c, kind)
            if candidate in legal_moves:
                self.apply_human_move(candidate)
            else:
                self.status_label.config(text=f"Cannot place {kind} there (check reserves).")
                self.redraw()
            return

        # 3. clicked own stack -> highlight valid neighbour directions
        if stack[-1][0] == self.board.turn:
            stack_moves = [
                mv for mv in legal_moves
                if mv[0] == 'move' and mv[1] == r and mv[2] == c
            ]
            if len(stack_moves) > 0:
                self.selected_rc = (r, c)
                for mv in stack_moves:
                    dr, dc = mv[3]
                    nr, nc = r + dr, c + dc
                    self.valid_dirs.setdefault((nr, nc), []).append(mv)
                self.status_label.config(text=f"Selected stack ({r}, {c}): click a green square.")
            else:
                self.status_label.config(text="No legal stack moves from that square.")
        self.redraw()

    def apply_human_move(self, move):
        self.board = apply_move(self.board, move)
        self.selected_rc = None
        self.valid_dirs = {}
        self.clear_split_buttons()
        self.redraw()

        if self.check_end_of_game():
            return

        # start AI turn on background thread so window never freezes
        self.start_ai_turn()

    def check_end_of_game(self) -> bool:
        winner = check_winner(self.board)
        if winner is not None:
            self.game_over = True
            if winner == 'draw':
                self.status_label.config(text="Game Over: Draw!")
            elif winner == 'W':
                self.status_label.config(text="Game Over: White (You) Wins!")
            else:
                self.status_label.config(text="Game Over: Black (AI) Wins!")
            return True
        if self.board.ply >= 300:
            self.game_over = True
            self.status_label.config(text="Game Over: Draw (300 plies)!")
            return True
        return False

    def start_ai_turn(self):
        self.ai_thinking = True
        self.ai_result = None
        self.status_label.config(text="AI is thinking...")
        self.root.update_idletasks()

        board_copy = self.board.copy()
        depth = self.depth_var.get()

        def worker():
            self.ai_result = compute_ai_move(board_copy, depth)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        self.root.after(50, self.poll_ai_turn, t)

    def poll_ai_turn(self, thread: threading.Thread):
        if thread.is_alive():
            self.root.after(50, self.poll_ai_turn, thread)
            return

        self.ai_thinking = False
        if self.ai_result is not None:
            self.board = apply_move(self.board, self.ai_result)
            # update stack viewer on AI destination if placed/moved
            if self.ai_result[0] == 'place':
                self.update_stack_viewer((self.ai_result[1], self.ai_result[2]))
        self.redraw()
        self.check_end_of_game()


def launch_gui():
    root = tk.Tk()
    TakGUI(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
