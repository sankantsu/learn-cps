# 06 — Call a continuation MORE THAN ONCE = backtracking search — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Tests for the exercise — every line should say PASS.
import sys
# sys.setrecursionlimit(1_000_000)

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:44} {detail}")

def is_solution(sol, n):
    return (isinstance(sol, tuple) and len(sol) == n and
            all(0 <= c < n for c in sol) and
            all(sol[i] != sol[j] and abs(sol[i] - sol[j]) != j - i
                for i in range(n) for j in range(i + 1, n)))

def attempt(thunk):
    try:
        return thunk()
    except Exception as e:
        return f"!! {type(e).__name__}: {e}"

def all_solutions(n):
    sols = []
    queens_k(n, sols.append)
    return sols

def first_solution(n):
    calls = []
    first_queens_k(n, lambda s: calls.append(("found", s)), lambda: calls.append(("not_found",)))
    return calls

def count_calls(thunk):
    """How many Python function calls thunk() makes (a measure of search work)."""
    calls = 0
    def prof(frame, event, arg):
        nonlocal calls
        if event == "call":
            calls += 1
    sys.setprofile(prof)
    try:
        thunk()
    finally:
        sys.setprofile(None)
    return calls

print("\n--- exercise tests ---")

# 1-3. queens_k finds exactly the known solutions.
got = attempt(lambda: sorted(all_solutions(4)))
report("queens_k(4): both solutions", got == [(1, 3, 0, 2), (2, 0, 3, 1)], f"{got}")

KNOWN = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 8: 92}
got = {n: attempt(lambda n=n: all_solutions(n)) for n in KNOWN}
counts = {n: len(s) if isinstance(s, list) else s for n, s in got.items()}
report("queens_k(n): solution counts", counts == KNOWN, f"{counts}")

valid = all(isinstance(s, list) and all(is_solution(x, n) for x in s) and len(set(s)) == len(s)
            for n, s in got.items())
report("queens_k(n): all valid, no duplicates", valid)

# 4-5. first_queens_k calls exactly one of its continuations, exactly once.
got = attempt(lambda: first_solution(8))
report("first_queens_k(8): found once, valid",
       isinstance(got, list) and len(got) == 1 and got[0][0] == "found" and is_solution(got[0][1], 8),
       f"{got}")

got = {n: attempt(lambda n=n: first_solution(n)) for n in (2, 3)}
report("first_queens_k(2), (3): not_found once",
       all(g == [("not_found",)] for g in got.values()), f"{got}")

# 6. ...and it really STOPS: far less work than searching everything.
full = count_calls(lambda: attempt(lambda: all_solutions(8)))
first = count_calls(lambda: attempt(lambda: first_solution(8)))
first_ok = attempt(lambda: first_solution(8))
first_ok = isinstance(first_ok, list) and len(first_ok) == 1 and first_ok[0][0] == "found"
report("first_queens_k(8) stops early", first_ok and first * 5 < full,
       f"(function calls: first={first}, full search={full})")
