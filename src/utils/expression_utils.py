"""Evaluate a function of x written by a model, safely: a parsed allow-list of operators and functions, never `eval`."""

from __future__ import annotations

import ast
import math

from models.visual_errors import ExpressionError

ALLOWED_FUNCTIONS = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "exp": math.exp, "log": math.log,
                     "sqrt": math.sqrt, "abs": abs, "tanh": math.tanh}  # what the storyboarder is told it may use
ALLOWED_NAMES = {"pi": math.pi, "e": math.e}                  # constants, besides the variable `x`
BINARY_OPERATORS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
                    ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}  # + - * / **
SAMPLE_COUNT = 121                                            # points per curve; smooth at plot size
MIN_VISIBLE_SHARE = 0.6                                       # a curve must stay inside the y range on 60% of its x range


def parse_expression(text: str) -> ast.Expression:
    """Give me the parsed expression, refusing every name, call or operator outside the allow-list."""

    try:
        tree = ast.parse(text.replace("^", "**"), mode="eval")
    except SyntaxError as broken:
        raise ExpressionError(f"`{text}` is not a valid expression: {broken.msg}") from broken
    called_names = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            continue
        if isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.USub, ast.UAdd, ast.Load)):
            continue
        if isinstance(node, tuple(BINARY_OPERATORS)):
            continue
        if isinstance(node, ast.Name) and (node.id == "x" or node.id in ALLOWED_NAMES
                                           or (node.id in ALLOWED_FUNCTIONS and id(node) in called_names)):
            continue
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ALLOWED_FUNCTIONS
                and len(node.args) == 1 and not node.keywords):
            continue
        raise ExpressionError(f"`{text}` uses `{ast.dump(node)[:40]}`; allowed are x, numbers, + - * / **, "
                              f"{', '.join(sorted(ALLOWED_FUNCTIONS))}, pi, e")

    return tree


def _evaluate(node: ast.AST,
              x: float) -> float:
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, x)
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return x if node.id == "x" else ALLOWED_NAMES[node.id]
    if isinstance(node, ast.UnaryOp):
        value = _evaluate(node.operand, x)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp):
        return BINARY_OPERATORS[type(node.op)](_evaluate(node.left, x), _evaluate(node.right, x))
    if isinstance(node, ast.Call):
        return ALLOWED_FUNCTIONS[node.func.id](*(_evaluate(argument, x) for argument in node.args))

    raise ExpressionError(f"cannot evaluate {ast.dump(node)[:40]}")


def evaluate_at(tree: ast.Expression,
                x: float) -> float | None:
    """Give me f(x), or None where it is undefined (a log of a negative, a division by zero)."""

    try:
        value = _evaluate(tree, x)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError):
        return None
    if isinstance(value, complex):
        return None

    return value if math.isfinite(value) else None


def sample_curve(text: str,
                 x_range: list[float],
                 y_range: list[float]) -> list[list[float]]:
    """Give me the curve's points inside the y range, the longest unbroken run of them; raise when it barely shows."""

    if len(x_range) != 2 or len(y_range) != 2:
        raise ExpressionError("x_range and y_range must each hold exactly [min, max]")
    tree = parse_expression(text)
    low, high = x_range
    step = (high - low) / (SAMPLE_COUNT - 1)
    runs, current = [], []
    for index in range(SAMPLE_COUNT):
        x = low + step * index
        y = evaluate_at(tree, x)
        if y is not None and y_range[0] <= y <= y_range[1]:
            current.append([round(x, 4), round(y, 4)])
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    longest = max(runs, key=len) if runs else []
    if len(longest) < MIN_VISIBLE_SHARE * SAMPLE_COUNT:
        raise ExpressionError(f"`{text}` stays inside y_range {y_range} on only {len(longest)} of {SAMPLE_COUNT} "
                              f"points of x_range {x_range}; widen y_range or narrow x_range")

    return longest


def calculate_slope(text: str,
                    x: float) -> float:
    """Give me f'(x) by a central difference, for drawing a tangent."""

    tree = parse_expression(text)
    step = 1e-4
    after, before = evaluate_at(tree, x + step), evaluate_at(tree, x - step)
    if after is None or before is None:
        raise ExpressionError(f"`{text}` has no slope at x={x}")
    slope = (after - before) / (2 * step)                     # f'(x) = (f(x + h) - f(x - h)) / 2h

    return slope
