"""Traditional Minimax with optional alpha-beta pruning and tactical move ordering."""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter
from threading import Event
from .model import BLACK
from .evaluation import evaluate, get_evaluator, WIN_SCORE


class SearchCancelled(Exception):
    """Raised when a caller invalidates an in-progress search."""


@dataclass
class SearchStats:
    nodes: int = 0
    leaves: int = 0
    cutoffs: int = 0
    elapsed_seconds: float = 0.0
    best_score: int = 0


class MinimaxAI:
    def __init__(self, depth: int = 2, candidate_limit: int = 10,
                 alpha_beta: bool = True, heuristic: str = "Window Patterns",
                 cancel_event: Event | None = None):
        self.depth = depth
        self.candidate_limit = candidate_limit
        self.alpha_beta = alpha_beta
        self.heuristic = heuristic
        self.evaluator = get_evaluator(heuristic)
        self.cancel_event = cancel_event
        self.stats = SearchStats()
        self._maximizing_player = BLACK

    def _check_cancelled(self):
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise SearchCancelled

    def choose_move(self, board, player: int):
        start = perf_counter()
        self.stats = SearchStats()
        self._maximizing_player = player
        self._check_cancelled()
        moves = self._ordered_moves(board, player)
        if not moves:
            return None
        best_move, best_score = moves[0], -float("inf")
        alpha, beta = -float("inf"), float("inf")
        for move in moves:
            self._check_cancelled()
            r, c = move
            board.place(r, c, player)
            try:
                score = self._search(board, 3 - player, self.depth - 1, alpha, beta)
            finally:
                board.remove(r, c)
            if score > best_score:
                best_move, best_score = move, score
            alpha = max(alpha, score)
            if self.alpha_beta and alpha >= beta:
                self.stats.cutoffs += 1
                break
        self.stats.best_score = int(best_score)
        self.stats.elapsed_seconds = perf_counter() - start
        return best_move

    def _ordered_moves(self, board, player: int):
        candidates = board.candidate_moves()
        opponent = 3 - player
        scored = []
        for r, c in candidates:
            self._check_cancelled()
            board.place(r, c, player)
            own_win = board.is_win_at(r, c, player)
            own_score = self.evaluator(board, player)
            board.remove(r, c)
            board.place(r, c, opponent)
            block_win = board.is_win_at(r, c, opponent)
            opp_score = self.evaluator(board, opponent)
            board.remove(r, c)
            # Immediate win, mandatory block, then combined tactical potential.
            tactical = (WIN_SCORE * 2 if own_win else 0) + (WIN_SCORE if block_win else 0)
            scored.append((tactical + own_score + int(opp_score * 0.9), r, c))
        scored.sort(reverse=True)
        return [(r, c) for _, r, c in scored[:self.candidate_limit]]

    def _search(self, board, player: int, depth: int, alpha: float, beta: float) -> int:
        self._check_cancelled()
        self.stats.nodes += 1
        winner = board.winner()
        if winner:
            self.stats.leaves += 1
            if winner == self._maximizing_player:
                return WIN_SCORE + depth
            return -WIN_SCORE - depth
        if depth <= 0 or board.is_draw():
            self.stats.leaves += 1
            return self.evaluator(board, self._maximizing_player)
        moves = self._ordered_moves(board, player)
        if not moves:
            self.stats.leaves += 1
            return self.evaluator(board, self._maximizing_player)

        if player == self._maximizing_player:
            value = -float("inf")
            for r, c in moves:
                self._check_cancelled()
                board.place(r, c, player)
                try:
                    score = self._search(board, 3 - player, depth - 1, alpha, beta)
                finally:
                    board.remove(r, c)
                value = max(value, score)
                alpha = max(alpha, value)
                if self.alpha_beta and alpha >= beta:
                    self.stats.cutoffs += 1
                    break
            return int(value)

        value = float("inf")
        for r, c in moves:
            self._check_cancelled()
            board.place(r, c, player)
            try:
                score = self._search(board, 3 - player, depth - 1, alpha, beta)
            finally:
                board.remove(r, c)
            value = min(value, score)
            beta = min(beta, value)
            if self.alpha_beta and alpha >= beta:
                self.stats.cutoffs += 1
                break
        return int(value)
