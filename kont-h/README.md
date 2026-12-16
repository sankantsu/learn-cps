# Kont-H: Kont with effect handlers

Kont-H is Kont with *effect* handlers instead of built-in exceptions, generators and call/cc.
It keeps Kont's core language (stages 1–2, unit, and stage 3's built-in errors), drops
`try`/`raise`, `generator`/`next`/`yield` and `call/cc`, and adds two forms:
`handle` and `perform`.

The question it asks: can one mechanism replace those features? Kont builds each one
into the evaluator. In Kont-H they should become *programs*, handlers written in Kont-H.

| Milestone | Contents | Tests |
|-----------|----------|-------|
| 0 | The starting point: Kont's core, with built-in errors fatal (given) | `test_core.py` |
| 1 | `handle` / `perform` | `test_handlers.py` |
| 2 | Later: exceptions and generators as Kont-H programs, Kont's stage 3–4 tests ported | |

## Files

- `kont_h.py`: the evaluator. It starts as Kont's `kont.py` without `try`, generators
  and call/cc, and without their `fail` and `gen` parameters. Tests use only its
  `run(expr, env)` function and its `KontError` and `KontSyntaxError` classes.
- `test_core.py`: the core language, from Kont's tests. Passes from the start.
- `test_handlers.py`: milestone 1.

Run from the repository root: `uv run pytest kont-h`.

## Built-in errors

An unbound variable, calling a non-function, the wrong number of arguments, `+ - * <` on
anything but ints, and an operation that no handler handles: `run()` raises
`KontError`, and the program can't catch them. Every such error goes through
`error()` in `kont_h.py`, so that a later milestone can make them catchable in one place
(by *performing* an operation instead).

## New syntax

| Syntax | Meaning |
|--------|---------|
| `("perform", "op", a1, ..., an)` | evaluate the arguments left to right, then perform operation `op` with them |
| `("handle", body, clause, ...)` | evaluate `body` with this handler active |
| `("return", "x", e)` | clause: when `body` finishes with a value, bind it to `x` and evaluate `e`. Optional: without one, the body's value is the `handle`'s value |
| `("op", "name", ["a", "b"], "k", e)` | clause: when the body performs `name`, bind its arguments to `a`, `b` and its continuation to `k`, and evaluate `e` |

`("call", k, v)` resumes: the body continues as if the `perform` had returned `v`. A
continuation takes exactly one argument. Resume with `()` when there's nothing to return.

## The rules (Koka's)

- **The nearest handler wins.** `perform` goes to the innermost active `handle` that has a
  clause for the operation, skipping those that don't.
- **Dynamic, like `try`:** a function body performs to the handler active when it is
  *called*, not where it was *written*.
- **A clause's value is the `handle`'s value.** `k` is not called for you: the clause
  decides. Not calling it aborts the body, as with an exception: the rest of the body and
  the return clause never run.
- **`k` returns the handled rest of the body.** Calling `k` runs the body from the
  `perform` to the end, then the return clause, and gives that back to the clause.
  For example, `("+", ("call", "k", 2), 1)` adds 1 to the result of all that.
- **Deep handlers.** The rest of the body still runs under the same handler: its next
  `perform` goes to the same clauses.
- **Clauses run outside their own handler.** A `perform` inside a clause (or in the return
  clause) goes to the next handler out.
- **Clauses see the `handle`'s env**, plus their own parameters and `k`, not the body's
  local variables.
- **`k` is a value.** It can be called zero times, once, several times, or after the
  `handle` has returned, and it can be a program's value.

## Milestone 1: `handle` / `perform`

How to build it: the tests follow the Koka lessons, so the examples should be familiar.
Some questions to think about:

- `perform` has to find "the innermost active handler for this operation". In stage 3,
  `raise` found "the `try` active now" through a parameter of `eval_k`. What does a
  handler need to keep, and where?
- What does `k` have to contain? Calling it must run the rest of the body *up to the
  `handle`* (not the rest of the whole program, like call/cc), and then come back to
  whoever called `k`.
- When the body finishes, where does its value go? The first time, to the `handle`'s
  own `k`. But after a resume, to the clause that called `k`, which can be somewhere
  else entirely. Storing "where to return" as a mutable field of the handler, updated by each
  resume, looks attractive, as with stage 4's `caller_k`. One test breaks it: it
  re-enters a continuation from inside the body that the same continuation is running.
  Hint: the stack of active handlers, each with the place to return to, is itself a
  continuation (a *metacontinuation*).
- Thunks: resuming is a continuation call like any other (stage 2's rule). One test
  performs 100,000 times in a loop. Another raises from 100,000 levels deep.
- The trampoline tells thunks from values with `callable()`. A continuation can be a
  program's value. What should it be in Python, then?
