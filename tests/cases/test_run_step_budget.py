# <!-- sync: seed/cases.test_run_step_budget v2 -->
"""The whole run's graph gets its own step budget, never one attempt's.

The run's graph takes one step per item plus one per phase, so its steps grow with the work. The
per-attempt `recursion_limit` bounds one attempt's inner loop and stays small. Handed that limit, every
run over about 75 items stopped with a GraphRecursionError before its first model call.
"""

import ast
from pathlib import Path

from support import harness

import config

RUN_COMMAND = Path(__file__).resolve().parents[2] / "src" / "cli" / "run_command.py"


def _find_graph_invoke_limits() -> list[str]:
    """The source text of every `recursion_limit` value the run command hands to a graph's `invoke`."""

    tree = ast.parse(RUN_COMMAND.read_text(encoding="utf-8"))
    limits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "invoke":
            for argument in node.args:
                if isinstance(argument, ast.Dict):
                    for key, value in zip(argument.keys, argument.values):
                        if isinstance(key, ast.Constant) and key.value == "recursion_limit":
                            limits.append(ast.unparse(value))

    return limits


def test_the_run_step_budget_is_far_above_the_attempt_limit():
    budgets = config.Settings().budgets
    harness.check("the run step budget exists and is at least 100 attempt limits",
                  getattr(budgets, "run_steps", 0) >= 100 * budgets.recursion_limit, str(budgets))
    harness.check("and it binds from the local file's camelCase key",
                  config.Settings(budgets={"runSteps": 5000}).budgets.run_steps == 5000)


def test_a_run_step_budget_of_zero_is_refused():
    try:
        config.Budgets(run_steps=0)
        is_refused = False
    except ValueError:
        is_refused = True
    harness.check("a run step budget of zero is refused, never a run that stops at its first step", is_refused)


def test_the_run_graph_is_given_the_run_step_budget():
    limits = _find_graph_invoke_limits()
    harness.check("the run command invokes its graph once, with a step limit", len(limits) == 1, str(limits))
    harness.check("that limit is the run's own budget", all("run_steps" in limit for limit in limits), str(limits))
