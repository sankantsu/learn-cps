# 03b — Extra exercise: sum a nested tree, fail fast on bad data — my solutions
# Run the tests: python3 test.py --solution
#
# Combines the two ideas from 03:
#   - product_k:  continuations that CARRY A VALUE (the partial result)
#   - find_k:     walking a NESTED tree, with an early-exit continuation
#
# Write sum_tree_k(tree, ok, fail):
#   - tree is a list that may contain numbers and nested lists
#   - when everything is a number, call ok(total)
#   - as soon as you meet something that is not a number or a list,
#     call fail(f"not a number: {item!r}") — and do NO further work
#
# Rules (same spirit as lesson 03):
#   - do every addition with add_k (it counts them)
#   - nothing after a call: whatever comes "next" goes into a continuation
#   - ok or fail must be called EXACTLY ONCE per sum_tree_k call from the outside

additions = 0

def add_k(a, b, k):
    global additions
    additions += 1
    k(a + b)


def sum_tree_k(tree, ok, fail):
    assert isinstance(tree, list)
    if not tree:
        return ok(0)

    x, *rest = tree

    def then_add_rest(v):
        sum_tree_k(rest, lambda r: add_k(v, r, ok), fail)
    if isinstance(x, list):
        return sum_tree_k(x, then_add_rest, fail)
    if isinstance(x, int):
        then_add_rest(x)
    else:
        return fail(f"not a number: {x!r}")
