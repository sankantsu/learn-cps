# 06 — call/cc: "give me the rest of the program as a value" — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
class _Escape(Exception):
    def __init__(self, tag, value):
        self.tag, self.value = tag, value

def call_ec(f):
    tag = object()                       # unique id, so nested call_ec's don't mix up
    def escape(v):
        raise _Escape(tag, v)
    try:
        return f(escape)
    except _Escape as e:
        if e.tag is not tag:
            raise
        return e.value

def call_cc_k(f_k, k):
    escape = lambda v, _ignored_k: k(v)   # a continuation, packaged as a CPS function
    return f_k(escape, k)


# ======================= Exercises =======================
#
# EXERCISE 1 (part 1, warm-up): using call_ec, write first_negative(tree) that
# returns the first negative number in a nested list, or None. Write it as a
# normal recursive function; use `escape` to get out of the recursion at once.
#
# EXERCISE 2 (part 2): a loop made only of a saved continuation.
# Write count_up_k(limit, k) in CPS that calls k([0, 1, ..., limit]), WITHOUT
# any for/while loop and WITHOUT calling count_up_k recursively. Instead:
#   - use call_cc_k to capture `again` at the start, with initial value 0,
#   - after recording x, if x < limit, call `again` with x + 1 to jump back,
#   - otherwise call k with the recorded list.
# In direct style with a real call/cc, it would read:
#     out = []
#     x, again = call/cc(lambda c: (0, c))
#     out.append(x)
#     if x < limit: again((x + 1, again))
#     return out
# Hint: the value passed through call/cc can be a pair (x, again), since `again`
#       must be available again after every jump back.

def first_negative(tree):
    def walk(tree, escape):
        for item in tree:
            if isinstance(item, list):
                walk(item, escape)
            else:
                assert isinstance(item, int)
                if item < 0:
                    escape(item)
    return call_ec(lambda escape: walk(tree, escape))


def count_up_k(limit, k):
    def f_k(c, k):
        return k((0, c))
    out = []

    def g(v):
        x, again = v
        out.append(x)
        if x < limit:
            return again((x + 1, again), lambda _: k(out))
        return k(out)
    return call_cc_k(f_k, g)
