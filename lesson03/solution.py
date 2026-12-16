# 03 — Continuations ARE control flow: build your own `raise` and early `return` — my solutions
# Run: python3 solution.py   (no tests for this lesson yet)
# (The lesson itself is examples.py.)

# EXERCISE: write find_k(tree, pred, found, not_found) that searches a nested
# list like [1, [2, [3, 4]], 5] and calls `found` the instant it sees a
# match, without unwinding through the recursion.
def find_k(tree, pred, found, not_found):
    assert isinstance(tree, list)
    print(f"(Trace) find_k tree={tree}")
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

tree = [1, [2, [3, 4], 5], [6, 7]]
found = lambda x: print(f"Found {x}")
not_found = lambda : print("Not found")
find_k(tree, lambda x: x == 4, found, not_found)
find_k(tree, lambda x: x == -1, found, not_found)
