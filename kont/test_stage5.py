# Stage 5 tests: call/cc. Run from the repo root: uv run pytest -k stage5
import pytest

from interp import run

# As in stage 4, `("let", "_", e, body)` means "evaluate e, then body".


def COUNTER(start):
    """A generator yielding start, start + 1, start + 2, ... forever (stage 4)."""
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


def REENTER(n):
    """Jump back into a let n times. The counter generator is the only state
    that survives a jump, so it tells how many times the let ran."""
    return (
        "let",
        "g",
        COUNTER(1),
        (
            "let",
            "again",
            ("call/cc", ("fn", ["k"], "k")),
            (
                "let",
                "i",
                ("next", "g"),
                # Pass the continuation to itself, so `again` is bound to it again.
                ("if", ("<", "i", n), ("call", "again", "again"), "i"),
            ),
        ),
    )


def DEEP_ESCAPE(n):
    """Recurse n levels deep (not a tail call: `1 + ...` waits at every level),
    then jump out with the continuation captured before the recursion."""
    return (
        "call/cc",
        (
            "fn",
            ["out"],
            (
                "letrec",
                "down",
                (
                    "fn",
                    ["n"],
                    (
                        "if",
                        ("<", "n", 1),
                        ("call", "out", 42),
                        ("+", 1, ("call", "down", ("-", "n", 1))),
                    ),
                ),
                ("call", "down", n),
            ),
        ),
    )


STAGE5 = [
    # If the function returns normally, its value is the call/cc's value.
    ("no jump: the function's value", ("+", 1, ("call/cc", ("fn", ["k"], 5))), 6),
    # Calling k abandons the pending `10 + ...`: the call/cc's value is 5.
    (
        "calling k abandons the rest",
        ("+", 1, ("call/cc", ("fn", ["k"], ("+", 10, ("call", "k", 5))))),
        6,
    ),
    # Left to right: after the jump, the unbound "nope" must never be evaluated.
    (
        "nothing runs after the jump",
        ("call/cc", ("fn", ["k"], ("+", ("call", "k", 1), "nope"))),
        1,
    ),
    (
        "k can be passed to another function",
        (
            "let",
            "f",
            ("fn", ["exit"], ("*", 100, ("call", "exit", 7))),
            ("+", 1, ("call/cc", ("fn", ["k"], ("call", "f", "k")))),
        ),
        8,
    ),
    ("escape from 100_000 levels deep", DEEP_ESCAPE(100_000), 42),
    # A continuation is a value: it can be called again after its call/cc has
    # returned. Each call goes back into the let and runs the rest again.
    ("re-enter: jump back into a let", REENTER(3), 3),
    ("re-enter 100_000 times", REENTER(100_000), 100_000),
    # == on continuations compares identity, like functions.
    (
        "a continuation equals itself",
        ("let", "k", ("call/cc", ("fn", ["k"], "k")), ("==", "k", "k")),
        True,
    ),
    # A continuation remembers the try that was active where it was captured.
    # Here k is called inside an inner try, but the raise after the jump goes to
    # the outer try, which was active at the call/cc: 1 + 10.
    (
        "after a jump, raises go to the try active at the capture",
        (
            "try",
            (
                "let",
                "x",
                ("call/cc", ("fn", ["k"], ("try", ("call", "k", 1), "e", 100))),
                ("raise", "x"),
            ),
            "e",
            ("+", "e", 10),
        ),
        11,
    ),
    # call/cc accepts anything call can apply with one argument, so also a
    # continuation. Here the inner call/cc passes c, "10 + [] as the fn's
    # result", to k, so x is first bound to c. The body calls c with 5, which
    # jumps back: the fn returns 10 + 5, and x is bound again, now to 15.
    # This time calling x fails, and the handler returns it.
    (
        "call/cc on a continuation",
        (
            "let",
            "x",
            ("call/cc", ("fn", ["k"], ("+", 10, ("call/cc", "k")))),
            ("try", ("call", "x", 5), "e", "x"),
        ),
        15,
    ),
    # Built-in errors.
    ("built-in error: call/cc on a non-function", ("try", ("call/cc", 5), "e", -1), -1),
    (
        "built-in error: call/cc on a function of 2 parameters",
        ("try", ("call/cc", ("fn", ["a", "b"], 1)), "e", -1),
        -1,
    ),
    (
        "built-in error: calling k with no argument",
        ("try", ("call/cc", ("fn", ["k"], ("call", "k"))), "e", -1),
        -1,
    ),
    (
        "built-in error: calling k with 2 arguments",
        ("try", ("call/cc", ("fn", ["k"], ("call", "k", 1, 2))), "e", -1),
        -1,
    ),
]


@pytest.mark.parametrize("case", STAGE5, ids=lambda case: case[0])
def test_callcc(case):
    _, expr, want = case
    assert run(expr) == want


def test_continuation_value_survives_trampoline():
    """A program's value can be a continuation. The trampoline must hand it back
    rather than mistake it for a step to run. Called later, it finishes its own
    program, whose rest was just "return the value", so run() returns 42."""
    k = run(("call/cc", ("fn", ["k"], "k")))
    assert run(("call", "k", 42), {"k": k}) == 42
