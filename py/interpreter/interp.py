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

KEYWORDS = {"if", "let", "letrec", "fn", "call", "try", "raise"}


class UncaughtError(Exception):
    def __init__(self, v):
        self.value = v


def check_varname(var_name: str) -> bool:
    return (
        isinstance(var_name, str) and var_name not in OPS and var_name not in KEYWORDS
    )


@dataclass
class Closure:
    params: list
    body: object
    env: dict


def eval_list_k(lst, env, k, fail, elst=()):
    if not lst:
        return lambda: k(elst)
    x, *rest = lst

    def eval_rest_k(x):
        return eval_list_k(rest, env, k, fail, elst + (x,))

    return eval_k(x, env, eval_rest_k, fail)


def eval_k(expr, env, k, fail):
    assert isinstance(expr, (int, bool, str, tuple))
    assert isinstance(env, dict)
    assert callable(k)
    # Integer
    if isinstance(expr, int) and not isinstance(expr, bool):
        return lambda: k(expr)
    # Bool
    if isinstance(expr, bool):
        return lambda: k(expr)
    # Variable
    if isinstance(expr, str):
        var_name = expr
        assert var_name not in OPS
        return lambda: k(env[var_name])
    # Compound
    if isinstance(expr, tuple):
        e0 = expr[0]
        assert isinstance(e0, str)
        # Operator
        if e0 in OPS:
            assert len(expr) == 3
            op_name = e0
            op = OPS[op_name]
            return eval_k(
                expr[1],
                env,
                lambda lhs: eval_k(
                    expr[2], env, lambda rhs: lambda: k(op(lhs, rhs)), fail
                ),
                fail,
            )

        assert e0 in KEYWORDS
        if e0 == "if":

            def cond_k(cond):
                if cond:
                    return eval_k(expr[2], env, k, fail)
                else:
                    return eval_k(expr[3], env, k, fail)

            return eval_k(expr[1], env, cond_k, fail)
        if e0 == "let":
            var_name = expr[1]
            assert check_varname(var_name)

            def resume(e):
                new_env = env.copy()
                new_env[var_name] = e
                return eval_k(expr[3], new_env, k, fail)

            return eval_k(expr[2], env, resume, fail)
        if e0 == "letrec":
            fn_name = expr[1]
            assert check_varname(fn_name)
            new_env = env.copy()

            def resume(fn):
                assert isinstance(fn, Closure)
                new_env[fn_name] = fn
                return eval_k(expr[3], new_env, k, fail)

            return eval_k(expr[2], new_env, resume, fail)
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
                assert isinstance(fn, Closure)
                return eval_list_k(
                    expr[2:],
                    env,
                    lambda args: eval_k(
                        fn.body, {**fn.env, **dict(zip(fn.params, args))}, k, fail
                    ),
                    fail,
                )

            return eval_k(expr[1], env, resume, fail)
        if e0 == "try":
            err_name = expr[2]
            assert isinstance(err_name, str)

            def inner_fail(v):
                new_env = env.copy()
                new_env[err_name] = v
                return eval_k(expr[3], new_env, k, fail)

            return eval_k(expr[1], env, k, inner_fail)
        if e0 == "raise":
            return eval_k(expr[1], env, fail, fail)
    assert False


def run(expr, env=None):
    """Evaluate a program and return its value. The stable entry point for tests."""

    def raise_uncaught_error(v):
        raise UncaughtError(v)

    step = eval_k(expr, dict(env or {}), lambda v: v, raise_uncaught_error)
    while callable(step):
        step = step()
    return step
