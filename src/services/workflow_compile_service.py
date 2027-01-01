"""The workflow of one video, built from the step packet (`agent-context/steps/`), then its playbook, its style and its
type. Each level writes only what it changes: its `<name>.workflow.json` adds, removes, replaces or moves steps, sets
settings and adds run files to a step's reads, and its `<name>.md` gives every step shared text and each step its own part. A level's parent comes from
its `.md` file (`Playbook:` in a style, the folder of a type), never from the JSON file."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from models import output_contract
from models.workflow_errors import WorkflowRefused
from models.workflow_spec import BaseWorkflowSpec
from models.workflow_spec import CompiledStepSpec
from models.workflow_spec import CompiledWorkflowSpec
from models.workflow_spec import InstructionPartSpec
from models.workflow_spec import LevelWorkflowSpec
from models.workflow_spec import StepSpec
from models.workflow_spec import WorkflowChangeSpec
from utils import retired_names_utils

STEPS_FOLDER = "steps"                                        # the packet: one folder per step, and the base workflow
BASE_FILE = "base.workflow.json"                              # the shared steps every video starts from
STEP_FILE = "step.json"                                       # a step's own file inside its folder
WORKFLOW_SUFFIX = ".workflow.json"                            # a level's workflow file, beside its `.md`
DESIGN_SETTINGS = "design"                                    # the settings key of the look every step shares
REPLACES_MARK = " (replaces)"                                 # ending a heading, replaces the parents' parts of it
NOTED_HEADING = re.compile(r"(.+?) \([^()]*\)")               # a heading with a note in brackets at its end: its name first
YOU_ARE_HERE = "  <- you are here"                            # the mark of a step's own line in its list of all steps
PLAYBOOK_LINE = re.compile(r"^Playbook: `([a-z0-9-]+)`", re.M)  # a style's line naming its playbook
DEFAULT_TYPE_LINE = re.compile(r"^Default type: `([a-z0-9-]+)`", re.M)  # a style's line naming the type a new video takes
TYPES_FOLDER = "types"                                      # the types, one folder per style: types/<style>/<type>.md
TYPE_HEADING = "# Type:"                                    # how a type's file starts (agent-context/playbooks/README.md, "Files")
CHANGES_LINE = re.compile(r"^Changes: (.+?)(?:\n\n|\Z)", re.M | re.S)   # a type's line naming what it changes, up to the blank line after it


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise WorkflowRefused(f"{path.name} is not valid JSON: {error}") from error


def _read_packet(context_dir: Path) -> dict[str, StepSpec]:
    """Give me every step of the packet by its folder's name."""

    step_dict: dict[str, StepSpec] = {}
    for step_file in sorted((context_dir / STEPS_FOLDER).glob(f"*/{STEP_FILE}")):
        try:
            step = StepSpec.model_validate(_read_json(path=step_file))
        except ValidationError as error:
            raise WorkflowRefused(f"steps/{step_file.parent.name}/{STEP_FILE}: {error}") from error
        step_dict[step_file.parent.name] = step.model_copy(update={"id": step_file.parent.name})

    return step_dict


def _map_part_headings(packet: dict[str, StepSpec]) -> dict[str, str]:
    """Give me the step each part heading belongs to; a heading two steps claim is refused."""

    heading_dict: dict[str, str] = {}
    for step in packet.values():
        for heading in step.parts:
            if heading in heading_dict:
                raise WorkflowRefused(f"the part heading {heading!r} is claimed by the steps "
                                      f"{heading_dict[heading]!r} and {step.id!r}: give it to one")
            heading_dict[heading] = step.id

    return heading_dict


def _find_level_files(context_dir: Path,
                      playbook: str,
                      style: str,
                      video_type: str) -> list[tuple[str, Path]]:
    """Give me the `.md` file of each level the names reach, parent first, as (level, path)."""

    if video_type and not style:
        raise WorkflowRefused(f"the type {video_type!r} needs its style: a type lives in its style's folder")
    level_list: list[tuple[str, Path]] = []
    style_path = context_dir / "styles" / f"{style}.md"
    if style:
        if not style_path.is_file():
            raise WorkflowRefused(f"there is no style {style!r} (styles/{style}.md)")
        playbook_line = PLAYBOOK_LINE.search(style_path.read_text(encoding="utf-8"))
        if not playbook_line:
            raise WorkflowRefused(f"styles/{style}.md has no `Playbook:` line")
        if playbook and playbook != playbook_line.group(1):
            raise WorkflowRefused(f"the style {style!r} belongs to the playbook {playbook_line.group(1)!r}, "
                                  f"not {playbook!r}")
        playbook = playbook_line.group(1)
    if playbook:
        playbook_path = context_dir / "playbooks" / f"{playbook}.md"
        if not playbook_path.is_file():
            raise WorkflowRefused(f"there is no playbook {playbook!r} (playbooks/{playbook}.md)")
        level_list.append(("playbook", playbook_path))
    if style:
        level_list.append(("style", style_path))
    if video_type:
        type_path = context_dir / "types" / style / f"{video_type}.md"
        if not type_path.is_file():
            raise WorkflowRefused(f"the style {style!r} has no type {video_type!r} (types/{style}/{video_type}.md)")
        level_list.append(("type",type_path))

    return level_list


def _read_level_workflow(path: Path,
                         source: str) -> LevelWorkflowSpec:
    """Give me what a level changes; a level with no workflow file changes no step and no setting."""

    workflow_path = path.with_name(f"{path.stem}{WORKFLOW_SUFFIX}")
    if not workflow_path.is_file():
        return LevelWorkflowSpec()
    try:
        return LevelWorkflowSpec.model_validate(_read_json(path=workflow_path))
    except ValidationError as error:
        raise WorkflowRefused(f"{source}{WORKFLOW_SUFFIX}: {error}") from error


def _find_place(step_list: list[str],
                change: WorkflowChangeSpec,
                source: str) -> int:
    """Give me where an added or moved step goes in the list: before or after its anchor, or at the end."""

    anchor = change.before or change.after
    if not anchor:
        return len(step_list)
    if anchor not in step_list:
        raise WorkflowRefused(f"{source}: {change.verb} {change.step!r} names {anchor!r}, which the workflow does "
                              f"not hold there: {', '.join(step_list)}")

    return step_list.index(anchor) + (1 if change.after else 0)


def _apply_change(step_list: list[str],
                  change: WorkflowChangeSpec,
                  packet: dict[str, StepSpec],
                  source: str) -> list[str]:
    """Give me the list of steps after one change of a level."""

    new_step = change.with_step if change.verb == "replace" else change.step
    if new_step not in packet:
        raise WorkflowRefused(f"{source}: there is no step {new_step!r} in the packet (steps/{new_step}/)")
    if change.verb == "add":
        if change.step in step_list:
            raise WorkflowRefused(f"{source}: the step {change.step!r} is in the workflow already; move it instead")
        place = _find_place(step_list=step_list, change=change, source=source)
        return [*step_list[:place], change.step, *step_list[place:]]
    if change.step not in step_list:
        raise WorkflowRefused(f"{source}: {change.verb} {change.step!r}, which the workflow does not hold there: "
                              f"{', '.join(step_list)}")
    if change.verb == "remove":
        return [step for step in step_list if step != change.step]
    if change.verb == "replace":
        if change.with_step in step_list:
            raise WorkflowRefused(f"{source}: the step {change.with_step!r} is in the workflow already")
        return [change.with_step if step == change.step else step for step in step_list]
    remaining_list = [step for step in step_list if step != change.step]
    place = _find_place(step_list=remaining_list, change=change, source=source)

    return [*remaining_list[:place], change.step, *remaining_list[place:]]


def _merge_settings(settings_dict: dict[str, dict[str, Any]],
                    level_settings: dict[str, dict[str, Any]],
                    step_list: list[str],
                    packet: dict[str, StepSpec],
                    source: str) -> None:
    """Merge a level's settings into the workflow's, key by key; a key set to null goes back to the step's default."""

    for key, value_dict in level_settings.items():
        if key != DESIGN_SETTINGS and key not in step_list:
            raise WorkflowRefused(f"{source}: sets settings of {key!r}, which the workflow does not hold there")
        target = settings_dict.setdefault(key, {})
        for name, value in value_dict.items():
            if key != DESIGN_SETTINGS and name not in packet[key].settings:
                raise WorkflowRefused(f"{source}: the step {key!r} has no setting {name!r}; its settings are "
                                      f"{', '.join(packet[key].settings) or 'none'}")
            if value is None:
                target.pop(name, None)
            else:
                target[name] = value


def _merge_reads(extra_read_dict: dict[str, list[str]],
                 level_reads: dict[str, list[str]],
                 step_list: list[str],
                 source: str) -> None:
    """Add a level's extra reads to the workflow's, step by step, each file once and in the order they were added."""

    for step_id, read_list in level_reads.items():
        if step_id not in step_list:
            raise WorkflowRefused(f"{source}: adds reads to {step_id!r}, which the workflow does not hold there")
        target = extra_read_dict.setdefault(step_id, [])
        target.extend(read for read in read_list if read not in target)


def _split_parts(text: str) -> list[tuple[str, str]]:
    """Give me a level's `.md` text as (heading, text) parts; the text before the first heading has the heading ""."""

    part_list: list[tuple[str, str]] = []
    heading = ""
    line_list: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            part_list.append((heading, "\n".join(line_list).strip()))
            heading = line[3:].strip()
            line_list = []
        elif not line.startswith("# "):
            line_list.append(line)
    part_list.append((heading, "\n".join(line_list).strip()))

    return [(heading, text) for heading, text in part_list if text]


def _list_reads(step: StepSpec,
                extra_read_dict: dict[str, list[str]]) -> list[str]:
    """Give me every run file a step reads: its own, then the ones its levels added."""

    return [*step.reads, *(read for read in extra_read_dict.get(step.id, []) if read not in step.reads)]


def _check_reads(step_list: list[str],
                 packet: dict[str, StepSpec],
                 base: BaseWorkflowSpec,
                 extra_read_dict: dict[str, list[str]]) -> None:
    """Refuse a workflow where a step reads a file no earlier step wrote, or names a tool the base does not know."""

    written_set = set(base.inputs)
    for step_id in step_list:
        step = packet[step_id]
        for tool in step.tools:
            if tool not in base.tools:
                raise WorkflowRefused(f"the step {step_id!r} names the tool {tool!r}; the tools are "
                                      f"{', '.join(base.tools)}")
        for read in _list_reads(step=step, extra_read_dict=extra_read_dict):
            if read not in written_set:
                raise WorkflowRefused(f"the step {step_id!r} reads {read!r}, which no step before it writes: "
                                      f"move it after the step that writes it, or add that step")
        written_set.update(step.writes)


def _build_step_map(step_list: list[StepSpec],
                    current_id: str) -> list[str]:
    """Give me every step of the workflow in order, one line each with its short line, the step `current_id` marked."""

    line_list = []
    for number, step in enumerate(step_list, start=1):
        mark = YOU_ARE_HERE if step.id == current_id else ""
        line_list.append(f"{number}. {step.id}: {step.short}{mark}")

    return line_list


def _compile_step(step: StepSpec,
                  first: str,
                  step_map: list[str],
                  settings: dict[str, Any],
                  read_list: list[str],
                  shared_list: list[InstructionPartSpec],
                  part_list: list[InstructionPartSpec]) -> CompiledStepSpec:

    return CompiledStepSpec(first=first,
                            map=step_map,
                            id=step.id,
                            short=step.short,
                            does=step.does,
                            runner=step.runner,
                            node=step.node,
                            workers=step.workers,
                            tools=step.tools,
                            reads=read_list,
                            writes=step.writes,
                            settings={**step.settings, **settings},
                            shared=shared_list,
                            parts=part_list)


def list_playbook_styles(context_dir: Path,
                        playbook: str) -> list[str]:
    """Give me the names of the playbook's styles, the ones whose file names it as their playbook."""

    name_list = []
    for style_path in sorted((context_dir / "styles").glob("*.md")):
        playbook_line = PLAYBOOK_LINE.search(style_path.read_text(encoding="utf-8"))
        if playbook_line and playbook_line.group(1) == playbook:
            name_list.append(style_path.stem)

    return name_list


def find_style_playbook(context_dir: Path,
                       style: str) -> str | None:
    """Give me the playbook the style names on its `Playbook:` line, "" when it names none, and None when there is no
    style of that name."""

    style_path = context_dir / "styles" / f"{style}.md"
    if not style or not style_path.is_file():
        return None
    playbook_line = PLAYBOOK_LINE.search(style_path.read_text(encoding="utf-8"))

    return playbook_line.group(1) if playbook_line else ""


def find_default_type(context_dir: Path,
                       style: str) -> str:
    """Give me the type a new video of the style takes when none is chosen, from the style's `Default type:` line; ""
    when the style names none, and a new video is made in the style as it is written."""

    style_path = context_dir / "styles" / f"{style}.md"
    if not style or not style_path.is_file():
        return ""
    default_type_line = DEFAULT_TYPE_LINE.search(style_path.read_text(encoding="utf-8"))

    return default_type_line.group(1) if default_type_line else ""


def list_style_types(context_dir: Path,
                      style: str) -> list[dict]:
    """Give me the style's types as {name, changes}, by name: `changes` is the type's `Changes:` line in the words a
    person reads, with no file names in backticks."""

    type_list = []
    for type_path in sorted((context_dir / TYPES_FOLDER / style).glob("*.md")):
        text = type_path.read_text(encoding="utf-8")
        if not text.startswith(TYPE_HEADING):
            continue
        changes_match = CHANGES_LINE.search(text)
        changes = " ".join(changes_match.group(1).split()).replace("`", "") if changes_match else ""
        type_list.append({"name": type_path.stem, "changes": changes})

    return type_list


def compile_workflow(context_dir: Path,
                     playbook: str = "",
                     style: str = "",
                     video_type: str = "") -> CompiledWorkflowSpec:
    """Give me the workflow of a video made in this playbook, style and type: the base steps changed by each level in
    turn, with each step's settings and every text it is given. A workflow that cannot be built is refused by name."""

    # 1. The packet, the base workflow and the levels, parent first.
    packet = _read_packet(context_dir=context_dir)
    heading_dict = _map_part_headings(packet=packet)
    base = BaseWorkflowSpec.model_validate(_read_json(path=context_dir / STEPS_FOLDER / BASE_FILE))
    level_list = _find_level_files(context_dir=context_dir, playbook=playbook, style=style, video_type=video_type)
    step_list = list(base.steps)
    for step_id in step_list:
        if step_id not in packet:
            raise WorkflowRefused(f"steps/{BASE_FILE} names {step_id!r}, which has no folder in steps/")
    settings_dict: dict[str, dict[str, Any]] = {key: dict(value) for key, value in base.settings.items()}
    extra_read_dict: dict[str, list[str]] = {}
    shared_list: list[InstructionPartSpec] = []
    part_dict: dict[str, list[InstructionPartSpec]] = {}

    # 2. Each level's step changes, settings and text, in turn.
    for level, path in level_list:
        source = path.relative_to(context_dir).with_suffix("").as_posix()  # "styles/demo-style" on every system
        level_workflow = _read_level_workflow(path=path, source=source)
        for change in level_workflow.steps:      # a type changes steps as a style does: the lowest level overrides all
            step_list = _apply_change(step_list=step_list, change=change, packet=packet, source=source)
        _merge_settings(settings_dict=settings_dict,
                        level_settings=level_workflow.settings,
                        step_list=step_list,
                        packet=packet,
                        source=source)
        _merge_reads(extra_read_dict=extra_read_dict,
                     level_reads=level_workflow.reads,
                     step_list=step_list,
                     source=source)
        for heading, text in _split_parts(text=path.read_text(encoding="utf-8")):
            part_heading = heading.removesuffix(REPLACES_MARK)  # the worker reads the heading without the mark
            part = InstructionPartSpec(source=f"{source}.md", heading=part_heading, text=text)
            if part_heading not in heading_dict:
                noted = NOTED_HEADING.fullmatch(part_heading)
                if noted and noted.group(1) in heading_dict:
                    raise WorkflowRefused(f"{source}.md has the part {heading!r}: a step's part is headed "
                                          f"{noted.group(1)!r} to add to its parents' part, or "
                                          f"{noted.group(1) + REPLACES_MARK!r} to replace it; any other note in "
                                          f"brackets gives it to every worker instead of its step")
                target_list = shared_list
            else:
                step_id = heading_dict[part_heading]
                if step_id not in step_list:
                    raise WorkflowRefused(f"{source}.md has the part {heading!r} for the step {step_id!r}, which its "
                                          f"workflow does not hold")
                target_list = part_dict.setdefault(step_id, [])
            if heading.endswith(REPLACES_MARK):  # only the parents' parts of this heading go; the rest keep their order
                target_list[:] = [kept for kept in target_list
                                  if kept.heading != part_heading or kept.source == part.source]
            target_list.append(part)

    # 3. The order is checked, and each step gets its settings and its text.
    _check_reads(step_list=step_list, packet=packet, base=base, extra_read_dict=extra_read_dict)
    ordered_step_list = [packet[step_id] for step_id in step_list]
    compiled_list = [_compile_step(step=packet[step_id],
                                   first=base.first,
                                   step_map=_build_step_map(step_list=ordered_step_list, current_id=step_id),
                                   settings=settings_dict.get(step_id, {}),
                                   read_list=_list_reads(step=packet[step_id], extra_read_dict=extra_read_dict),
                                   shared_list=shared_list,
                                   part_list=part_dict.get(step_id, []))
                     for step_id in step_list]
    level_names = [path.relative_to(context_dir).as_posix() for _, path in level_list]
    playbook_name = next((path.stem for level, path in level_list if level == "playbook"), "")

    return CompiledWorkflowSpec(playbook=playbook_name,
                                style=style,
                                video_type=video_type,
                                levels=[f"{STEPS_FOLDER}/{BASE_FILE}", *level_names],
                                steps=compiled_list,
                                design=settings_dict.get(DESIGN_SETTINGS, {}))


def _render_part(part: InstructionPartSpec) -> str:
    heading = part.heading or "Introduction"

    return f"## {heading} ({part.source})\n\n{part.text}"


def write_run_workflow(output_root: Path,
                       workflow: CompiledWorkflowSpec) -> Path:
    """Keep the run's workflow in its folder, so every worker of the run reads the same one."""

    path = output_root / output_contract.WORKFLOW_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{workflow.model_dump_json(by_alias=True, indent=2)}\n", encoding="utf-8")

    return path


def read_run_workflow(output_root: Path) -> CompiledWorkflowSpec | None:
    """Give me the workflow the run keeps; None for a run made before workflows."""

    path = output_root / output_contract.WORKFLOW_FILE
    if not path.is_file():
        return None

    kept_workflow = retired_names_utils.upgrade_retired_names(_read_json(path=path))    # a run made before a rename still resumes

    return CompiledWorkflowSpec.model_validate(kept_workflow)


def render_step_guidance(workflow: CompiledWorkflowSpec,
                         phase: str) -> str:
    """Give me the text of the playbook, style and type for the worker `phase` names: every step's shared parts, then
    its own step's parts; "" when the workflow gives it none."""

    step_id_list = [step.id for step in workflow.steps if phase in step.workers][:1]

    return render_guidance_for_steps(workflow=workflow, step_id_list=step_id_list)


def render_guidance_for_steps(workflow: CompiledWorkflowSpec,
                              step_id_list: list[str]) -> str:
    """Give me the text of the playbook, style and type for one worker who does these steps: the shared parts once,
    then each step's own parts; "" when the workflow gives them none."""

    step_list = [step for step in workflow.steps if step.id in step_id_list]
    if not step_list:
        return ""
    first_block = [f"# Before anything else\n\n{step_list[0].first}"] if step_list[0].first else []
    if step_list[0].map:
        first_block.append("# All the steps of this video\n\n" + "\n".join(step_list[0].map))
    if not (step_list[0].shared or any(step.parts for step in step_list)):
        return "\n\n".join(first_block)
    level_names = ", ".join(workflow.levels[1:])
    block_list = first_block + [f"# The playbook, style and type of this video\n\nEvery step of this video follows these parts "
                                f"({level_names}). Where a later file and an earlier one differ, the later one wins."]
    block_list += [_render_part(part=part) for part in step_list[0].shared]
    for step in step_list:
        if step.parts:
            block_list.append(f"# Your step's part: {step.does}")
            block_list += [_render_part(part=part) for part in step.parts]

    return "\n\n".join(block_list)


def check_program_steps(context_dir: Path,
                        workflow: CompiledWorkflowSpec,
                        is_agent_answering: bool) -> list[str]:
    """Give me one line per step the run itself does not do, for the agent to do before the run (skill mode). In
    program mode such a step is refused by name, and so is a workflow that changes the order of the program's own
    steps, which the run cannot follow yet."""

    base_node_list = [step.node for step in compile_workflow(context_dir=context_dir).steps]
    node_list = [step.node for step in workflow.steps if step.node]
    if node_list != base_node_list:
        raise WorkflowRefused(f"this workflow changes the program's own steps ({' -> '.join(node_list)} instead of "
                              f"{' -> '.join(base_node_list)}), which `mvs run` cannot follow yet")
    outside_list = [step for step in workflow.steps if not step.node]
    if outside_list and not is_agent_answering:
        raise WorkflowRefused(f"the steps {', '.join(step.id for step in outside_list)} have no program step yet: "
                              f"make this video in skill mode (`--profile harness`), where the agent does them")

    return [f"the agent's step before the run: {step.id}: {step.does}" for step in outside_list]


def find_workflow_problems(context_dir: Path) -> list[str]:
    """Give me one line per playbook, style or type whose workflow cannot be built; none when all build."""

    problem_list: list[str] = []
    name_list = [{"playbook": path.stem} for path in sorted((context_dir / "playbooks").glob("*.md"))
                 if path.stem != "README"]
    name_list += [{"style": path.stem} for path in sorted((context_dir / "styles").glob("*.md"))]
    name_list += [{"style": path.parent.name, "video_type": path.stem}
                  for path in sorted((context_dir / "types").glob("*/*.md"))]
    for style_path in sorted((context_dir / "styles").glob("*.md")):
        default_names = {"style": style_path.stem,
                         "video_type": find_default_type(context_dir=context_dir, style=style_path.stem)}
        if default_names["video_type"] and default_names not in name_list:
            name_list.append(default_names)                   # a default type with no file of its own is refused by name
    for names in name_list:
        try:
            compile_workflow(context_dir=context_dir, **names)
        except WorkflowRefused as refusal:
            problem_list.append(f"{' / '.join(names.values())}: {refusal}")

    return problem_list
