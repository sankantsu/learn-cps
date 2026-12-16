# 07 — Delimited continuations: capture only PART of the rest of the program — tests
# Run: python3 test.py              tests exercise.py
#      python3 test.py --solution   tests solution.py
import importlib
import sys

# Use every name from exercise.py (or solution.py) as if it were defined here.
_module = importlib.import_module("solution" if "--solution" in sys.argv[1:] else "exercise")
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})

# ---------------------------------------------------------------------------
# Test programs. They call reset_k and shift_k by name, so the Exercise 3
# tests can swap in reset_f and shift_f.

def ex22(k, mk):
    # 1 + reset(10 + shift(c -> c(c(1))))
    return reset_k(
        lambda k1, mk1: shift_k(
            lambda c, k2, mk2: c(1, lambda a, mk3: c(a, k2, mk3), mk2),   # c(c(1))
            lambda v, mk4: add(10, v, k1, mk4),                          # 10 + □
            mk1),
        lambda r, mk5: add(1, r, k, mk5),                                # 1 + □
        mk)

def no_shift(k, mk):
    # reset(1 + 2) + 10
    return reset_k(lambda k1, mk1: add(1, 2, k1, mk1),
                   lambda r, mk2: add(r, 10, k, mk2), mk)

def abort(k, mk):
    # 1 + reset(10 + shift(c -> 5))
    return reset_k(
        lambda k1, mk1: shift_k(lambda c, k2, mk2: (lambda: k2(5, mk2)),
                                lambda v, mk3: add(10, v, k1, mk3), mk1),
        lambda r, mk4: add(1, r, k, mk4), mk)

def multi_shot(k, mk):
    # reset([shift(c -> c(1) ++ c(2))])     c(x) = [x]
    return reset_k(
        lambda k1, mk1: shift_k(
            lambda c, k2, mk2: c(1, lambda xs, mk3: c(2, lambda ys, mk4: (lambda: k2(xs + ys, mk4)), mk3), mk2),
            lambda v, mk5: (lambda: k1([v], mk5)), mk1),
        k, mk)

def nested(k, mk):
    # reset(1 + reset(10 + shift(c -> c(c(100)))))   the shift only reaches the inner reset
    return reset_k(
        lambda k1, mk1: reset_k(
            lambda k2, mk2: shift_k(
                lambda c, k3, mk3: c(100, lambda a, mk4: c(a, k3, mk4), mk3),
                lambda v, mk5: add(10, v, k2, mk5), mk2),
            lambda r, mk6: add(1, r, k1, mk6), mk1),
        k, mk)

def shift_inside(k, mk):
    # reset(1000 + reset(1 + shift(c1 -> 10 + shift(c2 -> 100))))
    # shift: the inner shift still sees the inner reset: it aborts "10 + □" -> 1000 + 100
    # (with shift0 it would see the OUTER reset and abort "1000 + 10 + □" -> 100)
    return reset_k(
        lambda k1, mk1: reset_k(
            lambda k2, mk2: shift_k(
                lambda c1, k3, mk3: shift_k(lambda c2, k4, mk4: (lambda: k4(100, mk4)),
                                            lambda v, mk5: add(10, v, k3, mk5), mk3),
                lambda v, mk6: add(1, v, k2, mk6), mk2),
            lambda r, mk7: add(1000, r, k1, mk7), mk1),
        k, mk)

def captured_twice_later(k, mk):
    # let c = reset(10 + shift(c -> c)) in c(1) * 100 + c(2)     c(x) = 10 + x
    def body(k1, mk1):
        return shift_k(lambda c, k2, mk2: (lambda: k2(("cont", c), mk2)),
                       lambda v, mk3: add(10, v, k1, mk3), mk1)
    def after(pair, mk2):
        _, c = pair
        return c(1, lambda a, mk3: c(2, lambda b, mk4: (lambda: k(a * 100 + b, mk4)), mk3), mk2)
    return reset_k(body, after, mk)

def count_shifts(n, k, mk):
    # shift(c -> c(1)) + shift(c -> c(1)) + ... + 0     (n shifts)
    if n == 0:
        return lambda: k(0, mk)
    return shift_k(lambda c, k2, mk2: c(1, k2, mk2),
                   lambda one, mk1: count_shifts(n - 1, lambda r, mk3: add(one, r, k, mk3), mk1),
                   mk)

def deep_count(n):
    return lambda k, mk: reset_k(lambda k1, mk1: count_shifts(n, k1, mk1), k, mk)

def deep_abort_body(n, k, mk):
    # 1 + (1 + (1 + ... shift(c -> 7)))    (n additions waiting, all thrown away)
    if n == 0:
        return shift_k(lambda c, k2, mk2: (lambda: k2(7, mk2)), k, mk)
    return lambda: deep_abort_body(n - 1, lambda v, mk1: add(1, v, k, mk1), mk)

def deep_abort(n):
    return lambda k, mk: reset_k(lambda k1, mk1: deep_abort_body(n, k1, mk1), k, mk)

PROGRAMS = [
    ("1 + reset(10 + shift(c -> c(c(1))))", ex22, 22),
    ("reset(1 + 2) + 10 (no shift)", no_shift, 13),
    ("abort: 1 + reset(10 + shift(c -> 5))", abort, 6),
    ("multi-shot: c(1) ++ c(2)", multi_shot, [1, 2]),
    ("nested resets", nested, 121),
    ("shift body stays inside its reset", shift_inside, 1100),
    ("c used twice after its reset ended", captured_twice_later, 1112),
    ("100,000 shifts, each resumed", deep_count(100_000), 100_000),
    ("abort from 100,000 deep", deep_abort(100_000), 7),
]


# ---------------------------------------------------------------------------
# Tests — every line should say PASS.

def report(label, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {label:42} {detail}")

def attempt(thunk):
    try:
        return thunk()
    except Exception as e:
        return f"!! {type(e).__name__}: {e}"

print("\n--- exercise 1 tests ---")
for label, prog, want in PROGRAMS:
    got = attempt(lambda: run(prog))
    report(label, got == want, f"(got {got!r})")

got = attempt(lambda: reentry_program([]))
report("re-entry: c(f) where f() = c(g)", got == 201, f"(got {got!r})")

print("\n--- exercise 2 tests ---")
for label, predicted, program in [
        ("PREDICT_22", PREDICT_22, lambda log: run(ex22_probed(log))),
        ("PREDICT_REENTRY", PREDICT_REENTRY, reentry_program)]:
    log = []
    result = attempt(lambda: program(log))
    if isinstance(result, str) and result.startswith("!!"):
        report(label, False, f"(exercise 1 first: {result})")
    elif predicted is None:
        report(label, False, "(fill in your prediction)")
    else:
        report(label, predicted == log, "" if predicted == log else f"(probes recorded {log})")

print("\n--- exercise 3 tests (optional) ---")

def run_function_form(prog):
    global reset_k, shift_k
    saved = reset_k, shift_k
    reset_k, shift_k = reset_f, shift_f
    try:
        return run(prog, lambda v: v)
    finally:
        reset_k, shift_k = saved

if attempt(lambda: reset_f(lambda k, m: k(0, m), lambda v, m: v, lambda v: v)) == \
        "!! NotImplementedError: ":
    print("SKIP  (reset_f / shift_f not written)")
else:
    for label, prog, want in PROGRAMS:
        got = attempt(lambda: run_function_form(prog))
        report(label, got == want, f"(got {got!r})")
