# 01 — Direct style vs. CPS — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests — every line should say PASS.

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:40} {detail}")

def calls_to_k(f, *args):
    """Run f(*args, k) and return the list of values k was called with."""
    calls = []
    try:
        f(*args, calls.append)
    except Exception as e:
        calls.append(f"!! {type(e).__name__}: {e}")
    return calls

def spy(name, op):
    """Replace exercise.<name> by a CPS operation that records its arguments."""
    log = []
    def recorded(a, b, k):
        log.append((a, b))
        k(op(a, b))
    setattr(_module, name, recorded)
    return log

print("\n--- exercise tests ---")

# 1. The values: k is called exactly once, with the right result.
got = calls_to_k(mul_k, 6, 7)
report("mul_k(6, 7)", got == [42], f"(k called with {got})")
for f in ("ex1", "ex2"):
    for args, want in [((2, 3, 4, 5), 45), ((1, 2, 3, 4), 21), ((0, 0, 1, 1), 0)]:
        got = calls_to_k(getattr(_module, f), *args)
        report(f"{f}{args}", got == [want], f"(k called with {got})")

# 2. The order: ex1 adds a + b first, ex2 adds c + d first. Every operation
#    goes through add_k and mul_k (they are replaced by recording versions).
add_k_orig, mul_k_orig = _module.add_k, _module.mul_k
for f, want in [("ex1", [(2, 3), (4, 5)]), ("ex2", [(4, 5), (2, 3)])]:
    adds = spy("add_k", lambda a, b: a + b)
    muls = spy("mul_k", lambda a, b: a * b)
    got = calls_to_k(getattr(_module, f), 2, 3, 4, 5)
    report(f"{f}: additions in order", adds == want, f"(add_k called with {adds})")
    report(f"{f}: one mul_k(5, 9)", muls == [(5, 9)] and got == [45], f"(mul_k called with {muls})")
    _module.add_k, _module.mul_k = add_k_orig, mul_k_orig
