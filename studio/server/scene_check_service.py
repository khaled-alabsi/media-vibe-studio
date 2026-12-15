"""The checks d2v makes only when a scene is drawn: the template page refusing its own content (a hash table step naming a
key the table does not hold yet, a 3D `sit` given a `to`) and the layout check on the drawn scene (a picture outside
the frame). The studio asks d2v to draw the scene once, at a few frames a second, and hands back d2v's own findings, so the
page lists a problem while the scene is edited instead of the video refusing it later."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import threading
from collections import OrderedDict
from pathlib import Path

import animation_timing_service
import plain_findings
import pre_video_service
import preview_video_service
import repo_paths
import scene_preview_service

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

import config  # noqa: E402  d2v's settings
from services import scene_render_service  # noqa: E402
from validators import scene_validator  # noqa: E402

CHECK_FPS = 2                                             # the checks read the layout at each animation, so few frames are drawn
CACHE_SIZE = 64                                           # an unchanged scene is not drawn again
RENDER_FAILED_CODE = "RENDER_FAILED"                      # d2v's own code for a scene its renderer refuses
NOT_DRAWN_CODE = "SCENE_NOT_DRAWN"                        # the compile refused the scene, so nothing was drawn and nothing checked
PAGE_ERROR_LINE = re.compile(r"(?:^|\s)[A-Za-z]*Error: (.+)$")   # "Error: ..." and "TypeError: ..." alike
STACK_LINE = re.compile(r"^at\s")                         # a line of the error's stack, which says nothing to the person editing
RENDER_LOCK = threading.Lock()                            # one drawing at a time: each one starts a browser
CACHE_LOCK = threading.Lock()                             # the request threads read and change CACHE together
CACHE: "OrderedDict[str, list[dict]]" = OrderedDict()


def _refusal_text(error: str) -> str:
    """The sentence the template page threw, the first "Error:" line of the renderer's output; with none, the last line that
    is not a line of the stack."""

    for line in error.splitlines():                           # "page.evaluate: Error: get eagle, which is not in the table"
        found = PAGE_ERROR_LINE.search(line.strip())
        if found:
            return found.group(1).strip()
    sentence_list = [line.strip() for line in error.splitlines() if line.strip() and not STACK_LINE.match(line.strip())]

    return sentence_list[-1] if sentence_list else (error.strip().splitlines()[-1] if error.strip() else "the renderer refused the scene and printed nothing")


def _read_spoken_seconds(project_dir: Path | None) -> dict[str, float]:
    """Give me the seconds the project's pre-video spoke each line in, by its words; none when it has no pre-video. A check
    that timed lines by their words passed a 10 s clip under a line the voice spoke in 12.6 s, and the build refused it."""

    if project_dir is None:
        return {}
    data_path = project_dir / pre_video_service.PRE_VIDEO_DIR_NAME / pre_video_service.DATA_FILE
    if not data_path.is_file():
        return {}
    data = json.loads(data_path.read_text(encoding="utf-8"))
    spoken_seconds_by_words: dict[str, float] = {}
    for scene in data.get("scenes") or []:
        for line in scene.get("lines") or []:
            if line.get("words") and isinstance(line.get("seconds"), (int, float)):
                spoken_seconds_by_words[line["words"].strip()] = float(line["seconds"])

    return spoken_seconds_by_words


def check_scene(scene: dict,
                resolution: tuple[int, int],
                style_name: str,
                project_dir: Path | None = None) -> list[dict]:
    """Give me what d2v finds when it draws this scene: the page's refusal, or the layout check's findings. `project_dir`
    is the scene's project, whose kept pictures (made or uploaded) a `resource:` name draws, as in the live view. A scene
    d2v's compile refuses is not drawn: it gets one finding that says so and why, never an empty list."""

    picture_dir = project_dir / scene_preview_service.MEDIA_DIR_NAME if project_dir is not None else None
    # the tool's page and the kit are in the key, so a fix to the page checks the scene again instead of giving old findings;
    # the pictures' folder is in it too, so a scene checked without its pictures is checked again with them
    page_print = preview_video_service.find_template_fingerprint(template=str(scene.get("template", "")))
    # a line the pre-video spoke is timed by its spoken seconds, and those seconds are in the key: a new pre-video checks again
    spoken_seconds_by_words = _read_spoken_seconds(project_dir=project_dir)
    timing = animation_timing_service.estimate_timing_for_scene(scene=scene, spoken_seconds_by_words=spoken_seconds_by_words)
    key_parts = [scene, list(resolution), style_name, page_print, str(picture_dir or ""), timing]
    key = hashlib.sha256(json.dumps(key_parts, sort_keys=True).encode("utf-8")).hexdigest()
    with CACHE_LOCK:
        cached_list = CACHE.get(key)
        if cached_list is not None:
            CACHE.move_to_end(key)
            return cached_list
    timeline, compile_finding_list = scene_preview_service.compile_scene_timeline(scene=scene, timing=timing,
                                                                                  resolution=resolution,
                                                                                  style_name=style_name, fps=CHECK_FPS,
                                                                                  picture_dir=picture_dir)
    finding_list: list[dict] = []
    if timeline is None:
        reason = "; ".join(str(finding.get("detail") or finding.get("code")) for finding in compile_finding_list)
        finding_list = [{"code": NOT_DRAWN_CODE, "detail": f"the scene could not be drawn: {reason or 'the compile refused it'}",
                         "fix": ""}]
    else:
        timeline["videoSeed"] = "studio-check"
        timeline["language"] = "en"
        with RENDER_LOCK, tempfile.TemporaryDirectory(prefix="studio-check-") as scene_folder:
            scene_dir = Path(scene_folder)
            (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
            outcome = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
            if not outcome["ok"]:
                finding_list = [{"code": RENDER_FAILED_CODE, "detail": _refusal_text(outcome["error"]), "fix": ""}]
            else:
                report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
                finding_list = plain_findings.say_for_the_studio(report.as_dict()["findings"])
    with CACHE_LOCK:
        CACHE[key] = finding_list
        while len(CACHE) > CACHE_SIZE:
            CACHE.popitem(last=False)

    return finding_list
