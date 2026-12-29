"""Every module under `src/` is reached by this suite, or says in one line why it is not.

The hole this closes is the one nothing else can see. A suite is judged by what it asserts, and a
module no test ever names asserts nothing - it does not fail, it does not appear in a summary, and it
looks exactly like a module that is covered. Counting tests, lines or assertions will never find it,
because the gap is in what was never written.

`REACHED_THROUGH` is what keeps this honest rather than a rubber stamp. A module in it is not
excused - it is claimed to be exercised through something else, and the claim is written where a
reader can check it. **Every module this playbook adds needs a case file or an entry here**, and an
entry that no longer holds is a failure too: a module listed here that a test now imports directly
must lose its entry, or the map slowly becomes a list of things nobody looked at.

Parsed with `ast`, never grepped: an import inside a docstring or a comment is not an import, and a
coverage check that counts one is the same class of lie it exists to catch.
"""

from __future__ import annotations

import ast
from pathlib import Path

from support.harness import check

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
TESTS = ROOT / "tests"

# module -> how it is exercised without any test importing it. One line, checkable by a reader.
REACHED_THROUGH = {
    "prompts.picture_messages":
        "the picture writer's and critic's messages, built through chain_dispatch_service; test_picture_prompt asserts "
        "the scene, the whole video and the critic's points in each call's human message",
    "schemas.picture_prompt_record":
        "the picture writer's answer shape, parsed through chain_dispatch_service; test_picture_prompt's scripted "
        "descriptions pass through it",
    "schemas.picture_critique_record":
        "the picture critic's answer shape, parsed through chain_dispatch_service; test_picture_prompt's accept, revise "
        "and refuse answers pass through it",
    "agent_client.agent_result":
        "the carrier the engine's job handles are typed with; a chain pipeline fills that slot with "
        "models.chain_call_result, asserted in test_phase_nodes",
    "graph.nodes.retry_loop.nodes.capture_node":
        "a node of the chain subgraph; the call log it captures is asserted in test_chain_attempt_loop",
    "graph.nodes.retry_loop.nodes.record_node":
        "a node of the chain subgraph; the store rows it writes are asserted in test_chain_attempt_loop",
    "graph.nodes.retry_loop.nodes.snapshot_node":
        "a node of the chain subgraph; it claims the attempt directory every attempt writes into",
    "graph.nodes.retry_loop.nodes.validate_node":
        "a node of the chain subgraph; every acceptance and rejection goes through it",

    # Nothing in the suite drives these. Each one needs a case file: an entry here is a note that it
    # does not have one yet, never a decision that it does not need a test.
    "services.dry_run_service": "driven by the work node's dry run in test_phase_nodes",

    # The video pipeline's steps, every one driven end to end by test_pipeline_rehearsal (real graph, Kokoro, Manim,
    # ffmpeg; only the model is a fake), which asserts their outputs: the phases, the call counts, the retry note,
    # the finished video's checks.
    "graph.nodes.chain_attempt_loop.nodes.render_scene_node":
        "the attempt subgraph's post-call node; every scene of test_pipeline_rehearsal is compiled, rendered and "
        "reviewed through it",
    "models.presenter_errors": "raised by presenter_service and caught in test_presenter and test_model_server_kinds as "
                               "presenter_service.PresenterNotMade",
    "models.server_model_spec": "the carrier of a model's record; test_vidu_avatar and test_video_generation read every field the "
                                "studio shows from the records built with it",
    "models.picture_share_result": "the carrier of a finished video that shows the same photo; test_picture_share reads its name and "
                                   "files from the refusals built with it",
    "services.picture_share_service": "every refusal and every planned second use is asserted in test_picture_share through "
                                      "studio_project_service.list_shared_picture_refusals, the way the build calls it",
    "models.narration_pace": "built by narration_service.build_pace for every script request and check in "
                             "test_pipeline_rehearsal",
    "schemas.fact_check_record": "parses the fact critic's answer in test_pipeline_rehearsal; test_fact_check judges "
                                 "the file it becomes",
    "schemas.final_review_record": "parses the final critic's answer in test_pipeline_rehearsal; its summary is read "
                                   "back from the file it becomes",
    "prompts.retry_messages": "the retry note test_pipeline_rehearsal finds in the rejected scene's second request",
    "utils.json_store_utils": "every phase file, record and call log test_phase_files and test_phase_nodes read back went through it",
}


def _module_names() -> list[str]:
    """Every module under `src/` as a dotted name. A package with an empty `__init__` is not one."""

    names: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        parts = path.relative_to(SRC).with_suffix("").parts
        if any(part.startswith(".") or part == "__pycache__" for part in parts):
            continue
        if parts[-1] == "__init__":
            body = ast.parse(path.read_text(encoding="utf-8")).body
            code = [node for node in body
                    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))]
            if not code:
                continue                    # a namespace file with nothing in it to test
            parts = parts[:-1]
        if parts:
            names.append(".".join(parts))

    return names


def _imported_by_tests() -> set[str]:
    """Every module name the suite imports, however it spells the import."""

    found: set[str] = set()
    for path in sorted(TESTS.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module)
                for alias in node.names:
                    found.add(f"{node.module}.{alias.name}")     # `from services import x`
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name)

    return found


def test_no_module_ships_without_a_test_or_a_stated_reason():
    modules = _module_names()
    imported = _imported_by_tests()
    check("there are modules to check", len(modules) > 10, str(len(modules)))

    unreached = [name for name in modules
                 if name not in imported and name not in REACHED_THROUGH]
    check("every module is imported by a test or listed with the reason it is not",
          unreached == [], "\n".join(f"          {name}" for name in unreached))


def test_the_reasons_are_kept_current():
    modules = set(_module_names())
    imported = _imported_by_tests()

    gone = sorted(name for name in REACHED_THROUGH if name not in modules)
    check("no reason is given for a module that no longer exists", gone == [], str(gone))

    now_direct = sorted(name for name in REACHED_THROUGH if name in imported)
    check("a module a test now imports has lost its entry", now_direct == [],
          f"these are tested directly and no longer need an excuse: {now_direct}")

    empty = sorted(name for name, why in REACHED_THROUGH.items() if len(why.strip()) < 20)
    check("every reason says something a reader can check", empty == [], str(empty))
