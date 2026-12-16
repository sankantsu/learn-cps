# Final exercises (optional): the two hardest ideas, one more time
# Run the tests: python3 test.py
#
#   Ex A  recursive data + ok/fail continuations + rebuilding (lessons 03, 03b, 03c)
#   Ex B  full-CPS search with "ask for the next answer" + trampoline (lessons 04, 06)
#
# Replace each `raise NotImplementedError` with your code. As before, write the
# direct-style version first, then the CPS one.


def trampoline(step):
    while callable(step):
        step = step()
    return step


# ======================= Ex A: replace the first match =======================
# A tree is a (possibly nested) Python list of ints, e.g. [1, [2, [3, 4]], 5].
# Find the FIRST leaf (left to right) where pred(leaf) is true, and return a NEW
# tree where only that leaf is replaced by f(leaf). Don't mutate the input.
# Stop as soon as you've found it: pred must not be called on later leaves.
#
#   replace_first([1, [2, [3, 4]], 5], is_even, times10)
#       == (True, [1, [20, [3, 4]], 5])      # 4 is NOT replaced: only the first
#   replace_first([1, 3], is_even, times10)
#       == (False, [1, 3])
#
# Step A: replace_first(tree, pred, f) in direct style (ANF), returning a pair
#         (found?, tree). (Notice how much of the code is about the flag.)
# Step B: replace_first_k(tree, pred, f, found, not_found) in CPS:
#         call found(new_tree) or not_found(), exactly one of them, exactly once.
#         No flag: which continuation you call IS the flag.
#
# Hint: if you get stuck on the shape, think "head, then rest". The head can be a leaf or
#       a sublist. If it's a sublist and nothing matches inside it, the search
#       must carry on into the rest.

def replace_first(tree, pred, f):
    raise NotImplementedError

def replace_first_k(tree, pred, f, found, not_found):
    raise NotImplementedError


# ======================= Ex B: all paths, one at a time =======================
# A graph is a dict: node -> list of neighbours (every node is a key).
# Find SIMPLE paths (no node twice) from start to goal, depth-first, trying
# neighbours in list order. A path is a tuple of nodes, start and goal included.
# Once you reach the goal, that path ends: don't look at the goal's neighbours.
#
#   G = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
#   paths from "a" to "d", in order:  ("a", "b", "d"), ("a", "c", "d")
#
# Step A: paths_gen(graph, start, goal): a generator yielding the paths in order.
#         (Python saves the "where was I in the search" continuation for you.)
#
# Step B: paths_k(graph, start, goal, found, not_found), full CPS. No
#         generators, no for/while loops, no exceptions:
#           - for each path, call found(path, retry). `retry` is a zero-argument
#             function: calling it resumes the search for the NEXT path.
#           - when there are no more paths, call not_found().
#         It's the caller who decides whether to continue, so stopping early
#         comes for free. E.g. "give me the first path":
#             found = lambda path, retry: path       # just don't call retry
#         and "give me all paths":
#             found = lambda path, retry: (out.append(path), retry)[1]
#
#         The tests run trampoline(paths_k(...)), so:
#           - EVERY call must `return` its result (found's result, not_found's
#             result, ...), so the return values travel back to the trampoline.
#           - found may return `retry` itself, meaning "trampoline, please call
#             it". So retry must work as a thunk.
#         Get the small tests passing first. The deep tests (a 3000-node chain)
#         then need thunks in the right places (lesson 04's rule: every cycle
#         in the call graph must pass through a thunk).
#
# paths_gen can't pass the deep tests (Python's stack), so they only run paths_k.

def paths_gen(graph, start, goal):
    raise NotImplementedError

def paths_k(graph, start, goal, found, not_found):
    raise NotImplementedError
