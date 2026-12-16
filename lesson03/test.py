# 03 — Continuations ARE control flow: build your own `raise` and early `return` — tests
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
    print(f"{'PASS' if ok else 'FAIL'}  {label:54} {detail}")

def search(tree, targets):
    """Run find_k; return (continuation calls, the numbers pred was called on)."""
    calls, seen = [], []
    def pred(x):
        if isinstance(x, list):     # calling pred on a nested list is allowed: it's no match
            return False
        seen.append(x)
        return x in targets
    try:
        find_k(tree, pred, lambda x: calls.append(("found", x)), lambda: calls.append(("not_found",)))
    except Exception as e:
        calls.append(f"!! {type(e).__name__}: {e}")
    return calls, seen

TREE = [1, [2, [3, 4], 5], [6, 7]]

print("\n--- exercise tests ---")

cases = [
    # tree,                targets,   expected calls,      numbers pred may see
    (TREE,                 {4},       [("found", 4)],      [1, 2, 3, 4]),
    (TREE,                 {3, 4, 5}, [("found", 3)],      [1, 2, 3]),
    (TREE,                 {1},       [("found", 1)],      [1]),
    (TREE,                 {7},       [("found", 7)],      [1, 2, 3, 4, 5, 6, 7]),
    (TREE,                 {-1},      [("not_found",)],    [1, 2, 3, 4, 5, 6, 7]),
    ([],                   {1},       [("not_found",)],    []),
    ([[[]]],               {1},       [("not_found",)],    []),
    ([[], [[8]], 9],       {8, 9},    [("found", 8)],      [8]),
]
for tree, targets, want, may_see in cases:
    calls, seen = search(tree, targets)
    label = f"find_k({tree}, in {sorted(targets)})"
    report(label, calls == want, f"(got {calls})")
    if calls == want:
        report("  ...and pred saw only those numbers", seen == may_see, f"(pred saw {seen})")
