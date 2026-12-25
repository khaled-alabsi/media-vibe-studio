"""Draw the scenes of a Studio project as stills before its voice exists, with each line's seconds taken from its words, and
name what the scene check would refuse. A photo too small, a box over a face or a word at the edge then shows in about a
minute, not after the voice is spoken.

    .venv/bin/python scripts/preview_project_scenes.py output/<project>/project.json <folder for the stills> [scene id ...]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROGRAM_ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "main.py").is_file())
sys.path[:0] = [str(PROGRAM_ROOT), str(PROGRAM_ROOT / "src"), str(PROGRAM_ROOT / "renderer")]

import config  # noqa: E402
import event_timing  # noqa: E402
import theme  # noqa: E402
from schemas.visual_spec import VisualSpec  # noqa: E402
from services import scene_render_service, studio_project_service, timeline_compile_service  # noqa: E402
from validators import scene_validator  # noqa: E402

RESOURCE_PREFIX = "resource:"
SPOKEN_WORDS_PER_SECOND = 2.7        # the speech alone; the pause after each line comes on top
PAUSE_SECONDS = 0.7
FADE_SECONDS = 1.0                   # the scene lasts this much longer, so its last still is taken before the scene fades
PREVIEW_FPS = 15


def _replace_resources(value: object,
                       media_dir: Path) -> object:
    """Give me the scene's data with each file of the project as its full path."""

    if isinstance(value, dict):
        return {key: _replace_resources(value=part, media_dir=media_dir) for key, part in value.items()}
    if isinstance(value, list):
        return [_replace_resources(value=part, media_dir=media_dir) for part in value]
    if isinstance(value, str) and value.startswith(RESOURCE_PREFIX):
        return str(media_dir / value[len(RESOURCE_PREFIX):])

    return value


def _plan_animation_times(scene: dict) -> list[dict]:
    """Give me each line of the scene with its planned start and end second."""

    animation_list = []
    start = 0.0
    for number, animation in enumerate(scene["animations"], start=1):
        silent_seconds = studio_project_service.find_silent_seconds(animation=animation)
        spoken_seconds = len(animation["words"].split()) / SPOKEN_WORDS_PER_SECOND + PAUSE_SECONDS
        seconds = silent_seconds if silent_seconds else spoken_seconds + float(animation.get("hold") or 0.0)
        animation_list.append({"index": number, "start": round(start, 2), "end": round(start + seconds, 2)})
        start += seconds

    return animation_list


def draw_scene(project: dict,
               scene: dict,
               media_dir: Path,
               scene_dir: Path) -> list[str]:
    """Draw one scene's stills into `scene_dir` and give me what is wrong with it, one line per fault."""

    scene_dir.mkdir(parents=True, exist_ok=True)
    animation_list = _plan_animation_times(scene=scene)
    event_list = [{"animation": number, "events": studio_project_service.list_animation_events(animation=animation)}
                  for number, animation in enumerate(scene["animations"], start=1)]
    spec = VisualSpec(template=scene["template"], header="", web_data=_replace_resources(value=scene["data"], media_dir=media_dir),
                      animations=event_list)
    timeline, report = timeline_compile_service.compile_timeline(
        spec=spec, scene={"slug": scene["id"], "duration": animation_list[-1]["end"] + FADE_SECONDS, "animations": animation_list},
        resolution=tuple(project["resolution"]), fps=PREVIEW_FPS)
    if timeline is None:
        return [str(finding.as_dict()) for finding in report.findings]

    timeline_path = scene_dir / "timeline.json"
    placed_timeline = event_timing.place_event_starts(timeline=timeline)
    timeline_path.write_text(json.dumps({**placed_timeline, "style": project["style"], "layoutOnly": True}), encoding="utf-8")
    outcome = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    if not outcome["ok"]:
        return [outcome["error"]]
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)

    return [str(finding.as_dict()) for finding in layout_report.findings]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project_file", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("scene_id_list", nargs="*", metavar="scene id")
    arguments = parser.parse_args()
    project = json.loads(arguments.project_file.read_text(encoding="utf-8"))
    media_dir = arguments.project_file.resolve().parent / "media"
    theme.apply_style(project["style"])

    fault_count = 0
    for scene in project["scenes"]:
        if arguments.scene_id_list and scene["id"] not in arguments.scene_id_list:
            continue
        fault_list = draw_scene(project=project, scene=scene, media_dir=media_dir, scene_dir=arguments.output_dir.resolve() / scene["id"])
        fault_count += len(fault_list)
        print(f"{scene['id']}: {'nothing refused' if not fault_list else ''}", *fault_list, sep="\n  " if fault_list else "", flush=True)

    return 1 if fault_count else 0


if __name__ == "__main__":
    sys.exit(main())
