"""The words a `text` event lays over a recording stand on the screen: the page is read in the order the renderer draws
its frames (a late moment, back to the first frame, then forward), and the scene check refuses a scene whose `text`
event showed no words on any frame."""

import json
import subprocess
import tempfile
from pathlib import Path

from support import harness, page_probe

from validators import scene_validator

WORDS = "SPOILER ALERT"
SCRIPT = """
  await window.D2V.seek(8.7);
  await window.D2V.seek(0);
  for (let frame = 1; frame <= 38; frame += 1) { await window.D2V.seek(frame / 15); }
  return window.D2V.listShownTexts().map((shown) => shown.text);"""


def _write_recording(path: Path) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x282828:s=360x640:r=10:d=10", "-c:v",
                    "libx264", "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120)


def test_a_film_title_at_the_scenes_first_second_shows_its_words_defect():
    # The defect: a spoiler warning whose `text` event stood at second 0 showed no words in any frame of the built video.
    # The title hid itself and showed itself at the same second, and a page drawn frame by frame from the first one never
    # ran the second instruction again.
    with tempfile.TemporaryDirectory() as folder:
        recording = Path(folder) / "night.mp4"
        _write_recording(recording)
        data = {"src": str(recording), "recording_width": 360, "recording_height": 640, "layout": "full",
                "texts": [{"id": "spoiler", "text": WORDS, "place": "middle", "look": "film_title"}]}
        events = [(1, {"action": "play", "targets": [], "at": 0.0}), (1, {"action": "text", "targets": ["spoiler"], "at": 0.0})]
        shown = page_probe.probe([page_probe.make_case("screen_recording", data, events, SCRIPT, time=0.0,
                                                       resolution=page_probe.TALL)])[0]

    harness.check("the words stand on the screen at 2.5 s of a page drawn from its first frame", shown == [WORDS], str(shown))


def _judge(shown_id_list: list[str]):
    """Judge a scene whose timeline lays the words `spoiler` and whose page showed the texts `shown_id_list`."""

    scene_dir = Path(tempfile.mkdtemp()) / "s04-spoiler"
    scene_dir.mkdir(parents=True)
    timeline = {"template": "screen_recording", "events": [{"animation": 1, "action": "text", "targets": ["spoiler"], "at": 0.0}]}
    shown = {"stepSeconds": 0.1667, "endSeconds": 4.0, "words": {text_id: WORDS for text_id in shown_id_list},
             "changes": [{"time": 0, "ids": shown_id_list}]}
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps({"snapshots": [], "crossings": [], "shownTexts": shown}),
                                                                encoding="utf-8")

    return scene_validator.validate_layout_file(scene_dir, 24)


def test_a_scene_whose_words_never_show_is_refused():
    report = _judge([])
    harness.check("the scene is refused, naming the words' id",
                  harness.codes(report) == {"TEXT_NEVER_SHOWN"} and "'spoiler'" in report.findings[0].detail and not report.is_acceptable,
                  str(report.as_dict()))


def test_a_scene_whose_words_show_passes():
    report = _judge(["text:spoiler"])
    harness.check("words the page showed pass", report.ok, str(report.as_dict()))
