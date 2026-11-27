"""After a script answer: ask the fact critic about it, and write the critic's issues where the script's check reads
them. A critic that gives no answer checks nothing, and the script is judged by code alone."""

from __future__ import annotations

import json

from models import output_contract
from models.attempt_request import AttemptRequest
from models.run_context import RunContext
from services import call_log_service
from services import chain_dispatch_service
from services import run_input_service
from services import validation_service
from utils import json_store_utils

CRITIC_ROLE = "critic"                                        # the role whose model checks the narration's facts
FACT_CHECK_KIND = "fact-check"                                # its message builder and answer schema

__all__ = ["check_script_facts"]


def _read_paragraphs(run_input: dict) -> dict[str, str]:
    """The document's paragraphs by id (`p017`) on a document run, so the critic judges against the source; empty on a
    topic run."""

    return {paragraph["id"]: paragraph["text"] for paragraph in run_input.get("paragraphs") or []}


def check_script_facts(ctx: RunContext,
                       request: AttemptRequest) -> None:
    """Ask the critic about the script this attempt wrote; its issues go to `02_fact_check.json`."""

    output_root = ctx.paths.output_root
    (output_root / output_contract.FACT_CHECK_FILE).unlink(missing_ok=True)
    script_path = output_root / output_contract.SCRIPT_FILE
    if not script_path.is_file():
        return
    # the critic is the costly check: asked only for a script the code checks (animations, markup, language) pass, since
    # those refuse it anyway and the critic would judge a text about to change. Its minor issues are recorded, never
    # refused; a major one (the viewer would learn something false) refuses the script within its attempts
    if not validation_service.validate_script_by_code(ctx).is_acceptable:
        ctx.log.info("      fact check skipped: the script's code checks refuse it first")
        return
    run_input = run_input_service.read_run_input(output_root)
    critic_request = AttemptRequest(job_kind=FACT_CHECK_KIND, attempt=request.attempt, repository=request.repository,
                                    module=request.module, paths=request.paths, ignore=request.ignore,
                                    inputs={"outline": json.loads(ctx.paths.loop_items.read_text(encoding="utf-8")),
                                            "script": json_store_utils.read_json(script_path),
                                            "paragraphs": _read_paragraphs(run_input),
                                            "output_kind": run_input["outputKind"]})
    messages = chain_dispatch_service.build_messages(critic_request)
    result = chain_dispatch_service.invoke_chain(ctx.model, CRITIC_ROLE, FACT_CHECK_KIND, messages)
    where = {"phase": "script", "slug": None, "attempt": request.attempt, "kind": FACT_CHECK_KIND}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      fact check no answer ({reason}); script judged by code")
        return
    issue_list = result.parsed.get("issues", [])
    major = sum(issue.get("severity") == "major" for issue in issue_list)
    json_store_utils.write_json(output_root / output_contract.FACT_CHECK_FILE, result.parsed)
    ctx.log.info(f"      fact check: {len(issue_list)} issue(s), {major} major; the minor ones recorded in "
                 f"{output_contract.FACT_CHECK_FILE}, a major one refuses the script")
    for issue in issue_list:
        ctx.log.warning(f"        {issue.get('scene')} animation {issue.get('animation')} ({issue.get('severity')}): "
                        f"{issue.get('detail')}")
