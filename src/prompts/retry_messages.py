"""The note every retry carries: what the validator rejected in the last answer, in its own words."""

from __future__ import annotations

from langchain_core.prompts import PromptTemplate

from models.attempt_request import AttemptRequest

RETRY_NOTE = PromptTemplate.from_template("""\
YOUR PREVIOUS ANSWER WAS REJECTED. It was discarded, so answer in full again, fixing each point:
{findings}
""")
REPAIR_NOTE = PromptTemplate.from_template("""\
YOUR PREVIOUS ANSWER WAS REJECTED. It is kept and shown above; fix each point by editing it:
{findings}
""")                                                          # a repair edits the answer, never writes it again

__all__ = ["render_finding_lines", "render_previous_findings"]


def render_finding_lines(finding_list: list[dict]) -> str:
    """Give me one line for each finding: its code, what is wrong and how to fix it."""

    # `detail` and `fix` are the keys a stored finding carries: see `models/validation_report.py`.
    line_list = [f"  - {finding.get('code')}: {finding.get('detail', '')} -> {finding.get('fix', '')}".rstrip(" ->")
                 for finding in finding_list]

    return "\n".join(line_list)


def render_previous_findings(request: AttemptRequest,
                             is_repair: bool = False) -> str:
    """Give me the retry note for this attempt, or nothing on a first attempt. A repair's note says the answer is kept
    and edited, so it never contradicts the request's own "answer with the edits"."""

    if not request.findings:
        return ""

    return (REPAIR_NOTE if is_repair else RETRY_NOTE).format(findings=render_finding_lines(request.findings))
