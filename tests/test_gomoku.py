import unittest
from gomoku.model import Board, BLACK, WHITE
from gomoku.evaluation import HEURISTIC_OPTIONS, evaluate, evaluate_open_threats
from gomoku.search import MinimaxAI, SearchCancelled


class RulesTests(unittest.TestCase):
    def test_horizontal_win_standard(self):
        b = Board(9)
        for c in range(4): b.place(2, c, BLACK)
        b.place(2, 4, BLACK)
        self.assertTrue(b.is_win_at(2, 4, BLACK))

    def test_exact_five_rejects_overline(self):
        b = Board(9, exact_five=True)
        for c in range(6): b.place(2, c, BLACK)
        self.assertFalse(b.is_win_at(2, 2, BLACK))
        self.assertEqual(b.winner(), 0)

    def test_standard_accepts_overline(self):
        b = Board(9)
        for c in range(6): b.place(2, c, BLACK)
        self.assertTrue(b.is_win_at(2, 2, BLACK))

    def test_diagonal_win(self):
        b = Board(9)
        for i in range(5): b.place(i, i, WHITE)
        self.assertEqual(b.winner(), WHITE)

    def test_draw(self):
        # A full, non-winning 5x5 position (the checkerboard would win diagonally).
        b = Board(5, cells=[
            [2, 2, 1, 2, 2], [2, 2, 2, 2, 1], [1, 2, 1, 1, 2],
            [1, 2, 1, 1, 2], [2, 1, 2, 2, 2],
        ], moves_played=25)
        self.assertTrue(b.is_draw())

    def test_ai_takes_immediate_win(self):
        b = Board(9)
        for c in range(4): b.place(4, c, WHITE)
        self.assertEqual(MinimaxAI(1, 8).choose_move(b, WHITE), (4, 4))

    def test_ai_blocks_immediate_loss(self):
        b = Board(9)
        for c in range(4): b.place(4, c, BLACK)
        self.assertEqual(MinimaxAI(1, 8).choose_move(b, WHITE), (4, 4))

    def test_heuristics_are_distinct_and_available_by_name(self):
        b = Board(9)
        for move in [(4, 3, BLACK), (4, 4, BLACK), (4, 5, BLACK), (3, 4, WHITE)]:
            b.place(*move)
        self.assertEqual(HEURISTIC_OPTIONS, ("Window Patterns", "Open Threats"))
        self.assertNotEqual(evaluate(b, BLACK), evaluate_open_threats(b, BLACK))

    def test_both_algorithms_preserve_immediate_win_and_block(self):
        for heuristic in HEURISTIC_OPTIONS:
            winning = Board(9)
            for c in range(4): winning.place(4, c, WHITE)
            blocking = Board(9)
            for c in range(4): blocking.place(4, c, BLACK)
            for alpha_beta in (False, True):
                ai = MinimaxAI(1, 8, alpha_beta, heuristic)
                self.assertEqual(ai.choose_move(winning, WHITE), (4, 4))
                ai = MinimaxAI(1, 8, alpha_beta, heuristic)
                self.assertEqual(ai.choose_move(blocking, WHITE), (4, 4))

    def test_alpha_beta_and_plain_minimax_agree_on_score_and_move(self):
        board = Board(9)
        for move in [(4, 4, BLACK), (4, 5, WHITE), (5, 4, BLACK), (3, 4, WHITE)]:
            board.place(*move)
        for heuristic in HEURISTIC_OPTIONS:
            plain = MinimaxAI(2, 6, False, heuristic)
            pruned = MinimaxAI(2, 6, True, heuristic)
            self.assertEqual(plain.choose_move(board.clone(), BLACK),
                             pruned.choose_move(board.clone(), BLACK))
            self.assertEqual(plain.stats.best_score, pruned.stats.best_score)

    def test_cancelled_search_stops_before_expanding(self):
        from threading import Event
        event = Event()
        event.set()
        with self.assertRaises(SearchCancelled):
            MinimaxAI(2, 6, cancel_event=event).choose_move(Board(9), BLACK)


if __name__ == "__main__":
    unittest.main()
