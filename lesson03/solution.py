# 03 — Continuations ARE control flow: build your own `raise` and early `return` — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# EXERCISE: write find_k(tree, pred, found, not_found) that searches a nested
# list like [1, [2, [3, 4]], 5] and calls `found` the instant it sees a
# match, without unwinding through the recursion.
#
#   - Look at the numbers left to right, going into nested lists as you meet
#     them (depth first).
#   - Call found(x) for the first number x with pred(x), or not_found() if
#     there is none: exactly one of them, exactly once.
#   - Stop at the match: don't call pred on any number after it.
def find_k(tree, pred, found, not_found):
    assert isinstance(tree, list)
    if not tree:
        return not_found()

    item, *rest = tree
    if pred(item):
        return found(item)

    def find_rest():
        find_k(rest, pred, found, not_found)

    if isinstance(item, list):
        find_k(item, pred, found, find_rest)
    else:
        find_rest()
