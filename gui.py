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
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Tak Board Game")
        self.root.minsize(760, 530)

        self.canvas_px = 500
        self.size_var = tk.IntVar(value=5)
        self.depth_var = tk.IntVar(value=2)
        self.piece_var = tk.StringVar(value='F')

        self.board = Board(5)
        self.legal_moves = []
        # interactive PlayTak-style step-by-step stack drop state:
        # None, or {'origin': (r, c), 'carry': k, 'dir': None or (dr, dc), 'drops': [...]}
        self.move_state = None
        self.inspected_rc = None

        self.ai_thinking = False
        self.ai_result = None
        self.game_over = False
        self.game_id = 0  # increments on New Game / Size Change so old AI threads are ignored

        self._build_layout()
        self.new_game()

    def _build_layout(self):
        # left: resizable board canvas (starts at 500x500)
        self.canvas = tk.Canvas(
            self.root,
            width=self.canvas_px,
            height=self.canvas_px,
            bg='#D7B889',
            highlightthickness=1,
            highlightbackground='#5C4033'
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<Button-3>', lambda e: self.cancel_stack_move())
        self.canvas.bind('<Configure>', self.on_canvas_resize)

        # right: control sidebar frame
        self.sidebar = tk.Frame(self.root, width=250, padx=10, pady=10)
        self.sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        # board size selector (always starts a fresh game of the chosen size)
        tk.Label(self.sidebar, text="Board Size:", font=('Arial', 10, 'bold')).pack(anchor='w')
        size_frame = tk.Frame(self.sidebar)
        size_frame.pack(anchor='w', pady=(0, 8))
        tk.Radiobutton(size_frame, text="5x5", variable=self.size_var, value=5, command=self.new_game).pack(side=tk.LEFT)
        tk.Radiobutton(size_frame, text="6x6", variable=self.size_var, value=6, command=self.new_game).pack(side=tk.LEFT)

        # AI depth selector
        tk.Label(self.sidebar, text="AI Depth:", font=('Arial', 10, 'bold')).pack(anchor='w')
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
        tk.Button(self.sidebar, text="New Game", width=24, command=self.new_game).pack(pady=(4, 10))

        # reserve counts label
        self.reserves_label = tk.Label(self.sidebar, text="", justify=tk.LEFT, font=('Arial', 9))
        self.reserves_label.pack(anchor='w', pady=(0, 8))

        # status label
        self.status_label = tk.Label(
            self.sidebar,
            text="",
            justify=tk.LEFT,
            wraplength=225,
            fg='#1E3A8A',
            font=('Arial', 9, 'bold')
        )
        self.status_label.pack(anchor='w', pady=(0, 8))

        # quick action buttons during stack move (Drop Rest Here / Cancel)
        self.action_frame = tk.Frame(self.sidebar)
        self.action_frame.pack(anchor='w', fill=tk.X, pady=(0, 8))

        # selected stack viewer (bottom-to-top list)
        tk.Label(self.sidebar, text="Selected Stack (bottom -> top):", font=('Arial', 9, 'bold')).pack(anchor='w')
        self.stack_listbox = tk.Listbox(self.sidebar, height=7, width=28, font=('Courier', 9))
        self.stack_listbox.pack(anchor='w', pady=(2, 6))

        # short controls hint
        hint = (
            "Stack Controls:\n"
            "• Click stack to pick up\n"
            "• Click stack again to leave 1 behind\n"
            "• Click green squares 1-by-1 to drop\n"
            "• Right-click to cancel"
        )
        tk.Label(self.sidebar, text=hint, justify=tk.LEFT, fg='#475569', font=('Arial', 8)).pack(anchor='w')

    def on_canvas_resize(self, event):
        new_px = max(300, min(event.width, event.height))
        if abs(new_px - self.canvas_px) > 2:
            self.canvas_px = new_px
            self.redraw()

    def new_game(self):
        self.game_id += 1
        self.ai_thinking = False
        self.ai_result = None
        size = self.size_var.get()
        self.board = Board(size)
        self.legal_moves = generate_moves(self.board)
        self.move_state = None
        self.inspected_rc = None
        self.game_over = False
        self.update_action_buttons()
        self.update_stack_viewer(None)
        self.redraw()

    def cancel_stack_move(self):
        if self.move_state is not None:
            self.move_state = None
            self.update_action_buttons()
            self.redraw()

    # --- Helpers for PlayTak-style click-by-click stack dropping ---
    def _matching_stack_moves(self, origin, carry=None, direction=None):
        sr, sc = origin
        res = []
        for mv in self.legal_moves:
            if mv[0] != 'move' or mv[1] != sr or mv[2] != sc:
                continue
            if carry is not None and sum(mv[4]) != carry:
                continue
            if direction is not None and mv[3] != direction:
                continue
            res.append(mv)
        return res

    def _get_step_targets(self):
        """Return dict {(r, c): action_tag} for highlighted clickable squares during stack move."""
        if self.move_state is None:
            return {}

        sr, sc = self.move_state['origin']
        carry = self.move_state['carry']
        direction = self.move_state['dir']
        drops = self.move_state['drops']
        targets = {}

        # before choosing direction: highlight every valid orthogonal neighbor
        if direction is None:
            for mv in self._matching_stack_moves((sr, sc)):
                if sum(mv[4]) <= carry:
                    dr, dc = mv[3]
                    targets[(sr + dr, sc + dc)] = 'first_step'
            return targets

        # after direction is locked: check if we can drop 1 more here and/or step forward
        dr, dc = direction
        step_idx = len(drops)  # 1-based distance from origin
        cr, cc = sr + dr * step_idx, sc + dc * step_idx
        candidates = self._matching_stack_moves((sr, sc), carry=carry, direction=direction)

        prefix = tuple(drops[:-1])
        cur_count = drops[-1]
        full_drops = tuple(drops)

        for mv in candidates:
            p = mv[4]
            # can drop 1 more piece on current square `cr, cc`
            if len(p) >= step_idx and p[:step_idx - 1] == prefix and p[step_idx - 1] >= cur_count + 1:
                targets[(cr, cc)] = 'drop_here'
            # can step forward to next square and drop 1 piece there
            if len(p) > step_idx and p[:step_idx] == full_drops:
                targets[(cr + dr, cc + dc)] = 'step_forward'

        return targets

    def _build_preview_board(self):
        """Return (board_to_draw, hand_pieces, hand_pos_rc) so drops show live on the board."""
        if self.move_state is None:
            return self.board, [], None

        preview = self.board.copy()
        sr, sc = self.move_state['origin']
        carry = self.move_state['carry']
        direction = self.move_state['dir']
        drops = self.move_state['drops']

        stack = preview.grid[sr][sc]
        hand = stack[-carry:]
        del stack[-carry:]

        if direction is None:
            return preview, hand, (sr, sc)

        dr, dc = direction
        cr, cc = sr, sc
        for d in drops:
            cr += dr
            cc += dc
            dropped = hand[:d]
            hand = hand[d:]
            t_stack = preview.grid[cr][cc]
            if len(t_stack) > 0 and t_stack[-1][1] == 'S':
                t_stack[-1] = (t_stack[-1][0], 'F')
            t_stack.extend(dropped)

        return preview, hand, (cr, cc)

    def _can_drop_rest_here(self):
        """Return complete move tuple if all remaining pieces in hand can be dropped on current square."""
        if self.move_state is None or self.move_state['dir'] is None:
            return None
        sr, sc = self.move_state['origin']
        carry = self.move_state['carry']
        direction = self.move_state['dir']
        drops = self.move_state['drops']
        rem = carry - sum(drops)
        if rem <= 0:
            return None
        final_drops = tuple(drops[:-1] + [drops[-1] + rem])
        candidate = ('move', sr, sc, direction, final_drops)
        return candidate if candidate in self.legal_moves else None

    def update_action_buttons(self):
        for w in self.action_frame.winfo_children():
            w.destroy()
        if self.move_state is None:
            return

        drop_rest_mv = self._can_drop_rest_here()
        if drop_rest_mv is not None:
            rem = self.move_state['carry'] - sum(self.move_state['drops'])
            tk.Button(
                self.action_frame,
                text=f"Drop Remaining ({rem}) Here",
                bg='#DCFCE7',
                command=lambda m=drop_rest_mv: self.apply_human_move(m)
            ).pack(fill=tk.X, pady=(0, 3))

        tk.Button(
            self.action_frame,
            text="Cancel Stack Move",
            command=self.cancel_stack_move
        ).pack(fill=tk.X)

    def update_stack_viewer(self, rc, board_ref=None):
        if board_ref is None:
            board_ref = self.board
        self.stack_listbox.delete(0, tk.END)
        if rc is None:
            self.stack_listbox.insert(tk.END, "(click a square)")
            return
        r, c = rc
        stack = board_ref.grid[r][c]
        if len(stack) == 0:
            self.stack_listbox.insert(tk.END, f"({r}, {c}) is empty")
            return
        kind_names = {'F': 'Flat', 'S': 'Wall', 'C': 'Capstone'}
        for idx, (col, kind) in enumerate(stack):
            tag = "top" if idx == len(stack) - 1 else f"#{idx + 1}"
            self.stack_listbox.insert(tk.END, f"{idx + 1}: {col} {kind_names[kind]} ({tag})")

    def _draw_piece_shape(self, cx, cy, cell, color, kind, is_hand=False):
        fill_c = '#F8FAFC' if color == 'W' else '#1E293B'
        out_c = '#1D4ED8' if is_hand else ('#1E293B' if color == 'W' else '#E2E8F0')
        line_w = 3 if is_hand else 2

        if kind == 'F':
            half = cell * 0.25
            self.canvas.create_rectangle(
                cx - half, cy - half, cx + half, cy + half,
                fill=fill_c, outline=out_c, width=line_w
            )
        elif kind == 'S':
            w_half = cell * 0.09
            h_half = cell * 0.27
            self.canvas.create_rectangle(
                cx - w_half, cy - h_half, cx + w_half, cy + h_half,
                fill=fill_c, outline=out_c, width=line_w
            )
        elif kind == 'C':
            rad = cell * 0.23
            self.canvas.create_oval(
                cx - rad, cy - rad, cx + rad, cy + rad,
                fill=fill_c, outline=out_c, width=line_w
            )

    def redraw(self):
        self.canvas.delete('all')
        draw_board, hand, hand_rc = self._build_preview_board()
        targets = self._get_step_targets()

        size = draw_board.size
        side = self.canvas_px
        cell = side / size

        for r in range(size):
            for c in range(size):
                x1 = c * cell
                y1 = r * cell
                x2 = x1 + cell
                y2 = y1 + cell

                bg = '#E6CCA0' if (r + c) % 2 == 0 else '#D2B07C'
                outline = '#5C4033'
                width = 1

                if self.move_state is not None and self.move_state['origin'] == (r, c) and self.move_state['dir'] is None:
                    bg = '#DBEAFE'
                    outline = '#1D4ED8'
                    width = 3
                elif (r, c) in targets:
                    action = targets[(r, c)]
                    bg = '#FEF08A' if action == 'drop_here' else '#BBF7D0'
                    outline = '#15803D'
                    width = 3

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline=outline, width=width)

                stack = draw_board.grid[r][c]
                if len(stack) > 0:
                    # 1. buried stones as thin horizontal bars along bottom edge
                    buried = stack[:-1]
                    bar_h = max(3, min(6, int(cell * 0.06)))
                    bottom_y = y2 - 4
                    for b_color, _ in buried:
                        fill_c = '#F8FAFC' if b_color == 'W' else '#1E293B'
                        out_c = '#334155' if b_color == 'W' else '#94A3B8'
                        self.canvas.create_rectangle(
                            x1 + 7, bottom_y - bar_h, x2 - 7, bottom_y,
                            fill=fill_c, outline=out_c, width=1
                        )
                        bottom_y -= (bar_h + 1)
                        if bottom_y < y1 + cell * 0.55:
                            break

                    # 2. top piece in centre
                    top_color, top_kind = stack[-1]
                    cx = (x1 + x2) / 2
                    cy = (y1 + y2) / 2 - (6 if len(buried) > 0 else 0)
                    self._draw_piece_shape(cx, cy, cell, top_color, top_kind)

                    if len(stack) > 1:
                        self.canvas.create_text(
                            x1 + 11, y1 + 10,
                            text=str(len(stack)),
                            fill='#1E293B',
                            font=('Arial', 8, 'bold')
                        )

                # if player is currently holding pieces over this square, show floating hand badge
                if hand_rc == (r, c) and len(hand) > 0:
                    if len(stack) == 0 and self.move_state['dir'] is None:
                        # draw lifted stack slightly raised on origin square
                        top_c, top_k = hand[-1]
                        self._draw_piece_shape((x1 + x2) / 2, (y1 + y2) / 2 - 6, cell, top_c, top_k, is_hand=True)
                    self.canvas.create_rectangle(
                        x2 - 46, y1 + 3, x2 - 3, y1 + 19,
                        fill='#1D4ED8', outline='#FFFFFF', width=1
                    )
                    self.canvas.create_text(
                        x2 - 24, y1 + 11,
                        text=f"Hand:{len(hand)}",
                        fill='#FFFFFF',
                        font=('Arial', 7, 'bold')
                    )

        self.reserves_label.config(
            text=(
                f"Board: {size}x{size} | Ply: {self.board.ply}\n"
                f"White (You) -> Stones: {self.board.stones['W']} | Caps: {self.board.caps['W']}\n"
                f"Black (AI)  -> Stones: {self.board.stones['B']} | Caps: {self.board.caps['B']}"
            )
        )

        if not self.game_over and not self.ai_thinking:
            if self.move_state is not None:
                rem = self.move_state['carry'] - sum(self.move_state['drops'])
                if self.move_state['dir'] is None:
                    self.status_label.config(
                        text=f"Carrying {rem} piece(s). Click green square to step, or click stack again to carry {rem - 1}."
                    )
                else:
                    self.status_label.config(
                        text=f"{rem} piece(s) left in hand: click yellow square to drop another here, or green to step forward."
                    )
            elif self.board.ply < 2:
                self.status_label.config(text="Your turn (W): First turn places opponent's Flat!")
            else:
                self.status_label.config(text="Your turn (White)")

    def on_canvas_click(self, event):
        size = self.board.size
        cell = self.canvas_px / size
        c = int(event.x // cell)
        r = int(event.y // cell)
        if not (0 <= r < size and 0 <= c < size):
            return

        self.inspected_rc = (r, c)
        self.update_stack_viewer((r, c))

        if self.game_over or self.ai_thinking or self.board.turn != 'W':
            return

        # --- CASE 1: Stack move is currently in progress ---
        if self.move_state is not None:
            sr, sc = self.move_state['origin']
            carry = self.move_state['carry']
            direction = self.move_state['dir']
            targets = self._get_step_targets()

            # A) Before stepping: clicking origin square again leaves 1 piece behind
            if direction is None and (r, c) == (sr, sc):
                valid_carries = sorted({sum(mv[4]) for mv in self._matching_stack_moves((sr, sc)) if sum(mv[4]) < carry})
                if len(valid_carries) > 0:
                    self.move_state['carry'] = valid_carries[-1]
                else:
                    self.move_state = None
                self.update_action_buttons()
                self.redraw()
                return

            # B) Clicked a highlighted target square!
            if (r, c) in targets:
                action = targets[(r, c)]
                if action == 'first_step':
                    dr, dc = r - sr, c - sc
                    # if current carry exceeds max allowed in this direction (e.g. adjacent wall flatten), clamp carry
                    dir_carries = [sum(mv[4]) for mv in self._matching_stack_moves((sr, sc), direction=(dr, dc)) if sum(mv[4]) <= carry]
                    self.move_state['carry'] = max(dir_carries)
                    self.move_state['dir'] = (dr, dc)
                    self.move_state['drops'] = [1]
                elif action == 'drop_here':
                    self.move_state['drops'][-1] += 1
                elif action == 'step_forward':
                    self.move_state['drops'].append(1)

                # if hand is now empty, complete the move automatically!
                if sum(self.move_state['drops']) == self.move_state['carry']:
                    final_mv = (
                        'move',
                        sr,
                        sc,
                        self.move_state['dir'],
                        tuple(self.move_state['drops'])
                    )
                    self.apply_human_move(final_mv)
                else:
                    self.update_action_buttons()
                    preview, _, _ = self._build_preview_board()
                    self.update_stack_viewer((r, c), board_ref=preview)
                    self.redraw()
                return

            # C) If direction hasn't locked yet and user clicks elsewhere, switch cleanly; if mid-drop, ignore stray clicks
            if direction is not None:
                return
            self.move_state = None
            self.update_action_buttons()

        # --- CASE 2: No stack picked up -> Place on empty OR pick up own stack ---
        stack = self.board.grid[r][c]
        if len(stack) == 0:
            kind = 'F' if self.board.ply < 2 else self.piece_var.get()
            candidate = ('place', r, c, kind)
            if candidate in self.legal_moves:
                self.apply_human_move(candidate)
            else:
                self.status_label.config(text=f"Cannot place {kind} there (check reserves).")
                self.redraw()
            return

        if stack[-1][0] == self.board.turn:
            stack_moves = self._matching_stack_moves((r, c))
            if len(stack_moves) > 0:
                max_carry = max(sum(mv[4]) for mv in stack_moves)
                self.move_state = {
                    'origin': (r, c),
                    'carry': max_carry,
                    'dir': None,
                    'drops': []
                }
                self.update_action_buttons()
            else:
                self.status_label.config(text="No legal stack moves from that square.")
        self.redraw()

    def apply_human_move(self, move):
        self.board = apply_move(self.board, move)
        self.move_state = None
        self.update_action_buttons()
        self.legal_moves = generate_moves(self.board)
        self.redraw()

        if self.check_end_of_game():
            return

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
        current_game_id = self.game_id
        self.status_label.config(text="AI is thinking...")
        self.root.update_idletasks()

        board_copy = self.board.copy()
        depth = self.depth_var.get()

        def worker():
            res = compute_ai_move(board_copy, depth)
            if self.game_id == current_game_id:
                self.ai_result = res

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        self.root.after(50, self.poll_ai_turn, t, current_game_id)

    def poll_ai_turn(self, thread: threading.Thread, expected_game_id: int):
        if self.game_id != expected_game_id:
            return
        if thread.is_alive():
            self.root.after(50, self.poll_ai_turn, thread, expected_game_id)
            return

        self.ai_thinking = False
        if self.ai_result is not None:
            self.board = apply_move(self.board, self.ai_result)
            self.legal_moves = generate_moves(self.board)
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
