# 08 — Delimited continuations: capture only PART of the rest of the program
# Run: python3 08_delimited.py
#
# In lesson 07, call/cc gave us k = "the rest of the WHOLE program". Calling
# k(v) never comes back: it abandons what's running and goes to the end.
#
# A DELIMITED continuation is only a piece of the rest of the program: from
# the capture point up to a marker. When the piece is finished, it RETURNS a
# value to whoever called it, like an ordinary function. Two operators:
#
#   reset(e)        put a marker (a "delimiter") around e
#   shift(c -> e)   inside a reset: c = "the rest of the program from here up
#                   to the nearest reset". Run e instead; e's value becomes
#                   the value of the whole reset.
#
#   1 + reset(10 + shift(c -> c(c(1))))
#       c is "10 + □", stopping at the reset, so c(x) = 10 + x
#       c(c(1)) = c(11) = 21; the reset gives 21; the answer is 1 + 21 = 22
#
# The question of this lesson: how do we make a continuation stop at the
# marker and come back? The answer is a second stack of continuations, the
# METACONTINUATION.
#
#   Part 1: call/cc can't do it
#   Part 2: shift/reset that cheats by using the Python stack
#   Part 3: the metacontinuation as an explicit stack (exercises)


# ======================= Part 1: call/cc can't do it =======================
# Lesson 07's call/cc, as a reminder:

def call_cc_k(f_k, k):
    escape = lambda v, _ignored_k: k(v)
    return f_k(escape, k)

def add_k(a, b, k): return k(a + b)

# Let's try to compute 10 + callcc(c -> c(c(1))), hoping for 21:

def try_21(k):
    return call_cc_k(lambda c, k1: c(1, lambda a: c(a, k1)),     # c(c(1))
                     lambda v: add_k(10, v, k))                 # 10 + □

print("--- part 1: call/cc ---")
print("  10 + callcc(c -> c(c(1))) =", try_21(lambda v: v), "(we wanted 21)")

# We get 11. c(1) jumps to "10 + □, then THE END OF THE PROGRAM". Nobody comes
# back to run the outer c(...), because escape throws away the continuation it
# is called with (`_ignored_k`). That is right for call/cc, but now we want c(1)
# to give 11 BACK to its caller.


# ======================= Part 2: the cheat =======================
# This is the first definition of shift/reset in CPS (Danvy & Filinski 1990).
# Here continuations RETURN their results (no trampoline), like 07's:

def reset_1(body_k, k):
    return k(body_k(lambda v: v))           # NON-tail call: wait for the body

def shift_1(f_k, k):
    c = lambda v, k2: k2(k(v))              # NON-tail call: wait for k(v)
    return f_k(c, lambda v: v)

# Why does this stop at the reset? reset_1 gives the body the IDENTITY as its
# continuation. So the k that shift_1 receives is "10 + □, then return". The
# "then return" is the marker: k(v) runs up to it and gives the value back to
# whoever called k(v), which is c. And c passes it on to its own caller's k2.
# The shift body also gets the identity, so its value is returned to reset_1,
# which passes it to the reset's k.

def ex22_1(k):
    # 1 + reset(10 + shift(c -> c(c(1))))
    return reset_1(
        lambda k1: shift_1(lambda c, k2: c(1, lambda a: c(a, k2)),   # c(c(1))
                           lambda v: add_k(10, v, k1)),             # 10 + □
        lambda r: add_k(1, r, k))                                   # 1 + □

print("\n--- part 2: shift/reset on the Python stack ---")
print("  1 + reset(10 + shift(c -> c(c(1)))) =", ex22_1(lambda v: v))

# It works! So where is the cheat? Both NON-tail calls wait for a value to come
# back, and while they wait, the Python stack remembers who is waiting:
#
#   reset_1:  "when the body returns, give its value to k"
#   c:        "when k(v) returns, give its value to k2"
#
# Each of these waiting frames remembers one continuation, so the Python stack
# is acting as a STACK OF CONTINUATIONS. We never wrote that stack down; Python
# keeps it for us.
#
# The bill comes with depth. A loop where every step does a shift and resumes:

def count_shifts_1(n, k):
    # reset(shift(c -> c(1)) + shift(c -> c(1)) + ... + 0), n shifts
    if n == 0:
        return k(0)
    return shift_1(lambda c, k2: c(1, k2),
                   lambda one: count_shifts_1(n - 1, lambda r: k(one + r)))

def count_1(n):
    return reset_1(lambda k1: count_shifts_1(n, k1), lambda v: v)

print("  count_1(100) =", count_1(100))
try:
    count_1(10_000)
except RecursionError:
    print("  count_1(10_000) = RecursionError")

# In lesson 04 we fixed this with a trampoline: return a thunk instead of
# calling. That doesn't work here. If the body returned a thunk, reset_1 would
# get the thunk, not the body's value, and couldn't pass a value to k. A
# trampoline only works when every call is a TAIL call, and reset_1 and c
# depend on non-tail calls.
#
# The fix is lesson 04 one level up. There, the Python stack was holding
# "what to do next", and we turned it into a value we pass around: k. Here,
# the Python stack is holding "which continuation is waiting for this one to
# finish". Turn that into a value we pass around too: mk.


# ======================= Part 3: the metacontinuation =======================
# Every CPS function now takes TWO continuations, and every continuation takes
# the second one along with its value:
#
#   k  : (v, mk) -> step      "the rest of the program, up to the nearest reset"
#   mk : a stack of k's,      "who is waiting for the current reset to finish",
#                             one entry per active reset, innermost on top
#
# mk is an immutable linked list:   ()  is empty,   (k, rest)  is k on top of rest.
# Immutable matters: when c is called twice, both runs must start from the
# SAME stack, and neither may change the other's.
#
# Continuations never capture mk; it arrives with every value. That is the
# whole point: a captured continuation can be run on top of a different stack
# than the one it was captured on.
#
# All functions return a THUNK (lambda: ...) instead of calling a continuation
# directly, so run()'s trampoline keeps the Python stack flat.

def run(body_k, mk0=()):
    step = body_k(lambda v, mk: v, mk0)
    while callable(step):
        step = step()
    return step

def add(a, b, k, mk): return lambda: k(a + b, mk)

def depth(mk):
    n = 0
    while mk != ():
        _, mk = mk
        n += 1
    return n

def probe(log, v, k, mk):
    """Record the current depth of mk in log, then continue with v."""
    log.append(depth(mk))
    return lambda: k(v, mk)


# ======================= Exercises =======================
#
# EXERCISE 1: write the three operations of the metacontinuation.
#
#   reset_k(body_k, k, mk)
#       body_k(k, mk) runs the body. The body runs with a NEW reset on mk, so
#       when it finishes, its value goes to the k that was waiting for it.
#       Hint: the body's continuation is the same for every reset, so it
#             can't be k. It has to look at mk to find out where to go.
#
#   shift_k(f_k, k, mk)
#       f_k(c, k, mk) runs the shift body with c = the captured continuation.
#       With a single kind of reset, the piece up to the nearest reset is
#       exactly k. The shift body runs INSIDE the same reset: its value
#       becomes the value of the reset.
#
#   c(v, k2, mk2)      (you create c inside shift_k)
#       Run the captured piece with v, ON TOP OF THE CALLER'S stack, so that
#       when the piece reaches its end, the value goes back to k2.
#       Question: what does "the piece reaches its end" do, in your reset_k?
#
# Each one is one or two lines. Return thunks.


def pop(v, mk):
    k_out, rest = mk
    return lambda: k_out(v, rest)

def reset_k(body_k, k, mk):
    return lambda: body_k(pop, (k, mk))

def shift_k(f_k, k, mk):
    c = lambda v, k2, mk2: k(v, (k2, mk2))
    return lambda: f_k(c, pop, mk)


# EXERCISE 2: predict before you run. Fill in the depth of mk that `probe`
# records at each P, in the order the probes run. Then run the file.
#
#   1 + reset(P2; 10 + shift(c -> P3; c(1) then a -> P5; c(a)))  then P6
#   with P1 before the reset, and P4 at the start of "10 + □" every time
#   c's piece runs.

PREDICT_22 = [0, 1, 1, 2, 1, 2, 0]

def ex22_probed(log):
    def body(k1, mk1):
        def shift_body(c, k2, mk2):
            return probe(log, None, lambda _, mk: c(1, lambda a, mk3:            # P3
                   probe(log, None, lambda _, mk4: c(a, k2, mk4), mk3), mk),     # P5
                   mk2)
        return probe(log, None, lambda _, mk: shift_k(shift_body,                # P2
               lambda v, mk5: probe(log, v, lambda v, mk6: add(10, v, k1, mk6), mk5),   # P4
               mk), mk1)
    return lambda k, mk: probe(log, None, lambda _, mk0: reset_k(body,           # P1
           lambda r, mk7: probe(log, r, lambda r, mk8: add(1, r, k, mk8), mk7),  # P6
           mk0), mk)


# And the re-entry program from Kont-H's tests, in shift/reset:
#
#   let c = reset(100 + shift(c -> c)())      the reset returns c itself
#   c(f)  where  f() = c(g)  and  g() = P2; 1    and  f starts with P1
#
# c(f) runs "100 + f()". f calls c again, which runs "100 + g()" = 101 and
# comes back to f. So c(f) = 100 + 101 = 201. (A call/cc-style c would give 101.)

PREDICT_REENTRY = [1, 2]

def reentry_program(log):
    first = run(lambda k, mk: reset_k(
        lambda k1, mk1: shift_k(lambda c, k2, mk2: (lambda: k2(("cont", c), mk2)),
                                lambda fn, mk3: call_then_add_k(fn, k1, mk3), mk1),
        k, mk))
    _, c = first
    g = lambda k, mk: probe(log, 1, k, mk)                                       # P2
    f = lambda k, mk: probe(log, None, lambda _, mk1: c(g, k, mk1), mk)           # P1
    return run(lambda k, mk: c(f, k, mk))

def call_then_add_k(fn, k, mk):
    return lambda: fn(lambda v, mk1: add(100, v, k, mk1), mk)


# EXERCISE 3 (optional): the metacontinuation as a FUNCTION.
#
# Danvy & Filinski wrote mk as a function m(v), not as a stack: "give the
# value of the current reset to whoever is waiting". Write the same three
# operations with mk a function. At the top level, m is `lambda v: v`.
#
#   push k onto mk     becomes   lambda v: k(v, m)
#   pop and call top   becomes   m(v)
#
# The tests run the same programs with your functions in place of reset_k and
# shift_k. Turning this function into the stack of Exercise 1 is called
# defunctionalization (each lambda becomes a data constructor: here, `push`
# becomes a cons cell).

pop_f = lambda v, m: lambda: m(v)

def reset_f(body_k, k, m):
    return lambda: body_k(pop_f, lambda v: k(v, m))

def shift_f(f_k, k, m):
    c = lambda v, k2, m2: k(v, lambda v: k2(v, m2))
    return lambda: f_k(c, pop_f, m)


# ======================= Bridge to Kont-H (questions, no answers) =======================
#
# Kont-H's handlers are the same machine with richer frames:
#
#   shift/reset (here)                   | Kont-H
#   -------------------------------------+-----------------------------------------
#   a frame is a k                       | a frame is (handler clauses, env, k)
#   shift captures up to the TOP frame   | perform looks for the frame that handles
#                                        |   the op. What happens to the frames
#                                        |   above it, and what goes into k?
#   the shift body runs INSIDE its reset | a clause runs OUTSIDE its handler.
#                                        |   Which frames does the clause run with?
#   the end of the body pops             | the end of the body pops AND runs the
#                                        |   return clause. With which k and mk?
#   c(v) puts the caller's k on top      | calling k must re-install the handler.
#                                        |   Whose k goes into the re-installed frame?
#
# (The shift-body difference has a name: shift/reset vs shift0/reset0. Deep
# effect handlers behave like shift0. The test "shift body stays inside its
# reset" below is exactly where the two differ.)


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
