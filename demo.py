import subprocess
import sys
from pathlib import Path

from gomoku.model import Board, BLACK, WHITE
from gomoku.search import MinimaxAI
from gomoku.evaluation import HEURISTIC_OPTIONS


def section(title):
    print(f"\n{'=' * 64}\n{title}\n{'=' * 64}", flush=True)


def show(board, move=None):
    print("\n   " + " ".join(str(c) for c in range(board.size)))
    for r, row in enumerate(board.cells):
        cells = [".XO"[v] for v in row]
        if move and move[0] == r:
            cells[move[1]] = "*"
        print(f"{r:2} " + " ".join(cells))


def make(stones):
    board = Board(9)
    for r, c, p in stones:
        board.place(r, c, p)
    return board


def tactic(title, stones):
    section(title)
    board = make(stones)
    show(board)
    move = MinimaxAI(depth=2, candidate_limit=8).choose_move(board.clone(), WHITE)
    print(f"\nAI (O) chooses {move}, marked with *")
    show(board, move)


def compare():
    section("3) Minimax vs Alpha-Beta, both heuristics (depth 3, 7 moves)")
    board = make([(4, 4, BLACK), (4, 5, WHITE), (5, 4, BLACK),
                  (3, 4, WHITE), (5, 5, BLACK), (3, 5, WHITE)])
    show(board)
    print(f"\n{'Search':12}{'Heuristic':17}{'Move':9}{'Score':8}{'Nodes':7}{'Cutoffs':9}Time(s)")
    for heuristic in HEURISTIC_OPTIONS:
        for name in ("Minimax", "Alpha-Beta"):
            ai = MinimaxAI(3, 7, name == "Alpha-Beta", heuristic)
            move = ai.choose_move(board.clone(), BLACK)
            s = ai.stats
            print(f"{name:12}{heuristic:17}{str(move):9}{s.best_score:<8}"
                  f"{s.nodes:<7}{s.cutoffs:<9}{s.elapsed_seconds:.2f}", flush=True)
    print("\nSame move and score, fewer nodes with Alpha-Beta.")


if __name__ == "__main__":
    print("GOMOKU AI DEMO   (X = Black / human, O = White / AI)")
    tactic("1) The AI takes an immediate win",
           [(4, c, WHITE) for c in range(4)])
    tactic("2) The AI blocks the opponent",
           [(4, c, BLACK) for c in range(4)])
    compare()
    section("4) Automated tests")
    sys.stdout.flush()
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                   cwd=Path(__file__).resolve().parent)