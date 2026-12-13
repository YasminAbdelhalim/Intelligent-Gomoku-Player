"""Tkinter interface for human-versus-AI Gomoku."""
from __future__ import annotations
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from .model import Board, BLACK, WHITE
from .evaluation import HEURISTIC_OPTIONS
from .search import MinimaxAI, SearchCancelled

BG = "#202021"
PANEL = "#000000"
GOLD = "#997C46"


class GomokuApp:
    def __init__(self, root=None):
        self.root = root or tk.Tk()
        self.root.title("Gomoku | Strategic AI")
        self.root.configure(bg=BG)
        self.root.minsize(740, 620)
        self.size_var = tk.StringVar(value="15")
        self.custom_var = tk.StringVar(value="17")
        self.rule_var = tk.StringVar(value="Standard Gomoku")
        self.level_var = tk.StringVar(value="Medium")
        self.algorithm_var = tk.StringVar(value="Alpha-Beta")
        self.heuristic_var = tk.StringVar(value=HEURISTIC_OPTIONS[0])
        self.status_var = tk.StringVar()
        self.board = Board(15)
        self.history = []
        self.human_turn = True
        self.game_over = False
        self.ai_busy = False
        self._search_generation = 0
        self._position_generation = 0
        self._active_ai_cancel = None
        self._comparison_cancel = None
        self._comparison_busy = False
        self.result_text = None
        self._build_ui()
        self._new_game()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG, padx=18, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="GOMOKU", font=("Segoe UI", 21, "bold"), fg="#f3f0e8", bg=BG).pack(side="left")
        tk.Label(header, text="MINIMAX SEARCH", font=("Segoe UI", 9, "bold"), fg=GOLD, bg=BG).pack(side="left", padx=14, pady=(7, 0))
        controls = tk.Frame(self.root, bg=PANEL, padx=12, pady=10)
        controls.pack(fill="x", padx=16)
        self._label(controls, "Board").pack(side="left")
        sizes = ["9", "11", "13", "15", "Custom"]
        self.size_box = ttk.Combobox(controls, textvariable=self.size_var, values=sizes, state="readonly", width=8)
        self.size_box.pack(side="left", padx=(6, 12))
        self.custom_entry = ttk.Entry(controls, textvariable=self.custom_var, width=4)
        self.custom_entry.pack(side="left", padx=(0, 12))
        self.size_box.bind("<<ComboboxSelected>>", self._toggle_custom_size)
        self._toggle_custom_size()
        self._label(controls, "Rules").pack(side="left")
        ttk.Combobox(controls, textvariable=self.rule_var, values=["Standard Gomoku", "Exact Five"], state="readonly", width=15).pack(side="left", padx=(6, 12))
        self._label(controls, "Difficulty").pack(side="left")
        ttk.Combobox(controls, textvariable=self.level_var, values=["Easy", "Medium", "Hard"], state="readonly", width=9).pack(side="left", padx=6)
        self._button(controls, "New Game", self._new_game, accent=True).pack(side="right", padx=3)
        ai_controls = tk.Frame(self.root, bg=PANEL, padx=12, pady=8)
        ai_controls.pack(fill="x", padx=16, pady=(5, 0))
        self._label(ai_controls, "Search").pack(side="left")
        ttk.Combobox(ai_controls, textvariable=self.algorithm_var,
                     values=["Minimax", "Alpha-Beta"], state="readonly", width=12).pack(side="left", padx=(6, 14))
        self._label(ai_controls, "Heuristic").pack(side="left")
        ttk.Combobox(ai_controls, textvariable=self.heuristic_var,
                     values=HEURISTIC_OPTIONS, state="readonly", width=20).pack(side="left", padx=6)
        self.compare_button = self._button(ai_controls, "Compare Options", self._start_comparison)
        self.compare_button.pack(side="right", padx=3)
        actions = tk.Frame(self.root, bg=BG, padx=14, pady=7)
        actions.pack(fill="x")
        self._button(actions, "Undo Turn", self._undo).pack(side="right", padx=3)
        self._button(actions, "Restart", self._new_game).pack(side="right", padx=3)
        self.status = tk.Label(self.root, textvariable=self.status_var, bg=BG, fg="#e9e4d8", font=("Segoe UI", 11, "bold"), anchor="w", padx=20, pady=7)
        self.status.pack(fill="x")
        self.canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=20, pady=(0, 8))
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        self.info_var = tk.StringVar(value="Black moves first  •  Connect five stones to win")
        tk.Label(self.root, textvariable=self.info_var, bg=BG, fg="#98a8ad", font=("Segoe UI", 9), pady=8).pack()

    @staticmethod
    def _label(parent, text):
        return tk.Label(parent, text=text, bg=PANEL, fg="#d6dfe1", font=("Segoe UI", 9))

    @staticmethod
    def _button(parent, text, command, accent=False):
        return tk.Button(parent, text=text, command=command, relief="flat", padx=11, pady=5,
                         bg=GOLD if accent else "#000000", fg="#000000" if accent else "#e7edef",
                         activebackground="#b8975a" if accent else "#3a3a3a",
                         activeforeground="#000000" if accent else "#ffffff",
                         font=("Segoe UI", 9, "bold"), cursor="hand2")

    def _new_game(self):
        try:
            size = int(self.custom_var.get()) if self.size_var.get() == "Custom" else int(self.size_var.get())
            new_board = Board(size, self.rule_var.get() == "Exact Five")
        except (ValueError, TypeError):
            messagebox.showerror("Invalid board size", "Choose a size of at least 5.")
            return
        # Search runs on a snapshot, but invalidate its callback and stop work
        # before replacing the live position or changing board dimensions.
        self._search_generation += 1
        self._position_generation += 1
        if self._active_ai_cancel is not None:
            self._active_ai_cancel.set()
            self._active_ai_cancel = None
        self._cancel_comparison()
        self.compare_button.configure(state="normal")
        self.board = new_board
        self.result_text = None
        self.history = []
        self.human_turn = True
        self.game_over = False
        self.ai_busy = False
        self.info_var.set("Black moves first  •  Connect five stones to win")
        self._draw()
        self._update_status()

    def _toggle_custom_size(self, _event=None):
        if hasattr(self, "custom_entry"):
            self.custom_entry.configure(state="normal" if self.size_var.get() == "Custom" else "disabled")

    def _cancel_comparison(self):
        if self._comparison_cancel is not None:
            self._comparison_cancel.set()
            self._comparison_cancel = None
        self._comparison_busy = False
        if hasattr(self, "compare_button") and not self.game_over:
            self.compare_button.configure(state="normal")

    def _geometry(self):
        n = self.board.size
        margin = max(24, min(38, self.canvas.winfo_width() // 16))
        span = min(self.canvas.winfo_width(), self.canvas.winfo_height()) - 2 * margin
        step = max(1, span / (n - 1))
        ox = (self.canvas.winfo_width() - step * (n - 1)) / 2
        oy = (self.canvas.winfo_height() - step * (n - 1)) / 2
        return ox, oy, step

    def _draw(self):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        self.canvas.delete("all")
        n = self.board.size
        ox, oy, step = self._geometry()
        self.canvas.configure(bg=BG)
        pad = step * 0.8
        end = (n - 1) * step
        self.canvas.create_rectangle(ox - pad, oy - pad, ox + end + pad, oy + end + pad, fill="#c99a5b", outline="")
        for i in range(n):
            x, y = ox + i * step, oy + i * step
            self.canvas.create_line(ox, y, ox + (n - 1) * step, y, fill="#62462d", width=1)
            self.canvas.create_line(x, oy, x, oy + (n - 1) * step, fill="#62462d", width=1)
        radius = max(4, min(15, step * 0.39))
        for r in range(n):
            for c in range(n):
                piece = self.board.cells[r][c]
                if piece:
                    x, y = ox + c * step, oy + r * step
                    fill = "#000000" if piece == BLACK else "#f3eee3"
                    outline = "#000000" if piece == BLACK else "#9f998e"
                    self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=fill, outline=outline, width=1)
        if self.result_text:
            cx, cy = self.canvas.winfo_width() / 2, self.canvas.winfo_height() / 2
            text = self.canvas.create_text(cx, cy, text=self.result_text, fill="#f3f0e8", font=("Segoe UI", 26, "bold"))
            x1, y1, x2, y2 = self.canvas.bbox(text)
            box = self.canvas.create_rectangle(x1 - 24, y1 - 14, x2 + 24, y2 + 14, fill=BG, outline=GOLD, width=3)
            self.canvas.tag_lower(box, text)

    def _click(self, event):
        if self.game_over or self.ai_busy or not self.human_turn:
            return
        ox, oy, step = self._geometry()
        col, row = round((event.x - ox) / step), round((event.y - oy) / step)
        if not (0 <= row < self.board.size and 0 <= col < self.board.size):
            return
        if (event.x - (ox + col*step))**2 + (event.y - (oy + row*step))**2 > (step * 0.48)**2:
            return
        if self.board.cells[row][col] != 0:
            return
        self._play(row, col, BLACK)
        if not self.game_over:
            self.human_turn = False
            self.ai_busy = True
            self.compare_button.configure(state="disabled")
            self._update_status("AI is thinking…")
            snapshot = self.board.clone()
            level = self.level_var.get()
            algorithm = self.algorithm_var.get()
            heuristic = self.heuristic_var.get()
            generation = self._search_generation
            cancel_event = threading.Event()
            self._active_ai_cancel = cancel_event
            threading.Thread(target=self._think,
                             args=(snapshot, level, algorithm, heuristic, generation, cancel_event),
                             daemon=True).start()

    def _think(self, snapshot, level, algorithm, heuristic, generation, cancel_event):
        depth, limit = {"Easy": (1, 6), "Medium": (2, 9), "Hard": (3, 10)}[level]
        engine = MinimaxAI(depth, limit, alpha_beta=(algorithm == "Alpha-Beta"),
                           heuristic=heuristic, cancel_event=cancel_event)
        try:
            move = engine.choose_move(snapshot, WHITE)
        except SearchCancelled:
            return
        self.root.after(0, lambda: self._finish_ai(
            move, engine.stats, generation, algorithm, heuristic))

    def _finish_ai(self, move, stats, generation, algorithm, heuristic):
        if generation != self._search_generation or not self.ai_busy:
            return
        self.ai_busy = False
        self._active_ai_cancel = None
        if move is not None and not self.game_over:
            self._play(*move, WHITE)
        self.info_var.set(
            f"{algorithm} / {heuristic}  •  "
            f"score {stats.best_score:,}  •  {stats.nodes:,} nodes  •  "
            f"{stats.cutoffs:,} cutoffs  •  {stats.elapsed_seconds:.3f}s"
        )
        if not self.game_over:
            self.human_turn = True
            self.compare_button.configure(state="normal")
            self._update_status()
        else:
            self.compare_button.configure(state="disabled")

    def _start_comparison(self):
        if self._comparison_busy or self.ai_busy or self.game_over:
            return
        self._comparison_busy = True
        self.compare_button.configure(state="disabled")
        generation = self._search_generation
        position_generation = self._position_generation
        cancel_event = threading.Event()
        self._comparison_cancel = cancel_event
        snapshot = self.board.clone()
        level = self.level_var.get()
        threading.Thread(target=self._compare_searches,
                         args=(snapshot, level, generation, position_generation, cancel_event),
                         daemon=True).start()

    def _compare_searches(self, snapshot, level, generation, position_generation, cancel_event):
        depth, limit = {"Easy": (1, 6), "Medium": (2, 9), "Hard": (3, 10)}[level]
        results = []
        try:
            for algorithm in ("Minimax", "Alpha-Beta"):
                for heuristic in HEURISTIC_OPTIONS:
                    if cancel_event.is_set():
                        return
                    engine = MinimaxAI(depth, limit, alpha_beta=(algorithm == "Alpha-Beta"),
                                       heuristic=heuristic, cancel_event=cancel_event)
                    move = engine.choose_move(snapshot.clone(), BLACK)
                    results.append((algorithm, heuristic, move, engine.stats))
        except SearchCancelled:
            return
        self.root.after(0, lambda: self._finish_comparison(
            results, generation, position_generation, cancel_event))

    def _finish_comparison(self, results, generation, position_generation, cancel_event):
        if (generation != self._search_generation
                or position_generation != self._position_generation
                or cancel_event.is_set()):
            return
        self._comparison_busy = False
        self._comparison_cancel = None
        self.compare_button.configure(state="normal")
        self._show_comparison(results)

    def _show_comparison(self, results):
        window = tk.Toplevel(self.root)
        window.title("Search and heuristic comparison")
        window.configure(bg=BG)
        window.transient(self.root)
        tk.Label(window,
                 text="Four AI configurations suggest a move for the current player (Black) at the same difficulty. Scores use each heuristic's scale.",
                 bg=BG, fg="#e9e4d8", padx=12, pady=10).pack(anchor="w")
        columns = ("algorithm", "heuristic", "move", "score", "nodes", "leaves", "cutoffs", "seconds")
        table = ttk.Treeview(window, columns=columns, show="headings", height=4)
        labels = ("Search", "Heuristic", "Move", "Score", "Nodes", "Leaves", "Cutoffs", "Seconds")
        widths = (95, 125, 65, 85, 80, 80, 80, 85)
        for column, label, width in zip(columns, labels, widths):
            table.heading(column, text=label)
            table.column(column, width=width, anchor="center")
        for algorithm, heuristic, move, stats in results:
            table.insert("", "end", values=(algorithm, heuristic, move, stats.best_score,
                                              stats.nodes, stats.leaves, stats.cutoffs,
                                              f"{stats.elapsed_seconds:.3f}"))
        table.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def _play(self, row, col, player):
        self._position_generation += 1
        self._cancel_comparison()
        self.board.place(row, col, player)
        self.history.append((row, col, player))
        self._draw()
        if self.board.is_win_at(row, col, player):
            self.game_over = True
            self.compare_button.configure(state="disabled")
            self._update_status("You win!" if player == BLACK else "AI wins!")
            self.result_text = "You win!" if player == BLACK else "AI wins!"
            self._draw()
        elif self.board.is_draw():
            self.game_over = True
            self.compare_button.configure(state="disabled")
            self._update_status("Draw - board is full")
            self.result_text = "Draw - board is full"
            self._draw()

    def _undo(self):
        if self.ai_busy or not self.history:
            return
        self._cancel_comparison()
        # Normally undo a complete human/AI pair. A human win (or a draw
        # completed by Black) has no AI reply, so undo only that final move.
        remove_count = 1 if self.game_over and self.history[-1][2] == BLACK else min(2, len(self.history))
        for _ in range(remove_count):
            r, c, _p = self.history.pop()
            self.board.remove(r, c)
        self.game_over = False
        self.result_text = None
        # Black is next after a whole-turn undo or after removing a winning
        # Black move. Keep the invariant explicit if history is ever extended.
        while len(self.history) % 2:
            r, c, _p = self.history.pop()
            self.board.remove(r, c)
        self._position_generation += 1
        self.human_turn = True
        self.compare_button.configure(state="normal")
        self._draw()
        self._update_status()

    def _update_status(self, override=None):
        if override:
            self.status_var.set(override)
        elif self.game_over:
            return
        else:
            self.status_var.set(f"Your turn  ·  Black  ·  {self.board.size}×{self.board.size}" if self.human_turn else "AI turn  ·  White")

    def run(self):
        self.root.mainloop()
