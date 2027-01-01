"""A video's workflow is built from the step packet, then its playbook, its style and its type, each writing only what it
changes: these tests build small levels in a copy of `agent-context/` and read the compiled workflow."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.messages import SystemMessage

from support import harness
import config
from graph.graph_assembly import build_graph_for_inspection
from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from models.workflow_errors import WorkflowRefused
from steps import chain_dispatch_service
from services import drawing_look_service
from services import workflow_compile_service
from models.ignore_list import IgnoreList

BASE_STEPS = ["enumerate", "script", "narrate", "direct", "work", "finalize"]  # the program's six steps before workflows
WHO_IS_STEPS = ["timeline-research", "rank-events", "research-enhancement", "write-story", "script", "validate-script",
                "script-quality-gate", "script-entertainment", "words-rule-check", "narrate", "scene-plan", "words-against-plan",
                "draw-sketches", "work", "own-look", "finalize"]  # sixteen, in order: the events are ranked before more media is searched and the story written


def _make_context() -> Path:
    """A copy of the real step packet, with one playbook, one style and one type of the tests' own."""

    context_dir = Path(tempfile.mkdtemp()) / "agent-context"
    shutil.copytree(src=config.AGENT_CONTEXT_DIR / "steps",
                    dst=context_dir / "steps")
    for folder in ("playbooks", "styles", "types/demo-style"):
        (context_dir / folder).mkdir(parents=True)
    (context_dir / "steps" / "research").mkdir(exist_ok=True)  # the copy's own research step, given the tests' settings
    (context_dir / "steps" / "research" / "step.json").write_text(json.dumps({
        "does": "Finds the facts.", "runner": "tools", "tools": ["web-search"], "reads": ["request"],
        "writes": ["research-note"], "parts": ["Research"], "settings": {"sources": 5, "language": "en"}}),
        encoding="utf-8")
    (context_dir / "steps" / "clip-search").mkdir()
    (context_dir / "steps" / "clip-search" / "step.json").write_text(json.dumps({
        "does": "Finds clips.", "runner": "tools", "tools": ["web-search"], "reads": ["research-note"],
        "writes": ["clips"], "parts": ["Clips"]}), encoding="utf-8")
    (context_dir / "steps" / "facts").mkdir()
    (context_dir / "steps" / "facts" / "step.json").write_text(json.dumps({
        "does": "Reads the facts from the request.", "runner": "worker", "reads": ["request"],
        "writes": ["research-note"]}), encoding="utf-8")
    (context_dir / "steps" / "cutout").mkdir()
    (context_dir / "steps" / "cutout" / "step.json").write_text(json.dumps({
        "does": "Cuts the background out.", "runner": "program", "reads": ["scenes"], "writes": ["cutouts"]}),
        encoding="utf-8")
    _write_level(context_dir=context_dir,
                 relative="playbooks/demo",
                 markdown="# Playbook: demo\n\nEvery video of this playbook tells one story.\n\n"
                          "## For every worker\n\n- Facts only.\n\n## Planner\n\n- Playbook planner rule.\n",
                 workflow={"steps": [{"add": "research", "before": "enumerate"}],
                           "settings": {"research": {"sources": 8}}})
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n\n## Planner\n\n- Style planner rule.\n\n"
                          "## Research (replaces)\n\n- Style research rule.\n",
                 workflow={"steps": [{"add": "clip-search", "after": "research"}],
                           "settings": {"research": {"language": "de"}}})
    _write_level(context_dir=context_dir,
                 relative="types/demo-style/neon",
                 markdown="# Type: neon\n\nStyle: `demo-style`.\nChanges: neon colours.\n\n"
                          "## Planner\n\n- Type planner rule.\n",
                 workflow={"steps": [{"add": "cutout", "after": "work"}],
                           "settings": {"design": {"colours": "neon"}}})

    return context_dir


def _write_level(context_dir: Path,
                 relative: str,
                 markdown: str,
                 workflow: dict | None) -> None:

    (context_dir / f"{relative}.md").write_text(markdown, encoding="utf-8")
    workflow_path = context_dir / f"{relative}.workflow.json"
    if workflow is None:
        workflow_path.unlink(missing_ok=True)
    else:
        workflow_path.write_text(json.dumps(workflow), encoding="utf-8")


def _step_ids(workflow) -> list[str]:
    return [step.id for step in workflow.steps]


def _refusal(context_dir: Path,
             **names: str) -> str:
    """The message the compiler refuses with, or "" when it builds the workflow."""

    try:
        workflow_compile_service.compile_workflow(context_dir=context_dir, **names)
    except WorkflowRefused as refusal:
        return str(refusal)

    return ""


def test_the_base_workflow_is_the_programs_six_steps_in_order():
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR)
    harness.check("the base workflow holds the six steps in order", _step_ids(workflow) == BASE_STEPS,
                  str(_step_ids(workflow)))
    rendered = build_graph_for_inspection().get_graph().draw_mermaid()
    for step in workflow.steps:
        harness.check(f"step {step.id}'s node {step.node!r} is in the program's graph", step.node in rendered)


def test_every_step_starts_with_the_owners_sentence_to_read_the_constitution_first_defect():
    # Defect: workers and the agent did steps of a video without reading the constitution or the whole workflow first, and
    # the video broke three of its rules. Fix: the owner's sentence stands first in every compiled step and on top of the
    # text every worker is given for its step.
    sentence = "Read the fucking constitution, the playbook and the style, and understand the whole workflow before you do anything."
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
    for step in workflow.steps:
        harness.check(f"step {step.id} starts with the owner's sentence",
                      list(step.model_dump())[0] == "first" and step.first == sentence, step.first)
        guidance = workflow_compile_service.render_guidance_for_steps(workflow=workflow, step_id_list=[step.id])
        harness.check(f"the text given for step {step.id} opens with the owner's sentence",
                      guidance.startswith(f"# Before anything else\n\n{sentence}"), guidance[:120])


def test_every_step_lists_all_steps_under_the_first_line_and_marks_where_you_are_defect():
    # Defect: a step's worker knew only its own step, so a rule was put into earlier steps than the one that makes the
    # choice. Fix: under the first line every step lists all the workflow's steps, each with a short line, and marks its
    # own with "you are here" (the owner's request).
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, playbook="who-is")
    step_count = len(workflow.steps)
    for number, step in enumerate(workflow.steps, start=1):
        harness.check(f"step {step.id} lists all {step_count} steps right after its first line",
                      list(step.model_dump())[1] == "map" and len(step.map) == step_count, str(step.map))
        marked_list = [line for line in step.map if line.endswith(workflow_compile_service.YOU_ARE_HERE)]
        harness.check(f"step {step.id} marks itself, and only itself, as where you are",
                      marked_list == [step.map[number - 1]] and step.short in marked_list[0], str(marked_list))
        harness.check(f"every line of step {step.id}'s map has a short line",
                      all(line.split(": ", 1)[1].strip() for line in step.map), str(step.map))
        guidance = workflow_compile_service.render_guidance_for_steps(workflow=workflow, step_id_list=[step.id])
        harness.check(f"the text given for step {step.id} shows the map under the first line",
                      guidance.split("\n\n")[2].startswith("# All the steps") and step.map[number - 1] in guidance, guidance[:400])


def test_every_worker_a_step_asks_has_its_entry_in_the_context_map():
    phases = json.loads((config.AGENT_CONTEXT_DIR / config.CONTEXT_MAPPING_FILE).read_text(encoding="utf-8"))["phases"]
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR)
    for step in workflow.steps:
        for worker in step.workers:
            harness.check(f"step {step.id}'s worker {worker!r} is in context_map.json", worker in phases)


def test_a_style_adds_a_step_without_writing_its_playbooks_steps():
    context_dir = _make_context()
    playbook = workflow_compile_service.compile_workflow(context_dir=context_dir, playbook="demo")
    harness.check("the playbook adds research before the planner", _step_ids(playbook) == ["research", *BASE_STEPS],
                  str(_step_ids(playbook)))
    style = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    harness.check("the style adds clip search after research and keeps the playbook's steps",
                  _step_ids(style) == ["research", "clip-search", *BASE_STEPS], str(_step_ids(style)))
    harness.check("the style's playbook is read from its Playbook line", style.playbook == "demo", style.playbook)


def test_remove_replace_and_move_change_the_parents_list():
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"steps": [{"add": "clip-search", "after": "research"},
                                     {"remove": "finalize"},
                                     {"replace": "research", "with": "facts"},
                                     {"move": "clip-search", "after": "script"}]})
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    harness.check("finalize removed, research replaced by facts, clip search moved after the script",
                  _step_ids(workflow) == ["facts", "enumerate", "script", "clip-search", "narrate", "direct", "work"],
                  str(_step_ids(workflow)))


def test_a_child_sets_only_the_settings_it_changes():
    context_dir = _make_context()
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, video_type="neon", style="demo-style")
    research = next(step for step in workflow.steps if step.id == "research")
    harness.check("the playbook's sources and the style's language, over the step's defaults",
                  research.settings == {"sources": 8, "language": "de"}, str(research.settings))
    harness.check("the type's design settings", workflow.design == {"colours": "neon"}, str(workflow.design))
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"settings": {"research": {"sources": None}}})
    reset = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    research = next(step for step in reset.steps if step.id == "research")
    harness.check("a setting set to null goes back to the step's default", research.settings["sources"] == 5,
                  str(research.settings))


def test_a_childs_part_is_added_after_its_parents_and_replaces_only_when_it_says_so():
    context_dir = _make_context()
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style", video_type="neon")
    planner = next(step for step in workflow.steps if step.id == "enumerate")
    planner_text = [part.text for part in planner.parts]
    harness.check("the planner gets the playbook's, the style's and the type's parts, parent first",
                  planner_text == ["- Playbook planner rule.", "- Style planner rule.", "- Type planner rule."],
                  str(planner_text))
    research = next(step for step in workflow.steps if step.id == "research")
    harness.check("a part marked (replaces) is the only part of its step",
                  [part.text for part in research.parts] == ["- Style research rule."], str(research.parts))
    shared_text = [part.text for part in planner.shared]
    harness.check("every step gets the playbook's text before its first part and its shared part",
                  "Every video of this playbook tells one story." in shared_text and "- Facts only." in shared_text,
                  str(shared_text))


def _write_script_levels(context_dir: Path,
                         style_parts: str,
                         type_parts: str = "") -> None:
    """The playbook gives the script step a Scriptwriter and a Fact critic part and two shared parts; the style and the
    type give the parts passed."""

    _write_level(context_dir=context_dir,
                 relative="playbooks/demo",
                 markdown="# Playbook: demo\n\nEvery video of this playbook tells one story.\n\n"
                          "## Every worker\n\n- Playbook every rule.\n\n## For every worker\n\n- Facts only.\n\n"
                          "## Scriptwriter\n\n- Playbook script rule.\n\n## Fact critic\n\n- Playbook critic rule.\n",
                 workflow={"steps": [{"add": "research", "before": "enumerate"}]})
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown=f"# Style: demo-style\n\nPlaybook: `demo`.\n\n{style_parts}",
                 workflow=None)
    _write_level(context_dir=context_dir,
                 relative="types/demo-style/neon",
                 markdown=f"# Type: neon\n\nStyle: `demo-style`.\nChanges: neon.\n\n{type_parts}",
                 workflow=None)


def _script_part_texts(context_dir: Path,
                       video_type: str = "") -> list[str]:
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style", video_type=video_type)
    script = next(step for step in workflow.steps if step.id == "script")

    return [part.text for part in script.parts]


def test_a_replacing_step_part_keeps_the_steps_other_parts_defect():
    # Defect: a style's `## Scriptwriter (replaces)` emptied every part of the script step, so the playbook's Fact critic
    # part was lost too. Fix: a replacing part removes only the parents' parts of its own heading.
    context_dir = _make_context()
    _write_script_levels(context_dir=context_dir,
                         style_parts="## Scriptwriter (replaces)\n\n- Style script rule.\n")
    part_texts = _script_part_texts(context_dir=context_dir)
    harness.check("the style's Scriptwriter replaces the playbook's, and the playbook's Fact critic stays",
                  part_texts == ["- Playbook critic rule.", "- Style script rule."], str(part_texts))


def test_two_replacing_parts_of_one_step_both_stay_defect():
    # Defect: a style that wrote `## Scriptwriter (replaces)`, then `## Fact critic (replaces)`, lost its own
    # Scriptwriter part, since the second heading emptied the step again.
    # Fix: each replacing part removes only the parents' parts of its own heading.
    context_dir = _make_context()
    _write_script_levels(context_dir=context_dir,
                         style_parts="## Scriptwriter (replaces)\n\n- Style script rule.\n\n"
                                     "## Fact critic (replaces)\n\n- Style critic rule.\n")
    part_texts = _script_part_texts(context_dir=context_dir)
    harness.check("the script step ends with exactly the style's own two parts",
                  part_texts == ["- Style script rule.", "- Style critic rule."], str(part_texts))


def test_a_replacing_shared_part_replaces_the_parents_part_of_that_heading_defect():
    # Defect: a style's `## Every worker (replaces)` replaced nothing: it was added after the playbook's part of the same
    # heading. Fix: a replacing shared part removes the parents' shared parts of its heading, and only those.
    context_dir = _make_context()
    _write_script_levels(context_dir=context_dir,
                         style_parts="## Every worker (replaces)\n\n- Style every rule.\n")
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    shared_text = [part.text for part in workflow.steps[0].shared]
    harness.check("the playbook's Every worker part is replaced, its other shared parts and opening text stay",
                  shared_text == ["Every video of this playbook tells one story.", "- Facts only.", "Playbook: `demo`.",
                                  "- Style every rule."],
                  str(shared_text))


def test_a_types_replacing_part_replaces_the_styles_and_the_playbooks_part_defect():
    # Defect: a type's `## Scriptwriter (replaces)` emptied the whole script step, the playbook's Fact critic included.
    # Fix: the type's part removes the style's and the playbook's parts of that heading, a parent's mark counted as none.
    context_dir = _make_context()
    _write_script_levels(context_dir=context_dir,
                         style_parts="## Scriptwriter (replaces)\n\n- Style script rule.\n",
                         type_parts="## Scriptwriter (replaces)\n\n- Type script rule.\n")
    part_texts = _script_part_texts(context_dir=context_dir, video_type="neon")
    harness.check("the type's Scriptwriter is the only one, and the playbook's Fact critic stays",
                  part_texts == ["- Playbook critic rule.", "- Type script rule."], str(part_texts))


def test_the_worker_reads_a_replacing_parts_heading_without_the_mark_defect():
    # Defect: the worker was shown the heading `## Scriptwriter (replaces) (styles/demo-style.md)`, the compiler's mark
    # included. Fix: a part keeps its heading without the mark, and the worker reads `## Scriptwriter`.
    context_dir = _make_context()
    _write_script_levels(context_dir=context_dir,
                         style_parts="## Scriptwriter (replaces)\n\n- Style script rule.\n")
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    guidance = workflow_compile_service.render_guidance_for_steps(workflow=workflow, step_id_list=["script"])
    harness.check("the worker reads the heading without the mark",
                  "## Scriptwriter (styles/demo-style.md)" in guidance
                  and workflow_compile_service.REPLACES_MARK not in guidance, guidance)


def test_a_type_overrides_steps_and_settings_like_a_style_defect():
    # Defect: the compiler refused a type that removed a step or set a step's settings, while the owner's levels are
    # like subclasses: "the bottom that overrides all" is the type. Fix: a type changes steps and settings as a
    # style does.
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="types/demo-style/neon",
                 markdown="# Type: neon\n\nStyle: `demo-style`.\nChanges: neon.\n",
                 workflow={"steps": [{"remove": "clip-search"}], "settings": {"research": {"sources": 2}}})
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style", video_type="neon")
    harness.check("the type removes the step its style added", "clip-search" not in _step_ids(workflow),
                  str(_step_ids(workflow)))
    research = next(step for step in workflow.steps if step.id == "research")
    harness.check("the type's setting wins over the playbook's", research.settings["sources"] == 2,
                  str(research.settings))


def test_a_step_reading_what_no_earlier_step_wrote_is_refused():
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"steps": [{"move": "clip-search", "before": "research"}, {"add": "clip-search"}]})
    harness.check("adding a step not in the list as a move is refused, by name",
                  "clip-search" in _refusal(context_dir=context_dir, style="demo-style"))
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"steps": [{"add": "clip-search", "before": "research"}]})
    refusal = _refusal(context_dir=context_dir, style="demo-style")
    harness.check("clip search before research reads a note nobody wrote yet",
                  "research-note" in refusal and "clip-search" in refusal, refusal)


def test_a_level_adds_reads_to_a_step_and_each_one_must_be_written_before_it():
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"reads": {"script": ["research-note", "research-note"], "enumerate": ["research-note"]}})
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    read_dict = {step.id: step.reads for step in workflow.steps}
    harness.check("the step keeps its own reads and gains the level's, once each",
                  read_dict["script"] == ["outline", "research-note"], str(read_dict["script"]))
    harness.check("another step gains the level's read too, after its own",
                  read_dict["enumerate"] == ["request", "research-note"], str(read_dict["enumerate"]))
    harness.check("a step the level does not name keeps its own reads", read_dict["narrate"] == ["script"],
                  str(read_dict["narrate"]))
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"reads": {"script": ["no-such-file"]}})
    refusal = _refusal(context_dir=context_dir, style="demo-style")
    harness.check("an added read no earlier step writes is refused, naming the step and the file",
                  "script" in refusal and "no-such-file" in refusal, refusal)
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"reads": {"no-such-step": ["research-note"]}})
    refusal = _refusal(context_dir=context_dir, style="demo-style")
    harness.check("an added read for a step the workflow does not hold is refused by name",
                  "no-such-step" in refusal, refusal)


def test_unknown_steps_tools_settings_and_parts_are_refused_by_name():
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"steps": [{"add": "no-such-step"}]})
    harness.check("a step no packet holds", "no-such-step" in _refusal(context_dir=context_dir, style="demo-style"))
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n",
                 workflow={"settings": {"research": {"no_such_setting": 1}}})
    harness.check("a setting the step does not have",
                  "no_such_setting" in _refusal(context_dir=context_dir, style="demo-style"))
    (context_dir / "steps" / "research" / "step.json").write_text(json.dumps({
        "does": "Finds the facts.", "runner": "tools", "tools": ["telepathy"], "reads": ["request"],
        "writes": ["research-note"], "settings": {"sources": 5}}), encoding="utf-8")
    harness.check("a tool the base does not know", "telepathy" in _refusal(context_dir=context_dir, playbook="demo"))
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n\n## Clips\n\n- Clip rule.\n",
                 workflow=None)
    refusal = _refusal(context_dir=context_dir, style="demo-style")
    harness.check("a part for a step the workflow does not hold", "Clips" in refusal, refusal)


def test_a_steps_part_heading_with_a_note_other_than_replaces_is_refused_by_name_defect():
    # Defect: a long style headed its parts "Scene plan (replaces the short style's tools by part)" and "Scriptwriter (adds)";
    # the program matched neither to its step, so every worker read them and the scene plan's rules replaced nothing.
    # Fix: a heading that names a step's part with any note in brackets but " (replaces)" is refused, naming both forms.
    for heading in ("Planner (adds)", "Planner (replaces the short style's tools)"):
        context_dir = _make_context()
        _write_level(context_dir=context_dir,
                     relative="styles/demo-style",
                     markdown=f"# Style: demo-style\n\nPlaybook: `demo`.\n\n## {heading}\n\n- Style planner rule.\n",
                     workflow=None)
        refusal = _refusal(context_dir=context_dir, style="demo-style")
        harness.check(f"the heading {heading!r} is refused, naming the part and the replaces mark",
                      heading in refusal and "Planner (replaces)" in refusal, refusal)
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\n\n## Worked example (v2)\n\n- An example.\n",
                 workflow=None)
    harness.check("a free part with a note in brackets still builds",
                  _refusal(context_dir=context_dir, style="demo-style") == "")


def test_a_style_and_a_playbook_that_do_not_match_are_refused():
    context_dir = _make_context()
    _write_level(context_dir=context_dir,
                 relative="playbooks/other",
                 markdown="# Playbook: other\n",
                 workflow=None)
    harness.check("a style named with another playbook than its own",
                  "demo" in _refusal(context_dir=context_dir, playbook="other", style="demo-style"))
    harness.check("a type with no style", "style" in _refusal(context_dir=context_dir, video_type="neon"))


def test_every_who_is_style_ranks_its_events_then_writes_the_story_with_its_images():
    for style in workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR, playbook="who-is"):
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style=style)
        step_dict = {step.id: step for step in workflow.steps}
        order_list = [step_id for step_id in _step_ids(workflow)
                      if step_id in ("timeline-research", "rank-events", "research-enhancement", "write-story", "script")]
        harness.check(f"{style}: the events are ranked after the research, and the story is written before the script",
                      order_list == ["timeline-research", "rank-events", "research-enhancement", "write-story", "script"],
                      str(order_list))
        ranking_text = " ".join(part.text for part in step_dict["rank-events"].parts)
        harness.check(f"{style}: the ranking gives a score from 0 to 10", "score from 0 to 10" in ranking_text, ranking_text)
        story_text = " ".join(part.text for part in step_dict["write-story"].parts)
        harness.check(f"{style}: the story takes the highest scores and selects the images of each scene",
                      "events with the highest scores" in story_text and "Select the images of each scene" in story_text,
                      story_text[:300])
        harness.check(f"{style}: the media search and the story read the ranking",
                      "ranked-events" in step_dict["research-enhancement"].reads
                      and "ranked-events" in step_dict["write-story"].reads, "")
        harness.check(f"{style}: the scene plan reads the images the story selected",
                      "outline" in step_dict["scene-plan"].reads, str(step_dict["scene-plan"].reads))


def test_every_film_and_series_character_style_checks_the_law_before_the_voice_and_the_drawings():
    # The owner: a step "before too much done from the video that validate if it's legal", which accepts low risk and
    # "between mid and low". Of the drawings a viewer asked for: "stylize them more, less fidelity more style".
    style_list = workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR,
                                                              playbook="film-and-series-character")
    harness.check("the playbook has the Star Trek style", "star-trek" in style_list, str(style_list))
    for style in style_list:
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style=style)
        step_list = _step_ids(workflow)
        harness.check(f"{style}: the copyright review comes before the voice, the drawings and the build",
                      "copyright-review" in step_list
                      and step_list.index("copyright-review") < min(step_list.index(step_id)
                                                                    for step_id in ("narrate", "draw-sketches", "work")),
                      str(step_list))
        review_text = " ".join(part.text for step in workflow.steps if step.id == "copyright-review" for part in step.parts)
        harness.check(f"{style}: the review passes a level between low and moderate and judges the pictures",
                      "`LOW TO MODERATE` pass" in review_text and "every planned picture, film and sound" in review_text,
                      review_text[:300])
        harness.check(f"{style}: a drawing is a page of a picture book",
                      workflow.design.get("drawing_looks") == ["picture-book"], str(workflow.design))
        harness.check(f"{style}: the program holds that look", "picture-book" in drawing_look_service.load_drawing_looks(), "")


def test_the_quotation_style_scores_its_quotations_in_a_step_of_its_own():
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="quotation")
    step_dict = {step.id: step for step in workflow.steps}
    harness.check("the quotation is selected right after the hunt and before the research",
                  _step_ids(workflow)[:3] == ["quote-hunt", "select-quotation", "timeline-research"], str(_step_ids(workflow)))
    selection_text = " ".join(part.text for part in step_dict["select-quotation"].parts)
    harness.check("the step gives scores and takes the highest",
                  "a score from 0 to 10" in selection_text and "Take the one with the highest score" in selection_text,
                  selection_text[:300])
    hunt_text = " ".join(part.text for part in step_dict["quote-hunt"].parts)
    harness.check("the hunt itself chooses none", "Choose none here" in hunt_text and "Pick" not in hunt_text, hunt_text[-300:])
    for step_id in ("timeline-research", "rank-events", "write-story", "script"):
        harness.check(f"{step_id} reads the chosen quotation", "chosen-quotation" in step_dict[step_id].reads,
                      str(step_dict[step_id].reads))


def test_every_who_is_style_validates_its_script_and_is_told_the_techniques_defect():
    # Defect: every video of the playbook went out with facts thrown one after another; the owner: "this mistake happen all the
    # time ... It seems like all workers ignore it". No step said how a link is made, and a style may replace the playbook's text.
    # Fix: a step of its own mends the script before the voice, and the techniques stand in parts that no style replaces.
    style_list = workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR, playbook="who-is")
    harness.check("the playbook has its styles", "quotation" in style_list and "who-is-place" in style_list, str(style_list))
    for style in style_list:
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style=style)
        step_list = _step_ids(workflow)
        text_dict = {step.id: " ".join(part.text for part in step.parts) for step in workflow.steps}
        harness.check(f"{style} validates the script after it is written and before the words rule check and the voice",
                      "validate-script" in step_list
                      and step_list.index("script") < step_list.index("validate-script")
                      < step_list.index("words-rule-check") < step_list.index("narrate"), str(step_list))
        harness.check(f"{style} tells the story step how events are joined", "Join the events with" in text_dict["write-story"],
                      text_dict["write-story"][:300])
        harness.check(f"{style} tells the script step how a fact is built in", "Put a fact inside what somebody does"
                      in text_dict["script"], text_dict["script"][:300])
        harness.check(f"{style} gives the new step its checklist and its gate",
                      all(words in text_dict["validate-script"] for words in ("Go through the checklist", "The quality gate")),
                      text_dict["validate-script"][:300])
        harness.check(f"{style} has the build refuse a script that was not validated", workflow.design.get("script_validated") is True,
                      str(workflow.design))


def test_two_subagent_steps_judge_every_script_before_the_voice():
    # the owner: "I want a special step as a quality [gate] for the script before making the video ... it should be a subagent", then
    # "after ... that ... another step which is entertainment checker ... two subagents".
    for playbook in ("who-is", "film-and-series-character", "what-if"):
        for style in workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR, playbook=playbook):
            workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style=style)
            step_list = _step_ids(workflow)
            text_dict = {step.id: " ".join(part.text for part in step.parts) for step in workflow.steps}
            place_list = [step_list.index(step) for step in ("validate-script", "script-quality-gate", "script-entertainment",
                                                             "words-rule-check", "narrate")]
            harness.check(f"{style} has the gate, then the entertainment, then the rules, then the voice", place_list == sorted(place_list),
                          str(step_list))
            harness.check(f"{style} gives both steps their text",
                          bool(text_dict["script-quality-gate"].strip()) and bool(text_dict["script-entertainment"].strip()), style)


def test_who_is_actor_makes_its_sixteen_steps_in_order():
    who_is = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
    harness.check("who-is researches, enhances the research, plans, writes, speaks, plans each scene sentence by sentence, "
                  "checks the words against the plan, draws the sketches, builds, reviews, checks the rules and joins",
                  _step_ids(who_is) == WHO_IS_STEPS, str(_step_ids(who_is)))
    harness.check("the director, the content step and the gap filling step are gone from who-is",
                  not {"direct", "content", "media-gap-filling"} & set(_step_ids(who_is)), str(_step_ids(who_is)))
    reads = {step.id: step.reads for step in who_is.steps}
    harness.check("the story step reads the research the steps before it wrote",
                  {"research-note", "usable-media", "gap-list"} <= set(reads["write-story"]), str(reads["write-story"]))
    harness.check("the scriptwriter reads the research note and the usable media",
                  {"research-note", "usable-media"} <= set(reads["script"]), str(reads["script"]))
    harness.check("the scene designer reads the usable media and the drawn sketches",
                  {"usable-media", "sketches"} <= set(reads["work"]), str(reads["work"]))
    harness.check("the scene plan comes after the voice and writes the direction the later steps read",
                  "narration" in reads["scene-plan"] and "direction" in reads["words-against-plan"]
                  and "direction" in reads["work"], str(reads))
    harness.check("the sketches are drawn after the plan check that orders them",
                  "sketch-list" in reads["draw-sketches"], str(reads["draw-sketches"]))
    # the owner, of the helper that checked the finished video: "Remove this step from flow". The maker looks at it once.
    harness.check("the maker's own look reads the spoken words and the shown pictures, and assembly reads it",
                  {"narration", "scenes"} <= set(reads["own-look"]) and "own-look" in reads["finalize"], str(reads))
    harness.check("the words rule check reads the script and the research, and the voice waits for it",
                  {"script", "research-note"} <= set(reads["words-rule-check"])
                  and "words-rule-check" in reads["narrate"], str(reads))
    part_dict = {step.id: " ".join(part.text for part in step.parts) for step in who_is.steps}
    # the owner removed the plan check's own critic: "Remove this plan critic. It's not part of the style or the flow."
    harness.check("the plan check has a find part and an enhance part, and no critic of its own",
                  all(text in part_dict["words-against-plan"] for text in ("Part 1, find the issue", "Part 2, enhance it"))
                  and "subagent" not in part_dict["words-against-plan"] and "critic" not in part_dict["words-against-plan"],
                  part_dict["words-against-plan"][:300])
    harness.check("the scene plan, the sketch step, the words rule check and the own look are each given their own part, "
                  "and the own look holds the scene review's checks and starts no helper",
                  all(part_dict[step_id] for step_id in ("scene-plan", "draw-sketches", "words-rule-check", "own-look"))
                  and "Judge each rendered scene against its words" in part_dict["own-look"]
                  and "Start no subagent" in part_dict["own-look"],
                  str({step_id: bool(text) for step_id, text in part_dict.items()}))
    harness.check("the scriptwriter is told to write only the words", "Write only the words" in part_dict["script"],
                  part_dict["script"][:200])


def test_who_is_and_recording_run_their_own_steps():
    who_is = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
    research = next(step for step in who_is.steps if step.id == "timeline-research")
    harness.check("the timeline research step is given the playbook's timeline research part",
                  any("Wikipedia" in part.text for part in research.parts), str(research.parts))
    sketches = next(step for step in who_is.steps if step.id == "draw-sketches")
    # every drawing rule of every style is in one picture protocol, and the sketch step is sent to it before its first prompt
    protocol_text = (config.AGENT_CONTEXT_DIR / "base" / "picture-protocol.md").read_text(encoding="utf-8")
    harness.check("the sketch step is sent to the picture protocol, which forbids a protected picture as a reference",
                  any("base/picture-protocol.md" in part.text for part in sketches.parts)
                  and "No protected photo or film frame is ever" in protocol_text, str(sketches.parts)[:300])
    enhancement = next(step for step in who_is.steps if step.id == "research-enhancement")
    harness.check("research enhancement writes one line on what each item shows and the gap list",
                  "what it really shows" in " ".join(part.text for part in enhancement.parts)
                  and "gap-list" in enhancement.writes, str(enhancement.writes))
    recording = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, playbook="recording")
    harness.check("recording replaces the usual steps with its own",
                  _step_ids(recording) == ["import-recording", "enhance-words", "cloned-voice", "avatar",
                                           "recording-video"], str(_step_ids(recording)))


def test_a_run_keeps_its_workflow_and_a_worker_reads_its_steps_text_from_it():
    run_root = Path(tempfile.mkdtemp())
    workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="news")
    workflow_compile_service.write_run_workflow(output_root=run_root, workflow=workflow)
    kept = workflow_compile_service.read_run_workflow(output_root=run_root)
    harness.check("the run folder keeps the compiled workflow", kept == workflow)
    planner_text = workflow_compile_service.render_step_guidance(workflow=kept, phase="enumerate")
    harness.check("the planner is told the style's planner part", "Plan the scenes as the seven parts" in planner_text,
                  planner_text[:300])
    harness.check("the planner is told the style's part for every worker", "Big Ears News" in planner_text)
    harness.check("the planner is not told the scriptwriter's part", "Write it as spoken TV news" not in planner_text)
    harness.check("a run with no workflow file tells nothing more",
                  workflow_compile_service.read_run_workflow(output_root=Path(tempfile.mkdtemp())) is None)


def test_a_workers_prompt_ends_with_its_steps_text_from_the_runs_workflow():
    run_root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=run_root, module="m", output_root_override=run_root)
    request = AttemptRequest(job_kind="outline", attempt=1, repository=run_root, module="m", paths=paths,
                             ignore=IgnoreList())
    original = chain_dispatch_service.MESSAGE_BUILDERS["outline"]
    chain_dispatch_service.MESSAGE_BUILDERS["outline"] = _build_probe_messages
    try:
        before = chain_dispatch_service.build_messages(request)[0].content
        workflow = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="news")
        workflow_compile_service.write_run_workflow(output_root=run_root, workflow=workflow)
        after = chain_dispatch_service.build_messages(request)[0].content
    finally:
        chain_dispatch_service.MESSAGE_BUILDERS["outline"] = original
    harness.check("with no workflow file, the system text is the builder's own", before == "probe system text", before)
    harness.check("with one, the planner's system text ends with the style's planner part",
                  after.startswith("probe system text") and "Plan the scenes as the seven parts" in after, after[:200])


def _build_probe_messages(request) -> list:
    return [SystemMessage(content="probe system text"), HumanMessage(content="probe")]


def _check_program_steps_refusal(context_dir: Path,
                                 workflow,
                                 is_agent_answering: bool) -> str:
    """The message `check_program_steps` refuses with, or "" when it lets the workflow run."""

    try:
        workflow_compile_service.check_program_steps(context_dir=context_dir,
                                                     workflow=workflow,
                                                     is_agent_answering=is_agent_answering)
    except WorkflowRefused as error:
        return str(error)

    return ""


def test_program_mode_refuses_a_workflow_with_steps_it_cannot_run():
    context_dir = _make_context()
    workflow = workflow_compile_service.compile_workflow(context_dir=context_dir, style="demo-style")
    refusal = _check_program_steps_refusal(context_dir=context_dir, workflow=workflow, is_agent_answering=False)
    harness.check("program mode names the steps only an agent does today", "research" in refusal, refusal)
    agent_line_list = workflow_compile_service.check_program_steps(context_dir=context_dir,
                                                                   workflow=workflow,
                                                                   is_agent_answering=True)
    harness.check("skill mode is told which steps are its own before the run",
                  any("research" in line for line in agent_line_list), str(agent_line_list))
    who_is = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
    for is_agent_answering in (False, True):
        refusal = _check_program_steps_refusal(context_dir=config.AGENT_CONTEXT_DIR,
                                               workflow=who_is,
                                               is_agent_answering=is_agent_answering)
        harness.check(f"a who-is video replaces the director's step, which `mvs run` cannot follow "
                      f"(agent answering: {is_agent_answering})",
                      "changes the program's own steps" in refusal, refusal)
    base = workflow_compile_service.compile_workflow(context_dir=config.AGENT_CONTEXT_DIR, style="news")
    harness.check("a workflow of the program's own steps runs in program mode",
                  workflow_compile_service.check_program_steps(context_dir=config.AGENT_CONTEXT_DIR,
                                                               workflow=base,
                                                               is_agent_answering=False) == [])


def test_a_styles_types_are_listed_with_what_each_changes_and_a_style_is_found_by_its_playbook():
    context_dir = _make_context()
    (context_dir / "types" / "demo-style" / "notes.md").write_text("Notes on the types, no type.\n", encoding="utf-8")

    type_list = workflow_compile_service.list_style_types(context_dir=context_dir, style="demo-style")
    real_list = workflow_compile_service.list_style_types(context_dir=config.AGENT_CONTEXT_DIR, style="large-language-model")

    harness.check("a style's types are its type files, each with its Changes line; a file that is no type is left out",
                  type_list == [{"name": "neon", "changes": "neon colours."}], str(type_list))
    harness.check("a style with no type folder has no types",
                  workflow_compile_service.list_style_types(context_dir=context_dir, style="no-such-style") == [], "")
    harness.check("the repository's types of a style are listed by name, in words with no backticks",
                  [type["name"] for type in real_list] == ["cyber-retro", "dual-retro"]
                  and all(type["changes"] and "`" not in type["changes"] for type in real_list), str(real_list))
    harness.check("a style is found with the playbook it names, and a missing style is None",
                  (workflow_compile_service.find_style_playbook(context_dir=context_dir, style="demo-style"),
                   workflow_compile_service.find_style_playbook(context_dir=context_dir, style="no-such-style"),
                   workflow_compile_service.find_style_playbook(context_dir=context_dir, style=""))
                  == ("demo", None, None), "")


def test_a_style_names_the_type_a_new_video_takes_and_a_default_the_style_lacks_is_a_problem():
    context_dir = _make_context()
    harness.check("a style with no Default type line has no default type",
                  workflow_compile_service.find_default_type(context_dir=context_dir, style="demo-style") == "", "")
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\nDefault type: `neon`.\n",
                 workflow={"steps": [{"add": "clip-search", "after": "research"}]})
    harness.check("the style's Default type line names its default type",
                  workflow_compile_service.find_default_type(context_dir=context_dir, style="demo-style") == "neon", "")
    harness.check("the repository's actor style takes the film set type for a new video",
                  workflow_compile_service.find_default_type(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
                  == "film-set", "")
    harness.check("no style has no default type",
                  workflow_compile_service.find_default_type(context_dir=context_dir, style="") == "", "")
    _write_level(context_dir=context_dir,
                 relative="styles/demo-style",
                 markdown="# Style: demo-style\n\nPlaybook: `demo`.\nDefault type: `gold`.\n",
                 workflow={"steps": [{"add": "clip-search", "after": "research"}]})
    problem_list = workflow_compile_service.find_workflow_problems(context_dir=context_dir)
    harness.check("a default type the style has no file for is a problem of the style",
                  problem_list == ["demo-style / gold: the style 'demo-style' has no type 'gold' "
                                   "(types/demo-style/gold.md)"], str(problem_list))


def test_every_playbook_style_and_type_of_the_repository_compiles():
    problem_list = workflow_compile_service.find_workflow_problems(context_dir=config.AGENT_CONTEXT_DIR)
    harness.check("every level compiles", problem_list == [], "\n".join(problem_list))
