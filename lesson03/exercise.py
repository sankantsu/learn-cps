# 03 — The call stack is just a continuation. Move it to the heap. — exercise
# Run the tests: python3 test.py
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
def trampoline(step):
    while callable(step):
        step = step()
    return step


# EXERCISE: convert fib(n) = fib(n-1) + fib(n-2) to CPS + trampoline.
# It has TWO recursive calls — the first continuation must start the second.
def fib(n):
    ...  # your code here

def fib_k(n, k):
    ...  # your code here

def fib_t(n, k):
    ...  # your code here
