"""A request folder: `mvs new-request` writes `request.md` and `resources/`, and `run --request` reads them.

The owner fills one section per worker; each worker's message carries its own section and no other worker's, an empty
section changes no message, and a picture in `resources/` is named `resource:<file>` and drawn from the run's copy.
"""

from __future__ import annotations

import io
import json
import logging
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness
from support import prompt_requests

import cli
from cli import run_command
from models import request_sections
from models.run_errors import BadTarget
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from prompts import owner_request_messages
from schemas.visual_spec import VisualSpec
from steps import casting_service
from services import picture_source_service
from services import request_folder_service
from services import run_input_service
from services import timeline_compile_service
from services import web_template_contract_service
from utils import request_markdown_utils

# What the owner writes, one marker per section, so a message shows exactly which sections reached it. The text above
# the first section and the hints between `<!--` and `-->` are for the owner only, and reach no worker.
FILLED_REQUEST = """\
# Video request

How to fill this file. MARK-HEADER

## The video

<!-- What the video is about. MARK-HINT -->

Idea: how a coffee order flows MARK-VIDEO
Audience: new baristas
Length in seconds: 45
Language: de

## Planner

Open on the counter, then the kitchen. MARK-PLANNER

## Scriptwriter

A warm tone; never say "latte". MARK-SCRIPT

## Director

The whiteboard look. MARK-DIRECTOR

## Scene designer

### Scene 1
Show resource:logo.png on the counter. MARK-DESIGNER

## Notes

Keep it calm. MARK-NOTES
"""
ONLY_IDEA_REQUEST = FILLED_REQUEST.split("## The video")[0] + """\
## The video

Idea: how a coffee order flows

## Planner

## Scriptwriter

## Director

## Scene designer

## Notes
"""
OWNER_HEADING = owner_request_messages.OWNER_HEADING
# Which markers each request must carry; every other marker must be absent from it.
EXPECTED_MARKERS = {"outline": {"MARK-VIDEO", "MARK-PLANNER", "MARK-NOTES"},
                    "script": {"MARK-SCRIPT", "MARK-NOTES"},
                    "direct": {"MARK-DIRECTOR", "MARK-NOTES"},
                    "visualize": {"MARK-DESIGNER", "MARK-NOTES"},
                    "enhance": {"MARK-DESIGNER", "MARK-NOTES"},
                    "fact-check": set(), "review": set(), "final-review": set()}
ALL_MARKERS = {"MARK-HEADER", "MARK-HINT", "MARK-VIDEO", "MARK-PLANNER", "MARK-SCRIPT", "MARK-DIRECTOR",
               "MARK-DESIGNER", "MARK-NOTES"}
RESOURCE_KINDS = ("direct", "visualize", "enhance")            # the requests that list the owner's pictures


def _write_picture(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((8, 8), 200, dtype=np.uint8)).save(path)

    return path


def _make_folder(request_text: str) -> Path:
    """A request folder as the owner leaves it: `request.md`, a picture, the folder's own note and a file that is
    no picture the program can draw."""

    folder = Path(tempfile.mkdtemp()) / "coffee-request"
    folder.mkdir()
    (folder / request_sections.REQUEST_FILE).write_text(request_text, encoding="utf-8")
    _write_picture(folder / request_sections.RESOURCES_DIR / "logo.png")
    (folder / request_sections.RESOURCES_DIR / request_sections.RESOURCES_NOTE_FILE).write_text("note", encoding="utf-8")
    (folder / request_sections.RESOURCES_DIR / "clip.gif").write_bytes(b"GIF89a")

    return folder


def _parse_run(*words: str) -> tuple:
    """A `run` line parsed as `mvs` parses it, with what it prints kept for the test."""

    args = cli.build_parser().parse_args(["run", *words])
    stream = io.StringIO()
    logger = logging.getLogger(f"request-folder-{id(stream)}")
    logger.addHandler(logging.StreamHandler(stream))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    args.logger = logger

    return args, stream


def _start_run(folder: Path,
               *words: str) -> tuple[dict, Path, str]:
    """A new run from the folder, as `run --request` starts one: its run input, its run folder, what it printed."""

    output_file = Path(tempfile.mkdtemp()) / "coffee.mp4"
    args, stream = _parse_run("--request", str(folder), "--output", str(output_file), *words)
    paths = run_command.resolve_paths(args)
    run_input, _ = run_command._resolve_run_input(paths, args)

    return run_input, paths.output_root, stream.getvalue()


def test_new_request_writes_a_section_per_worker_and_a_resources_folder():
    folder = Path(tempfile.mkdtemp()) / "my-video"
    code = cli.main(["new-request", str(folder)])
    request_file = folder / request_sections.REQUEST_FILE
    harness.check("new-request exits 0", code == 0, str(code))
    text = request_file.read_text(encoding="utf-8") if request_file.is_file() else ""
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]
    harness.check("request.md holds every section, in the run's order",
                  headings == ["The video", "Planner", "Scriptwriter", "Director", "Scene designer", "Notes"], headings)
    for label in ("Idea:", "Audience:", "Length in seconds:", "Language:"):
        harness.check(f"the video section asks for {label}", f"\n{label}\n" in text, label)
    harness.check("the header names the resource: form and the run line",
                  "resource:" in text and f"--request {folder}" in text, text[:600])
    harness.check("resources/ is there with its note",
                  (folder / request_sections.RESOURCES_DIR / request_sections.RESOURCES_NOTE_FILE).is_file())

    # the template as written is a request the program reads: every section empty but the idea it asks for
    request_file.write_text(text.replace("\nIdea:\n", "\nIdea: a coffee order\n"), encoding="utf-8")
    owner_request = request_folder_service.read_request(folder)
    harness.check("the unfilled template reads as empty sections but the video's idea",
                  {key: value for key, value in owner_request["sections"].items() if value}
                  == {"video": "Idea: a coffee order"}, owner_request["sections"])

    # a second call never overwrites what the owner wrote
    second = cli.main(["new-request", str(folder)])
    harness.check("a second new-request keeps the owner's request.md",
                  second == 0 and "Idea: a coffee order" in request_file.read_text(encoding="utf-8"))


def test_a_run_from_a_request_folder_keeps_the_idea_the_sections_and_the_pictures():
    folder = _make_folder(FILLED_REQUEST)
    run_input, output_root, printed = _start_run(folder)
    harness.check("the idea is the run's topic", run_input["topic"] == "how a coffee order flows MARK-VIDEO",
                  run_input["topic"])
    harness.check("the length and the language come from the video section",
                  (run_input["durationSeconds"], run_input["language"]) == (45.0, "de"),
                  f"{run_input['durationSeconds']} {run_input['language']}")
    sections = run_input["request"]["sections"]
    harness.check("each section is kept under its key",
                  sections == {"video": "Idea: how a coffee order flows MARK-VIDEO\nAudience: new baristas\n"
                                        "Length in seconds: 45\nLanguage: de",
                               "planner": "Open on the counter, then the kitchen. MARK-PLANNER",
                               "scriptwriter": "A warm tone; never say \"latte\". MARK-SCRIPT",
                               "director": "The whiteboard look. MARK-DIRECTOR",
                               "sceneDesigner": "### Scene 1\nShow resource:logo.png on the counter. MARK-DESIGNER",
                               "notes": "Keep it calm. MARK-NOTES"}, json.dumps(sections, indent=1))
    stored = (output_root / "00_input.json").read_text(encoding="utf-8")
    harness.check("the header and the hints are not kept", "MARK-HEADER" not in stored and "MARK-HINT" not in stored)
    harness.check("the pictures are listed and copied into the run folder",
                  run_input["request"]["resources"] == ["logo.png"]
                  and (output_root / request_sections.RUN_RESOURCES_DIR / "logo.png").is_file()
                  and not (output_root / request_sections.RUN_RESOURCES_DIR / "clip.gif").exists(),
                  str(run_input["request"]["resources"]))
    harness.check("a file that is no PNG, JPG or SVG is named in one warning", "clip.gif" in printed, printed)
    harness.check("a resume and an --item redo read the same request back",
                  run_input_service.read_run_input(output_root)["request"] == run_input["request"])

    given, _, _ = _start_run(folder, "--duration", "60", "--language", "en")
    harness.check("the command line's length and language win over the section's",
                  (given["durationSeconds"], given["language"]) == (60.0, "en"),
                  f"{given['durationSeconds']} {given['language']}")
    harness.check("`mvs --request ...` is a run line", "--request" in cli.RUN_SHORTHAND_FLAGS)

    topic_output = Path(tempfile.mkdtemp()) / "topic.mp4"
    args, _ = _parse_run("--topic", "how tea is made", "--output", str(topic_output))
    topic_input, _ = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("a topic run has no request", topic_input["request"] is None
                  and topic_input["language"] == "en", str(topic_input.get("request")))


def test_a_scene_heading_stays_inside_its_section_and_a_missing_section_is_empty():
    section_dict = request_markdown_utils.split_sections("# Title\n\n## Notes\n\n### Scene 1\nCalm.  \n\n\n\nQuiet.\n")
    harness.check("### Scene 1 is part of the notes, with no space at a line's end and no run of blank lines",
                  section_dict["notes"] == "### Scene 1\nCalm.\n\nQuiet.", repr(section_dict["notes"]))
    harness.check("a section the file lacks is empty", section_dict["director"] == "", repr(section_dict["director"]))


def test_a_request_with_no_idea_or_an_unknown_section_is_refused_by_name():
    cases = {"no idea": (FILLED_REQUEST.replace("Idea: how a coffee order flows MARK-VIDEO", "Idea:"), "Idea:"),
             "a misspelled section": (FILLED_REQUEST.replace("## Director", "## Directer"), "Directer"),
             "a length that is no number": (FILLED_REQUEST.replace("Length in seconds: 45",
                                                                   "Length in seconds: long"), "long")}
    for name, (text, named) in cases.items():
        try:
            request_folder_service.read_request(_make_folder(text))
            message = ""
        except BadTarget as refused:
            message = str(refused)
        harness.check(f"{name} is refused, naming {named!r}", named in message, message)
    empty = Path(tempfile.mkdtemp())
    try:
        request_folder_service.read_request(empty)
        message = ""
    except BadTarget as refused:
        message = str(refused)
    harness.check("a folder with no request.md is refused, naming the file and new-request",
                  "request.md" in message and "new-request" in message, message)


def test_each_worker_message_carries_its_own_section_and_no_other_workers():
    owner_request = request_folder_service.read_request(_make_folder(FILLED_REQUEST))
    rendered = prompt_requests.render_requests("video", owner_request=owner_request)
    for kind, (system_text, human_text) in rendered.items():
        expected = EXPECTED_MARKERS[kind]
        found = {marker for marker in ALL_MARKERS if marker in system_text + human_text}
        harness.check(f"the {kind} request carries exactly its own sections", found == expected,
                      f"found {sorted(found)}, expected {sorted(expected)}")
        harness.check(f"the {kind} request is headed as the owner's instructions only when it carries any",
                      (OWNER_HEADING in human_text) == bool(expected or kind in RESOURCE_KINDS), kind)
        harness.check(f"the {kind} request lists the owner's pictures only when it may draw them",
                      ("`resource:logo.png`" in human_text) == (kind in RESOURCE_KINDS), kind)
    outline_text = rendered["outline"][1]
    harness.check("the heading is the plain one the owner asked for",
                  OWNER_HEADING.startswith("THE OWNER'S INSTRUCTIONS FOR THIS VIDEO\n"), OWNER_HEADING)
    harness.check("the heading says the owner's words win where they conflict with the general rules",
                  "Where they conflict with your general rules, follow them" in outline_text, outline_text[-900:])


def test_an_empty_section_adds_nothing_to_its_workers_message():
    folder = _make_folder(ONLY_IDEA_REQUEST)
    (folder / request_sections.RESOURCES_DIR / "logo.png").unlink()
    owner_request = request_folder_service.read_request(folder)
    plain = prompt_requests.render_requests("video")
    with_request = prompt_requests.render_requests("video", owner_request=owner_request)
    for kind in plain:
        if kind == "outline":
            continue
        harness.check(f"the {kind} request is unchanged by empty sections", with_request[kind] == plain[kind], kind)
    harness.check("the planner gets the idea alone",
                  "Idea: how a coffee order flows" in with_request["outline"][1]
                  and "Planner" not in with_request["outline"][1].split(OWNER_HEADING)[-1])


def test_a_film_shelfs_portrait_and_can_photos_are_drawn_from_the_runs_copy_defect():
    # Defect: a long actor video's closing film shelf failed to draw, "resource:portrait.jpg: the browser cannot read
    # this picture file": the shelf names its pictures in `photo` fields, and only `src` fields were turned into files.
    # Fix: a `photo` field that names a picture is turned into the run's copy like a `src`.
    resource_dir = Path(tempfile.mkdtemp()) / request_sections.RUN_RESOURCES_DIR
    portrait = _write_picture(resource_dir / "portrait.jpg")
    still = _write_picture(resource_dir / "still.jpg")
    report = ValidationReport("film_archive")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"photo": "resource:portrait.jpg", "cans": [{"id": "a", "name": "A", "year": "2000",
                                                                "photo": "resource:still.jpg"}]},
        report=report, resource_dir=resource_dir)
    harness.check("the portrait and the can's photo are the run's copies",
                  report.ok and resolved["photo"] == str(portrait) and resolved["cans"][0]["photo"] == str(still),
                  str(resolved))
    unknown = ValidationReport("film_archive")
    picture_source_service.resolve_picture_sources(scene_data={"photo": "resource:missing.jpg", "cans": []},
                                                   report=unknown, resource_dir=resource_dir)
    harness.check("a portrait that names no picture is refused by name", harness.codes(unknown) == {"RESOURCE_UNKNOWN"},
                  str(unknown.findings))


def _find_given_picture_fields(schema: dict) -> set[str]:
    """Give me the name of every field below `schema` that takes a file of the request (`resource:<file>`)."""

    name_set = set()
    for name, field in schema.get("properties", {}).items():
        if any(choice["value"] == "resource:" for choice in field.get("prefix_choices", [])):
            name_set.add(name)
        name_set |= _find_given_picture_fields(field) | _find_given_picture_fields(field.get("items", {}))

    return name_set


def test_every_field_that_takes_a_given_picture_is_turned_into_its_file_defect():
    # Defect: a video in the board game look failed to draw, "The source image cannot be decoded": its tools name the board and the
    # figure in fields of their own, and only `src` and `photo` fields were turned into files.
    # Fix: these fields are turned into files too, and this test reads every tool's contract for a field nobody turns into one.
    contract_dict = web_template_contract_service.load_web_template_contracts()
    missing_dict = {tool: name_set for tool, contract in contract_dict.items()
                    if (name_set := _find_given_picture_fields(contract.data_schema) - set(picture_source_service.PICTURE_FIELD_NAMES))}
    harness.check("no tool has a picture field the program leaves as `resource:<file>`", missing_dict == {}, str(missing_dict))


def test_a_resource_name_is_drawn_from_the_runs_copy_and_an_unknown_one_is_refused_by_name():
    resource_dir = Path(tempfile.mkdtemp()) / request_sections.RUN_RESOURCES_DIR
    logo = _write_picture(resource_dir / "logo.png")
    _write_picture(resource_dir.parent / "outside.png")
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "logo", "src": "resource:logo.png"}]}, report=report, resource_dir=resource_dir)
    harness.check("resource:logo.png is the run's copy, with no credit",
                  report.ok and resolved == {"objects": [{"id": "logo", "src": str(logo)}]}, str(resolved))
    for source in ("resource:menu.png", "resource:../outside.png"):
        unknown = ValidationReport("motion")
        picture_source_service.resolve_picture_sources(scene_data={"objects": [{"id": "x", "src": source}]},
                                                       report=unknown, resource_dir=resource_dir)
        finding = unknown.findings[0] if unknown.findings else None
        harness.check(f"{source} is refused by name, the fix listing the pictures there are",
                      finding is not None and finding.code == "RESOURCE_UNKNOWN" and source in finding.detail
                      and "resource:logo.png" in finding.fix, str(finding))
    none_given = ValidationReport("motion")
    picture_source_service.resolve_picture_sources(scene_data={"objects": [{"id": "x", "src": "resource:logo.png"}]},
                                                   report=none_given, resource_dir=None)
    harness.check("a run with no pictures of the owner's refuses a resource: name",
                  harness.codes(none_given) == {"RESOURCE_UNKNOWN"}, str(none_given.findings))

    # through the compile step a scene goes through, with the run's copy named by the plan
    spec = {"template": "motion", "header": "The counter",
            "web_data": {"objects": [{"id": "logo", "src": "resource:logo.png", "width": 300, "height": 300,
                                      "x": 900, "y": 500}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["logo"]}]}]}
    scene = {"slug": "s01-counter", "duration": 2.0, "animations": [{"index": 1, "start": 0.0, "end": 2.0}]}
    plan = ScenePlanRequest(template="motion", cast_dict={}, on_screen_dict={1: []}, resource_dir=resource_dir)
    timeline, compiled = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene,
                                                                   (1920, 1080), 30, plan=plan)
    drawn = (timeline or {}).get("data", {}).get("objects", [{}])[0].get("src")
    harness.check("a scene's resource: object compiles to the run's copy", drawn == str(logo),
                  f"{drawn} {compiled.findings}")
    entries = casting_service.build_scene_entries(web_data=spec["web_data"], resolved_data=(timeline or {}).get("data", {}),
                                                  animation_events=spec["animations"], animations=[{"index": 1, "text": "words"}])
    harness.check("the owner's own picture is not sent to casting to be judged", entries == [], str(entries))
