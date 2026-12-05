"""The screen recording tool: a recording of an app plays with the scene's clock (so every frame of the video shows the
recording's own picture of that second), stops on a pause, and a place on it is pointed at like with a laser pen (a
circle round it or an arrow to it, with its words on the place) and zoomed onto.

Each case builds the scene the tool's example or a teacher's form would save, opens the tool's page in a browser through
the page probe (`support/web_page_probe.mjs`), seeks to a second and reads what the page shows."""

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 3.0
RESOLUTION = (1920, 1080)
VIDEO_SECOND = "() => document.querySelector('video').currentTime"


def _read_example() -> dict:
    contract = json.loads((config.WEB_TEMPLATES_DIR / "screen_recording.contract.json").read_text(encoding="utf-8"))

    return copy.deepcopy(contract["example"])


def _build_job(data: dict,
               events: list[dict],
               seek: float,
               expression: str,
               look: str = "dark") -> dict:
    animation_number_list = sorted({event["animation"] for event in events})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in events if event["animation"] == number]}
                           for number in animation_number_list]
    spec = {"template": "screen_recording", "header": "A walk through the app", "web_data": data,
            "animations": animation_spec_list}
    animation_list = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number}
                      for number in animation_number_list]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-screen-recording", "animations": animation_list,
                                          "duration": ANIMATION_S * len(animation_list) + 0.5}, RESOLUTION, 15)
    assert timeline is not None and report.ok, report.render_summary()
    timeline = event_timing.place_event_starts(timeline=timeline)
    theme.apply_style(look)
    style = dict(theme.STYLES[look])
    style["NAME"] = look
    style["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(config.WEB_TEMPLATES_DIR), "timeline": timeline, "style": style, "seek": seek,
            "expression": expression}


def _probe(job_list: list[dict]) -> list:
    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        answer_list = json.loads(output_path.read_text(encoding="utf-8"))
    for answer in answer_list:
        assert "error" not in answer, answer["error"]

    return [answer["value"] for answer in answer_list]


def test_the_recording_shows_the_second_the_scene_has_reached_and_stands_still_on_a_pause() -> None:
    example = _read_example()
    played_events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "pause"}]
    later_start = {**example["data"], "clip_start": 1.0, "speed": 0.5}

    playing, paused, from_later = _probe([
        _build_job(data=example["data"], events=played_events, seek=2.5, expression=VIDEO_SECOND),
        _build_job(data=example["data"], events=played_events, seek=5.5, expression=VIDEO_SECOND),
        _build_job(data=later_start, events=played_events, seek=2.0, expression=VIDEO_SECOND),
    ])

    assert abs(playing - 2.5) < 0.1, "1 second of the scene plays 1 second of the recording"
    assert abs(paused - 3.0) < 0.1, "a pause at the second animation's start holds the recording there"
    assert abs(from_later - 2.0) < 0.1, "a scene that starts on second 1 at half speed is on second 2 after 2 seconds"


def test_a_play_can_jump_to_a_second_and_a_scene_longer_than_its_recording_holds_a_late_picture_defect() -> None:
    # The defect: a scene longer than its recording sent the video to 0.05 s before its end; Chromium never finished that
    # seek, so the page kept the recording's first picture. The fix holds a picture 0.25 s before the end. A jump to a
    # second is `jump_to`, since `at` already says where in its animation an event starts.
    example = _read_example()
    jumped_events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "play", "jump_to": 1.0}]

    jumped, held = _probe([
        _build_job(data=example["data"], events=jumped_events, seek=4.0, expression=VIDEO_SECOND),
        _build_job(data=example["data"], events=[{"animation": 1, "action": "play"},
                                                 {"animation": 2, "action": "point", "targets": ["title-box"]},
                                                 {"animation": 3, "action": "clear"}], seek=8.9, expression=VIDEO_SECOND),
    ])

    assert abs(jumped - 2.0) < 0.1, f"the second play jumps to second 1 and has played 1 second since, not {jumped}"
    assert 6.0 < held < 6.6, "the 6.7 s recording holds a picture near its end"


def test_a_place_pointed_at_is_circled_with_its_words_on_it_zoomed_onto_and_the_next_gets_an_arrow() -> None:
    example = _read_example()
    expression = ("() => { const pens = [...document.querySelectorAll('.rec-pen')]; "
                  "const labels = [...document.querySelectorAll('.rec-label')]; "
                  "const frame = document.querySelector('.rec-frame').getBoundingClientRect(); "
                  "const inFrame = (box) => box.left >= frame.left && box.right <= frame.right && box.top >= frame.top && box.bottom <= frame.bottom; "
                  "return {pens: pens.map((pen) => [parseFloat(getComputedStyle(pen).opacity), parseFloat(getComputedStyle(pen).strokeDashoffset)]), "
                  "labels: labels.map((label) => [parseFloat(getComputedStyle(label).opacity), label.textContent, inFrame(label.getBoundingClientRect())]), "
                  "zoom: new DOMMatrix(getComputedStyle(document.querySelector('.rec-view')).transform).a}; }")

    before, circled, arrowed = _probe([
        _build_job(data=example["data"], events=example["events"], seek=2.9, expression=expression),
        _build_job(data=example["data"], events=example["events"], seek=5.9, expression=expression),
        _build_job(data=example["data"], events=example["events"], seek=8.9, expression=expression),
    ])

    circle, arrow_line, arrow_head = circled["pens"]
    assert [pen[0] for pen in before["pens"]] == [0, 0, 0] and before["zoom"] == 1
    assert circle[0] == 1 and abs(circle[1]) < 1, "the laser circle is drawn whole"
    assert circled["labels"][0] == [1, "The title counts its letters", True], "its words show inside the recording"
    assert circled["zoom"] > 2, "the view has moved in onto the circled place"
    assert arrow_line[0] == 0 and arrow_head[0] == 0, "the arrow waits for its own animation"
    assert arrowed["pens"][0][0] == 0, "the circle goes when the arrow comes"
    assert arrowed["pens"][1][0] == 1 and arrowed["pens"][2][0] == 1 and arrowed["zoom"] == 1
    assert arrowed["labels"][1] == [1, "Make sits far from the scenes", True]


def test_a_zoom_onto_a_place_with_no_circle_fills_almost_the_frame_defect() -> None:
    # The defect: a zoom onto the part of the screen a walk happens in kept room for a circle that was never drawn, so a
    # place of 0.6 of the width moved the view in by only 1.2 times.
    example = _read_example()
    form = {"id": "form", "x": 0.08, "y": 0.02, "width": 0.6, "height": 0.36}
    data = {**example["data"], "marks": [*example["data"]["marks"], form]}
    zoom_level = "() => new DOMMatrix(getComputedStyle(document.querySelector('.rec-view')).transform).a"

    (zoom,) = _probe([_build_job(data=data, events=[{"animation": 1, "action": "play"},
                                                     {"animation": 1, "action": "zoom", "targets": ["form"]}],
                                 seek=2.9, expression=zoom_level)])

    assert abs(zoom - 0.96 / 0.6) < 0.05, f"the form fills almost the frame's width, zoom {zoom}"


def test_a_circle_round_a_place_at_the_recording_edge_shows_whole_defect() -> None:
    # The defect: the circles were drawn inside the recording's frame, so one round a button at the edge of a phone
    # recording was cut by the frame. The pen now lies in a layer a little larger than the frame.
    example = _read_example()
    edge = {"id": "edge", "x": 0.8, "y": 0.4, "width": 0.19, "height": 0.08, "label": "Runs off the screen"}
    data = {**example["data"], "marks": [edge]}
    reach = ("() => { const pen = document.querySelector('.rec-pen').getBoundingClientRect(); "
             "const frame = document.querySelector('.rec-frame').getBoundingClientRect(); "
             "const window = document.querySelector('.rec-pen-window').getBoundingClientRect(); "
             "return {pastFrame: pen.right > frame.right, insideWindow: pen.right <= window.right, "
             "inFrame: document.querySelector('.rec-pen').closest('.rec-frame') !== null}; }")

    (answer,) = _probe([_build_job(data=data, events=[{"animation": 1, "action": "point", "targets": ["edge"]}],
                                   seek=2.9, expression=reach)])

    assert answer == {"pastFrame": True, "insideWindow": True, "inFrame": False}, answer


def test_the_recording_takes_its_own_shape_from_the_file_defect() -> None:
    # The defect: the width and height of each recording had to be typed by hand; a phone recording left at the PC's
    # 1440 x 900 was squeezed into a wide box. The page now reads the file's own size; the sample is 1440 x 900.
    example = _read_example()
    shape = ("() => { const box = document.querySelector('.rec-frame').getBoundingClientRect(); "
             "return Math.round(box.width / box.height * 100) / 100; }")

    own, given = _probe([_build_job(data=example["data"], events=[{"animation": 1, "action": "play"}], seek=1.0,
                                    expression=shape),
                         _build_job(data={**example["data"], "recording_width": 390, "recording_height": 844},
                                    events=[{"animation": 1, "action": "play"}], seek=1.0, expression=shape)])

    assert own == 1.6, f"the sample's own shape is 1440 to 900, not {own}"
    assert abs(given - 390 / 844) < 0.01, "a size the teacher gives is kept"


def test_a_recording_filling_the_whole_video_has_no_frame_round_it_and_its_title_on_it() -> None:
    # The owner: show the recording without the background frame. In a frame under the title it filled about half the
    # video's width; filling the whole video, the 1440 x 900 sample reaches the video's bottom and, under the title's
    # slim 64 px bar, its top.
    example = _read_example()
    reach = ("() => { const box = document.querySelector('.rec-frame').getBoundingClientRect(); "
             "const stage = document.getElementById('stage').getBoundingClientRect(); "
             "const header = document.querySelector('.d2v-header'); "
             "return {top: Math.round(box.top - stage.top), bottom: Math.round(stage.bottom - box.bottom), "
             "headerOnTop: Number(getComputedStyle(header).zIndex) > 0}; }")

    (answer,) = _probe([_build_job(data={**example["data"], "layout": "full"}, events=[{"animation": 1, "action": "play"}],
                                   seek=1.0, expression=reach)])

    assert answer == {"top": 64, "bottom": 0, "headerOnTop": True}, answer


def test_a_full_recording_stands_on_the_looks_paper_not_on_white_defect() -> None:
    # The defect: with `layout: "full"` the space beside a tall recording and the bar behind the title were white
    # whatever the look, while every other tool stands on the look's paper (beige in the whiteboard look). The fix lets
    # the page, the stage and the title's bar take the look's background.
    example = _read_example()
    paper = ("() => ({page: getComputedStyle(document.body).backgroundColor, stage: getComputedStyle(document.getElementById('stage')).backgroundColor, "
             "bar: getComputedStyle(document.getElementById('stage'), '::before').backgroundColor, "
             "title: getComputedStyle(document.querySelector('.d2v-header')).color})")
    whiteboard, dark = _probe([_build_job(data={**example["data"], "layout": "full"}, events=[{"animation": 1, "action": "play"}],
                                          seek=1.0, expression=paper, look=look) for look in ("whiteboard", "dark")])

    for look, answer in (("whiteboard", whiteboard), ("dark", dark)):
        background = theme.STYLES[look]["BACKGROUND"]
        paper_colour = f"rgb({int(background[1:3], 16)}, {int(background[3:5], 16)}, {int(background[5:7], 16)})"
        assert answer["page"] == paper_colour and answer["bar"] == paper_colour, f"{look}: the page and the bar are the look's {paper_colour}, not {answer}"
        assert answer["stage"] in (paper_colour, "rgba(0, 0, 0, 0)"), f"{look}: the stage shows the look's paper through it, not {answer}"
    assert whiteboard["title"] != dark["title"], "the title takes the look's text colour, dark on the beige and light on the dark look"


def test_a_place_the_recording_does_not_have_is_refused_by_name() -> None:
    animation_spec_list = [{"animation": 1, "events": [{"action": "point", "targets": ["nowhere"]}]}]
    spec = {"template": "screen_recording", "header": "A walk", "web_data": _read_example()["data"],
            "animations": animation_spec_list}

    _, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01", "animations": [{"index": 1, "start": 0, "end": 3}], "duration": 3.5},
        RESOLUTION, 15)

    assert not report.ok
    assert "nowhere" in " ".join(finding["detail"] for finding in report.as_dict()["findings"])


if __name__ == "__main__":
    harness.run_module(sys.modules[__name__])
