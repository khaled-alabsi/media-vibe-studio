"""How one model call ENDED, judged from the call log on disk. A pure function over bytes.

This runs before any check on the record, and a finding here is an early return: a call that was
cut short, or that produced thinking and no answer, has no record worth reading. Whatever record
an EARLIER attempt left on disk must not be judged as this attempt's.

Every code is a different cause with a different fix, which is why "the answer was empty" is not
one code. An empty answer after a `length` finish is an output budget too small for thinking plus
answer. A reply the program stopped because it repeated one passage is a loop, which a larger limit only
lengthens. An empty answer after a `stop` finish with thinking on disk is a model that never got to
the answer. An answer in prose is a model that ignored the structure it was asked for.
"""

from __future__ import annotations

from pathlib import Path

from models.validation_report import ValidationReport
from services import call_log_service
from utils import chain_response_utils

__all__ = ["validate_chain_response", "CUT_AT_LIMIT"]

# What Ollama and every OpenAI-compatible host report when the output cap ended the reply.
CUT_AT_LIMIT = "length"


def validate_chain_response(call_log_path: Path,
                            subject: str) -> ValidationReport:
    report = ValidationReport(subject=subject)

    # --- existence: always first, and always an early return ---------------------------------
    report.mark_ran("CALL_LOG_MISSING")
    if not call_log_path.is_file() or not call_log_path.stat().st_size:
        report.add("CALL_LOG_MISSING", f"{subject}: no model call was logged for this attempt",
                   fix="this is a playbook bug: the call node must write the call log before validation")

        return report

    response = call_log_service.read_call_log(call_log_path).get("response", {})

    report.mark_ran("MODEL_CALL_FAILED")
    if response.get("outcome") != "completed":
        report.add("MODEL_CALL_FAILED", f"{subject}: the model call raised: {response.get('detail', '')}",
                   fix="check that the model host is running and that the role's model is installed")

        return report

    report.mark_ran("RESPONSE_CUT_AT_LIMIT")
    if response.get("finishReason") == CUT_AT_LIMIT:
        report.add("RESPONSE_CUT_AT_LIMIT",
                   f"{subject}: the host ended the reply at its output limit after "
                   f"{response.get('outputTokens')} output tokens",
                   fix="raise the role's output limit: it bounds thinking plus answer, and thinking is spent first")

        return report

    report.mark_ran("RESPONSE_LOOPED")
    if response.get("finishReason") == chain_response_utils.LOOPED:
        report.add("RESPONSE_LOOPED",
                   f"{subject}: the reply wrote the same passage over and over, and the program stopped it after "
                   f"{len(response.get('thinking') or '')} characters of thinking",
                   fix="decide each point once and write the answer; never check or draft the same part again")

        return report

    report.mark_ran("RESPONSE_THINKING_ONLY")
    report.mark_ran("MODEL_NO_STRUCTURED_OUTPUT")
    if response.get("parsed") is None:
        if response.get("thinking") and not response.get("text"):
            report.add("RESPONSE_THINKING_ONLY",
                       f"{subject}: the reply holds {len(response['thinking'])} characters of thinking "
                       "and no answer",
                       fix="answer with the structure you were asked for, not only with reasoning")
        else:
            report.add("MODEL_NO_STRUCTURED_OUTPUT",
                       f"{subject}: the reply did not parse into the structure asked for "
                       f"({response.get('parsingError') or 'nothing was returned'})",
                       fix="return the structure through the function you were given, with every required field")

    return report
