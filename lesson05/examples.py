# 05 — Call a continuation MORE THAN ONCE = backtracking search
# Run: python3 examples.py
#
# A normal function returns once. A continuation is just a function,
# so nothing stops you calling it several times — "continue the rest of
# the program with THIS value... now with THAT value..."

def choose(options, k):          # run the rest of the program once per option
    for x in options:
        k(x)

# Find all Pythagorean triples a <= b <= c <= 20.
# Read it top to bottom like straight-line code that "picks" values.
def with_a(a):
    def with_b(b):
        def with_c(c):
            if a * a + b * b == c * c:
                print((a, b, c))
        choose(range(b, 21), with_c)
    choose(range(a, 21), with_b)

print("--- nested defs ---")
choose(range(1, 21), with_a)

# ---------- the same search, flat: choose + require ----------
# Python lambdas can't contain an `if`, which is why the version above needs
# nested defs. One helper fixes that — and it's a real CPS idea, not a hack:
#
#   require(cond, k): continue with k only if cond holds.
#   If it doesn't hold, k is simply NEVER CALLED — this branch dies, control
#   falls back to the nearest `choose` loop, and it tries the next value.
#   "Not calling the continuation" = backtracking (like `exit` skipping
#   work in lesson 02).

def require(cond, k):
    if cond:
        k()

print("--- choose + require ---")
choose(range(1, 21), lambda a:
    choose(range(a, 21), lambda b:
        choose(range(b, 21), lambda c:
            require(a * a + b * b == c * c, lambda: print((a, b, c))))))

# Read it as straight-line code:
#   pick a, pick b, pick c, require a² + b² = c², print.
# Logic languages call this pair `amb` (choose) and `require`/`guard`.

# Each `choose` is a fork in the road. When a branch finishes, control
# falls back to the loop in the enclosing `choose`, which tries the next
# value — backtracking, for free. Prolog, parser combinators, and
# constraint solvers are built on this.
# (Python's nested generator comprehensions are this same idea, sugared.)
