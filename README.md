# CPS, hands-on

Learning continuation-passing style by writing code, not by reading theory.

Each lesson lives in its own folder:

| File | What it is |
|---|---|
| `lessonNN/examples.py` | The lesson: explanation and worked examples. Read, run, tweak. |
| `lessonNN/exercise.py` | The exercises, unsolved: you implement these. |
| `lessonNN/solution.py` | My solutions to the exercises, all tests passing. |
| `lessonNN/test.py` | Tests for the exercises (every line should say `PASS`). |

```sh
cd lesson07
python3 examples.py               # the lesson
python3 test.py                   # check exercise.py
python3 test.py --solution        # check solution.py instead

python3 check.py [--solution]     # from the root: a summary for every lesson
```

To do a lesson yourself, edit `exercise.py` and don't look at `solution.py`. Run the
tests as scripts (`python3 test.py`), not with `python -m`: they import `exercise.py`
or `solution.py` from their own folder.

## Lessons

| Folder | Idea |
|------|------|
| `lesson01` | A function takes an extra argument `k` and calls it instead of returning |
| `lesson02` | Callbacks → futures → async/await are all CPS |
| `lesson03` | Two continuations = exceptions; skipping one = early exit |
| `lesson04` | Trampolines; the continuation chain is the call stack |
| `lesson05` | Store a continuation to pause and resume later = coroutines, generators |
| `lesson06` | Call a continuation many times = backtracking search (n-queens) |
| `lesson07` | call/cc: escape continuations and re-entering a saved continuation |
| `lesson08` | Delimited continuations: shift/reset, and the metacontinuation as an explicit stack |

Lesson 02's `solution.py` was written by Claude: my own solution was in the JavaScript
version of the lessons, since removed.

## Extras (`extra/`)

| Folder | What it is |
|------|------|
| `extra/lesson03b`, `extra/lesson03c` | Practice: converting direct style to CPS, step by step |
| `extra/lesson04b` | Watch a trampoline run, one step at a time (examples only) |
| `extra/lesson04c` | Continuations → classes → an explicit stack → a plain loop (examples only) |
| `extra/recap`, `extra/final` | Optional recap exercises covering lessons 01–07 |

## Project: Kont (`kont/`)

Kont, a tiny language with a CPS interpreter in Python, built in stages
after the lessons ([README](kont/README.md)).

## Project: Kont-H (`kont-h/`)

Kont with effect handlers instead of built-in exceptions, generators and call/cc
([README](kont-h/README.md)).

Run the tests of both with `uv run pytest` from the repository root (or `pip install pytest && pytest`).
