# Kont-H core tests: Kont's core language, unchanged. Run from the repo root:
# uv run pytest kont-h/test_core.py
#
# These are Kont's stage 1-2 and unit tests, and stage 3's built-in errors,
# which are fatal in Kont-H for now: run() raises KontError.
import re
import sys
import tracemalloc

import pytest

import kont_h
from kont_h import run


def FACT(n):
    return (
        "letrec",
        "fact",
        (
            "fn",
            ["n"],
            ("if", ("<", "n", 1), 1, ("*", "n", ("call", "fact", ("-", "n", 1)))),
        ),
        ("call", "fact", n),
    )


def FIB(n):
    return (
        "letrec",
        "fib",
        (
            "fn",
            ["n"],
            (
                "if",
                ("<", "n", 2),
                "n",
                ("+", ("call", "fib", ("-", "n", 1)), ("call", "fib", ("-", "n", 2))),
            ),
        ),
        ("call", "fib", n),
    )


def SUM(n):
    """Non-tail recursion: the pending `n + ...` must be remembered at every level."""
    return (
        "letrec",
        "sum",
        (
            "fn",
            ["n"],
            ("if", ("<", "n", 1), 0, ("+", "n", ("call", "sum", ("-", "n", 1)))),
        ),
        ("call", "sum", n),
    )


def LOOP(n):
    """Tail recursion: the recursive call is the last thing the function does."""
    return (
        "letrec",
        "loop",
        (
            "fn",
            ["n", "acc"],
            (
                "if",
                ("<", "n", 1),
                "acc",
                ("call", "loop", ("-", "n", 1), ("+", "acc", "n")),
            ),
        ),
        ("call", "loop", n, 0),
    )


TWICE = (
    "let",
    "twice",
    ("fn", ["f", "x"], ("call", "f", ("call", "f", "x"))),
    ("let", "inc", ("fn", ["n"], ("+", "n", 1)), ("call", "twice", "inc", 5)),
)

ADDER = (
    "let",
    "make_adder",
    ("fn", ["a"], ("fn", ["b"], ("+", "a", "b"))),
    ("let", "add5", ("call", "make_adder", 5), ("call", "add5", 10)),
)

LEXICAL = (
    "let",
    "x",
    1,
    ("let", "f", ("fn", [], "x"), ("let", "x", 2, ("call", "f"))),
)

LET_NOT_REC = ("let", "x", 1, ("let", "x", ("fn", [], "x"), ("call", "x")))

CORE = [
    ("literal int", 42, 42),
    ("literal bool", True, True),
    ("literal unit", (), ()),
    ("variable", "y", 7),  # env = {"y": 7}
    ("arithmetic", ("-", ("*", 6, 7), ("+", 1, 1)), 40),
    ("comparison", ("==", ("+", 1, 2), 3), True),
    ("== on different types", ("==", 1, True), False),
    ("unit == unit", ("==", (), ()), True),
    ("unit is not 0", ("==", (), 0), False),
    ("if: true branch", ("if", ("<", 1, 2), 10, 20), 10),
    ("if: false branch", ("if", ("<", 2, 1), 10, 20), 20),
    ("if: untaken branch unevaluated", ("if", True, 1, "no_such_var"), 1),
    ("let", ("let", "x", 5, ("+", "x", "y")), 12),
    ("let: shadowing", ("let", "x", 1, ("let", "x", 2, "x")), 2),
    ("let: inner doesn't leak", ("let", "x", 1, ("+", ("let", "x", 2, "x"), "x")), 3),
    ("call: zero args", ("call", ("fn", [], 99)), 99),
    (
        "call: arg order",
        ("call", ("fn", ["a", "b", "c"], ("-", ("-", "a", "b"), "c")), 10, 3, 2),
        5,
    ),
    ("call: unit argument", ("call", ("fn", ["x"], "x"), ()), ()),
    ("higher-order (twice)", TWICE, 7),
    ("closure (make_adder)", ADDER, 15),
    ("lexical scope", LEXICAL, 1),
    ("let: value can't see its own name", LET_NOT_REC, 1),
    ("letrec: fact(10)", FACT(10), 3628800),
    ("letrec: fib(15)", FIB(15), 610),
    # Far deeper than Python's recursion limit (1000).
    ("non-tail recursion: sum(100_000)", SUM(100_000), 5000050000),
    ("tail recursion: loop(100_000)", LOOP(100_000), 5000050000),
]

ENV = {"y": 7}


@pytest.mark.parametrize("case", CORE, ids=lambda case: case[0])
def test_core(case):
    _, expr, want = case
    got = run(expr, dict(ENV))
    # type check: in Python, False == 0
    assert got == want and type(got) is type(want)


@pytest.mark.parametrize(
    "expr, must_mention",
    [
        ("nope", "nope"),
        (
            ("let", "f", ("fn", [], "secret"), ("let", "secret", 2, ("call", "f"))),
            "secret",
        ),
        (
            ("+", ("letrec", "loop_fn", ("fn", [], 1), 0), ("call", "loop_fn")),
            "loop_fn",
        ),
        (("call", 12345), "12345"),
        (("+", 1, ("fn", [], 1)), "+"),
        (("+", True, 1), "+"),
        (("<", (), ()), "<"),
        (("call", ("fn", ["a"], "a"), 1, 2), "argument"),
    ],
    ids=[
        "unbound variable",
        "lexical scope: unbound at definition",
        "letrec: name doesn't leak outside",
        "calling a non-function",
        "operator on a function",
        "bool is not an int",
        "unit is not an int",
        "wrong number of arguments",
    ],
)
def test_builtin_errors_are_fatal(expr, must_mention):
    """Built-in errors raise kont_h.KontError, whose message says what went wrong."""
    with pytest.raises(kont_h.KontError, match=re.escape(must_mention)):
        run(expr)


def max_depth(thunk):
    """Run thunk() and return the deepest Python call stack seen (via a profiler)."""
    depth = best = 0

    def prof(frame, event, arg):
        nonlocal depth, best
        if event == "call":
            depth += 1
            best = max(best, depth)
        elif event == "return":
            depth -= 1

    sys.setprofile(prof)
    try:
        thunk()
    finally:
        sys.setprofile(None)
    return best


def test_python_stack_depth_constant():
    depths = {n: max_depth(lambda n=n: run(SUM(n))) for n in (10, 100, 300)}
    assert len(set(depths.values())) == 1, f"max Python stack depth by n: {depths}"


def peak_memory(expr):
    tracemalloc.start()
    try:
        run(expr)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_proper_tail_calls():
    small, big = peak_memory(LOOP(2_000)), peak_memory(LOOP(20_000))
    assert big < 2 * small + 20_000, (
        f"loop: peak memory {small} bytes for n=2_000 but {big} for n=20_000"
    )


def test_function_value_survives_trampoline():
    inc = run(("fn", ["x"], ("+", "x", 1)))
    assert run(("call", "inc", 41), {"inc": inc}) == 42
