"""Game rules and board model for Standard and Exact Five Gomoku."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

EMPTY, BLACK, WHITE = 0, 1, 2
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


@dataclass
class Board:
    size: int = 15
    exact_five: bool = False
    cells: Optional[list[list[int]]] = None
    moves_played: int = 0

    def __post_init__(self):
        if self.size < 5:
            raise ValueError("Board size must be at least 5")
        if self.cells is None:
            self.cells = [[EMPTY] * self.size for _ in range(self.size)]

    def clone(self) -> "Board":
        return Board(self.size, self.exact_five, [row[:] for row in self.cells], self.moves_played)

    def place(self, row: int, col: int, player: int) -> None:
        if player not in (BLACK, WHITE) or not (0 <= row < self.size and 0 <= col < self.size):
            raise ValueError("Invalid move")
        if self.cells[row][col] != EMPTY:
            raise ValueError("Intersection is occupied")
        self.cells[row][col] = player
        self.moves_played += 1

    def remove(self, row: int, col: int) -> None:
        if self.cells[row][col] != EMPTY:
            self.cells[row][col] = EMPTY
            self.moves_played -= 1

    def line_length(self, row: int, col: int, player: int, dr: int, dc: int) -> int:
        count = 1
        for sign in (-1, 1):
            r, c = row + sign * dr, col + sign * dc
            while 0 <= r < self.size and 0 <= c < self.size and self.cells[r][c] == player:
                count += 1
                r += sign * dr
                c += sign * dc
        return count

    def is_win_at(self, row: int, col: int, player: int) -> bool:
        for dr, dc in DIRECTIONS:
            length = self.line_length(row, col, player, dr, dc)
            if length == 5 or (length > 5 and not self.exact_five):
                return True
        return False

    def winner(self) -> int:
        for r in range(self.size):
            for c in range(self.size):
                p = self.cells[r][c]
                if p and self.is_win_at(r, c, p):
                    return p
        return EMPTY

    def is_draw(self) -> bool:
        return self.moves_played == self.size * self.size and not self.winner()

    def candidate_moves(self, radius: int = 2) -> list[tuple[int, int]]:
        if self.moves_played == 0:
            mid = self.size // 2
            return [(mid, mid)]
        candidates = set()
        for r in range(self.size):
            for c in range(self.size):
                if self.cells[r][c] == EMPTY:
                    continue
                for dr in range(-radius, radius + 1):
                    for dc in range(-radius, radius + 1):
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < self.size and 0 <= cc < self.size and self.cells[rr][cc] == EMPTY:
                            candidates.add((rr, cc))
        return sorted(candidates, key=lambda m: (abs(m[0] - self.size // 2) + abs(m[1] - self.size // 2), m))
