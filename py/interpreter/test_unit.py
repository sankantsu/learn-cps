# Unit tests (the value, not the testing kind): run from the repo root with
# uv run pytest -k unit
#
# `()` is the unit literal. Like ints and bools, it evaluates to itself: the
# Python value `()`. Unit carries no information; it is what an expression
# returns when it has nothing useful to return.
import re

import pytest

import interp
from interp import run

UNIT = [
    ("unit literal", (), ()),
    ("unit in let", ("let", "u", (), "u"), ()),
    ("unit == unit", ("==", (), ()), True),
    ("unit == unit, via a variable", ("let", "u", (), ("==", "u", ())), True),
    ("unit is not 0", ("==", (), 0), False),
    ("unit is not False", ("==", (), False), False),
    ("0 is not unit", ("==", 0, ()), False),
    ("zero-argument function returning unit", ("call", ("fn", [], ())), ()),
    ("unit as an argument", ("call", ("fn", ["x"], 1), ()), 1),
    ("unit passed through a function", ("call", ("fn", ["x"], "x"), ()), ()),
    # Unit works with the other stages' features like any other value.
    ("raise unit", ("try", ("raise", ()), "e", "e"), ()),
    ("try returns unit", ("try", (), "e", 1), ()),
    ("call/cc: resume with unit", ("call/cc", ("fn", ["k"], ("call", "k", ()))), ()),
]


@pytest.mark.parametrize("case", UNIT, ids=lambda case: case[0])
def test_unit(case):
    _, expr, want = case
    got = run(expr)
    # type check: in Python, () == () but also e.g. False == 0
    assert got == want and type(got) is type(want)


@pytest.mark.parametrize(
    "expr, must_mention",
    [
        (("+", (), 1), "+"),
        (("+", 1, ()), "+"),
        (("<", (), ()), "<"),
        (("call", ()), "()"),
    ],
    ids=["unit + 1", "1 + unit", "unit < unit", "calling unit"],
)
def test_unit_errors(expr, must_mention):
    """Unit is not a number or a function: using it as one is a built-in error,
    not a Python crash."""
    with pytest.raises(interp.UncaughtError, match=re.escape(must_mention)):
        run(expr)


@pytest.mark.parametrize(
    "expr, want",
    [
        (("+", (), 1), 7),
        (("call", ()), 7),
    ],
    ids=["unit + 1", "calling unit"],
)
def test_unit_errors_are_catchable(expr, want):
    assert run(("try", expr, "e", 7)) == want
