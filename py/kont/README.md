# Kont: a CPS interpreter for a tiny language

A project after lessons 01–07. We build an interpreter in stages. Each stage adds one feature.
The point: once the evaluator is in CPS, features like exceptions,
generators and call/cc each take a few lines in the evaluator. Programs
written *in* the language never need to be rewritten in CPS by hand.

| Stage | Feature | Tests |
|-------|---------|-------|
| 1 | The core language: direct-style evaluator, then CPS evaluator | `test_stage1.py` |
| 2 | Trampoline: deep recursion in the language, proper tail calls | `test_stage2.py` |
| 3 | `raise` / `try` | `test_stage3.py` |
| 4 | Generators (`yield`) | `test_stage4.py` |
| 5 | call/cc | `test_stage5.py` |

## Files

- `interp.py`: the CPS evaluator. It grows with every stage. Tests only use its
  `run(expr, env)` function, so its internals can change freely.
- `direct.py`: the direct-style evaluator from stage 1, frozen, kept for comparison.
- `test_stage<N>.py`: the tests for each stage. All stages are re-run every time,
  so a new feature can't silently break an old one.

Run the tests from the repository root with `uv run pytest`, or with plain `pytest`
if you have it installed. Add `-k stage1` to run one stage.
Each finished stage is tagged in git (`stage1`, `stage2`, ...), so
`git diff stage1 stage2 -- py/interpreter/interp.py` shows what a feature cost.
(The directory was called `py/interpreter/` until it was renamed to `py/kont/`;
the stage tags use the old path.)

## The language

There's no parser: a program is a Python value, an AST written as nested tuples.

| Syntax | Meaning |
|--------|---------|
| `5`, `True` | literal (int or bool) |
| `()` | unit: the value of an expression with nothing useful to return. Evaluates to the Python value `()` |
| `"x"` | variable reference |
| `("+", a, b)` | also `"-"`, `"*"`, `"<"`, `"=="`; both sides evaluated, left first |
| `("if", c, t, e)` | evaluate `c`, then evaluate *only* `t` or *only* `e` |
| `("let", "x", e, body)` | evaluate `e` (in the outer env), bind it to `x`, evaluate `body` |
| `("letrec", "f", fn_expr, body)` | like `let`, but `fn_expr` can refer to `f` itself (recursion) |
| `("fn", ["x", "y"], body)` | a function (closure) with parameters `x`, `y` |
| `("call", f, a1, a2, ...)` | evaluate `f`, then the arguments left to right; call it |

Example, factorial:

```python
(
    "letrec",
    "fact",
    (
        "fn",
        ["n"],
        ("if", ("<", "n", 1), 1, ("*", "n", ("call", "fact", ("-", "n", 1)))),
    ),
    ("call", "fact", 5),
)  # => 120
```

An environment maps names to values. Extend it without mutating it, e.g. `{**env, name: value}`,
so an outer env never sees inner bindings. Functions use *lexical* scope: a
closure remembers the env where its `fn` was evaluated, not the env where it's called.

## Stage 1: the core language

- **Step A:** `evaluate(expr, env)` in direct style (`direct.py`). It's one big if/elif
  on the kind of expression. Write it in ANF (name every recursive result) so
  step B is mechanical.
- **Step B:** `eval_k(expr, env, k)` in CPS (`interp.py`): the same cases, converted with the
  recipe from lesson 03c. The interesting cases are `call` (evaluating a *list* of arguments in
  CPS) and applying a closure. `eval_k` must never fall back to the direct-style evaluator.

Without a trampoline, every step of the CPS evaluator is a nested Python call,
so even `fib(8)` overflows Python's stack. The stage 1 CPS tests therefore use small inputs, and stage 2 fixes this.

## Stage 2: trampoline and proper tail calls

Programs in the language should be able to recurse 100,000 levels deep, far past
Python's limit of 1000. Use the trampoline from lesson 04:

- Make `eval_k` hand back thunks (zero-argument functions) instead of making
  every next step a nested Python call. Then change `run()` to drive them with a
  trampoline loop.
- Where do the thunks go? Lesson 04's rule: every cycle in the call graph must
  pass through a thunk. Look for every way that control can loop back: one
  `eval_k` calling another, and also continuations calling continuations
  (think of returning from 100,000 levels of `sum`).
- Every call in tail position must `return` its result, or the thunks get lost.
- The trampoline tells thunks from final values with `callable()`. Can a
  program's value ever be callable? (One test returns a function from `run()`.)

**Proper tail calls.** In CPS, a call in tail position passes its own `k` on
unchanged, so a tail-recursive loop in the language doesn't grow the
continuation. It runs in constant memory, however many times it goes round. Scheme
requires this, and Python doesn't have it. Your evaluator gets it for free,
as long as no case wraps `k` in a new continuation that does nothing.
`test_proper_tail_calls` checks this by measuring memory: the tail-recursive `loop` must stay
flat, while the non-tail `sum` grows with `n`, as it has to.

## Stage 3: `raise` / `try`

New syntax:

| Syntax | Meaning |
|--------|---------|
| `("raise", e)` | evaluate `e` and raise its value (any value: a number, a function, ...) |
| `("try", body, "e", handler)` | evaluate `body`. If it raises a value, bind it to `e` and evaluate `handler` instead |

Errors the interpreter itself detects become language errors too, so a `try` can catch them:

- an unbound variable
- calling something that isn't a function
- calling a function with the wrong number of arguments (checked after the arguments
  are evaluated, as in Python)
- `+ - * <` on anything but ints. Bools are not ints here, even though Python's `bool`
  is a subclass of `int`. `==` takes any two values and never fails; values of
  different types are never equal.

Their value is up to you, e.g. a message string. The tests don't look at it.

`run()` must turn an error that nobody caught into a Python exception: define
`class UncaughtError(Exception)` in `interp.py`, with the raised value in its `.value`
attribute. For built-in errors, its message must say what went wrong, such as the variable's name.

How to build it: lesson 03's second continuation. `eval_k` gets one more parameter, the
continuation to call when something is raised, and every case passes it along. Then
think about these:

- What does `raise` do with the normal continuation `k`?
- Which error continuation does `try` give its body? And the handler: if the handler
  raises, where does that go?
- A function's body raises: which `try` catches it? The tests say it's the one that's
  active when the function is *called*, not the one where it was *written*. Where does a
  function body get its error continuation from, then?
- Thunks: calling the error continuation is a continuation call like any other
  (stage 2's rule). A `raise` at the bottom of 100,000 levels jumps straight to the
  handler, with no unwinding.

Optional, no tests: how would `evaluate` in `direct.py` do this? It would have to borrow
Python's own `try`/`except`. In CPS, exceptions are not a feature of the host language.

## Stage 4: generators

New syntax:

| Syntax | Meaning |
|--------|---------|
| `("generator", body)` | a generator value. It remembers the env, like `fn`, but doesn't run `body` yet |
| `("next", g)` | evaluate `g`, run its body until the next `yield`, and return the yielded value |
| `("yield", e)` | evaluate `e` and pause the running generator: the `next` that resumed it returns the value. When the generator is resumed, the `yield` expression's own value is the value it yielded |

The rules, mostly Python's:

- When the body returns, the generator is finished. Its value is ignored, and that `next`
  is a built-in error, like Python's `StopIteration`. So is every later `next`.
- A `raise` that escapes the body goes to the `try` around the `next` that is running
  *now*, not the one that started the body. The generator is then finished too.
- `yield` works like `raise`: it goes to the generator that is running when it happens,
  even from inside a function the body calls. This makes the generators *stackful*,
  like Lua's coroutines; Python allows `yield` only directly in a generator's own body.
- New built-in errors: `next` on something that isn't a generator, and `yield` when no
  generator is running.

There's no sequencing form, so the tests write "`e`, then `body`" as `("let", "_", e, body)`.

How to build it: lesson 05's `pause`. A paused computation is just a saved continuation.
Then think about these:

- What does a generator value have to remember between two `next`s? What does it hold
  before the first one?
- `yield` has to get back to the pending `next`. Where does it find that `next`'s
  continuation? It's the same question as "where does `raise` find its `try`" in stage
  3, and the tests give the same answer: the one that's active now.
- The body can run across several `next`s, each called from a different place, inside a
  different `try`. When the body finally returns or raises, which `k` and `fail` should
  it use? (Three tests fail if the body keeps the first caller's.)
- Thunks: resuming a generator and yielding are continuation calls like any other
  (stage 2's rule). One test yields 100,000 times.

## Stage 5: call/cc

New syntax:

| Syntax | Meaning |
|--------|---------|
| `("call/cc", f)` | evaluate `f`, anything `call` can apply to one argument (a one-parameter function, or a continuation), and call it with the *current continuation* `k`: "the rest of the program after this `call/cc`" |

`k` is a value like any other: it can be passed, returned and stored. Call it with
`("call", k, v)`:

- The computation that called `k` is abandoned, and the program goes on as if the
  `call/cc` had returned `v`.
- If `f` returns normally instead, its value is the `call/cc`'s value.
- `k` can still be called after its `call/cc` has returned. Then the rest of the program
  after the `call/cc` runs again (the tests count the runs with a stage 4 generator).
- A continuation remembers the `try` that was active where it was captured. A `raise`
  after the jump goes there, not to a `try` around the call.
- `==` on continuations compares identity, like functions.
- New built-in errors: calling a continuation with anything but one argument.
  `call/cc` on a non-function, or on a function that doesn't take one argument, is the
  same error as `call` would give.

Not covered by the tests: jumping into a generator's body from outside its `next`,
or out of it. Python has no call/cc to copy from, and Scheme's answer needs more
machinery than this stage is about.

How to build it: in your evaluator, the current continuation already exists. It's
the `k` that `eval_k` gets. call/cc only turns it into a value the program can hold.

- What does a continuation value need to remember? Look at what calling `k` in
  `eval_k` does with `fail` and `gen`: do you need to store them too?
- Where does calling a continuation go through? `call` already decides what can be
  applied (stage 3's `apply_fn_k`).
- What does calling a continuation do with the `k` of the `call` expression?
  (Compare stage 3: what does `raise` do with its `k`?)
- Thunks: a jump is a continuation call like any other (stage 2's rule). One test
  jumps back 100,000 times.

Optional, no tests: `direct.py` can't do this at all, not even by borrowing from
Python. Python's own stack can be unwound by an exception, but never re-entered.
