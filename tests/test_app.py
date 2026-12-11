import threading
import unittest
import tkinter as tk
from tkinter import ttk

from gomoku.app import GomokuApp
from gomoku.model import BLACK, WHITE
from gomoku.search import SearchStats


class GomokuAppStateTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display is unavailable: {exc}")
        self.app = GomokuApp(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        if hasattr(self, "root"):
            try:
                self.root.destroy()
            except tk.TclError:
                pass

    def test_new_game_invalidates_active_search_before_board_resize(self):
        old_generation = self.app._search_generation
        cancel_event = threading.Event()
        self.app._active_ai_cancel = cancel_event
        self.app.ai_busy = True
        self.app.size_var.set("9")

        self.app._new_game()
        self.app._finish_ai((14, 14), SearchStats(), old_generation,
                            "Alpha-Beta", "Window Patterns")

        self.assertTrue(cancel_event.is_set())
        self.assertGreater(self.app._search_generation, old_generation)
        self.assertEqual(self.app.board.size, 9)
        self.assertEqual(self.app.history, [])
        self.assertEqual(self.app.board.moves_played, 0)
        self.assertFalse(self.app.ai_busy)

    def test_app_exposes_search_options_and_comparison_table(self):
        self.app.algorithm_var.set("Minimax")
        self.app.heuristic_var.set("Open Threats")
        self.assertEqual(self.app.algorithm_var.get(), "Minimax")
        self.assertEqual(self.app.heuristic_var.get(), "Open Threats")

        self.app._show_comparison([
            ("Minimax", "Window Patterns", (4, 4), SearchStats(nodes=12, best_score=37)),
            ("Alpha-Beta", "Open Threats", (4, 4), SearchStats(nodes=7, best_score=22)),
        ])
        self.root.update_idletasks()
        comparison = next(child for child in self.root.winfo_children()
                          if isinstance(child, tk.Toplevel))
        table = next(child for child in comparison.winfo_children()
                     if isinstance(child, ttk.Treeview))
        self.assertEqual(len(table.get_children()), 2)

    def test_undo_after_human_win_removes_only_winning_black_move(self):
        moves = [
            (4, 0, BLACK), (0, 0, WHITE), (4, 1, BLACK), (0, 1, WHITE),
            (4, 2, BLACK), (0, 2, WHITE), (4, 3, BLACK), (0, 3, WHITE),
            (4, 4, BLACK),
        ]
        for row, col, player in moves:
            self.app.board.place(row, col, player)
        self.app.history = moves[:]
        self.app.game_over = True
        self.app.human_turn = False

        self.app._undo()

        self.assertFalse(self.app.game_over)
        self.assertTrue(self.app.human_turn)
        self.assertEqual(len(self.app.history), 8)
        self.assertEqual(self.app.history[-1][2], WHITE)
        self.assertEqual(self.app.board.cells[4][4], 0)
        self.assertEqual(self.app.board.moves_played, 8)

    def test_undo_after_ai_win_removes_the_winning_turn_pair(self):
        moves = [
            (0, 0, BLACK), (4, 0, WHITE), (0, 2, BLACK), (4, 1, WHITE),
            (0, 4, BLACK), (4, 2, WHITE), (1, 1, BLACK), (4, 3, WHITE),
            (1, 3, BLACK), (4, 4, WHITE),
        ]
        for row, col, player in moves:
            self.app.board.place(row, col, player)
        self.app.history = moves[:]
        self.app.game_over = True
        self.app.human_turn = False

        self.app._undo()

        self.assertFalse(self.app.game_over)
        self.assertTrue(self.app.human_turn)
        self.assertEqual(len(self.app.history), 8)
        self.assertEqual(self.app.history[-1][2], WHITE)
        self.assertEqual(self.app.board.cells[4][4], 0)
        self.assertEqual(self.app.board.moves_played, 8)


if __name__ == "__main__":
    unittest.main()
