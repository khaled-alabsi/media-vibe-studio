"""Render every web template's contract example as a short demo, tall (beside the presenter's place) and wide, and
write the gallery: one screenshot of each and a page that says what each template is for and what it can do.

The screenshots go to docs/sources/assets/templates/ (the page links them as @assets/templates/<file>) and the page to docs/pages/templates.md, both in the documentation
website at the repository root (kept in git); the demo clips go to output/template-demos/ (videos stay out of git),
and this script makes them again on any machine.

Usage, from the repository root: .venv/bin/python docs/templates/build_template_gallery.py [template ...] [--format tall|wide|both]
"""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image


def _find_program_root() -> Path:
    """Give me the d2v folder, the one that holds playbook.default.json, searched upward from this file."""
    for folder in Path(__file__).resolve().parents:
        if (folder / "playbook.default.json").is_file():
            return folder
    raise FileNotFoundError("no folder above this script holds playbook.default.json, so d2v was not found")


PROGRAM_ROOT = _find_program_root()
sys.path.insert(0, str(PROGRAM_ROOT / "src"))

from schemas.visual_spec import VisualSpec  # noqa: E402
from services import presenter_place_service  # noqa: E402
from services import scene_render_service  # noqa: E402
from services import timeline_compile_service  # noqa: E402
from services import web_template_contract_service  # noqa: E402

REPO_ROOT = PROGRAM_ROOT.parent
IMAGE_DIR = REPO_ROOT / "docs" / "sources" / "assets" / "templates"
DEMO_DIR = REPO_ROOT / "output" / "template-demos"
GALLERY_PAGE = REPO_ROOT / "docs" / "pages" / "templates.md"
ANIMATION_SECONDS = 2.0
TAIL_SECONDS = 0.6
FPS = 15
# a tall run's presenter after the opening: her small round face at the top right, beside the scene's title
TALL_PRESENTER_FACE = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name="shorts",
                                                                       kind_name="video", template="agenda")
RESOLUTION_BY_FORMAT = {"tall": (1080, 1920), "wide": (1920, 1080)}
SCREENSHOT_WIDTH_BY_FORMAT = {"tall": 270, "wide": 480}


def _build_spec(template: str,
                example: dict) -> tuple[dict, list[dict]]:
    """Give me a scene of `template`'s contract example, one animation per animation its events name, and its animations."""
    animation_number_list = sorted({event["animation"] for event in example["events"]})
    animation_spec_list = []
    for number in animation_number_list:
        event_list = [{key: value for key, value in event.items() if key != "animation"}
                      for event in example["events"] if event["animation"] == number]
        animation_spec_list.append({"animation": number, "events": event_list})
    spec = {"template": template, "header": template.replace("_", " ").capitalize(), "web_data": example["data"],
            "animations": animation_spec_list}
    animation_list = [{"index": number, "start": ANIMATION_SECONDS * (number - 1), "end": ANIMATION_SECONDS * number}
                 for number in range(1, len(animation_spec_list) + 1)]

    return spec, animation_list


def _render_demo(template: str,
                 example: dict,
                 video_format: str) -> str:
    """Render one template's demo in one format; give me "" when it was made, else what went wrong."""
    spec, animation_list = _build_spec(template=template, example=example)
    scene = {"slug": f"demo-{template}", "animations": animation_list, "duration": ANIMATION_SECONDS * len(animation_list) + TAIL_SECONDS}
    visual_spec = VisualSpec.model_validate(spec)
    timeline, report = timeline_compile_service.compile_timeline(spec=visual_spec,
                                                                 scene=scene,
                                                                 resolution=RESOLUTION_BY_FORMAT[video_format],
                                                                 fps=FPS)
    if not report.ok:
        return report.render_summary()
    if video_format == "tall":
        timeline["presenterFace"] = TALL_PRESENTER_FACE
    scene_dir = Path(tempfile.mkdtemp(prefix=f"d2v-demo-{template}-"))
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    if not rendered["ok"]:
        shutil.rmtree(scene_dir, ignore_errors=True)
        return rendered.get("error") or "the renderer made no video"

    # 1. the demo clip, out of git; the last still, small, into the gallery
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(scene_dir / "video.mp4", DEMO_DIR / f"{template}-{video_format}.mp4")
    last_still = sorted((scene_dir / "keyframes").glob("*.png"))[-1]
    image = Image.open(last_still).convert("RGB")
    width = SCREENSHOT_WIDTH_BY_FORMAT[video_format]
    image = image.resize((width, round(image.height * width / image.width)))
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    image.save(IMAGE_DIR / f"{template}-{video_format}.jpg", quality=82)
    shutil.rmtree(scene_dir, ignore_errors=True)

    return ""


def _write_gallery_page(contract_dict: dict) -> None:
    """Write the page that shows every web template: what it is for, what it can do, and its two screenshots."""
    line_list = ["# Template gallery", "",
                 "Pick a web template by what it is for, what its scenes can do, and how it looks in a tall frame "
                 "and a wide one.", "",
                 "Each still shows the example of the template's contract. The empty lower left of a tall still "
                 "is the presenter's place.", ""]
    for template, contract in contract_dict.items():
        action_text = ", ".join(f"`{action}`" for action in contract.actions)
        line_list += [f"## `{template}`", "", f"For: {contract.use_for}.", "", f"Actions: {action_text}.", ""]
        image_list = [f"![{template} {video_format}](@assets/templates/{template}-{video_format}.jpg)"
                      for video_format in ("tall", "wide") if (IMAGE_DIR / f"{template}-{video_format}.jpg").is_file()]
        line_list += [" ".join(image_list) if image_list else "No still yet.", ""]
    GALLERY_PAGE.write_text("\n".join(line_list), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the web templates' demos and write their gallery.")
    parser.add_argument("templates", nargs="*", help="templates to render; none renders every web template")
    parser.add_argument("--format", choices=("tall", "wide", "both"), default="both")
    arguments = parser.parse_args()
    contract_dict = web_template_contract_service.load_web_template_contracts()
    template_list = arguments.templates or list(contract_dict)
    format_list = ["tall", "wide"] if arguments.format == "both" else [arguments.format]
    failure_count = 0
    for template in template_list:
        for video_format in format_list:
            error = _render_demo(template=template, example=contract_dict[template].example,
                                 video_format=video_format)
            print(f"{template} {video_format}: {'made' if not error else 'failed: ' + error[-200:]}", flush=True)
            failure_count += bool(error)
    _write_gallery_page(contract_dict=contract_dict)
    print(f"gallery: {GALLERY_PAGE.relative_to(REPO_ROOT)}; demos: {DEMO_DIR}", flush=True)

    return 1 if failure_count else 0


if __name__ == "__main__":
    sys.exit(main())
