# 02 — You already know CPS: callbacks, futures, async/await — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests — every line should say PASS.
import asyncio
import inspect

WANT = ["Ada's post 1: comment 1", "Ada's post 1: comment 2"]

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:44} {detail}")

async def calls_to_k(f, *args, wait=0.6):
    """Run f(*args, k), give it `wait` seconds, return the values k was called with."""
    calls = []
    try:
        f(*args, calls.append)
    except Exception as e:
        return [f"!! {type(e).__name__}: {e}"]
    await asyncio.sleep(wait)
    return calls

async def tests():
    print("\n--- exercise tests ---")

    # 1. fetch_comments_k answers LATER (not before it returns), exactly once.
    calls = []
    try:
        fetch_comments_k("p", calls.append)
    except Exception as e:
        calls.append(f"!! {type(e).__name__}: {e}")
    right_away = list(calls)
    await asyncio.sleep(0.3)
    report("fetch_comments_k: answers later", right_away == [] and calls != [],
           f"(right away: {right_away}, after 0.3 s: {calls})")
    report("fetch_comments_k: k called once", calls == [["p: comment 1", "p: comment 2"]], f"(got {calls})")

    # 2. fetch_comments returns a Future with the same comments.
    try:
        fut = fetch_comments("p")
        got = await asyncio.wait_for(fut, 1) if isinstance(fut, asyncio.Future) else fut
    except Exception as e:
        fut, got = None, f"!! {type(e).__name__}: {e}"
    report("fetch_comments: a Future", isinstance(fut, asyncio.Future) and got == ["p: comment 1", "p: comment 2"],
           f"(got {got!r})")

    # 3-4. Styles 1 and 2 call k exactly once with the first post's comments.
    for f in (first_comments_callbacks, first_comments_futures):
        got = await calls_to_k(f, 1)
        report(f"{f.__name__}(1)", got == [WANT], f"(k called with {got})")

    # 5. Style 3 is a coroutine function that returns them.
    try:
        got = await asyncio.wait_for(first_comments_await(1), 1)
    except Exception as e:
        got = f"!! {type(e).__name__}: {e}"
    report("first_comments_await(1)", inspect.iscoroutinefunction(first_comments_await) and got == WANT,
           f"(returned {got!r})")

asyncio.run(tests())
