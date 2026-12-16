# 04 — The call stack is just a continuation. Move it to the heap.
# Run: python3 examples.py
import sys

N = 100_000
print("recursion limit:", sys.getrecursionlimit())

# ---------- direct recursion: the stack remembers "what's left to do" ----------
def total(n):
    return 0 if n == 0 else n + total(n - 1)

try:
    print("direct:        ", total(N))
except RecursionError as e:
    print("direct:         RecursionError -", e)
# Each pending `n + ___` sits in a stack frame. 100k of them don't fit.

# ---------- naive CPS: still overflows in Python! ----------
def total_k(n, k):
    return k(0) if n == 0 else total_k(n - 1, lambda r: k(n + r))

try:
    print("naive cps:     ", total_k(N, lambda r: r))
except RecursionError as e:
    print("naive cps:      RecursionError -", e)
# Every call in CPS is a tail call, but Python (and Node) don't optimize
# tail calls, so k(...) calling k(...) calling k(...) still stacks up.

# ---------- CPS + trampoline ----------
# Instead of CALLING the next step, RETURN it as a thunk (a zero-arg lambda),
# and let a flat loop call it. Now the Python stack never grows.
def total_t(n, k):
    if n == 0:
        return lambda: k(0)
    return lambda: total_t(n - 1, lambda r: lambda: k(n + r))


def trampoline(step):
    while callable(step):
        step = step()
    return step


print("cps+trampoline:", trampoline(total_t(N, lambda r: r)))

# What moved where:
#   direct: pending "n + ___"  lives in   stack frames   (limited)
#   CPS:    pending "n + ___"  lives in   closures k     (heap, as big as RAM)
# The continuation is literally a reified call stack.
#
# This is how Scheme implementations, SML/NJ, Kotlin coroutines, etc. get deep
# recursion and suspendable functions: transform to CPS, then run on a loop.
