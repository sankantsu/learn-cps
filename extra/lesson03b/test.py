# 03b — Extra exercise: sum a nested tree, fail fast on bad data — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests — don't edit below. Every line should say PASS.

def check(tree, expect, max_additions=None):
    _module.additions = 0
    calls = []
    sum_tree_k(tree, lambda v: calls.append(("ok", v)), lambda e: calls.append(("fail", e)))
    status = "PASS" if calls == [expect] else "FAIL"
    if status == "PASS" and max_additions is not None and _module.additions > max_additions:
        status = "FAIL"
    print(f"{status}  {tree!r:32} -> {calls}  ({_module.additions} additions)")

check([1, 2, 3],                     ("ok", 6))
check([],                            ("ok", 0))
check([[[]]],                        ("ok", 0))
check([1, [2, [3, 4], 5], [6, 7]],   ("ok", 28))
check(["x"],                         ("fail", "not a number: 'x'"))
check([1, [2, ["x", 4], 5], [6, 7]], ("fail", "not a number: 'x'"), max_additions=0)
check([1, 2, 3, "y", "z"],           ("fail", "not a number: 'y'"), max_additions=0)

# The max_additions=0 tests are the interesting ones: when the bad item is
# found, the pending "add me to the rest" steps must simply never run.
#
# BONUS: make the error report WHERE the bad item is, e.g.
#   "not a number: 'x' at path [1, 1, 0]"   (index at each nesting level)
