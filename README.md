# Intelligent Gomoku Player

A complete human-versus-AI **Gomoku (Five-in-a-Row)** desktop game built in Python with Tkinter. The human player controls **Black** (moving first) against a **White** AI agent powered by traditional **Minimax** search, optional **Alpha-Beta Pruning**, tactical move ordering, and two independently selectable heuristic evaluation functions.

---

## Key Features

- **Flexible Board Configurations:** Preset board sizes ($9 \times 9$, $11 \times 11$, $13 \times 13$, $15 \times 15$) as well as custom board dimensions ($n \ge 5$).
- **Dual Rule Variants:**
  - **Standard Gomoku:** Five or more contiguous stones in a line win.
  - **Exact Five:** Only a maximal contiguous run of *exactly* five stones wins (overlines of 6+ are rejected).
- **Selectable Search &amp; Evaluation Engine:**
  - **Search Algorithms:** Traditional Minimax vs. Minimax with Alpha-Beta Pruning.
  - **Heuristic Functions:** **Window Patterns** (uncontested 5-cell window scoring) vs. **Open Threats** (maximal contiguous run scoring by length and open ends).
- **Side-by-Side Configuration Comparison:** Built-in **Compare Options** dialog that evaluates all four `(Algorithm × Heuristic)` combinations on the live board position and reports the chosen move, heuristic score, visited nodes, leaf evaluations, cutoffs, and execution time.
- **Difficulty Levels &amp; Optimization:**
  - **Easy:** Depth 1, top 6 candidates
  - **Medium:** Depth 2, top 9 candidates
  - **Hard:** Depth 3, top 10 candidates
  - **Spatial &amp; Tactical Pruning:** Restricts candidate generation to empty cells within Chebyshev radius 2 of occupied stones and orders moves by immediate wins, forced blocks, and combined tactical potential.
- **Responsive UI &amp; Controls:** Runs AI search on a background worker thread with safe cancellation on restart (`SearchCancelled`), plus turn-aware **Undo**, **Restart**, live status indicators, and win/draw detection.

---

## Project Structure

```text
AI_Project_Final/
├── main.py                     # Application entry point
├── gomoku/
│   ├── __init__.py
│   ├── model.py                # Board representation, Standard/Exact Five rules, candidate generation
│   ├── evaluation.py           # Window Patterns & Open Threats heuristic evaluators
│   ├── search.py               # Minimax & Alpha-Beta search engine, move ordering, SearchStats
│   └── app.py                  # Tkinter GUI, multithreaded search controller, comparison dialog
├── tests/
│   ├── test_gomoku.py          # Unit tests for rules, win/draw detection, heuristics, and search
│   ├── test_app.py             # GUI state, search cancellation, comparison table, and undo tests
│   └── benchmark.py            # Reproducible benchmark across tactical and midgame positions
├── docs/
│   ├── Report.pdf              # Full project documentation, literature review, and results
│   └── Diagrams/               # UML Class, Use Case, Block Diagrams, Flowcharts, and Plots
├── tools/
│   └── build_report.py         # Script to regenerate DOCX/PDF reports from Markdown
└── README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.10+** (verified on Python 3.12 and 3.14).
- No third-party runtime packages are required—the application uses only Python's standard library (`tkinter`, `threading`, `time`, `dataclasses`).

### Running the Game

```bash
python main.py
```

### Running Tests &amp; Benchmarks

Run the automated unit and UI test suite:

```bash
python -m unittest discover -s tests -v
```

Run the paired search and heuristic benchmark:

```bash
python tests/benchmark.py
```

---

## Algorithms &amp; Heuristics Overview

### 1. Search Engine (`gomoku/search.py`)

- **Traditional Minimax:** Alternates between maximizing (`MAX`) and minimizing (`MIN`) nodes up to a configurable depth limit, adjusting terminal win/loss scores by remaining depth to favor faster wins and delay losses.
- **Alpha-Beta Pruning:** Tracks lower (`alpha`) and upper (`beta`) bounds and prunes branches whenever $\alpha \ge \beta$, preserving the exact Minimax decision while drastically reducing search tree size.
- **Tactical Move Ordering:** Prioritizes immediate winning moves (`2 * WIN_SCORE`), mandatory opponent-win blocks (`WIN_SCORE`), and combined offensive/defensive potential before recursion so Alpha-Beta triggers cutoffs earlier.

### 2. Heuristic Evaluators (`gomoku/evaluation.py`)

- **Window Patterns (`evaluate`):** Scans all valid 5-cell windows across horizontal, vertical, and diagonal axes, scoring uncontested stones (`1` to `5`) and subtracting opponent potential with a `1.12x` defensive multiplier.
- **Open Threats (`evaluate_open_threats`):** Scans maximal contiguous stone runs once per run and scores them based on length (`1` to `4`) and number of open ends (`0`, `1`, or `2`), subtracting opponent threats with a `1.15x` defensive multiplier.

---

## Benchmark Summary

Evaluated on fixed $9 \times 9$ positions (`tests/benchmark.py`):


| Position                    | Configuration                | Move     | Nodes Visited | Leaves | Cutoffs | Time (s) |
| :--------------------------- | :---------------------------- | :--------: | :-------------: | :------: | :-------: | :--------: |
| **Immediate Win (Depth 2)** | Minimax / Window Patterns    | `(4, 4)` | 64            | 56     | 0       | 0.176    |
| **Immediate Win (Depth 2)** | Alpha-Beta / Open Threats    | `(4, 4)` | 15            | 11     | 7       | 0.034    |
| **Forced Block (Depth 2)**  | Minimax / Window Patterns    | `(4, 4)` | 72            | 64     | 0       | 0.202    |
| **Forced Block (Depth 2)**  | Alpha-Beta / Open Threats    | `(4, 4)` | 23            | 19     | 6       | 0.035    |
| **Midgame (Depth 3)**       | Minimax / Window Patterns    | `(3, 3)` | 399           | 343    | 0       | 1.746    |
| **Midgame (Depth 3)**       | Alpha-Beta / Window Patterns | `(3, 3)` | 75            | 55     | 12      | 0.562    |
| **Midgame (Depth 3)**       | Minimax / Open Threats       | `(5, 6)` | 399           | 343    | 0       | 0.431    |
| **Midgame (Depth 3)**       | Alpha-Beta / Open Threats    | `(5, 6)` | 75            | 55     | 12      | 0.139    |


- **Node Reduction:** Alpha-Beta pruning reduced visited nodes in the midgame position by **81.2%** (from 399 to 75) while returning the exact same optimal move and score as traditional Minimax.
- **Evaluator Speed:** `Open Threats` ran roughly **4x faster** than `Window Patterns` at Depth 3 (0.139s vs. 0.562s with Alpha-Beta) by evaluating maximal runs once instead of scanning overlapping 5-cell windows.

---

## Team Members &amp; Responsibilities


| Member                | Role &amp; Primary Module                                                                               |
| :--------------------- | :------------------------------------------------------------------------------------------------------- |
| **Manar Mekkawi**     | Game Logic, Board Model, Standard/Exact Five Rules &amp; Candidate Generation (`gomoku/model.py`)       |
| **Hadeer Anwar**      | Traditional Minimax Search &amp; Window Patterns Heuristic (`gomoku/search.py`, `gomoku/evaluation.py`) |
| **Noor Karam allah**  | Alpha-Beta Pruning, Tactical Move Ordering &amp; Search Statistics (`gomoku/search.py`)                 |
| **Mostafa Mohamed**   | Open Threats Heuristic &amp; Evaluator Selection Interface (`gomoku/evaluation.py`)                     |
| **Yasmin Abdelhalim** | Tkinter GUI, Multithreaded Search, Comparison Dialog &amp; Undo/Restart (`gomoku/app.py`, `main.py`)    |
| **Nourhan Sabry**     | Automated Unit/UI Testing, Benchmarking, UML/Flowchart Diagrams &amp; Report (`tests/`, `docs/`)        |


