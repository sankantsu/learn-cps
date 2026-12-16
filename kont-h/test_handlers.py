# Kont-H milestone 1 tests: handle / perform. Run from the repo root:
# uv run pytest kont-h/test_handlers.py
#
# The examples follow the Koka lessons: ask (resume once), raise (resume zero
# times), flip (resume twice), pure state (resume later), and handler order.
import re

import kont_h
import pytest
from kont_h import run

# --- Helpers that build Kont-H programs ------------------------------------


def SEQ(e, body):
    """`e`, then `body` (there is no sequencing form)."""
    return ("let", "_", e, body)


def GIVE(n, body, op="ask"):
    """Handle `op` (no arguments) by resuming with n."""
    return ("handle", body, ("op", op, [], "k", ("call", "k", n)))


def CATCH(body, e, handler):
    """try/except as a handler: `raise` never resumes."""
    return ("handle", body, ("op", "raise", [e], "_k", handler))


def SUM_ALL(body):
    """Run body for both results of every `flip`; add up all the results."""
    return (
        "handle",
        body,
        ("op", "flip", [], "k", ("+", ("call", "k", True), ("call", "k", False))),
    )


def STATE(init, body):
    """Pure state (Koka lesson 4): the handler's value is a function of the state."""
    return (
        "call",
        (
            "handle",
            body,
            ("return", "x", ("fn", ["s"], "x")),
            ("op", "get", [], "k", ("fn", ["s"], ("call", ("call", "k", "s"), "s"))),
            ("op", "set", ["v"], "k", ("fn", ["s"], ("call", ("call", "k", ()), "v"))),
        ),
        init,
    )


ASK = ("perform", "ask")
FLIP = ("perform", "flip")
GET = ("perform", "get")


def SET(v):
    return ("perform", "set", v)


def RAISE(v):
    return ("perform", "raise", v)


# Return the state, then add one to it.
NEXT = ("let", "n", GET, SEQ(SET(("+", "n", 1)), "n"))


def ASK_LOOP(n):
    """Perform ask n times in a tail-recursive loop and add up the answers."""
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
                ("call", "loop", ("-", "n", 1), ("+", "acc", ASK)),
            ),
        ),
        ("call", "loop", n, 0),
    )


def RAISE_FROM_DEPTH(n):
    """Recurse n levels (not in tail position), then raise from the bottom."""
    return (
        "letrec",
        "down",
        (
            "fn",
            ["n"],
            ("if", ("<", "n", 1), RAISE(99), ("+", 1, ("call", "down", ("-", "n", 1)))),
        ),
        ("call", "down", n),
    )


# --- Cases ---------------------------------------------------------------------

BASICS = [
    ("no perform: the body's value", ("handle", 5, ("op", "ask", [], "k", 0)), 5),
    ("return clause", ("handle", 5, ("return", "x", ("*", "x", 2))), 10),
    ("resume once", GIVE(21, ("perform", "ask")), 21),
    ("resume once: calling twice", GIVE(21, ("+", ASK, ASK)), 42),
    (
        "one argument",
        (
            "handle",
            ("perform", "double", 4),
            ("op", "double", ["a"], "k", ("call", "k", ("*", "a", 2))),
        ),
        8,
    ),
    (
        "two arguments",
        (
            "handle",
            ("perform", "sub", 10, 3),
            ("op", "sub", ["a", "b"], "k", ("call", "k", ("-", "a", "b"))),
        ),
        7,
    ),
    (
        "operation arguments are evaluated",
        (
            "handle",
            ("perform", "id", ("+", 1, 2)),
            ("op", "id", ["a"], "k", ("call", "k", "a")),
        ),
        3,
    ),
    (
        "resume with unit",
        (
            "handle",
            SEQ(("perform", "log", 5), 1),
            ("op", "log", ["v"], "k", ("call", "k", ())),
        ),
        1,
    ),
    (
        "several clauses in one handler",
        (
            "handle",
            ("-", ("perform", "a"), ("perform", "b")),
            ("op", "a", [], "k", ("call", "k", 10)),
            ("op", "b", [], "k", ("call", "k", 3)),
        ),
        7,
    ),
]

RESUME = [
    # zero times: an exception
    (
        "don't resume: abort the body",
        CATCH(("+", 1, RAISE(5)), "e", ("*", "e", 10)),
        50,
    ),
    ("don't resume: the rest never runs", CATCH(SEQ(RAISE(5), "nope"), "e", "e"), 5),
    (
        "don't resume: the return clause is skipped",
        (
            "handle",
            RAISE(5),
            ("return", "x", ("*", "x", 2)),
            ("op", "raise", ["e"], "k", "e"),
        ),
        5,
    ),
    # once, not in tail position: resume returns the HANDLED rest of the body
    (
        "resume returns after the return clause",
        (
            "handle",
            ("+", 1, ASK),
            ("return", "x", ("*", "x", 10)),
            ("op", "ask", [], "k", ("+", ("call", "k", 2), 1)),
        ),
        31,
    ),
    (
        "deep: the handler is still there after resume",
        (
            "handle",
            ("+", ("+", ASK, ASK), ASK),
            ("return", "x", ("*", "x", 100)),
            ("op", "ask", [], "k", ("+", ("call", "k", 1), 1)),
        ),
        303,
    ),
    # twice
    ("resume twice", SUM_ALL(("if", FLIP, 1, 0)), 1),
    (
        "resume twice, two flips",
        SUM_ALL(("+", ("if", FLIP, 10, 20), ("if", FLIP, 1, 2))),
        66,  # 11 + 12 + 21 + 22
    ),
    # later: resume is a value
    (
        "resume after the handle has returned",
        (
            "let",
            "k",
            ("handle", ("+", 1, ("perform", "grab")), ("op", "grab", [], "k", "k")),
            ("call", "k", 41),
        ),
        42,
    ),
    (
        "resume a stored continuation twice",
        (
            "let",
            "k",
            ("handle", ("+", 1, ("perform", "grab")), ("op", "grab", [], "k", "k")),
            ("+", ("call", "k", 1), ("call", "k", 2)),
        ),
        5,
    ),
    (
        "re-enter a continuation from inside its own resumed body",
        (
            "let",
            "k",
            (
                "handle",
                ("+", 100, ("call", ("perform", "grab"), ())),
                ("op", "grab", [], "k", "k"),
            ),
            # outer run: 100 + g(()), where g re-enters k: 100 + 1
            ("call", "k", ("fn", ["u"], ("call", "k", ("fn", ["u"], 1)))),
        ),
        201,
    ),
    ("pure state: get", STATE(41, ("+", GET, 1)), 42),
    ("pure state: set, then get", STATE(0, SEQ(SET(5), ("+", GET, GET))), 10),
    (
        "pure state: counter",
        STATE(1, ("+", ("*", NEXT, 100), ("+", ("*", NEXT, 10), NEXT))),
        123,
    ),
]

SCOPING = [
    ("nearest handler wins", GIVE(2, GIVE(1, ASK)), 1),
    (
        "an unhandled operation goes outward",
        GIVE(2, ("handle", ASK, ("op", "other", [], "k", ("call", "k", 0)))),
        2,
    ),
    (
        "inner handler still active after an outer resume",
        GIVE(1, GIVE(100, ("+", ASK, ("perform", "foo")), op="foo")),
        101,
    ),
    (
        # Two inner handlers for the same op, both re-installed by the ask
        # resume: they must come back in their original order.
        "inner frames come back in order: the innermost still wins",
        (
            "handle",
            (
                "handle",
                (
                    "handle",
                    ("+", ASK, ("perform", "tag")),
                    ("op", "tag", [], "k", ("call", "k", 2)),
                ),
                ("op", "tag", [], "k", ("call", "k", 1)),
            ),
            ("op", "ask", [], "k", ("call", "k", 0)),
        ),
        2,
    ),
    (
        "a clause runs outside its own handler",
        GIVE(10, ("handle", ASK, ("op", "ask", [], "k", ("call", "k", ("+", ASK, 1))))),
        11,
    ),
    (
        "the return clause runs outside its own handler",
        GIVE(
            7,
            (
                "handle",
                1,
                ("return", "x", ASK),
                ("op", "ask", [], "k", ("call", "k", 100)),
            ),
        ),
        7,
    ),
    (
        "clauses see the env of the handle, plus their parameters",
        (
            "let",
            "y",
            1,
            (
                "handle",
                ("let", "y", 2, ASK),
                ("op", "ask", [], "k", ("call", "k", "y")),
            ),
        ),
        1,
    ),
    (
        "the return clause sees the env of the handle",
        (
            "let",
            "y",
            1,
            ("handle", ("let", "y", 2, "y"), ("return", "x", ("+", "x", "y"))),
        ),
        3,
    ),
    (
        "a function performs to the handler active when it is CALLED",
        (
            "let",
            "f",
            GIVE(1, ("fn", [], ASK)),
            GIVE(2, ("call", "f")),
        ),
        2,
    ),
    (
        "operation arguments are evaluated left to right",
        STATE(
            1,
            (
                "handle",
                ("perform", "sub", NEXT, NEXT),
                ("op", "sub", ["a", "b"], "k", ("call", "k", ("-", "a", "b"))),
            ),
        ),
        -1,
    ),
]

# Koka lessons 4 and 6: the same program, two handler orders.
ORDER = [
    (
        "state outside raise: the update survives",
        STATE(0, SEQ(CATCH(SEQ(SET(5), RAISE(0)), "e", 0), GET)),
        5,
    ),
    (
        "raise outside state: the update is lost",
        CATCH(STATE(0, SEQ(SET(5), RAISE(0))), "e", ("+", "e", 1)),
        1,
    ),
    (
        "state outside flip: one state, shared by both branches",
        STATE(0, SUM_ALL(SEQ(FLIP, SEQ(SET(("+", GET, 1)), GET)))),
        3,  # 1 + 2
    ),
    (
        "flip outside state: each branch has its own state",
        SUM_ALL(STATE(0, SEQ(FLIP, SEQ(SET(("+", GET, 1)), GET)))),
        2,  # 1 + 1
    ),
]

DEEP = [
    ("100,000 performs in a loop", GIVE(1, ASK_LOOP(100_000)), 100_000),
    ("raise from 100,000 levels deep", CATCH(RAISE_FROM_DEPTH(100_000), "e", "e"), 99),
]


@pytest.mark.parametrize(
    "case", BASICS + RESUME + SCOPING + ORDER + DEEP, ids=lambda case: case[0]
)
def test_handlers(case):
    _, expr, want = case
    got = run(expr)
    assert got == want and type(got) is type(want)


def test_continuation_value_survives_trampoline():
    """A continuation can be a program's value, like a function (Kont stage 2).
    The trampoline must hand it back rather than mistake it for a step to run,
    and it must still work when passed back in."""
    k = run(("handle", ("+", 1, ("perform", "grab")), ("op", "grab", [], "k", "k")))
    assert run(("call", "k", 41), {"k": k}) == 42


@pytest.mark.parametrize(
    "expr, must_mention",
    [
        (ASK, "ask"),
        (GIVE(1, ("perform", "other")), "other"),
        (("handle", ASK, ("op", "ask", [], "k", ASK)), "ask"),
        (
            ("handle", ("perform", "ask", 1), ("op", "ask", [], "k", ("call", "k", 0))),
            "argument",
        ),
        (("handle", ASK, ("op", "ask", [], "k", ("call", "k"))), "argument"),
        (("handle", ASK, ("op", "ask", [], "k", ("call", "k", 1, 2))), "argument"),
    ],
    ids=[
        "no handler at all",
        "no handler for this operation",
        "a clause's perform doesn't reach its own handler",
        "perform and clause disagree on the arguments",
        "resume with no value",
        "resume with two values",
    ],
)
def test_errors(expr, must_mention):
    with pytest.raises(kont_h.KontError, match=re.escape(must_mention)):
        run(expr)


@pytest.mark.parametrize(
    "expr",
    [
        ("handle",),
        ("handle", 1, ("catch", "x", 1)),
        ("handle", 1, ("op", "ask", "x", "k", 1)),
        ("handle", 1, ("return", "x")),
        ("handle", 1, ("return", 5, "x")),
        ("perform",),
    ],
    ids=[
        "handle without a body",
        "unknown clause kind",
        "parameters must be a list",
        "return without a body",
        "return variable must be a name",
        "perform without an operation",
    ],
)
def test_syntax_errors(expr):
    with pytest.raises(kont_h.KontSyntaxError):
        run(expr)
