# 03 — The call stack is just a continuation. Move it to the heap. — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
def trampoline(step):
    while callable(step):
        step = step()
    return step


# EXERCISE: convert fib(n) = fib(n-1) + fib(n-2) to CPS + trampoline.
# It has TWO recursive calls — the first continuation must start the second.
def fib(n):
    if n <= 1:
        return n
    lhs = fib(n - 1)
    rhs = fib(n - 2)
    return lhs + rhs

def fib_k(n, k):
    if n <= 1:
        return k(n)
    fib_k(n - 1, lambda lhs: fib_k(n - 2, lambda rhs: k(lhs + rhs)))

def fib_t(n, k):
    if n <= 1:
        return lambda: k(n)
    return lambda: fib_t(n - 1, lambda lhs: fib_t(n - 2, lambda rhs: lambda: k(lhs + rhs)))
