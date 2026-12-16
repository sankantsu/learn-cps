# 07 — call/cc: "give me the rest of the program as a value" — tests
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

def attempt(thunk):
    try:
        return thunk()
    except Exception as e:
        return f"!! {type(e).__name__}: {e}"

print("\n--- exercise tests ---")

cases = [([1, [2, [-3, 4]], -5], -3), ([1, 2, 3], None), ([], None), ([[[-1]]], -1), ([0, [5, [6, -7]]], -7)]
for tree, want in cases:
    got = attempt(lambda: first_negative(tree))
    report(f"first_negative({tree})", got == want, f"(got {got!r})")

for limit, want in [(0, [0]), (3, [0, 1, 2, 3]), (10, list(range(11)))]:
    calls = []
    got = attempt(lambda: (count_up_k(limit, calls.append), calls)[1])
    report(f"count_up_k({limit})", got == [want], f"(got {got})")
