"""Named, independently selectable Gomoku position evaluators."""
from .model import BLACK, WHITE, EMPTY, DIRECTIONS

WIN_SCORE = 10_000_000
PATTERN_WEIGHTS = {5: 1_000_000, 4: 18_000, 3: 900, 2: 45, 1: 3}


def _score_player(board, player: int) -> int:
    score = 0
    n = board.size
    # Evaluate each length-five window. A blocked window cannot become a line.
    for dr, dc in DIRECTIONS:
        for r in range(n):
            for c in range(n):
                er, ec = r + 4 * dr, c + 4 * dc
                if not (0 <= er < n and 0 <= ec < n):
                    continue
                own = opp = 0
                for k in range(5):
                    v = board.cells[r + k * dr][c + k * dc]
                    own += v == player
                    opp += v == (WHITE if player == BLACK else BLACK)
                if opp == 0 and own:
                    score += PATTERN_WEIGHTS[own]
    # Open-ended four/three patterns receive a modest bonus via adjacent pairs.
    for r in range(n):
        for c in range(n):
            if board.cells[r][c] != player:
                continue
            for dr, dc in DIRECTIONS:
                rr, cc = r + dr, c + dc
                if 0 <= rr < n and 0 <= cc < n and board.cells[rr][cc] == player:
                    score += 2
    return score


def evaluate(board, perspective: int) -> int:
    """Window-pattern heuristic used by the original project.

    Each five-cell window scores uncontested stones; opponent potential is
    subtracted with a defensive multiplier. Keep this function as the default
    public API for existing callers.
    """
    winner = board.winner()
    if winner:
        return WIN_SCORE if winner == perspective else -WIN_SCORE
    opponent = WHITE if perspective == BLACK else BLACK
    # Threat awareness: opponent patterns count almost as strongly as our own.
    return _score_player(board, perspective) - int(_score_player(board, opponent) * 1.12)


def _score_open_runs(board, player: int) -> int:
    """Score maximal contiguous runs by length and number of open ends."""
    n = board.size
    weights = {
        1: (1, 2, 4),
        2: (8, 24, 80),
        3: (90, 500, 1_400),
        4: (1_800, 12_000, 45_000),
    }
    score = 0
    for dr, dc in DIRECTIONS:
        for r in range(n):
            for c in range(n):
                if board.cells[r][c] != player:
                    continue
                previous_r, previous_c = r - dr, c - dc
                if (0 <= previous_r < n and 0 <= previous_c < n
                        and board.cells[previous_r][previous_c] == player):
                    continue

                length = 0
                rr, cc = r, c
                while (0 <= rr < n and 0 <= cc < n
                       and board.cells[rr][cc] == player):
                    length += 1
                    rr += dr
                    cc += dc

                if length >= 5:
                    # Terminal wins are handled by evaluate_open_threats.
                    # Exact Five overlines do not count as a winning pattern.
                    continue

                open_ends = 0
                for end_r, end_c in ((r - dr, c - dc), (rr, cc)):
                    if (0 <= end_r < n and 0 <= end_c < n
                            and board.cells[end_r][end_c] == EMPTY):
                        open_ends += 1
                score += weights[length][open_ends]
    return score


def evaluate_open_threats(board, perspective: int) -> int:
    """Open-run heuristic: value contiguous lines by length and open ends.

    Unlike :func:`evaluate`, which sums all uncontested five-cell windows,
    this evaluator scores each maximal contiguous run once and distinguishes
    blocked, one-ended, and two-ended threats. Opponent threats are weighted
    defensively. It is available for independent speed/quality comparisons.
    """
    winner = board.winner()
    if winner:
        return WIN_SCORE if winner == perspective else -WIN_SCORE
    opponent = WHITE if perspective == BLACK else BLACK
    return _score_open_runs(board, perspective) - int(
        _score_open_runs(board, opponent) * 1.15
    )


HEURISTIC_OPTIONS = ("Window Patterns", "Open Threats")
HEURISTICS = {
    "Window Patterns": evaluate,
    "Open Threats": evaluate_open_threats,
}


def get_evaluator(name: str):
    """Return a named evaluator, raising ValueError for unknown names."""
    try:
        return HEURISTICS[name]
    except KeyError as exc:
        raise ValueError(
            f"Unknown heuristic {name!r}; choose one of {', '.join(HEURISTIC_OPTIONS)}"
        ) from exc
