# Final exercises (optional): the two hardest ideas, one more time — tests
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
    print(f"{'PASS' if ok else 'FAIL'}  {label:50} {detail}")

def attempt(thunk):
    try:
        return thunk()
    except Exception as e:
        return f"!! {type(e).__name__}: {e}"

import copy

# ---------- Ex A ----------
print("Ex A: replace the first match")
is_even = lambda x: x % 2 == 0
times10 = lambda x: x * 10

A_CASES = [
    ([1, [2, [3, 4]], 5],    [1, [20, [3, 4]], 5]),
    ([1, 3, 5],              None),
    ([],                     None),
    ([[], [[], [3, 4]]],     [[], [[], [3, 40]]]),
    ([[[[6]]], 8],           [[[[60]]], 8]),
    ([1, [3, [5]], 7, 8],    [1, [3, [5]], 7, 80]),
    ([[1, [3]], [[5], 2]],   [[1, [3]], [[5], 20]]),
]

def leaves(tree):
    return [y for x in tree for y in (leaves(x) if isinstance(x, list) else [x])]

def first_match_prefix(tree):
    ls = leaves(tree)
    for i, x in enumerate(ls):
        if is_even(x):
            return ls[:i + 1]
    return ls

def spy_pred(seen):
    return lambda x: (seen.append(x), is_even(x))[1]

# Step A (direct)
for tree, want in A_CASES:
    original = copy.deepcopy(tree)
    seen = []
    got = attempt(lambda: replace_first(tree, spy_pred(seen), times10))
    expect = (True, want) if want is not None else (False, original)
    ok = got == expect and tree == original and seen == first_match_prefix(original)
    report(f"replace_first({original})", ok,
           "" if ok else f"(got {got}, pred saw {seen}, input now {tree})")

# Step B (CPS)
def run_replace_k(tree, pred):
    calls = []
    replace_first_k(tree, pred, times10,
                    lambda t: calls.append(("found", t)),
                    lambda: calls.append(("not_found",)))
    return calls

for tree, want in A_CASES:
    original = copy.deepcopy(tree)
    seen = []
    got = attempt(lambda: run_replace_k(tree, spy_pred(seen)))
    expect = [("found", want)] if want is not None else [("not_found",)]
    ok = got == expect and tree == original and seen == first_match_prefix(original)
    report(f"replace_first_k({original})", ok,
           "" if ok else f"(got {got}, pred saw {seen}, input now {tree})")


# ---------- Ex B ----------
print("\nEx B: all paths, one at a time")

class LoggingGraph(dict):
    """A dict that records every node whose neighbours were looked up."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.log = []
    def __getitem__(self, node):
        self.log.append(node)
        return super().__getitem__(node)
    def get(self, node, default=None):
        self.log.append(node)
        return super().get(node, default)

def take(n, graph, start, goal):
    """Run paths_k, asking for up to n paths. Returns (paths, how it ended)."""
    out = []
    def found(path, retry):
        out.append(path)
        return retry if len(out) < n else "stopped"
    end = trampoline(paths_k(graph, start, goal, found, lambda: "exhausted"))
    return out, end

INF = float("inf")
G_DIAMOND = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
G_CYCLE   = {"a": ["b"], "b": ["a", "c"], "c": ["b", "d"], "d": []}
G_TANGLE  = {1: [2, 3], 2: [3, 4], 3: [2, 4], 4: [1]}
G_NONE    = {"a": ["b"], "b": ["a"], "c": []}

B_CASES = [
    ("diamond", G_DIAMOND, "a", "d", [("a", "b", "d"), ("a", "c", "d")]),
    ("cycle",   G_CYCLE,   "a", "d", [("a", "b", "c", "d")]),
    ("tangle",  G_TANGLE,  1, 4,     [(1, 2, 3, 4), (1, 2, 4), (1, 3, 2, 4), (1, 3, 4)]),
    ("no path", G_NONE,    "a", "c", []),
    ("start is goal", G_TANGLE, 1, 1, [(1,)]),
]

# Step A (generator)
for name, g, s, t, want in B_CASES:
    got = attempt(lambda: list(paths_gen(g, s, t)))
    report(f"paths_gen: {name}", got == want, "" if got == want else f"(got {got})")

# Step B (CPS): all paths, then "exhausted"
for name, g, s, t, want in B_CASES:
    got = attempt(lambda: take(INF, g, s, t))
    report(f"paths_k all: {name}", got == (want, "exhausted"),
           "" if got == (want, "exhausted") else f"(got {got})")

# Stopping early: the caller just doesn't call retry
got = attempt(lambda: take(1, G_TANGLE, 1, 4))
report("paths_k: first only", got == ([(1, 2, 3, 4)], "stopped"), f"(got {got})")
got = attempt(lambda: take(2, G_TANGLE, 1, 4))
report("paths_k: first two", got == ([(1, 2, 3, 4), (1, 2, 4)], "stopped"), f"(got {got})")

# ...and stopping really stops: a 6x6 grid (right/down moves) has 252 paths,
# but finding the first one should only look at ~10 nodes.
def grid(n):
    g = LoggingGraph()
    for r in range(n):
        for c in range(n):
            g[(r, c)] = [(r + dr, c + dc) for dr, dc in ((0, 1), (1, 0))
                         if r + dr < n and c + dc < n]
    return g

g1 = grid(6)
got1 = attempt(lambda: take(1, g1, (0, 0), (5, 5)))
gall = grid(6)
gotall = attempt(lambda: take(INF, gall, (0, 0), (5, 5)))
ok = (isinstance(got1, tuple) and len(got1[0]) == 1 and got1[1] == "stopped" and
      isinstance(gotall, tuple) and len(gotall[0]) == 252 and
      len(g1.log) <= 11 and len(g1.log) * 10 < len(gall.log))
report("paths_k: stopping early does little work", ok,
       f"(nodes looked up: first={len(g1.log)}, all={len(gall.log)})")

# Deep: 3000-node chain. Every node also has a dead end tried FIRST, so the
# search must back out of 3000 dead ends (deep retry chains, too).
N = 3000
deep = {i: [("dead", i), i + 1] for i in range(N - 1)}
deep[N - 1] = []
for i in range(N - 1):
    deep[("dead", i)] = []
got = attempt(lambda: take(INF, deep, 0, N - 1))
ok = isinstance(got, tuple) and got[0] == [tuple(range(N))] and got[1] == "exhausted"
report("paths_k: 3000-node chain with dead ends", ok,
       "" if ok else f"(got {str(got)[:120]})")
