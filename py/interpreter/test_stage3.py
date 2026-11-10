# Stage 3 tests: raise / try. Run from the repo root: uv run pytest -k stage3
import pytest

import interp
from interp import run

# interp.UncaughtError is looked up inside the tests (not imported here), so
# that stages 1-2 still run before you've defined it.


def DOWN(n):
    """Recurse n levels deep (not a tail call: `1 + ...` waits at every level),
    then raise 99 from the bottom."""
    return (
        "letrec",
        "down",
        (
            "fn",
            ["n"],
            (
                "if",
                ("<", "n", 1),
                ("raise", 99),
                ("+", 1, ("call", "down", ("-", "n", 1))),
            ),
        ),
        ("call", "down", n),
    )


STAGE3 = [
    ("try: no raise, body's value", ("try", ("+", 1, 2), "e", 0), 3),
    (
        "try: handler gets the raised value",
        ("try", ("raise", 7), "e", ("+", "e", 1)),
        8,
    ),
    # The pending `1 + ...` is abandoned: the result is the handler's value, 5.
    (
        "raise abandons the rest of the body",
        ("try", ("+", 1, ("raise", 5)), "e", "e"),
        5,
    ),
    # Like Python's `raise f()` where f() raises: the argument's raise wins,
    # and the outer raise never happens.
    (
        "raise inside raise's argument",
        ("try", ("raise", ("raise", 1)), "e", ("+", "e", 10)),
        11,
    ),
    # Left to right: after the raise, the unbound "nope" must never be evaluated.
    ("nothing runs after a raise", ("try", ("+", ("raise", 1), "nope"), "e", "e"), 1),
    # The handler runs in the env of the try, not of the raise.
    (
        "handler sees the try's env",
        ("let", "x", 1, ("try", ("let", "x", 2, ("raise", 0)), "e", "x")),
        1,
    ),
    (
        "e is bound only in the handler",
        ("try", ("try", ("raise", 1), "e", "e"), "err", ("+", "e", 0)),
        1,
    ),
    (
        "nested: inner handler re-raises to outer",
        (
            "try",
            ("try", ("raise", 1), "e", ("raise", ("+", "e", 10))),
            "e",
            ("*", "e", 2),
        ),
        22,
    ),
    (
        "raise inside a function, caught by the caller",
        (
            "let",
            "f",
            ("fn", ["n"], ("raise", ("*", "n", 10))),
            ("try", ("+", 1, ("call", "f", 4)), "e", "e"),
        ),
        40,
    ),
    # f is CREATED inside the inner try, but CALLED after that try has finished,
    # so its raise goes to the try that is active when it runs: the outer one.
    (
        "the active try catches, not the one where fn was written",
        (
            "let",
            "f",
            ("try", ("fn", [], ("raise", 1)), "e", 0),
            ("try", ("call", "f"), "e", ("+", "e", 100)),
        ),
        101,
    ),
    (
        "raised value can be a function",
        ("call", ("try", ("raise", ("fn", [], 5)), "f", "f")),
        5,
    ),
    # Errors detected by the interpreter itself are language errors too.
    ("built-in error: unbound variable", ("try", "nope", "e", 1), 1),
    ("built-in error: calling a non-function", ("try", ("call", 5), "e", 2), 2),
    ("raise from 100_000 levels deep", ("try", DOWN(100_000), "e", ("+", "e", 1)), 100),
]


@pytest.mark.parametrize("case", STAGE3, ids=lambda case: case[0])
def test_try(case):
    _, expr, want = case
    assert run(expr) == want


UNCAUGHT = [
    ("uncaught raise", ("raise", 42), 42),
    ("uncaught from a function", ("call", ("fn", [], ("+", 1, ("raise", 3)))), 3),
    (
        "handler's own raise goes outward",
        ("try", ("raise", 1), "e", ("raise", ("+", "e", 1))),
        2,
    ),
    ("uncaught from 100_000 levels deep", DOWN(100_000), 99),
]


@pytest.mark.parametrize("case", UNCAUGHT, ids=lambda case: case[0])
def test_uncaught(case):
    """run() turns an error nobody caught into a Python UncaughtError(value)."""
    _, expr, want = case
    with pytest.raises(interp.UncaughtError) as info:
        run(expr)
    assert info.value.value == want


@pytest.mark.parametrize(
    "expr, must_mention",
    [("nope", "nope"), (("call", 12345), "12345")],
    ids=["unbound variable", "calling a non-function"],
)
def test_uncaught_builtin_error_message(expr, must_mention):
    """Uncaught built-in errors become UncaughtError too, and the message says
    what went wrong (the variable's name, the value that isn't a function)."""
    with pytest.raises(interp.UncaughtError, match=must_mention):
        run(expr)
