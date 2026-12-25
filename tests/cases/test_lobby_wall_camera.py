"""The `lobby_wall` page's camera: how large the lit frame stands on the screen, in a wide frame and in a tall one."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models import video_format
from services import subtitle_image_service

FRAME_NAMES = ("first", "second", "third", "fourth")
READ_SCRIPT = "return window.lobbyState;"


def _read_lit_frame(name: str,
                    resolution: tuple[int, int],
                    caption_top: int | None = None) -> dict:
    """Give me the box on the screen of the frame `name`, its light and sign included, once the camera rests on it; the video
    burns its captions from row `caption_top` down when it is given."""

    photo = Path(tempfile.mkdtemp()) / "photo.png"
    Image.new(mode="RGB", size=(1600, 1600), color=(150, 120, 90)).save(photo)
    frame_list = [{"id": frame_name, "src": str(photo), "role": frame_name.title()} for frame_name in FRAME_NAMES]
    event_list = [(1, {"action": "wide"}), (2, {"action": "light", "targets": [name]})]
    case = page_probe.make_case(template="lobby_wall",
                                data={"frames": frame_list},
                                event_list=event_list,
                                script=READ_SCRIPT,
                                resolution=resolution)
    if caption_top:
        case["timeline"]["captionStrip"] = {"top": caption_top}
    state = page_probe.probe(case_list=[case])[0]
    harness.check(f"the wall is drawn with {name} lit", state is not None, str(state))

    return state["frameBoxList"][FRAME_NAMES.index(name)]


def test_the_lit_picture_fills_most_of_a_wide_frames_height_defect():
    # Defect: in a wide video the camera hardly moved, so the picture the voice speaks of filled a fifth of the screen's width.
    # Fix: in a wide frame the camera comes close to the lit frame, which stands whole with its light and its sign.
    width, height = page_probe.WIDE
    for name in FRAME_NAMES:
        box = _read_lit_frame(name=name, resolution=page_probe.WIDE)
        harness.check(f"wide: {name} fills at least 80% of the height", box["height"] >= 0.8 * height, str(box))
        is_whole = box["left"] >= 0 and box["top"] >= 0 and box["right"] <= width and box["bottom"] <= height
        harness.check(f"wide: {name} stands whole on the screen", is_whole, str(box))


def test_a_wide_video_with_burnt_captions_keeps_the_lit_frame_above_them_defect():
    # Defect: the signs of a wide wall reached under the row where the burnt captions start, so a caption of two lines lay on a sign.
    # Fix: the wall hangs above that row, and the camera keeps the lit frame above it too.
    caption_top = subtitle_image_service.find_caption_strip_top(video_format.LANDSCAPE)
    for name in FRAME_NAMES:
        box = _read_lit_frame(name=name, resolution=page_probe.WIDE, caption_top=caption_top)
        harness.check(f"captions: {name} stands above them", box["top"] >= 0 and box["bottom"] <= caption_top, f"{caption_top} {box}")
        harness.check(f"captions: {name} fills at least 80% of the free height", box["height"] >= 0.8 * caption_top, str(box))


def test_no_sign_is_cut_by_the_edge_of_a_wide_frame_defect():
    # Defect: once the camera came close to the lit frame of a wide wall, the words on the signs beside it were cut by the
    # screen's edge, and the build refused the scene. Fix: the words of a sign that is not lit are gone while the camera is close.
    photo = Path(tempfile.mkdtemp()) / "photo.png"
    Image.new(mode="RGB", size=(1600, 1600), color=(150, 120, 90)).save(photo)
    frame_list = [{"id": frame_name, "src": str(photo), "role": f"The {frame_name}", "year": "2017", "number": number}
                  for number, frame_name in enumerate(FRAME_NAMES, start=1)]
    event_list = [(1, {"action": "light", "targets": ["first"]}), (2, {"action": "light", "targets": ["second"]}),
                  (3, {"action": "light", "targets": ["fourth"]})]
    case = page_probe.make_case(template="lobby_wall",
                                data={"frames": frame_list},
                                event_list=event_list,
                                script="return window.D2V.listShownTexts().map((one) => one.text);",
                                resolution=page_probe.WIDE)
    finding_list = page_probe.find_scene_check_findings(timeline=case["timeline"], style=case["style"])
    off_frame_list = [str(finding) for finding in finding_list if finding.code == "TEXT_OFF_FRAME"]
    harness.check("the build's scene check finds no sign cut by the frame", off_frame_list == [], str(off_frame_list)[:600])

    shown_text_list = page_probe.probe(case_list=[case])[0]
    harness.check("the lit frame shows its role, its year and its number", sorted(shown_text_list or []) == ["2017", "4", "The fourth"],
                  str(shown_text_list))


def test_no_sign_is_cut_while_the_camera_of_a_wide_frame_moves_defect():
    # Defect: on the camera's way from the whole wall to a picture, and from one picture to the next, signs that left the screen
    # still showed their words, cut by its edge, and the build refused a scene whose first light came late in its sentence.
    # Fix: a sign's words fade out before the edge reaches them, at every moment of the move.
    photo = Path(tempfile.mkdtemp()) / "photo.png"
    Image.new(mode="RGB", size=(1600, 1600), color=(150, 120, 90)).save(photo)
    frame_list = [{"id": frame_name, "src": str(photo), "role": f"The {frame_name}", "year": "2017", "number": number}
                  for number, frame_name in enumerate(FRAME_NAMES, start=1)]
    event_list = [(1, {"action": "light", "targets": ["first"], "at": 0.6}), (2, {"action": "light", "targets": ["fourth"], "at": 0.1}),
                  (3, {"action": "wide", "at": 0.1})]
    read_shown = """return [...document.querySelectorAll(".lw-role, .lw-year")].filter((one) => getComputedStyle(one).visibility === "visible")
        .map((one) => { const range = document.createRange(); range.selectNodeContents(one); const box = range.getBoundingClientRect();
                        return {text: one.textContent, box: [box.left, box.top, box.right, box.bottom]}; });"""
    moment_list = [step * 0.2 for step in range(45)]
    case_list = [page_probe.make_case(template="lobby_wall",
                                      data={"frames": frame_list},
                                      event_list=event_list,
                                      script=read_shown,
                                      time=moment,
                                      resolution=page_probe.WIDE) for moment in moment_list]
    width = page_probe.WIDE[0]
    cut_list, shown_count = [], 0
    for moment, shown_list in zip(moment_list, page_probe.probe(case_list=case_list)):
        shown_count += len(shown_list or [])
        cut_list += [f"{moment:.1f} s: {one['text']} {one['box']}" for one in shown_list or [] if one["box"][0] < 0 or one["box"][2] > width]
    harness.check("the wall shows its signs' words at the moments read", shown_count > 0, str(shown_count))
    harness.check("no word is cut by the screen's edge at any moment", cut_list == [], f"{len(cut_list)}: {cut_list[:6]}")


def test_a_tall_wall_keeps_its_small_camera_move():
    box = _read_lit_frame(name="first", resolution=page_probe.TALL)
    harness.check("tall: the lit frame stays about half the screen wide", box["width"] <= 0.5 * page_probe.TALL[0], str(box))
