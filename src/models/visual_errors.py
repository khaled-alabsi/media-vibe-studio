"""The errors of turning a scene's visual spec into a picture; their text is shown to the model that wrote it."""

from __future__ import annotations


class DiagramSyntaxError(ValueError):
    """The diagram source breaks the supported subset; the message names the line and how to write it instead."""

    def __init__(self,
                 line_number: int,
                 line_text: str,
                 problem: str):
        self.line_number = line_number
        self.line_text = line_text
        self.problem = problem
        super().__init__(f"line {line_number} `{line_text.strip()}`: {problem}")


class DiagramLayoutError(RuntimeError):
    """Graphviz could not lay the graph out, or is not installed."""


class ExpressionError(ValueError):
    """A plot expression uses something outside the allow-list, or cannot be evaluated where it is drawn."""


class CustomCodeError(ValueError):
    """LLM-written scene code breaks a rule of the sandbox: an import, a name or a shape it may not use."""
