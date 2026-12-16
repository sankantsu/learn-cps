# 01 — Direct style vs. CPS — my solutions
# Run: python3 solution.py   (no tests for this lesson yet)
# (The lesson itself is examples.py.)

# EXERCISE: write mul_k(a, b, k) and use it to compute (2 + 3) * (4 + 5)
# entirely in CPS. Then try evaluating the right side first — only the
# nesting changes.
def add_k(a, b, k):
    # with tracing
    print("Adding", a, b)
    k(a + b)

def mul_k(a, b, k):
    k(a * b)

def ex1(a, b, c, d, k):
    add_k(a, b, lambda lhs: add_k(c, d, lambda rhs: mul_k(lhs, rhs, k)))

ex1(2, 3, 4, 5, lambda res: print(res))

def ex2(a, b, c, d, k):
    add_k(c, d, lambda rhs: add_k(a, b, lambda lhs: mul_k(lhs, rhs, k)))

ex2(2, 3, 4, 5, lambda res: print(res))
