# 01 — Direct style vs. CPS — exercise
# Run the tests: python3 test.py
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
def add_k(a, b, k): k(a + b)


# EXERCISE: write mul_k(a, b, k) and use it to compute (2 + 3) * (4 + 5)
# entirely in CPS. Then try evaluating the right side first — only the
# nesting changes.
#
# Write these three functions (test.py checks them):
#
#   mul_k(a, b, k)        call k(a * b)
#   ex1(a, b, c, d, k)    call k((a + b) * (c + d)), computing a + b FIRST
#   ex2(a, b, c, d, k)    the same, but computing c + d first
#
# Do every addition with add_k and every multiplication with mul_k.

def mul_k(a, b, k):
    ...  # your code here

def ex1(a, b, c, d, k):
    ...  # your code here

def ex2(a, b, c, d, k):
    ...  # your code here
