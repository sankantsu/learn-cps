# 02c — The recipe: converting direct style to CPS mechanically — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests — every line should say PASS.

def run(label, call, expect, extra_check=None):
    calls = []
    call(calls)
    status = "PASS" if calls == [expect] else "FAIL"
    note = ""
    if status == "PASS" and extra_check:
        ok_, note = extra_check()
        status = "PASS" if ok_ else "FAIL"
    print(f"{status}  {label:40} -> {calls} {note}")

print("Drill 1")
for xs in [[], [7], [1, 2, 3, 4]]:
    run(f"length_k({xs})", lambda c, xs=xs: length_k(xs, c.append), length(xs))

FLATTEN_CASES = [
    ([], []),
    ([1, 2], [1, 2]),
    ([1, [2, [3, 4], 5], [6, 7]], [1, 2, 3, 4, 5, 6, 7]),
    ([[[]], [[1]]], [1]),
]

print("Drill 2A (direct)")
for t, want in FLATTEN_CASES:
    run(f"flatten({t})", lambda c, t=t: c.append(flatten(t)), want)

print("Drill 2B (CPS)")
for t, want in FLATTEN_CASES:
    run(f"flatten_k({t})", lambda c, t=t: flatten_k(t, c.append), want)

def direct_map(t):
    def call(c):
        try:
            c.append(("ok", map_tree(half, t)))
        except ValueError as e:
            c.append(("fail", str(e)))
    return call

print("Drill 3A (direct)")
run("map_tree(half, [])",               direct_map([]),               ("ok", []))
run("map_tree(half, [2, [4, [6]], 8])", direct_map([2, [4, [6]], 8]), ("ok", [1, [2, [3]], 4]))
run("map_tree(half, [2, [3, 4], 6])",   direct_map([2, [3, 4], 6]),   ("fail", "odd: 3"))

print("Drill 3B (CPS)")
def m(t):
    def call(c):
        _module.half_calls = 0
        map_tree_k(half_k, t, lambda v: c.append(("ok", v)), lambda e: c.append(("fail", e)))
    return call
run("map_tree_k(half_k, [])",             m([]),             ("ok", []))
run("map_tree_k(half_k, [2, [4, [6]], 8])", m([2, [4, [6]], 8]), ("ok", [1, [2, [3]], 4]))
run("map_tree_k(half_k, [2, [3, 4], 6])",   m([2, [3, 4], 6]),   ("fail", "odd: 3"),
    extra_check=lambda: (_module.half_calls == 2, f"(half_k called {_module.half_calls}x, expected 2: stop at 3)"))
