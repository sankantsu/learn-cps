# 08 — Delimited continuations: capture only PART of the rest of the program
# Run: python3 examples.py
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
