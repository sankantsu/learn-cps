# Final exercises (optional): the two hardest ideas, one more time — my solutions
# Run the tests: python3 test.py --solution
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

# def replace_first(tree, pred, f):
#     def helper(found, tree):
#         # print("helper", found, tree)
#         assert isinstance(tree, (int, list))
#         if found:
#             return found, tree
#         if isinstance(tree, int):
#             if pred(tree):
#                 return True, f(tree)
#             return found, tree
#         assert isinstance(tree, list)
#         if not tree:
#             return found, tree
#         x, *rest = tree
#         found, x = helper(found, x)
#         found, rest = helper(found, rest)
#         return found, [x] + rest
#     return helper(False, tree)

def replace_first(tree, pred, f):
    assert isinstance(tree, (int, list))
    if isinstance(tree, int):
        if pred(tree):
            return True, f(tree)
        return False, tree
    assert isinstance(tree, list)
    if not tree:
        return False, []
    x, *rest = tree
    ok, x = replace_first(x, pred, f)
    if ok:
        return True, [x] + rest
    ok, rest = replace_first(rest, pred, f)
    if ok:
        return True, [x] + rest
    return False, [x] + rest


def replace_first_k(tree, pred, f, found, not_found):
    assert isinstance(tree, (int, list))
    if isinstance(tree, int):
        if pred(tree):
            return found(f(tree))
        return not_found()
    assert isinstance(tree, list)
    if not tree:
        return not_found()
    x, *rest = tree
    return replace_first_k(x, pred, f,
        lambda x: found([x] + rest),
        lambda: replace_first_k(rest, pred, f,
            lambda rest: found([x] + rest),
            lambda: not_found(),
        )
    )

# Example:
#
# [1, [3, 2], 4]
# found0 = lambda r: print(r)
# found1 = lambda r: found0([1] + r)
# found2 = lambda x: found1([x] + [4])
# found3 = lambda r: found2([3] + r)
# found4 = lambda x: found3([x] + [])
# found4(f(2)) = found4(20)
#              = found3([20])
#              = found2([3, 20])
#              = found1([[3, 20], 4])
#              = found0([1, [3, 20], 4])
#              = print([1, [3, 20], 4])

is_even = lambda x: x % 2 == 0
print(replace_first([1, 2, 3, 4], is_even, lambda x: x*10))
print(replace_first([1, [2, 3], 4], is_even, lambda x: x*10))
print(replace_first([1, 3, 5], is_even, lambda x: x*10))
print_found = lambda x: print(f"Found {x}")
print_not_found = lambda: print("Not found")
print(replace_first_k([1, 2, 3, 4], is_even, lambda x: x*10, print_found, print_not_found))
print(replace_first_k([1, [2, 3], 4], is_even, lambda x: x*10, print_found, print_not_found))
print(replace_first_k([1, 3, 5], is_even, lambda x: x*10, print_found, print_not_found))
print(replace_first_k([1, [3, 2], 4], is_even, lambda x: x*10, print_found, print_not_found))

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

# v1: for loop
# def paths_gen(graph, start, goal):
#     def dfs(cur, path):
#         path.append(cur)
#         if cur == goal:
#             yield tuple(path)
#         else:
#             for nxt in graph[cur]:
#                 if nxt in path:
#                     continue
#                 yield from dfs(nxt, path)
#         path.pop() # remove current state
#     yield from dfs(start, [])

# v2: recursion, list -> tuple
def paths_gen(graph, start, goal):
    def dfs(cur, nxts, path):
        if cur == goal:
            yield path
        else:
            if nxts:
                nxt, *rest = nxts
                if nxt not in path:
                    yield from dfs(nxt, graph[nxt], path + (nxt,))
                yield from dfs(cur, rest, path)
    yield from dfs(start, graph[start], (start,))


def paths_k(graph, start, goal, found, not_found):
    def dfs_k(cur, nxts, path, found, resume):
        if cur == goal:
            return found(path, resume)
        if not nxts:
            return resume
        nxt, *rest = nxts

        def dfs_rest():
            return lambda: dfs_k(cur, rest, path, found, resume)
        if nxt in path:
            return dfs_rest
        else:
            return lambda: dfs_k(nxt, graph[nxt], path + (nxt,), found, dfs_rest)

    return dfs_k(start, graph[start], (start,), found, not_found)

    

print("--- paths_gen examples ---")
print(list(paths_gen({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}, "a", "d")))
