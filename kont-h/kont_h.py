# The Kont-H evaluator: Kont's core (stages 1-2, unit, and stage 3's error
# checks) with no try/raise, generators or call/cc. See README.md.
# Tests only call run(expr, env) and catch KontError, so everything else here
# can change freely.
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
    "handle",
    "perform",
}


class KontSyntaxError(Exception):
    """The program itself is malformed (bad AST shape, bad variable name, ...)."""


class KontError(Exception):
    """A run-time error in the program: an unbound variable, calling a
    non-function, an unhandled operation, ... Fatal for now."""


def error(message):
    # Every run-time error goes through here, so that making them catchable
    # later (by performing an operation instead) is a change in one place.
    raise KontError(message)


def check_eval_input(expr, env) -> bool:
    return isinstance(expr, (int, bool, str, tuple)) and isinstance(env, dict)


def check_varname(var_name: str) -> bool:
    return (
        isinstance(var_name, str) and var_name not in OPS and var_name not in KEYWORDS
    )


@dataclass(eq=False)
class Closure:
    params: list
    body: object
    env: dict


@dataclass(eq=False)
class Continuation:
    k: object


@dataclass(eq=False)
class Handler:
    params: list
    body: object
    env: dict
    cont_name: str


@dataclass
class Frame:
    k_out: object
    handlers: dict[str, Handler]


def apply_op_k(op_name, lhs, rhs, k, mk):
    assert op_name in OPS
    if op_name in ("+", "-", "*", "<"):
        # Both operands should be int
        if type(lhs) is not int:
            return error(f"got an unexpected argument {lhs} for an operator {op_name}")
        if type(rhs) is not int:
            return error(f"got an unexpected argument {rhs} for an operator {op_name}")
    elif op_name == "==":
        # Prevent "1 == True" to be true
        if type(lhs) is not type(rhs):
            return k(False, mk)
    else:
        assert False
    op = OPS[op_name]
    return k(op(lhs, rhs), mk)


def apply_fn_k(fn, args, k, mk):
    if isinstance(fn, Continuation):
        if len(args) != 1:
            return error(f"expected 1 argument for a continuation, got {len(args)}")
        arg = args[0]
        return fn.k(arg, k, mk)
    if not isinstance(fn, Closure):
        return error(f"calling a non-function {fn}")
    if len(fn.params) != len(args):
        return error(f"expected {len(fn.params)} arguments, got {len(args)}")
    return eval_k(fn.body, {**fn.env, **dict(zip(fn.params, args))}, k, mk)


def search_frame(eff_name, mk):
    saved_mk = ()
    while mk:
        frame, mk = mk
        if eff_name in frame.handlers:
            return frame, saved_mk, mk
        saved_mk = (frame, saved_mk)
    return None, saved_mk, mk


def push_frames(saved_mk, mk):
    while saved_mk:
        frame, saved_mk = saved_mk
        mk = (frame, mk)
    return mk


def handle_effect_k(eff_name, env, args, k, mk):
    frame, saved_mk, mk = search_frame(eff_name, mk)
    if not frame:
        return error(f"Unhandled effect {eff_name}")

    hs = frame.handlers
    h = hs[eff_name]
    assert isinstance(h, Handler)

    if len(h.params) != len(args):
        return error(f"expected {len(h.params)} arguments, got {len(args)}")

    def cont(v, k2, mk):
        frame = Frame(k_out=k2, handlers=hs)
        mk = (frame, mk)
        mk = push_frames(saved_mk, mk)
        return lambda: k(v, mk)

    new_env = h.env.copy()
    new_env[h.cont_name] = Continuation(cont)

    return eval_k(h.body, {**new_env, **dict(zip(h.params, args))}, frame.k_out, mk)


def eval_list_k(lst, env, k, mk, elst=()):
    if not lst:
        return lambda: k(elst, mk)
    x, *rest = lst

    def eval_rest_k(x, mk):
        return eval_list_k(rest, env, k, mk, elst + (x,))

    return eval_k(x, env, eval_rest_k, mk)


def pop_mk(v, mk):
    frame, rest = mk
    return frame.k_out(v, rest)


def eval_k(expr, env, k, mk):
    assert callable(k)
    if not check_eval_input(expr, env):
        raise KontSyntaxError("Invalid program or environment")
    # Integer
    if isinstance(expr, int) and not isinstance(expr, bool):
        return lambda: k(expr, mk)
    # Bool
    if isinstance(expr, bool):
        return lambda: k(expr, mk)
    # Unit
    if expr == ():
        return lambda: k(expr, mk)
    # Variable
    if isinstance(expr, str):
        var_name = expr
        if not check_varname(var_name):
            raise KontSyntaxError(f"Invalid variable name {var_name}")
        if var_name not in env:
            return error(f"unbound variable {var_name}")
        return lambda: k(env[var_name], mk)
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
                lambda lhs, mk: eval_k(
                    expr[2],
                    env,
                    lambda rhs, mk: lambda: apply_op_k(op_name, lhs, rhs, k, mk),
                    mk,
                ),
                mk,
            )

        if e0 not in KEYWORDS:
            raise KontSyntaxError(f"Unknown keyword: {e0}")
        if e0 == "if":

            def cond_k(cond, mk):
                if cond:
                    return eval_k(expr[2], env, k, mk)
                else:
                    return eval_k(expr[3], env, k, mk)

            return eval_k(expr[1], env, cond_k, mk)
        if e0 == "let":
            var_name = expr[1]
            if not check_varname(var_name):
                raise KontSyntaxError(f"Invalid variable name {var_name}")

            def resume(e, mk):
                new_env = env.copy()
                new_env[var_name] = e
                return eval_k(expr[3], new_env, k, mk)

            return eval_k(expr[2], env, resume, mk)
        if e0 == "letrec":
            fn_name = expr[1]
            if not check_varname(fn_name):
                raise KontSyntaxError(f"Invalid variable name {fn_name}")
            if not isinstance(expr[2], tuple) or not expr[2] or expr[2][0] != "fn":
                raise KontSyntaxError("letrec should define a function")
            new_env = env.copy()

            def resume(fn, mk):
                assert isinstance(fn, Closure)
                new_env[fn_name] = fn
                return eval_k(expr[3], new_env, k, mk)

            return eval_k(expr[2], new_env, resume, mk)
        if e0 == "fn":
            params = expr[1]
            body = expr[2]
            return lambda: k(Closure(params, body, env), mk)
        if e0 == "call":

            def resume(fn, mk):
                return eval_list_k(
                    expr[2:],
                    env,
                    lambda args, mk: apply_fn_k(fn, args, k, mk),
                    mk,
                )

            return eval_k(expr[1], env, resume, mk)
        if e0 == "handle":
            if len(expr) < 2:
                raise KontSyntaxError("handle without a body")
            handler_body = expr[1]

            hs = {}
            return_clause = None
            for clause in expr[2:]:
                if clause[0] == "return":
                    if len(clause) < 3:
                        raise KontSyntaxError("return without a body")
                    var_name, return_body = clause[1], clause[2]
                    if not check_varname(var_name):
                        raise KontSyntaxError(f"Invalid variable name {var_name}")
                    return_clause = (var_name, return_body)
                elif clause[0] == "op":
                    eff_name = clause[1]
                    params = clause[2]
                    cont_name = clause[3]
                    body = clause[4]

                    if not isinstance(params, list):
                        raise KontSyntaxError("parameters must be a list")

                    hs[eff_name] = Handler(
                        params=params,
                        body=body,
                        env=env,
                        cont_name=cont_name,
                    )
                else:
                    raise KontSyntaxError(f"Unknown clause {clause[0]}")
            if return_clause is None:
                resume = pop_mk
            else:
                var_name, return_body = return_clause

                def resume(v, mk):
                    frame, rest = mk  # pop
                    new_env = env.copy()
                    new_env[var_name] = v
                    return eval_k(return_body, new_env, frame.k_out, rest)

            frame = Frame(k_out=k, handlers=hs)
            return eval_k(handler_body, env, resume, (frame, mk))
        if e0 == "perform":
            if len(expr) < 2:
                raise KontSyntaxError("perform without an operation")
            eff_name = expr[1]
            args = expr[2:]
            return eval_list_k(
                args,
                env,
                lambda args, mk: handle_effect_k(eff_name, env, args, k, mk),
                mk,
            )
    assert False


def run(expr, env=None):
    """Evaluate a program and return its value. The stable entry point for tests.
    Run-time errors propagate as KontError."""
    step = eval_k(expr, dict(env or {}), lambda v, mk: v, ())
    while callable(step):
        step = step()
    return step
