# 07 — Delimited continuations: capture only PART of the rest of the program — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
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
# records at each P, in the order the probes run. Then run test.py.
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
# reset" in test.py is exactly where the two differ.)
