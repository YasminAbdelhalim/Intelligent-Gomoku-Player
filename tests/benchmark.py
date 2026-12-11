"""Compare Minimax, alpha-beta, and both evaluators on fixed positions."""
from pathlib import Path
import sys

# Keep `python tests/benchmark.py` importable from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gomoku.model import Board, BLACK, WHITE
from gomoku.evaluation import HEURISTIC_OPTIONS
from gomoku.search import MinimaxAI


def fixture():
    board = Board(9)
    for move in [(4,4,BLACK),(4,5,WHITE),(5,4,BLACK),(3,4,WHITE),(5,5,BLACK),(3,5,WHITE)]:
        board.place(*move)
    return board


def tactical_win_fixture():
    board = Board(9)
    for col in range(4):
        board.place(4, col, WHITE)
    return board, WHITE


def tactical_block_fixture():
    board = Board(9)
    for col in range(4):
        board.place(4, col, BLACK)
    return board, WHITE


def has_immediate_win(board, player):
    for row, col in board.candidate_moves():
        board.place(row, col, player)
        won = board.is_win_at(row, col, player)
        board.remove(row, col)
        if won:
            return True
    return False


def main():
    print("position,algorithm,heuristic,move,score,nodes,leaves,cutoffs,seconds,quality")
    positions = [
        ("immediate-win", *tactical_win_fixture(), 2, 8),
        ("forced-block", *tactical_block_fixture(), 2, 8),
        ("midgame", fixture(), BLACK, 3, 7),
    ]
    for position_name, board, player, depth, limit in positions:
        for algorithm in ("Minimax", "Alpha-Beta"):
            for heuristic in HEURISTIC_OPTIONS:
                ai = MinimaxAI(depth=depth, candidate_limit=limit,
                               alpha_beta=(algorithm == "Alpha-Beta"),
                               heuristic=heuristic)
                move = ai.choose_move(board.clone(), player)
                quality = "n/a"
                if position_name == "immediate-win":
                    board.place(move[0], move[1], player)
                    quality = "pass" if board.is_win_at(move[0], move[1], player) else "fail"
                    board.remove(*move)
                elif position_name == "forced-block":
                    board.place(move[0], move[1], player)
                    quality = "pass" if not has_immediate_win(board, 3 - player) else "fail"
                    board.remove(*move)
                stats = ai.stats
                print(f"{position_name},{algorithm},{heuristic},{move},{stats.best_score},"
                      f"{stats.nodes},{stats.leaves},{stats.cutoffs},"
                      f"{stats.elapsed_seconds:.6f},{quality}")


if __name__ == "__main__":
    main()
