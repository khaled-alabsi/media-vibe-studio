"""Every model call's request, built from the rehearsal's invented coffee answers, for one output kind of run.

The messages a run of that kind would send, rendered with the real message builders: what the output-kind tests read to
prove which text each kind adds, and that a narrated video's messages stay as they were.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from models import output_kind as output_kinds
from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from services import chain_dispatch_service
from services import record_file_service
from services import run_paths_service
from services.ignore_list_service import IgnoreList
from support import pipeline_fakes

ALLOWED_TEMPLATES = ["title", "diagram", "log", "bullets"]    # fixed, so a new template elsewhere changes no message
SLUG = "s03-order-path"                                       # the scene the per-scene requests are built for
REQUEST_KINDS = ("outline", "script", "fact-check", "direct", "visualize", "enhance", "review", "final-review")
SECONDS_PER_ANIMATION = 3.0                                        # every animation's length in the invented timing
# the scene before the designed one, as its record holds it: a moving scene whose cup moves and whose till goes away
PREVIOUS_SPEC = {"template": "motion", "header": "The order arrives",
                 "web_data": {"objects": [{"id": "cup", "src": "object:coffee cup", "label": "Order", "x": 600,
                                           "y": 540, "visible": False},
                                          {"id": "till", "src": "object:cash register", "label": "Till", "x": 1300,
                                           "y": 560}],
                              "moves": [{"object": "cup", "animation": 1, "kind": "appear"},
                                        {"object": "cup", "animation": 2, "kind": "move", "to": [1200, 540]},
                                        {"object": "till", "animation": 2, "kind": "vanish", "start": 0.8}]},
                 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["cup"]}]}]}


def _build_outline_file(answers: dict) -> dict:
    """The outline as phase 1's file holds it."""

    items = [{"slug": scene["id"], "index": position, "role": scene["role"], "title": scene["title"],
              "goal": scene["goal"], "kind": scene["visual_kind"], "targetSeconds": scene["target_seconds"],
              "keyTerms": [], "sourceRefs": []}
             for position, scene in enumerate(answers["outline"]["scenes"], start=1)]

    return {"title": answers["outline"]["title"], "audience": answers["outline"]["audience"],
            "introduction": answers["outline"].get("introduction"), "agenda": answers["outline"].get("agenda"),
            "items": items}


def _build_timing(answers: dict) -> dict:
    """Phase 3's file for the invented script: every animation the same length, end to end."""

    scenes = []
    for scene in answers["script"]["scenes"]:
        animations = [{"index": index, "start": (index - 1) * SECONDS_PER_ANIMATION, "end": index * SECONDS_PER_ANIMATION,
                  "seconds": SECONDS_PER_ANIMATION, "words": len(animation["text"].split()), "text": animation["text"],
                  "cue": animation["cue"]}
                 for index, animation in enumerate(scene["animations"], start=1)]
        scenes.append({"slug": scene["id"], "duration": len(animations) * SECONDS_PER_ANIMATION, "animations": animations})

    return {"language": "en", "scenes": scenes}


def _write_still(path: Path) -> Path:
    """A small grey still, so a review request has a picture to carry."""

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((18, 32), 128, dtype=np.uint8)).save(path)

    return path


def _build_inputs(kind: str,
                  output_kind: str,
                  answers: dict,
                  root: Path,
                  owner_request: dict | None) -> dict:
    """What each request is handed, as its node hands it: a request folder's sections in the run input, and to the
    director's and the scene's requests as `owner_request`."""

    outline = _build_outline_file(answers)
    timing = _build_timing(answers)
    scene_timing = next(scene for scene in timing["scenes"] if scene["slug"] == SLUG)
    item = next(item for item in outline["items"] if item["slug"] == SLUG)
    direction = answers["direction"]
    shots = next(scene for scene in direction["scenes"] if scene["id"] == SLUG)["shots"]
    run_input = {"schemaVersion": 1, "topic": "How a coffee order flows", "document": "", "paragraphs": [],
                 "isDigest": False, "durationSeconds": 40.0, "language": "en", "outputKind": output_kind,
                 "hasCaptions": True, "outputFile": str(root / "coffee.mp4")}
    plan = {"template": "diagram", "cast": direction["cast"], "shots": shots}
    still = str(_write_still(root / "stills" / "still.png"))
    by_kind = {
        "outline": {"run_input": run_input, "allowed": ALLOWED_TEMPLATES},
        "script": {"run_input": run_input, "outline": outline,
                   "pace": {"chars_per_second": 15.0, "animation_gap_s": 0.25, "tail_s": 0.6}},
        "fact-check": {"outline": outline, "script": answers["script"], "paragraphs": {}},
        "direct": {"outline": outline, "timing": timing, "allowed": ALLOWED_TEMPLATES},
        "visualize": {"slug": SLUG, "item": item, "video_title": outline["title"], "timing": scene_timing,
                      "previous_spec": PREVIOUS_SPEC, "style": "whiteboard", "plan": plan},
        "review": {"slug": SLUG, "frames": [still] * len(scene_timing["animations"]), "animations": scene_timing["animations"],
                   "shots": shots},
        "final-review": {"cuts": [{"number": 1, "before": "s01-intro", "after": SLUG, "before_text": "first words",
                                   "after_text": "next words", "before_still": still, "after_still": still,
                                   "picture": still, "before_second": 3.0, "after_second": 1.0}],
                         "ending": {"slug": "s05-summary", "text": "last words", "still": still, "second": 3.0}},
    }
    by_kind["enhance"] = by_kind["visualize"]
    inputs = dict(by_kind[kind])
    if kind not in ("outline", "script"):
        inputs["output_kind"] = output_kind
    if owner_request is not None:
        run_input["request"] = owner_request
        if kind in ("direct", "visualize", "enhance"):
            inputs["owner_request"] = owner_request

    return inputs


def _render_text(content) -> str:
    """A message's text: its string, or its text parts with each picture written as one marker."""

    if isinstance(content, str):
        return content

    return "\n".join(part["text"] if part.get("type") == "text" else "[picture]" for part in content)


def render_requests(output_kind: str,
                    owner_request: dict | None = None) -> dict[str, tuple[str, str]]:
    """Give me every call's system text and human text, by request kind, as a run of `output_kind` sends them; with
    `owner_request`, as a run made from that request folder sends them."""

    answers = pipeline_fakes.build_pipeline_model().answers
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    run_paths_service.ensure_run_paths(paths)
    record_path = record_file_service.build_record_path(paths, SLUG)
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(answers["visuals"][SLUG]), encoding="utf-8")
    rendered = {}
    # one scene has no cut, so a one-scene kind never asks the final critic
    request_kinds = [kind for kind in REQUEST_KINDS
                     if not (kind == "final-review" and output_kind in output_kinds.SINGLE_SCENE_KINDS)]
    for kind in request_kinds:
        findings = [{"code": "EVENT_TARGET_UNKNOWN", "detail": "animation 1 names Waiter", "fix": "name a cast id"}]
        inputs = _build_inputs(kind=kind, output_kind=output_kind, answers=answers, root=root,
                               owner_request=owner_request)
        request = AttemptRequest(job_kind=kind, attempt=1, repository=root, module="m", paths=paths,
                                 ignore=IgnoreList(), inputs=inputs, findings=findings if kind == "enhance" else [])
        system_message, human_message = chain_dispatch_service.build_messages(request)
        rendered[kind] = (_render_text(system_message.content), _render_text(human_message.content))

    return rendered
