# Recap exercises (optional): one per concept, before the CPS interpreter — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests — every line should say PASS.
import sys

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:46} {detail}")

def attempt(thunk):
    try:
        return thunk()
    except Exception as e:
        return f"!! {type(e).__name__}: {e}"

def max_depth(run_it):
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
        run_it()
    finally:
        sys.setprofile(None)
    return best

def once(call):
    """Run call(k) with a recording k; return the list of values k received."""
    got = []
    call(lambda *v: got.append(v[0] if len(v) == 1 else v))
    return got

# ---- Ex 1
print("Ex 1: tree depth")
TREES = [(7, 0), ((1, 2), 1), (((1, 2), 3), 2), ((1, (2, (3, 4))), 3), ((((1, 2), (3, 4)), 5), 3)]
for t, want in TREES:
    report(f"tree_depth({t})", attempt(lambda: tree_depth(t)) == want,
           f"(got {attempt(lambda: tree_depth(t))})")
for t, want in TREES:
    got = attempt(lambda: once(lambda k: tree_depth_k(t, k)))
    report(f"tree_depth_k({t})", got == [want], f"(got {got})")

# ---- Ex 2
print("Ex 2: get_path_k")
DATA = {"a": {"b": {"c": 42}}, "x": 1}
def path_result(path):
    got = []
    get_path_k(DATA, path, lambda v: got.append(("ok", v)), lambda e: got.append(("fail", e)))
    return got
for path, want in [(["x"], ("ok", 1)), (["a", "b", "c"], ("ok", 42)), ([], ("ok", DATA)),
                   (["a", "q", "c"], ("fail", "missing key: 'q'")), (["nope"], ("fail", "missing key: 'nope'"))]:
    got = attempt(lambda: path_result(path))
    report(f"get_path_k(DATA, {path})", got == [want], f"(got {got})")

# ---- Ex 3
print("Ex 3: trampolined even/odd")
for n, want in [(0, True), (1, False), (10, True), (7, False), (100_001, False), (100_000, True)]:
    got = attempt(lambda: trampoline(is_even_t(n, lambda r: r)))
    report(f"is_even_t({n})", got == want, f"(got {got})")
depths = [max_depth(lambda n=n: attempt(lambda: trampoline(is_even_t(n, lambda r: r)))) for n in (10, 1000)]
report("is_even_t stack depth constant in n",
       len(set(depths)) == 1 and attempt(lambda: trampoline(is_even_t(1000, lambda r: r))) is True,
       f"(max depth for n=10,1000: {depths})")

# ---- Ex 4
print("Ex 4: wait_until")
def producer_consumer():
    ready.clear()
    buffer, log = [], []
    def produce(items, delay):
        if not items:
            return
        def step(d):
            if d > 0:
                return pause(lambda: step(d - 1))
            buffer.append(items[0])
            log.append(f"put {items[0]}")
            pause(lambda: produce(items[1:], delay))
        step(delay)
    def consume(n):
        if n == 0:
            log.append("consumer done")
            return
        def take():
            log.append(f"take {buffer.pop(0)}")
            pause(lambda: consume(n - 1))
        wait_until(lambda: len(buffer) > 0, take)
    consume(3)
    produce([1, 2, 3], 2)
    run()
    return log
got = attempt(producer_consumer)
want = ["put 1", "take 1", "put 2", "take 2", "put 3", "take 3", "consumer done"]
report("consumer waits for producer", got == want, f"(got {got})")
calls = []
got = attempt(lambda: (ready.clear(), wait_until(lambda: True, lambda: calls.append("now")), calls)[2])
report("already true: continues immediately", got == ["now"] and not ready, f"(got {got})")

# ---- Ex 5
print("Ex 5: subset sums")
for xs, target, want in [([1, 2, 3, 4, 5], 5, [(1, 4), (2, 3), (5,)]),
                         ([2, 4, 6], 5, []),
                         ([3, 3, 3], 6, [(3, 3), (3, 3), (3, 3)]),
                         ([1, 2, 3], 0, [()])]:
    got = attempt(lambda: sorted(once(lambda k: subset_sums_k(xs, target, k))))
    report(f"subset_sums_k({xs}, {target})", got == sorted(want), f"(got {got})")

# ---- Ex 6
print("Ex 6: escape from a callback")
for tree, limit, want, max_seen in [([1, [2, [30, 4]], 50], 10, 30, 3),
                                    ([1, 2, 3], 10, None, 3),
                                    ([[[[99]]]], 10, 99, 1),
                                    ([], 0, None, 0)]:
    _visited.clear()
    got = attempt(lambda: first_over(tree, limit))
    report(f"first_over({tree}, {limit})", got == want and len(_visited) <= max_seen,
           f"(got {got}, visited {_visited})")

# ---- Ex 7
print("Ex 7 (bonus): explicit stack")
for t, want in TREES:
    report(f"tree_depth_loop({t})", attempt(lambda: tree_depth_loop(t)) == want,
           f"(got {attempt(lambda: tree_depth_loop(t))})")
deep = 0
for _ in range(100_000):
    deep = (deep, 0)
got = attempt(lambda: tree_depth_loop(deep))
report("tree_depth_loop(100_000 levels deep)", got == 100_000, f"(got {got})")
