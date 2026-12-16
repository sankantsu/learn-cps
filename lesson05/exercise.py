# 05 — Call a continuation MORE THAN ONCE = backtracking search — exercise
# Run the tests: python3 test.py
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
def choose(options, k):          # run the rest of the program once per option
    for x in options:
        k(x)

def require(cond, k):
    if cond:
        k()


# EXERCISE: solve 4-queens (or SEND + MORE = MONEY) using `choose` and `require`.
# Add an `exit` continuation (from 02) so you can stop at the first solution.
#
# Write these two functions (test.py covers n-queens only):
#
#   queens_k(n, k)
#       Call k(solution) once for EVERY solution, in any order.
#       solution = tuple of length n, solution[row] = column of that row's queen.
#       e.g. for n=4: k((1, 3, 0, 2)) and k((2, 0, 3, 1))
#
#   first_queens_k(n, found, not_found)
#       Call found(solution) exactly once with the first solution you find,
#       or not_found() exactly once if there is none, and STOP searching
#       as soon as one is found.
#
# Tip: `require` the queen is safe right after choosing each row's column,
# not only at the end — otherwise n=8 tries 8^8 = 16 million boards.


def queens_k(n, k):
    ...  # your code here


def first_queens_k(n, found, not_found):
    ...  # your code here
