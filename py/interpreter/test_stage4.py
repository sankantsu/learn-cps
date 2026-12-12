# Stage 4 tests: generators. Run from the repo root: uv run pytest -k stage4
import pytest

import interp
from interp import run

# The language has no sequencing form, so `("let", "_", e, body)` is used to
# "evaluate e, then body".


def COUNTER(start):
    """A generator yielding start, start + 1, start + 2, ... forever."""
    return (
        "generator",
        (
            "letrec",
            "loop",
            (
                "fn",
                ["i"],
                ("let", "_", ("yield", "i"), ("call", "loop", ("+", "i", 1))),
            ),
            ("call", "loop", start),
        ),
    )


def SUM_NEXT(gen, n):
    """Call ("next", gen) n times and add up the values (a tail-recursive loop)."""
    return (
        "letrec",
        "take",
        (
            "fn",
            ["n", "acc"],
            (
                "if",
                ("<", "n", 1),
                "acc",
                ("call", "take", ("-", "n", 1), ("+", "acc", ("next", gen))),
            ),
        ),
        ("call", "take", n, 0),
    )


STAGE4 = [
    (
        "creating a generator doesn't run its body",
        ("let", "g", ("generator", ("raise", 1)), 5),
        5,
    ),
    # Left to right: the first next gets 1, the second gets 2.
    (
        "next returns the yielded values in order",
        (
            "let",
            "g",
            ("generator", ("let", "_", ("yield", 1), ("let", "_", ("yield", 2), 0))),
            ("+", ("next", "g"), ("*", 10, ("next", "g"))),
        ),
        21,
    ),
    (
        "a yield expression's value is the value it yielded",
        (
            "let",
            "g",
            ("generator", ("yield", ("+", ("yield", 1), 10))),
            ("let", "_", ("next", "g"), ("next", "g")),
        ),
        11,
    ),
    (
        "the body sees the env where the generator was created",
        (
            "let",
            "x",
            1,
            ("let", "g", ("generator", ("yield", "x")), ("let", "x", 2, ("next", "g"))),
        ),
        1,
    ),
    (
        "an infinite generator: take what you need",
        ("let", "g", COUNTER(1), SUM_NEXT("g", 10)),
        55,
    ),
    # a: 0, 1, then b: 100, then a: 2. Each generator keeps its own place.
    (
        "two generators keep separate state",
        (
            "let",
            "a",
            COUNTER(0),
            (
                "let",
                "b",
                COUNTER(100),
                (
                    "let",
                    "a1",
                    ("next", "a"),
                    (
                        "let",
                        "a2",
                        ("next", "a"),
                        (
                            "let",
                            "b1",
                            ("next", "b"),
                            (
                                "+",
                                ("+", "a1", "a2"),
                                ("+", "b1", ("*", ("next", "a"), 1000)),
                            ),
                        ),
                    ),
                ),
            ),
        ),
        2101,
    ),
    # Finishing: when the body returns, next is a built-in error (like Python's
    # StopIteration), and so is every later next. The body's value is ignored.
    (
        "an empty generator: the first next fails",
        ("try", ("next", ("generator", 5)), "e", -1),
        -1,
    ),
    (
        "next after the last yield fails",
        (
            "let",
            "g",
            ("generator", ("yield", 1)),
            ("let", "_", ("next", "g"), ("try", ("next", "g"), "e", -1)),
        ),
        -1,
    ),
    (
        "a finished generator stays finished",
        (
            "let",
            "g",
            ("generator", 0),
            (
                "let",
                "a",
                ("try", ("next", "g"), "e", -1),
                ("try", ("next", "g"), "e", ("+", "a", -1)),
            ),
        ),
        -2,
    ),
    # The end of the body (after the last yield) must not run again on a later
    # next. Advancing another generator makes a re-run visible: h has given 1
    # exactly once, so its next value is 2.
    (
        "a finished generator doesn't run the end of its body again",
        (
            "let",
            "h",
            COUNTER(1),
            (
                "let",
                "g",
                ("generator", ("let", "_", ("yield", 0), ("next", "h"))),
                (
                    "let",
                    "_",
                    ("next", "g"),
                    (
                        "let",
                        "_",
                        ("try", ("next", "g"), "e", 0),
                        ("let", "_", ("try", ("next", "g"), "e", 0), ("next", "h")),
                    ),
                ),
            ),
        ),
        2,
    ),
    # Built-in errors.
    ("built-in error: next on a non-generator", ("try", ("next", 5), "e", -1), -1),
    (
        "built-in error: next on a function",
        ("try", ("next", ("fn", [], 1)), "e", -1),
        -1,
    ),
    ("built-in error: yield outside a generator", ("try", ("yield", 1), "e", -1), -1),
    # yield works like raise: it goes to the generator that is running when it
    # happens, even from inside a function the body calls.
    (
        "yield from a function the body calls",
        (
            "let",
            "twice",
            ("fn", ["x"], ("yield", ("*", "x", 2))),
            (
                "let",
                "g",
                ("generator", ("let", "_", ("call", "twice", 1), ("call", "twice", 2))),
                ("+", ("next", "g"), ("next", "g")),
            ),
        ),
        6,
    ),
    # The function is created inside the body but called after next returned,
    # when no generator is running.
    (
        "a function written in a body, called outside, can't yield",
        (
            "let",
            "g",
            ("generator", ("yield", ("fn", [], ("yield", 1)))),
            ("let", "f", ("next", "g"), ("try", ("call", "f"), "e", -1)),
        ),
        -1,
    ),
    # The outer body calls next on the inner generator: the inner yields go to
    # the outer body, not to the outer next's caller.
    (
        "nested generators",
        (
            "let",
            "inner",
            COUNTER(1),
            (
                "let",
                "outer",
                (
                    "generator",
                    (
                        "let",
                        "_",
                        ("yield", ("*", 10, ("next", "inner"))),
                        ("yield", ("*", 10, ("next", "inner"))),
                    ),
                ),
                ("+", ("next", "outer"), ("next", "outer")),
            ),
        ),
        30,
    ),
    # Raises out of the body go to the try around the next that is running
    # now, not around the first next (which started the body).
    (
        "raise in the body goes to the current next's try",
        (
            "let",
            "g",
            ("generator", ("let", "_", ("yield", 1), ("raise", 5))),
            ("let", "a", ("next", "g"), ("try", ("next", "g"), "e", ("+", "e", "a"))),
        ),
        6,
    ),
    # A try inside the body keeps working across a yield, and its handler's
    # yield goes to the current next.
    (
        "a try in the body spans a yield",
        (
            "let",
            "g",
            (
                "generator",
                (
                    "try",
                    ("let", "_", ("yield", 1), ("raise", 5)),
                    "e",
                    ("yield", ("+", "e", 100)),
                ),
            ),
            ("let", "_", ("next", "g"), ("next", "g")),
        ),
        105,
    ),
    # Like Python: a raise that escapes the body finishes the generator, so a
    # later next fails with the "finished" error. It must not run any part of
    # the body again, which would raise 7 a second time. (== on the built-in
    # error value and 7 is False.)
    (
        "a raise out of the body finishes the generator",
        (
            "let",
            "g",
            ("generator", ("let", "_", ("yield", 1), ("raise", 7))),
            (
                "let",
                "_",
                ("next", "g"),
                (
                    "let",
                    "_",
                    ("try", ("next", "g"), "e", 0),
                    ("try", ("next", "g"), "e", ("==", "e", 7)),
                ),
            ),
        ),
        False,
    ),
    (
        "a body that raises at once isn't run again",
        (
            "let",
            "g",
            ("generator", ("raise", 3)),
            (
                "let",
                "_",
                ("try", ("next", "g"), "e", 0),
                ("try", ("next", "g"), "e", ("==", "e", 3)),
            ),
        ),
        False,
    ),
    # Far more yields than Python's recursion limit: yield and next must go
    # through the trampoline.
    ("100_000 yields", ("let", "g", COUNTER(1), SUM_NEXT("g", 100_000)), 5000050000),
]


@pytest.mark.parametrize("case", STAGE4, ids=lambda case: case[0])
def test_generators(case):
    _, expr, want = case
    assert run(expr) == want


def test_uncaught_raise_from_a_generator():
    with pytest.raises(interp.UncaughtError) as info:
        run(("next", ("generator", ("raise", 3))))
    assert info.value.value == 3


def test_generator_value_survives_trampoline():
    """A program's value can be a generator. The trampoline must hand it back
    rather than mistake it for a step to run, and the body must not have run."""
    g = run(("generator", ("yield", 42)))
    assert run(("next", "g"), {"g": g}) == 42
