# The CPS evaluator. It grows with every stage; see README.md.
# Tests only call run(expr, env), so everything else here can change freely.
import operator
from dataclasses import dataclass

OPS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "<": operator.lt,
    "==": operator.eq,
}

KEYWORDS = {
    "if",
    "let",
    "letrec",
    "fn",
    "call",
    "try",
    "raise",
    "generator",
    "yield",
    "next",
    "call/cc",
}


class KontSyntaxError(Exception):
    pass


class UncaughtError(Exception):
    def __init__(self, v):
        super().__init__(v)
        self.value = v


def check_eval_input(expr, env) -> bool:
    return isinstance(expr, (int, bool, str, tuple)) and isinstance(env, dict)


def check_varname(var_name: str) -> bool:
    return (
        isinstance(var_name, str) and var_name not in OPS and var_name not in KEYWORDS
    )


@dataclass
class KontError:
    message: str


@dataclass(eq=False)
class Closure:
    params: list
    body: object
    env: dict


@dataclass(eq=False)
class Generator:
    on_next: object = None
    caller_k: object = None
    fail: object = None


@dataclass(eq=False)
class Continuation:
    k: object


def apply_op_k(op_name, lhs, rhs, k, fail):
    assert op_name in OPS
    if op_name in ("+", "-", "*", "<"):
        # Both operands should be int
        if type(lhs) is not int:
            e = KontError(f"got an unexpected argument {lhs} for an operator {op_name}")
            return fail(e)
        if type(rhs) is not int:
            e = KontError(f"got an unexpected argument {rhs} for an operator {op_name}")
            return fail(e)
    elif op_name == "==":
        # Prevent "1 == True" to be true
        if type(lhs) is not type(rhs):
            return k(False)
    else:
        assert False
    op = OPS[op_name]
    return k(op(lhs, rhs))


def apply_fn_k(fn, args, k, fail, gen):
    if isinstance(fn, Continuation):
        if not len(args) == 1:
            e = KontError(f"expected 1 argument for a continuation, got {len(args)}")
            return fail(e)
        return fn.k(*args)
    if not isinstance(fn, Closure):
        e = KontError(f"calling a non-function {fn}")
        return fail(e)
    if len(fn.params) != len(args):
        e = KontError(f"expected {len(fn.params)} arguments, got {len(args)}")
        return fail(e)
    return eval_k(fn.body, {**fn.env, **dict(zip(fn.params, args))}, k, fail, gen)


def eval_list_k(lst, env, k, fail, gen, elst=()):
    if not lst:
        return lambda: k(elst)
    x, *rest = lst

    def eval_rest_k(x):
        return eval_list_k(rest, env, k, fail, gen, elst + (x,))

    return eval_k(x, env, eval_rest_k, fail, gen)


def eval_k(expr, env, k, fail, gen):
    assert callable(k) and callable(fail)
    assert isinstance(gen, (Generator, type(None)))
    if not check_eval_input(expr, env):
        raise KontSyntaxError("Invalid program or environment")
    # Integer
    if isinstance(expr, int) and not isinstance(expr, bool):
        return lambda: k(expr)
    # Bool
    if isinstance(expr, bool):
        return lambda: k(expr)
    # Unit
    if expr == ():
        return lambda: k(expr)
    # Variable
    if isinstance(expr, str):
        var_name = expr
        if not check_varname(var_name):
            raise KontSyntaxError(f"Invalid variable name {var_name}")
        if var_name not in env:
            e = KontError(f"unbound variable {var_name}")
            return fail(e)
        return lambda: k(env[var_name])
    # Compound
    if isinstance(expr, tuple):
        e0 = expr[0]
        if not isinstance(e0, str):
            raise KontSyntaxError
        # Operator
        if e0 in OPS:
            if not len(expr) == 3:
                raise KontSyntaxError(
                    f"{len(expr) - 1} arguments given to operator {e0}"
                )
            op_name = e0
            return eval_k(
                expr[1],
                env,
                lambda lhs: eval_k(
                    expr[2],
                    env,
                    lambda rhs: lambda: apply_op_k(op_name, lhs, rhs, k, fail),
                    fail,
                    gen,
                ),
                fail,
                gen,
            )

        if e0 not in KEYWORDS:
            raise KontSyntaxError(f"Unknown keyword: {e0}")
        if e0 == "if":

            def cond_k(cond):
                if cond:
                    return eval_k(expr[2], env, k, fail, gen)
                else:
                    return eval_k(expr[3], env, k, fail, gen)

            return eval_k(expr[1], env, cond_k, fail, gen)
        if e0 == "let":
            var_name = expr[1]
            if not check_varname(var_name):
                raise KontSyntaxError(f"Invalid variable name {var_name}")

            def resume(e):
                new_env = env.copy()
                new_env[var_name] = e
                return eval_k(expr[3], new_env, k, fail, gen)

            return eval_k(expr[2], env, resume, fail, gen)
        if e0 == "letrec":
            fn_name = expr[1]
            if not check_varname(fn_name):
                raise KontSyntaxError(f"Invalid variable name {fn_name}")
            if not isinstance(expr[2], tuple) or not expr[2] or expr[2][0] != "fn":
                raise KontSyntaxError("letrec should define a function")
            new_env = env.copy()

            def resume(fn):
                assert isinstance(fn, Closure)
                new_env[fn_name] = fn
                return eval_k(expr[3], new_env, k, fail, gen)

            return eval_k(expr[2], new_env, resume, fail, gen)
        if e0 == "fn":
            params = expr[1]
            body = expr[2]
            return lambda: k(
                Closure(
                    params,
                    body,
                    env,
                )
            )
        if e0 == "call":
            # expr[1]: fn
            # expr[2:]: args

            def resume(fn):
                return eval_list_k(
                    expr[2:],
                    env,
                    lambda args: apply_fn_k(fn, args, k, fail, gen),
                    fail,
                    gen,
                )

            return eval_k(expr[1], env, resume, fail, gen)
        if e0 == "try":
            err_name = expr[2]
            if not check_varname(err_name):
                raise KontSyntaxError(f"Invalid variable name {err_name}")

            def inner_fail(v):
                new_env = env.copy()
                new_env[err_name] = v
                return eval_k(expr[3], new_env, k, fail, gen)

            return eval_k(expr[1], env, k, inner_fail, gen)
        if e0 == "raise":
            return eval_k(expr[1], env, fail, fail, gen)
        if e0 == "generator":
            body = expr[1]
            g = Generator()

            def finished():
                e = KontError("generator exhausted")
                return g.fail(e)

            def exhausted(_v):
                g.on_next = finished
                return finished()

            def inner_fail(e):
                # Error in a generator discards a remaining continuation
                g.on_next = finished
                return g.fail(e)

            g.on_next = lambda: eval_k(body, env, exhausted, inner_fail, g)
            return lambda: k(g)
        if e0 == "yield":

            def resume(v):
                if gen is None:
                    e = KontError("yield outside a generator")
                    return fail(e)
                gen.on_next = lambda: k(v)
                return gen.caller_k(v)

            return eval_k(expr[1], env, resume, fail, gen)
        if e0 == "next":

            def resume(g):
                if not isinstance(g, Generator):
                    e = KontError("next on a non-generator")
                    return fail(e)
                g.caller_k = k
                g.fail = fail
                return g.on_next()

            return eval_k(expr[1], env, resume, fail, gen)
        if e0 == "call/cc":

            def resume(fn):
                if not isinstance(fn, Closure) and not isinstance(fn, Continuation):
                    e = KontError("call/cc on a non-function/continuation")
                    return fail(e)
                cont = Continuation(k)
                return apply_fn_k(fn, [cont], k, fail, gen)

            return eval_k(expr[1], env, resume, fail, gen)
    assert False


def run(expr, env=None):
    """Evaluate a program and return its value. The stable entry point for tests."""

    def raise_uncaught_error(v):
        raise UncaughtError(v)

    step = eval_k(expr, dict(env or {}), lambda v: v, raise_uncaught_error, None)
    while callable(step):
        step = step()
    return step
