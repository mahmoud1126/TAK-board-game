import sys
import tkinter as tk
import threading
import ai
from board import Board
from rules import check_winner
from moves import generate_moves, apply_move


def _find_winning_road(board: Board, color: str):
    def is_road(r, c):
        top = board.top(r, c)
        return top is not None and top[0] == color and top[1] in ('F', 'C')

    q = []
    parent = {}
    for r in range(board.size):
        if is_road(r, 0):
            q.append((r, 0))
            parent[(r, 0)] = None
    idx = 0
    while idx < len(q):
        r, c = q[idx]
        idx += 1
        if c == board.size - 1:
            path, cur = set(), (r, c)
            while cur is not None:
                path.add(cur)
                cur = parent[cur]
            return path
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < board.size and 0 <= nc < board.size and (nr, nc) not in parent and is_road(nr, nc):
                parent[(nr, nc)] = (r, c)
                q.append((nr, nc))

    q = []
    parent = {}
    for c in range(board.size):
        if is_road(0, c):
            q.append((0, c))
            parent[(0, c)] = None
    idx = 0
    while idx < len(q):
        r, c = q[idx]
        idx += 1
        if r == board.size - 1:
            path, cur = set(), (r, c)
            while cur is not None:
                path.add(cur)
                cur = parent[cur]
            return path
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < board.size and 0 <= nc < board.size and (nr, nc) not in parent and is_road(nr, nc):
                parent[(nr, nc)] = (r, c)
                q.append((nr, nc))

    return set()


def _touched_squares(move):
    if move is None:
        return set()
    if move[0] == 'place':
        return {(move[1], move[2])}
    _, r, c, (dr, dc), drops = move
    pts = {(r, c)}
    cr, cc = r, c
    for _ in drops:
        cr += dr
        cc += dc
        pts.add((cr, cc))
    return pts


class TakGUI:
    def __init__(self, root: tk.Tk, initial_tps: str | None = None):
        self.root = root
        self.root.title("Tak Board Game — Minimax & Alpha-Beta AI")
        self.root.minsize(820, 580)

        self.canvas_px = 520
        self.size_var = tk.IntVar(value=5)
        self.depth_var = tk.IntVar(value=2)
        self.algo_var = tk.BooleanVar(value=True)   # True -> Alpha-Beta, False -> Minimax
        self.heur_var = tk.IntVar(value=1)          # 1 -> H1 (Road Dist), 2 -> H2 (Piece/Stack)
        self.piece_var = tk.StringVar(value='F')

        self.board = Board(5)
        self.legal_moves = []
        self.move_state = None
        self.inspected_rc = None
        self.last_move_squares = set()
        self.winning_road_squares = set()

        self.ai_thinking = False
        self.ai_result = None
        self.game_over = False
        self.game_id = 0

        self._build_layout()
        if initial_tps:
            self.load_tps_position(initial_tps)
        else:
            self.new_game()

    def _build_layout(self):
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

        self.sidebar = tk.Frame(self.root, width=310, padx=10, pady=8)
        self.sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        # --- Board Size & AI Depth ---
        top_row = tk.Frame(self.sidebar)
        top_row.pack(fill=tk.X, pady=(0, 4))

        size_col = tk.Frame(top_row)
        size_col.pack(side=tk.LEFT, anchor='w')
        tk.Label(size_col, text="Board Size:", font=('Arial', 9, 'bold')).pack(anchor='w')
        size_btns = tk.Frame(size_col)
        size_btns.pack(anchor='w')
        tk.Radiobutton(size_btns, text="5x5", variable=self.size_var, value=5, command=self.new_game).pack(side=tk.LEFT)
        tk.Radiobutton(size_btns, text="6x6", variable=self.size_var, value=6, command=self.new_game).pack(side=tk.LEFT)

        depth_col = tk.Frame(top_row)
        depth_col.pack(side=tk.RIGHT, anchor='e')
        tk.Label(depth_col, text="AI Depth:", font=('Arial', 9, 'bold')).pack(anchor='w')
        depth_btns = tk.Frame(depth_col)
        depth_btns.pack(anchor='w')
        for d in (1, 2, 3):
            tk.Radiobutton(depth_btns, text=str(d), variable=self.depth_var, value=d).pack(side=tk.LEFT)

        # --- Search Algorithm ---
        tk.Label(self.sidebar, text="Search Algorithm:", font=('Arial', 9, 'bold')).pack(anchor='w')
        algo_frame = tk.Frame(self.sidebar)
        algo_frame.pack(anchor='w', pady=(0, 4))
        tk.Radiobutton(algo_frame, text="Alpha-Beta Pruning", variable=self.algo_var, value=True).pack(side=tk.LEFT)
        tk.Radiobutton(algo_frame, text="Minimax", variable=self.algo_var, value=False).pack(side=tk.LEFT)

        # --- Heuristic Function ---
        tk.Label(self.sidebar, text="Heuristic Function:", font=('Arial', 9, 'bold')).pack(anchor='w')
        heur_frame = tk.Frame(self.sidebar)
        heur_frame.pack(anchor='w', pady=(0, 4))
        tk.Radiobutton(heur_frame, text="H1 (Road Dist)", variable=self.heur_var, value=1).pack(side=tk.LEFT)
        tk.Radiobutton(heur_frame, text="H2 (Piece/Stack)", variable=self.heur_var, value=2).pack(side=tk.LEFT)

        # --- Place Piece ---
        tk.Label(self.sidebar, text="Place Piece:", font=('Arial', 9, 'bold')).pack(anchor='w')
        piece_frame = tk.Frame(self.sidebar)
        piece_frame.pack(anchor='w', pady=(0, 6))
        tk.Radiobutton(piece_frame, text="Flat", variable=self.piece_var, value='F').pack(side=tk.LEFT)
        tk.Radiobutton(piece_frame, text="Wall", variable=self.piece_var, value='S').pack(side=tk.LEFT)
        tk.Radiobutton(piece_frame, text="Capstone", variable=self.piece_var, value='C').pack(side=tk.LEFT)

        tk.Button(self.sidebar, text="New Game", width=32, command=self.new_game).pack(pady=(0, 8))

        # --- Reserves & Turn Status ---
        self.reserves_label = tk.Label(self.sidebar, text="", justify=tk.LEFT, font=('Arial', 8))
        self.reserves_label.pack(anchor='w', pady=(0, 4))

        self.status_label = tk.Label(
            self.sidebar,
            text="",
            justify=tk.LEFT,
            wraplength=285,
            fg='#1E3A8A',
            font=('Arial', 9, 'bold')
        )
        self.status_label.pack(anchor='w', pady=(0, 4))

        self.action_frame = tk.Frame(self.sidebar)
        self.action_frame.pack(anchor='w', fill=tk.X, pady=(0, 6))

        # --- Stack Inspector ---
        tk.Label(self.sidebar, text="Selected Stack (bottom -> top):", font=('Arial', 9, 'bold')).pack(anchor='w')
        self.stack_listbox = tk.Listbox(self.sidebar, height=7, width=35, font=('Courier', 9))
        self.stack_listbox.pack(anchor='w', fill=tk.X, pady=(2, 6))

        hint = (
            "Controls: Click empty square to place | Click stack to carry\n"
            "(click again to leave 1) | Click green/yellow to drop | Right-click cancel"
        )
        tk.Label(self.sidebar, text=hint, justify=tk.LEFT, fg='#475569', font=('Arial', 7)).pack(anchor='w')

    def load_tps_position(self, raw_tps: str):
        loaded = Board.from_tps(raw_tps.strip())
        self.game_id += 1
        self.ai_thinking = False
        self.ai_result = None
        self.size_var.set(loaded.size)
        self.board = loaded
        self.legal_moves = generate_moves(self.board)
        self.move_state = None
        self.inspected_rc = None
        self.last_move_squares = set()
        self.winning_road_squares = set()
        self.game_over = False
        self.status_label.config(fg='#1E3A8A')
        self.update_action_buttons()
        self.update_stack_viewer(None)
        self.redraw()

        if self.check_end_of_game():
            self.redraw()
            return
        if self.board.turn == 'B':
            self.start_ai_turn()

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
        self.last_move_squares = set()
        self.winning_road_squares = set()
        self.game_over = False
        self.status_label.config(fg='#1E3A8A')
        self.update_action_buttons()
        self.update_stack_viewer(None)
        self.redraw()

    def cancel_stack_move(self):
        if self.move_state is not None:
            self.move_state = None
            self.update_action_buttons()
            self.redraw()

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
        if self.move_state is None:
            return {}

        sr, sc = self.move_state['origin']
        carry = self.move_state['carry']
        direction = self.move_state['dir']
        drops = self.move_state['drops']
        targets = {}

        if direction is None:
            for mv in self._matching_stack_moves((sr, sc)):
                if sum(mv[4]) <= carry:
                    dr, dc = mv[3]
                    targets[(sr + dr, sc + dc)] = 'first_step'
            return targets

        dr, dc = direction
        step_idx = len(drops)
        cr, cc = sr + dr * step_idx, sc + dc * step_idx
        candidates = self._matching_stack_moves((sr, sc), carry=carry, direction=direction)

        prefix = tuple(drops[:-1])
        cur_count = drops[-1]
        full_drops = tuple(drops)

        for mv in candidates:
            p = mv[4]
            if len(p) >= step_idx and p[:step_idx - 1] == prefix and p[step_idx - 1] >= cur_count + 1:
                targets[(cr, cc)] = 'drop_here'
            if len(p) > step_idx and p[:step_idx] == full_drops:
                targets[(cr + dr, cc + dc)] = 'step_forward'

        return targets

    def _build_preview_board(self):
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
            self.stack_listbox.insert(tk.END, "(click any square to inspect)")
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

                if (r, c) in self.winning_road_squares:
                    bg = '#FDE047'
                    outline = '#B45309'
                    width = 3
                elif self.move_state is not None and self.move_state['origin'] == (r, c) and self.move_state['dir'] is None:
                    bg = '#DBEAFE'
                    outline = '#1D4ED8'
                    width = 3
                elif (r, c) in targets:
                    action = targets[(r, c)]
                    bg = '#FEF08A' if action == 'drop_here' else '#BBF7D0'
                    outline = '#15803D'
                    width = 3
                elif (r, c) in self.last_move_squares:
                    outline = '#D97706'
                    width = 3

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline=outline, width=width)

                stack = draw_board.grid[r][c]
                if len(stack) > 0:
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

                if hand_rc == (r, c) and len(hand) > 0:
                    if len(stack) == 0 and self.move_state['dir'] is None:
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
                f"Board: {size}x{size} | Ply: {self.board.ply} | Turn: {'White' if self.board.turn == 'W' else 'Black (AI)'}\n"
                f"White (You) -> Stones: {self.board.stones['W']:2d} | Caps: {self.board.caps['W']}\n"
                f"Black (AI)  -> Stones: {self.board.stones['B']:2d} | Caps: {self.board.caps['B']}"
            )
        )

        if not self.game_over and not self.ai_thinking:
            self.status_label.config(fg='#1E3A8A')
            if self.move_state is not None:
                rem = self.move_state['carry'] - sum(self.move_state['drops'])
                if self.move_state['dir'] is None:
                    self.status_label.config(
                        text=f"Carrying {rem} piece(s). Click green square to step, or click stack again to carry {rem - 1}."
                    )
                else:
                    self.status_label.config(
                        text=f"{rem} piece(s) left: click yellow square to drop more here, or green to step forward."
                    )
            elif self.board.ply < 2:
                self.status_label.config(text="Your turn (W): Opening turn places opponent's Flat!")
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

        if self.move_state is not None:
            sr, sc = self.move_state['origin']
            carry = self.move_state['carry']
            direction = self.move_state['dir']
            targets = self._get_step_targets()

            if direction is None and (r, c) == (sr, sc):
                valid_carries = sorted({sum(mv[4]) for mv in self._matching_stack_moves((sr, sc)) if sum(mv[4]) < carry})
                if len(valid_carries) > 0:
                    self.move_state['carry'] = valid_carries[-1]
                else:
                    self.move_state = None
                self.update_action_buttons()
                self.redraw()
                return

            if (r, c) in targets:
                action = targets[(r, c)]
                if action == 'first_step':
                    dr, dc = r - sr, c - sc
                    dir_carries = [sum(mv[4]) for mv in self._matching_stack_moves((sr, sc), direction=(dr, dc)) if sum(mv[4]) <= carry]
                    self.move_state['carry'] = max(dir_carries)
                    self.move_state['dir'] = (dr, dc)
                    self.move_state['drops'] = [1]
                elif action == 'drop_here':
                    self.move_state['drops'][-1] += 1
                elif action == 'step_forward':
                    self.move_state['drops'].append(1)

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

            if direction is not None:
                return
            self.move_state = None
            self.update_action_buttons()

        stack = self.board.grid[r][c]
        if len(stack) == 0:
            kind = 'F' if self.board.ply < 2 else self.piece_var.get()
            candidate = ('place', r, c, kind)
            if candidate in self.legal_moves:
                self.apply_human_move(candidate)
            else:
                self.status_label.config(text=f"Cannot place {kind} there (check reserves).", fg='#B91C1C')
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
                self.status_label.config(text="No legal stack moves from that square.", fg='#B91C1C')
        self.redraw()

    def apply_human_move(self, move):
        self.board = apply_move(self.board, move)
        self.last_move_squares = _touched_squares(move)
        self.move_state = None
        self.update_action_buttons()
        self.legal_moves = generate_moves(self.board)
        self.redraw()

        if self.check_end_of_game():
            self.redraw()
            return

        self.start_ai_turn()

    def check_end_of_game(self) -> bool:
        winner = check_winner(self.board)
        if winner is not None:
            self.game_over = True
            if winner in ('W', 'B'):
                self.winning_road_squares = _find_winning_road(self.board, winner)
            if winner == 'draw':
                self.status_label.config(text="Game Over: Draw!", fg='#1E3A8A')
            elif winner == 'W':
                self.status_label.config(text="Game Over: White (You) Wins!", fg='#15803D')
            else:
                self.status_label.config(text="Game Over: Black (AI) Wins!", fg='#B91C1C')
            return True
        if self.board.ply >= 300:
            self.game_over = True
            self.status_label.config(text="Game Over: Draw (300 plies)!", fg='#1E3A8A')
            return True
        return False

    def start_ai_turn(self):
        self.ai_thinking = True
        self.ai_result = None
        current_game_id = self.game_id

        depth = self.depth_var.get()
        use_ab = self.algo_var.get()
        heur = self.heur_var.get()
        algo_name = "Alpha-Beta" if use_ab else "Minimax"

        self.status_label.config(text=f"AI thinking ({algo_name}, H{heur}, Depth {depth})...", fg='#1E3A8A')
        self.root.update_idletasks()

        board_copy = self.board.copy()

        def worker():
            res = ai.best_move(board_copy, depth, use_alphabeta=use_ab, heuristic=heur)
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
            self.last_move_squares = _touched_squares(self.ai_result)
            self.legal_moves = generate_moves(self.board)
            if self.ai_result[0] == 'place':
                self.update_stack_viewer((self.ai_result[1], self.ai_result[2]))
        self.check_end_of_game()
        self.redraw()


def launch_gui(initial_tps: str | None = None):
    root = tk.Tk()
    TakGUI(root, initial_tps=initial_tps)
    root.mainloop()


if __name__ == "__main__":
    tps_arg = None
    if len(sys.argv) >= 3 and sys.argv[1] == "--tps":
        tps_arg = sys.argv[2]
    launch_gui(initial_tps=tps_arg)
