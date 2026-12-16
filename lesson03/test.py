# 03 — The call stack is just a continuation. Move it to the heap. — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests for the exercise — every line should say PASS.
# Convention: fib(0) = 0, fib(1) = 1, fib(2) = 1, fib(3) = 2, ...

FIBS = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:38} {detail}")

def attempt(thunk):
    """Run thunk(); return ("ok", value) or ("error", ExceptionName)."""
    try:
        return ("ok", thunk())
    except Exception as e:
        return ("error", type(e).__name__)

print("\n--- exercise tests ---")

# 1. Direct version: correct values.
got = [attempt(lambda n=n: fib(n)) for n in range(len(FIBS))]
report("fib(0..15)", got == [("ok", v) for v in FIBS],
       "" if got == [("ok", v) for v in FIBS] else f"got {got[:4]}...")

# 2. Plain CPS: k must be called exactly once, with the right value.
#    Only up to n=10: plain CPS in Python already overflows the default
#    recursion limit (1000) around n=13. Nothing ever returns until the very
#    end, so EVERY call so far is still on the stack. That's what step 5 fixes.
def cps_result(n):
    calls = []
    fib_k(n, calls.append)
    return calls
got = [attempt(lambda n=n: cps_result(n)) for n in range(11)]
want = [("ok", [v]) for v in FIBS[:11]]
report("fib_k(0..10) calls k once", got == want,
       "" if got == want else f"got {got[:4]}...")

# 3. Trampolined CPS: correct values via the trampoline.
got = [attempt(lambda n=n: trampoline(fib_t(n, lambda r: r))) for n in range(len(FIBS))]
want = [("ok", v) for v in FIBS]
report("trampoline(fib_t(0..15))", got == want,
       "" if got == want else f"got {got[:4]}...")

# 4. fib_t must not do the work itself: it should hand back a step (a thunk)
#    for the trampoline to run, not a finished number.
first = attempt(lambda: fib_t(10, lambda r: r))
report("fib_t(10, k) returns a thunk", first[0] == "ok" and callable(first[1]),
       f"(returned {first[1]!r})" if not callable(first[1]) else "")

# 5. Stack safety: the max stack depth while running must NOT grow with n.
#    (A recursion-limit test is too weak here: a half-trampolined version only
#    reaches ~n frames, which fits under any reasonable limit for small n.)
import sys

def max_depth(run):
    """Run run() and return the deepest Python call stack seen (via a profiler)."""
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
        run()
    finally:
        sys.setprofile(None)
    return best

depths = [max_depth(lambda n=n: attempt(lambda: trampoline(fib_t(n, lambda r: r))))
          for n in (5, 10, 20)]
report("fib_t stack depth constant in n", len(set(depths)) == 1,
       f"(max depth for n=5,10,20: {depths})")
naive = [max_depth(lambda n=n: attempt(lambda: cps_result(n))) for n in (5, 10)]
print(f"      (for comparison, plain fib_k max depth for n=5,10: {naive})")
