# The Kont-H evaluator: Kont's core (stages 1-2, unit, and stage 3's error
# checks) with no try/raise, generators or call/cc. See README.md.
# Tests only call run(expr, env) and catch KontError, so everything else here
# can change freely.
import operator
from dataclasses import dataclass

BINOPS = {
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
        isinstance(var_name, str)
        and var_name not in BINOPS
        and var_name not in KEYWORDS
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
class Clause:
    params: list
    body: object
    env: dict
    cont_name: str


@dataclass
class Frame:
    k_out: object
    clauses: dict[str, Clause]


def apply_binop_k(binop, lhs, rhs, k, mk):
    assert binop in BINOPS
    if binop in ("+", "-", "*", "<"):
        # Both operands should be int
        if type(lhs) is not int:
            return error(f"got an unexpected argument {lhs} for an operator {binop}")
        if type(rhs) is not int:
            return error(f"got an unexpected argument {rhs} for an operator {binop}")
    elif binop == "==":
        # Prevent "1 == True" to be true
        if type(lhs) is not type(rhs):
            return k(False, mk)
    else:
        assert False
    fn = BINOPS[binop]
    return k(fn(lhs, rhs), mk)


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


def search_frame(op_name, mk):
    inner = ()
    while mk:
        frame, outer = mk
        if op_name in frame.clauses:
            return frame, inner, outer
        inner = (frame, inner)
        mk = outer
    return None, inner, mk


def push_frames(inner, mk):
    while inner:
        frame, inner = inner
        mk = (frame, mk)
    return mk


def bind(clause, args, k):
    env = {**clause.env, clause.cont_name: k}
    return {**env, **dict(zip(clause.params, args))}


def perform_k(op_name, args, k, mk):
    frame, inner, outer = search_frame(op_name, mk)
    if not frame:
        return error(f"Unhandled effect {op_name}")

    clause = frame.clauses[op_name]

    if len(clause.params) != len(args):
        return error(f"expected {len(clause.params)} arguments, got {len(args)}")

    def resume(v, k_caller, mk_caller):
        new_frame = Frame(k_out=k_caller, clauses=frame.clauses)
        return lambda: k(v, push_frames(inner, (new_frame, mk_caller)))

    env = bind(clause, args, Continuation(resume))
    return eval_k(clause.body, env, frame.k_out, outer)


def eval_list_k(lst, env, k, mk, elst=()):
    if not lst:
        return lambda: k(elst, mk)
    x, *rest = lst

    def eval_rest_k(x, mk):
        return eval_list_k(rest, env, k, mk, elst + (x,))

    return eval_k(x, env, eval_rest_k, mk)


def pop_mk(v, mk):
    frame, outer = mk
    return frame.k_out(v, outer)


def make_clauses(clause_exprs, env):
    """Build Clause objects from the clause ASTs.
    Returns (clauses, return_clause); return_clause is (var_name, body) or None."""
    clauses = {}
    return_clause = None
    for clause_expr in clause_exprs:
        if clause_expr[0] == "return":
            if len(clause_expr) < 3:
                raise KontSyntaxError("return without a body")
            var_name, return_body = clause_expr[1], clause_expr[2]
            if not check_varname(var_name):
                raise KontSyntaxError(f"Invalid variable name {var_name}")
            return_clause = (var_name, return_body)
        elif clause_expr[0] == "op":
            op_name = clause_expr[1]
            params = clause_expr[2]
            cont_name = clause_expr[3]
            body = clause_expr[4]

            if not isinstance(params, list):
                raise KontSyntaxError("parameters must be a list")

            clauses[op_name] = Clause(
                params=params,
                body=body,
                env=env,
                cont_name=cont_name,
            )
        else:
            raise KontSyntaxError(f"Unknown clause {clause_expr[0]}")
    return clauses, return_clause


def make_return_k(return_clause, env):
    """Build the continuation for when the handle body returns a value."""
    if return_clause is None:
        return pop_mk
    var_name, return_body = return_clause

    def return_k(v, mk):
        frame, outer = mk
        return eval_k(return_body, {**env, var_name: v}, frame.k_out, outer)

    return return_k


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
    ### Compound
    if not isinstance(expr, tuple):
        raise KontSyntaxError(f"Invalid expression {expr}")
    e0 = expr[0]
    if not isinstance(e0, str):
        raise KontSyntaxError

    # Operator
    if e0 in BINOPS:
        if not len(expr) == 3:
            raise KontSyntaxError(f"{len(expr) - 1} arguments given to operator {e0}")
        binop = e0
        return eval_k(
            expr[1],
            env,
            lambda lhs, mk: eval_k(
                expr[2],
                env,
                lambda rhs, mk: lambda: apply_binop_k(binop, lhs, rhs, k, mk),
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

        def then_k(e, mk):
            new_env = env.copy()
            new_env[var_name] = e
            return eval_k(expr[3], new_env, k, mk)

        return eval_k(expr[2], env, then_k, mk)
    if e0 == "letrec":
        fn_name = expr[1]
        if not check_varname(fn_name):
            raise KontSyntaxError(f"Invalid variable name {fn_name}")
        if not isinstance(expr[2], tuple) or not expr[2] or expr[2][0] != "fn":
            raise KontSyntaxError("letrec should define a function")
        new_env = env.copy()

        def then_k(fn, mk):
            assert isinstance(fn, Closure)
            new_env[fn_name] = fn
            return eval_k(expr[3], new_env, k, mk)

        return eval_k(expr[2], new_env, then_k, mk)
    if e0 == "fn":
        params = expr[1]
        body = expr[2]
        return lambda: k(Closure(params, body, env), mk)
    if e0 == "call":

        def then_k(fn, mk):
            return eval_list_k(
                expr[2:],
                env,
                lambda args, mk: apply_fn_k(fn, args, k, mk),
                mk,
            )

        return eval_k(expr[1], env, then_k, mk)
    if e0 == "handle":
        if len(expr) < 2:
            raise KontSyntaxError("handle without a body")
        body = expr[1]
        clauses, return_clause = make_clauses(expr[2:], env)
        return_k = make_return_k(return_clause, env)
        frame = Frame(k_out=k, clauses=clauses)
        return eval_k(body, env, return_k, (frame, mk))
    if e0 == "perform":
        if len(expr) < 2:
            raise KontSyntaxError("perform without an operation")
        op_name = expr[1]
        args = expr[2:]
        return eval_list_k(
            args,
            env,
            lambda args, mk: perform_k(op_name, args, k, mk),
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
