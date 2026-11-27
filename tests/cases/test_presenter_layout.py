"""A scene the presenter `--presenter` speaks over is drawn with nothing under her round frame: the scene's timeline
carries the part of the picture she stands over, and both renderers lay the content out beside it. Each case renders a
small scene with and without her, in the tall and the wide format, and counts the drawn pixels inside her circle."""

import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from support import harness

import config
from models import video_format
from prompts import visual_messages
from schemas.visual_spec import VisualSpec
from services import presenter_place_service
from services import scene_render_service
from services import timeline_compile_service
from services import video_format_service

ANIMATION_S = 1.5
WEB_TEMPLATES = config.PLAYBOOK_ROOT / "renderer_web" / "templates"
CATALOGUE_BARS = {"template": "bars", "header": "Cups sold",
                  "bar_chart": {"unit": "cups a day",
                                "bars": [{"id": "mon", "label": "Monday", "amount": 120, "amount_label": ""},
                                         {"id": "tue", "label": "Tuesday", "amount": 260, "amount_label": ""},
                                         {"id": "sat", "label": "Saturday", "amount": 410, "amount_label": ""}]},
                  "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["mon", "tue"]}]},
                            {"animation": 2, "events": [{"action": "show", "targets": ["sat"]}]}]}
DRAWN_DIFFERENCE = 60                                         # a pixel this far from the background is drawn content
MAX_DRAWN_SHARE = 0.003                                       # video compression leaves a few stray pixels at most
TALL_CONTENT_BOTTOM_ROW = 1650                                # renderer/theme.py's tall content bottom
TALL_MIDDLE_ROW = 1100                                        # a tall drawing reaches below this row: it uses the lower half
TITLE_FONT_PX = 48                                            # page_kit.js's header size
MIN_DRAWN_SHARE_WITHOUT = 0.01                               # the scene without her draws under her place: the test bites


def _build_web_spec(name: str) -> dict:
    """A web template's example from its contract, as a designer's spec."""

    example = json.loads((WEB_TEMPLATES / f"{name}.contract.json").read_text(encoding="utf-8"))["example"]
    animation_number_list = sorted({event["animation"] for event in example["events"]})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                  for event in example["events"] if event["animation"] == number]}
                      for number in animation_number_list]

    return {"template": name, "header": name.replace("_", " ").capitalize(), "web_data": example["data"],
            "animations": animation_spec_list}


def _render_last_still(spec: dict,
                       format_name: str,
                       is_presenter_shown: bool,
                       work_dir: Path) -> Image.Image:
    """Render `spec` for `format_name`, with the presenter's box in its timeline when she is shown, and give me the
    scene's still at its last animation."""

    animation_count = len(spec["animations"])
    animations = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number}
             for number in range(1, animation_count + 1)]
    canvas = video_format_service.read_scene_canvas(format_name)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s02-a", "animations": animations,
                                                                  "duration": ANIMATION_S * animation_count + 0.5},
                                                                 canvas, 15)
    harness.check(f"`{spec['template']}` compiles", report.ok, report.render_summary())
    presenter_box = presenter_place_service.find_scene_presenter_box(presenter="young-woman",
                                                                     format_name=format_name,
                                                                     kind_name="video",
                                                                     template=spec["template"])
    presenter_face = presenter_place_service.find_scene_presenter_face(presenter="young-woman",
                                                                       format_name=format_name, kind_name="video",
                                                                       template=spec["template"])
    if is_presenter_shown and presenter_box is not None:
        timeline["presenterBox"] = presenter_box
    if is_presenter_shown and presenter_face is not None:
        timeline["presenterFace"] = presenter_face
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    harness.check(f"`{spec['template']}` renders", rendered["ok"], (rendered.get("error") or "")[-300:])
    still = work_dir / "last.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ANIMATION_S * animation_count - 0.2:.2f}", "-i",
                    str(work_dir / "video.mp4"), "-frames:v", "1", str(still)], check=True)

    return Image.open(still).convert("RGB")


def _measure_drawn_share(still: Image.Image,
                         format_name: str) -> float:
    """Give me the share of the presenter's circle, as the assembly lays it on this scene, that the scene draws on."""

    is_tall = format_name == video_format.SHORTS
    left, top, side = presenter_place_service.find_presenter_place(video=config.settings.video, is_tall=is_tall)
    screen_width, screen_height = video_format_service.read_canvas(format_name)
    scene_width, scene_height = still.size
    scene_top = video_format_service.read_scene_top(screen_height, scene_height) if is_tall else 0
    centre_x = left + side / 2 - (screen_width - scene_width) / 2
    centre_y = top + side / 2 - scene_top
    background = still.getpixel((4, scene_height // 2))
    inside, drawn = 0, 0
    for y in range(int(centre_y - side / 2), int(centre_y + side / 2), 3):
        for x in range(int(centre_x - side / 2), int(centre_x + side / 2), 3):
            if (x - centre_x) ** 2 + (y - centre_y) ** 2 > (side / 2) ** 2:
                continue
            inside += 1
            pixel = still.getpixel((x, y))
            drawn += max(abs(channel - base) for channel, base in zip(pixel, background)) > DRAWN_DIFFERENCE

    return drawn / max(inside, 1)


def _check_clear_under_presenter(spec: dict,
                                 format_name: str) -> None:
    work_dir = Path(tempfile.mkdtemp())
    (work_dir / "without").mkdir()
    (work_dir / "with").mkdir()
    still_without = _render_last_still(spec=spec, format_name=format_name, is_presenter_shown=False,
                                       work_dir=work_dir / "without")
    still_with = _render_last_still(spec=spec, format_name=format_name, is_presenter_shown=True,
                                    work_dir=work_dir / "with")
    without = _measure_drawn_share(still=still_without, format_name=format_name)
    shown = _measure_drawn_share(still=still_with, format_name=format_name)
    name = f"`{spec['template']}` in {format_name}"
    harness.check(f"{name} without a presenter draws where she would stand", without >= MIN_DRAWN_SHARE_WITHOUT,
                  f"{without:.1%} of her circle drawn on; {work_dir}")
    harness.check(f"{name} with a presenter draws nothing under her circle", shown <= MAX_DRAWN_SHARE,
                  f"{shown:.1%} of her circle drawn on; {work_dir}")


def test_a_manim_bar_chart_leaves_the_presenter_clear_defect():
    # Defect: round 17's tall video showed the presenter over the bottom bars of a chart: the scene was drawn on the
    # whole screen as if nobody stood there. Fix: the timeline carries her box and the scene's content is moved into
    # the free part of its area beside her. A tall scene now fills the screen and her small corner covers it (the
    # owner's later choice), so the wide one is checked.
    _check_clear_under_presenter(spec=CATALOGUE_BARS, format_name=video_format.LANDSCAPE)


def test_a_web_agenda_and_racing_bars_leave_the_presenter_clear_defect():
    # Defect: round 17's presenter covered the agenda's last stop name and the racing bars' bottom bars. Fix: the web
    # page's fit moves the content into the free part beside her, as the Manim scene does.
    for name in ("agenda", "racing_bars"):
        _check_clear_under_presenter(spec=_build_full_spec(name), format_name=video_format.LANDSCAPE)


def _find_drawn_rows(still: Image.Image,
                     first_row: int,
                     last_row: int) -> tuple[int, int]:
    """Give me the first and the last row between `first_row` and `last_row` that has a drawn pixel in it."""

    background = still.getpixel((4, still.size[1] // 2))
    drawn_rows = [y for y in range(first_row, last_row)
                  if any(max(abs(channel - base) for channel, base in zip(still.getpixel((x, y)), background))
                         > DRAWN_DIFFERENCE for x in range(0, still.size[0], 3))]

    return drawn_rows[0], drawn_rows[-1]


def test_a_tall_scene_after_the_opening_has_her_small_face_at_the_top_right_and_the_screen_under_it_defect():
    # Defect: a tall scene's presenter stood as a square at the lower left, so every drawing either stopped above her
    # or ran under her. Fix: after the opening she is a small round face at the top right on the row of the scene's
    # title, and the drawing is laid out and centred on the rows under her, down to the captions.
    video = config.settings.video
    left, top, side = presenter_place_service.find_presenter_place(video=video, is_tall=True)
    harness.check("her face stands at the top right, inside the screen", left + side <= video.shorts_width
                  and left > video.shorts_width / 2 and top >= 150, f"{left} {top} {side}")
    for name in ("funnel", "agenda"):
        arguments = dict(presenter="young-woman", format_name=video_format.SHORTS, kind_name="video", template=name)
        face = presenter_place_service.find_scene_presenter_face(**arguments)
        harness.check(f"a tall `{name}` scene gets no presenter box", presenter_place_service.find_scene_presenter_box(
            **arguments) is None)
        harness.check(f"a tall `{name}` scene gets her face: the content starts under it and the title ends before it",
                      face is not None and face["contentTop"] > face["bottom"] and face["titleRight"] < face["left"],
                      str(face))
        work_dir = Path(tempfile.mkdtemp())
        still = _render_last_still(spec=_build_full_spec(name), format_name=video_format.SHORTS,
                                   is_presenter_shown=True, work_dir=work_dir)
        first_row, last_row = _find_drawn_rows(still=still, first_row=face["bottom"], last_row=TALL_CONTENT_BOTTOM_ROW)
        harness.check(f"a tall `{name}` stays under her face and reaches the lower half of the screen (row "
                      f"{TALL_MIDDLE_ROW})", first_row >= face["contentTop"] - 5 and last_row > TALL_MIDDLE_ROW,
                      f"drawn rows {first_row} to {last_row}; {work_dir}")
        share = _measure_drawn_share(still=still, format_name=video_format.SHORTS)
        harness.check(f"a tall `{name}` draws nothing under her round face", share <= MAX_DRAWN_SHARE,
                      f"{share:.1%} of her circle drawn on; {work_dir}")


def test_a_long_tall_title_wraps_before_her_face_defect():
    # Defect: the title ran along the whole row, under the face now standing at its right end. Fix: the title wraps
    # before her face, on a web page and in a Manim scene.
    face = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name=video_format.SHORTS,
                                                             kind_name="video", template="bars")
    for spec in (_build_full_spec("funnel"), dict(CATALOGUE_BARS)):
        spec["header"] = "How many cups sold on the busy market street"
        work_dir = Path(tempfile.mkdtemp())
        _render_last_still(spec=spec, format_name=video_format.SHORTS, is_presenter_shown=True, work_dir=work_dir)
        layout = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
        header = next((text for text in layout["snapshots"][-1]["texts"] if text["id"] == "header"), None)
        harness.check(f"the `{spec['template']}` title is measured", header is not None, str(layout["snapshots"][-1])[:300])
        harness.check(f"the `{spec['template']}` title ends before her face (column {face['titleRight']})",
                      header is not None and header["box"][2] <= face["titleRight"] + 2,
                      f"title box {header and header['box']}; {work_dir}")


def _build_full_spec(name: str) -> dict:
    """The contract's example, with a racing-bars race of ten bars: the example's few bars never reached her corner, so
    the check without her could not show that the page draws there."""

    spec = _build_web_spec(name)
    if name == "racing_bars":
        data = spec["web_data"]
        # the example's own bars stay (its events name them); more join until there are ten, all nearly as long as the
        # longest: the race sorts the longest to the top, so only long bottom bars reach her bottom corner
        for index in range(len(data["items"]), 10):
            data["items"].append({"id": f"extra{index}", "name": f"City {index + 1}"})
        for period in data["periods"]:
            for index, item in enumerate(data["items"]):
                period["values"][item["id"]] = 1000 + index
        data["top"] = 10

    return spec


def test_the_presenter_box_covers_her_square_on_each_scene_she_speaks():
    left, top, side = presenter_place_service.find_presenter_place(video=config.settings.video, is_tall=False)
    box = presenter_place_service.find_scene_presenter_box(presenter="man", format_name=video_format.LANDSCAPE,
                                                           kind_name="video", template="bars")
    harness.check("the wide box holds her whole square, in the scene's pixels",
                  box["left"] <= left and box["right"] >= left + side and box["top"] <= top
                  and box["bottom"] >= top + side, f"{box} {left} {top} {side}")
    for presenter, kind_name, template, format_name in (("", "video", "bars", video_format.SHORTS),
                                                        ("man", "silent", "bars", video_format.SHORTS),
                                                        ("man", "video", "title", video_format.LANDSCAPE),
                                                        ("man", "video", "hosts", video_format.SHORTS)):
        harness.check(f"no box for presenter {presenter!r}, a {kind_name} run, a {format_name} `{template}` scene",
                      presenter_place_service.find_scene_presenter_box(presenter=presenter,
                                                                       format_name=format_name,
                                                                       kind_name=kind_name,
                                                                       template=template) is None)
    # a tall title is the opening, where she stands in a large round window at the top right: its box is that square
    left, top, side = presenter_place_service.find_presenter_place(video=config.settings.video, is_tall=True,
                                                                   is_opening=True)
    box = presenter_place_service.find_scene_presenter_box(presenter="man", format_name=video_format.SHORTS,
                                                           kind_name="video", template="title")
    harness.check("a tall title's box holds her big opening square",
                  box is not None and box["left"] <= left and box["right"] >= left + side, f"{box} {left} {side}")


def test_a_motion_designer_is_told_where_the_presenter_stands():
    # a moving scene is placed by the designer's own numbers on a frame-sized canvas the renderer cannot move, so its
    # designer is told her box; without a presenter, and for a template the renderer lays out, nothing is said
    request = type("R", (), {})()
    request.inputs = {"slug": "s02-a", "item": {"title": "Shops", "role": "body", "goal": "g"},
                      "plan": {"template": "motion", "cast": [], "shots": [
                          {"animation": 1, "on_screen": [], "action": "a"}], "agenda_stops": []},
                      "timing": {"slug": "s02-a", "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                             "text": "Words."}], "duration": 3.5},
                      "output_kind": "video", "video_title": "Shops", "video_format": "landscape",
                      "presenter": "young-woman"}
    box = presenter_place_service.find_scene_presenter_box(presenter="young-woman", format_name="landscape",
                                                           kind_name="video", template="motion")
    brief = visual_messages.render_scene_brief(request)
    harness.check("a wide motion brief names her box in pixels",
                  f"x {box['left']} to {box['right']} and y {box['top']} to {box['bottom']}" in brief, brief[-600:])
    request.inputs["presenter"] = ""
    harness.check("without a presenter the brief names no box", "A presenter speaks" not in
                  visual_messages.render_scene_brief(request))
    request.inputs["presenter"] = "young-woman"
    request.inputs["plan"]["template"] = "custom"
    custom_brief = visual_messages.render_scene_brief(request)
    harness.check("a custom brief names her box in Manim units", "of the Manim frame" in custom_brief,
                  custom_brief[-400:])


def test_a_tall_motion_designer_is_told_her_face_and_to_start_every_picture_under_it():
    request = type("R", (), {})()
    request.inputs = {"slug": "s02-a", "item": {"title": "Shops", "role": "body", "goal": "g"},
                      "plan": {"template": "motion", "cast": [], "shots": [
                          {"animation": 1, "on_screen": [], "action": "a"}], "agenda_stops": []},
                      "timing": {"slug": "s02-a", "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                             "text": "Words."}], "duration": 3.5},
                      "output_kind": "video", "video_title": "Shops", "video_format": "shorts",
                      "presenter": "young-woman"}
    face = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name="shorts",
                                                             kind_name="video", template="motion")
    brief = visual_messages.render_scene_brief(request)
    harness.check("a tall motion brief names her small face at the top right",
                  f"over x {face['left']} to {face['right']} and y {face['top']} to {face['bottom']}" in brief
                  and f"starts under y {face['contentTop']}" in brief, brief[-900:])
    harness.check("a tall motion brief keeps every picture between her face's row and the captions",
                  f"between y {face['contentTop']} and y" in brief, brief[-1800:])
    request.inputs["presenter"] = ""
    harness.check("without a presenter a tall motion brief starts pictures at row 300 and names no face",
                  "between y 300 and y" in visual_messages.render_scene_brief(request)
                  and "small round face" not in visual_messages.render_scene_brief(request))
