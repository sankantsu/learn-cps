# 06 — Call a continuation MORE THAN ONCE = backtracking search — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
def choose(options, k):          # run the rest of the program once per option
    for x in options:
        k(x)

def require(cond, k):
    if cond:
        k()


# EXERCISE: solve 4-queens (or SEND + MORE = MONEY) using `choose` and `require`.
# Add an `exit` continuation (from 03) so you can stop at the first solution.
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


def is_answer(sol : tuple[int]) -> bool:
    assert isinstance(sol, tuple)
    n = len(sol)
    for i in range(n):
        for j in range(i + 1, n):
            if sol[i] == sol[j]:
                return False
            if abs(sol[i] - sol[j]) == abs(i - j):
                return False
    return True


def queens_k(n, k):
    def place(placed):
        if len(placed) == n:
            return require(is_answer(placed), lambda: k(placed))
        require(is_answer(placed),
            lambda: choose(range(n), lambda c: place(placed + (c,))))
    place(())


def choose_k(options, k, found, not_found):
    if not options:
        return not_found()
    x, *rest = options

    def choose_rest():
        return lambda: choose_k(rest, k, found, not_found)
    return lambda: k(x, found, choose_rest)


def cond_k(cond, ok, fail):
    if cond:
        return ok()
    else:
        return fail()


def first_queens_k(n, found, not_found):
    def place(placed, found, not_found):
        if len(placed) == n:
            return cond_k(
                is_answer(placed),
                lambda: found(placed),
                not_found
            )
        return cond_k(
            is_answer(placed),
            lambda: choose_k(
                range(n),
                lambda c, found, not_found: place(placed + (c,), found, not_found),
                found,
                not_found,
            ),
            not_found,
        )
    step = place((), found, not_found)
    while callable(step):
        step = step()
    return step


print("--- first_queen_k ---")
found = lambda sol: print(sol)
not_found = lambda : print("Not found")
first_queens_k(4, found, not_found)
