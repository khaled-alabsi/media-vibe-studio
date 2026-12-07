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
               look: str = "dark",
               resolution: tuple[int, int] = RESOLUTION) -> dict:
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
                                          "duration": ANIMATION_S * len(animation_list) + 0.5}, resolution, 15)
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
                                                     {"animation": 1, "action": "zoom", "targets": ["form"]},
                                                     {"animation": 2, "action": "pause"}],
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

    own, given = _probe([_build_job(data={**example["data"], "layout": "framed"}, events=[{"animation": 1, "action": "play"}],
                                    seek=1.0, expression=shape),
                         _build_job(data={**example["data"], "layout": "framed", "recording_width": 390, "recording_height": 844},
                                    events=[{"animation": 1, "action": "play"}], seek=1.0, expression=shape)])

    assert own == 1.6, f"the sample's own shape is 1440 to 900, not {own}"
    assert abs(given - 390 / 844) < 0.01, "a size the teacher gives is kept"


COVER = ("() => { const stage = document.getElementById('stage').getBoundingClientRect(); "
         "const video = document.querySelector('video').getBoundingClientRect(); "
         "const frame = document.querySelector('.rec-frame'); const frameBox = frame.getBoundingClientRect(); "
         "const style = getComputedStyle(frame); "
         "return {coversStage: video.left <= stage.left + 0.5 && video.top <= stage.top + 0.5 && video.right >= stage.right - 0.5 && video.bottom >= stage.bottom - 0.5, "
         "frameIsStage: Math.abs(frameBox.width - stage.width) < 1 && Math.abs(frameBox.height - stage.height) < 1 && Math.abs(frameBox.left - stage.left) < 1 && Math.abs(frameBox.top - stage.top) < 1, "
         "plain: style.boxShadow === 'none' && style.borderRadius === '0px', layout: document.body.dataset.layout, "
         "zoom: new DOMMatrix(getComputedStyle(document.querySelector('.rec-view')).transform).a}; }")


def test_a_recording_with_no_layout_given_fills_the_whole_wide_frame_edge_to_edge_defect() -> None:
    # The defect: a recording whose `layout` was left out played in a rounded frame with a shadow, in the middle of the
    # video under the title, with the look's paper round it. The fix makes the whole video the default: no frame, and the
    # recording covers the video from edge to edge.
    example = _read_example()
    data = {key: value for key, value in example["data"].items() if key != "layout"}

    answer, framed = _probe([_build_job(data=data, events=[{"animation": 1, "action": "play"}], seek=1.0, expression=COVER),
                             _build_job(data={**data, "layout": "framed"}, events=[{"animation": 1, "action": "play"}],
                                        seek=1.0, expression=COVER)])

    assert answer == {"coversStage": True, "frameIsStage": True, "plain": True, "layout": "full", "zoom": 1}, answer
    assert framed["frameIsStage"] is False and framed["plain"] is False, "the framed layout stays for a teacher who asks for it"


def test_a_phone_recording_fills_a_tall_frame_edge_to_edge_defect() -> None:
    # The defect: in a tall video (a Short) every recording played in the content area under the title, a phone recording
    # in a frame with a zoom window under it. The fix lets a tall recording cover the whole 1080 x 1920 frame; a wide
    # recording in a tall frame stays drawn whole on top with its zoom window, as before.
    example = _read_example()
    phone = {key: value for key, value in example["data"].items() if key != "layout"}
    phone.update({"recording_width": 390, "recording_height": 844})
    events = [{"animation": 1, "action": "play"}]

    tall_phone, wide_in_tall = _probe([
        _build_job(data=phone, events=events, seek=1.0, expression=COVER, resolution=(1080, 1920)),
        _build_job(data={key: value for key, value in example["data"].items() if key != "layout"}, events=events, seek=1.0,
                   expression=COVER, resolution=(1080, 1920))])

    assert tall_phone == {"coversStage": True, "frameIsStage": True, "plain": True, "layout": "full", "zoom": 1}, tall_phone
    assert wide_in_tall["layout"] == "framed" and wide_in_tall["frameIsStage"] is False, wide_in_tall


def test_a_phone_film_with_a_crop_in_a_wide_frame_covers_it_and_its_marks_land_right_defect() -> None:
    # The defect: a tall phone film shown in a wide video sat as a narrow strip in the middle of the video. The fix covers
    # the whole frame with the cropped part of the film (the part cut away is the film's, never a letterbox), and a mark
    # given as a share of that part is circled where that part shows, and zooms onto where it shows.
    example = _read_example()
    crop = {"x": 0.0, "y": 0.3, "width": 1.0, "height": 0.3}
    mark = {"id": "middle", "x": 0.4, "y": 0.4, "width": 0.2, "height": 0.2, "label": "The middle"}
    data = {"src": example["data"]["src"], "recording_width": 390, "recording_height": 844, "crop": crop, "marks": [mark]}
    pen_centre = ("() => { const stage = document.getElementById('stage').getBoundingClientRect(); "
                  "const pen = document.querySelector('.rec-pen').getBoundingClientRect(); "
                  "return [Math.round((pen.left + pen.right) / 2 - stage.left), Math.round((pen.top + pen.bottom) / 2 - stage.top)]; }")

    cover, pen, zoomed = _probe([
        _build_job(data=data, events=[{"animation": 1, "action": "play"}], seek=1.0, expression=COVER),
        _build_job(data=data, events=[{"animation": 1, "action": "point", "targets": ["middle"]}], seek=2.9, expression=pen_centre),
        _build_job(data=data, events=[{"animation": 1, "action": "zoom", "targets": ["middle"]}, {"animation": 2, "action": "pause"}],
                   seek=2.9, expression=COVER)])

    assert cover["coversStage"] and cover["frameIsStage"] and cover["layout"] == "full", cover
    assert abs(pen[0] - 960) < 60 and abs(pen[1] - 540) < 60, f"the circle sits round the middle of the video, not at {pen}"
    assert zoomed["coversStage"] and zoomed["zoom"] > 1.5, f"the zoom moves in and the film still covers the video, not {zoomed}"


def test_a_zoom_that_leaves_the_view_moved_in_ends_zoomed_out_on_the_whole_recording_defect() -> None:
    # The defect: a scene whose last event zoomed in stayed zoomed in to its last frame. The fix zooms back out by itself
    # and holds the whole recording still for the scene's last 2 seconds (the scene here is 6.5 s long).
    example = _read_example()
    events = [{"animation": 1, "action": "zoom", "targets": ["title-box"]}, {"animation": 2, "action": "pause"}]

    zoomed_in, hold_start, at_end = _probe([_build_job(data=example["data"], events=events, seek=seek, expression=COVER)
                                            for seek in (2.9, 4.6, 6.4)])

    assert zoomed_in["zoom"] > 2, f"the view is moved in while the words are about the place, not {zoomed_in}"
    assert hold_start["zoom"] == 1 and at_end["zoom"] == 1, f"the whole recording holds still for the last 2 seconds: {hold_start} {at_end}"
    assert at_end["coversStage"], "the whole recording still fills the video edge to edge"


TITLE_STATE = ("() => { const header = document.querySelector('.d2v-header'); const band = document.querySelector('.rec-title-band'); "
               "return {title: parseFloat(getComputedStyle(header).opacity), band: band ? parseFloat(getComputedStyle(band).opacity) : null, "
               "colour: getComputedStyle(header).color, shade: band ? getComputedStyle(band).backgroundImage : ''}; }")


def test_the_scene_title_comes_in_at_its_title_event_and_lies_light_on_a_dark_band_defect() -> None:
    # The defect: the scene's title stood on the recording from the first frame, before the voice named it, and in the
    # whiteboard look its dark letters were unreadable over a dark film. The fix keeps the title and its band off until
    # a `title` event, and shows it in light letters on a soft dark band in every look.
    example = _read_example()
    data = {key: value for key, value in example["data"].items() if key != "layout"}
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "title"}]
    no_title = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "pause"}]

    before, after_whiteboard, after_dark, never = _probe([
        _build_job(data=data, events=events, seek=1.0, expression=TITLE_STATE),
        _build_job(data=data, events=events, seek=5.0, expression=TITLE_STATE, look="whiteboard"),
        _build_job(data=data, events=events, seek=5.0, expression=TITLE_STATE, look="dark"),
        _build_job(data=data, events=no_title, seek=5.0, expression=TITLE_STATE)])

    assert before["title"] == 0 and before["band"] == 0, f"nothing of the title shows before its word: {before}"
    assert never["title"] == 0 and never["band"] == 0, f"a scene with no title event shows no title: {never}"
    for look, shown in (("whiteboard", after_whiteboard), ("dark", after_dark)):
        assert shown["title"] == 1 and shown["band"] == 1, f"{look}: the title and its band are in after the event: {shown}"
        assert shown["colour"] == "rgb(255, 255, 255)" and "linear-gradient" in shown["shade"], f"{look}: light letters on the dark band: {shown}"


def test_a_tall_full_screen_title_shows_on_a_solid_backing_for_a_few_seconds_then_leaves_the_game_bar_clear_defect() -> None:
    # The defect: in a tall video a phone film fills the whole frame and the scene's title, drawn from its word to the
    # scene's end on a backing that faded to nothing, lay over the game's own top bar (score, timer), so neither could be
    # read. The fix gives the title in a tall full-screen recording a solid dark backing and takes it away 3 seconds
    # after it came in; a wide video keeps its title to the scene's end.
    example = _read_example()
    phone = {key: value for key, value in example["data"].items() if key != "layout"}
    phone.update({"recording_width": 390, "recording_height": 844})
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "title"}, {"animation": 3, "action": "pause"}]

    shown, gone, wide_late = _probe([
        _build_job(data=phone, events=events, seek=4.5, expression=TITLE_STATE, resolution=(1080, 1920)),
        _build_job(data=phone, events=events, seek=8.5, expression=TITLE_STATE, resolution=(1080, 1920)),
        _build_job(data={key: value for key, value in example["data"].items() if key != "layout"}, events=events, seek=8.5,
                   expression=TITLE_STATE)])

    assert shown["title"] == 1 and shown["band"] == 1, f"the title is in just after its word: {shown}"
    assert "rgba(8, 10, 16, 0.92) 0%" in shown["shade"] and "rgba(8, 10, 16, 0.92) 8" in shown["shade"], \
        f"the backing is solid behind the title, so the game's bar under it does not show through: {shown}"
    assert gone["title"] == 0 and gone["band"] == 0, f"the title and its backing are gone 5 seconds after its word: {gone}"
    assert wide_late["title"] == 1 and wide_late["band"] == 1, f"a wide video keeps its title to the scene's end: {wide_late}"


WORDS_STATE = ("() => { const stage = document.getElementById('stage').getBoundingClientRect(); "
               "return [...document.querySelectorAll('.rec-text')].map((element) => { const box = element.getBoundingClientRect(); "
               "return {opacity: parseFloat(getComputedStyle(element).opacity), "
               "letters: [...element.querySelectorAll('span')].map((letter) => parseFloat(getComputedStyle(letter).opacity)), "
               "inside: box.left >= stage.left && box.right <= stage.right && box.top >= stage.top && box.bottom <= stage.bottom, "
               "left: Math.round(box.left), top: Math.round(box.top)}; }); }")


def test_words_over_the_recording_come_in_at_their_event_with_their_effect_and_go_on_clear_defect() -> None:
    # The defect: the recording had no way to show words over it, so every sentence the voice said stayed unwritten. The
    # fix adds `texts`, off until a `text` event brings each in with its effect (pop, slide or type) in its place, and
    # `clear` with their ids takes them away.
    example = _read_example()
    text_list = [{"id": "first", "text": "No approval step", "place": "top_left", "effect": "pop"},
                 {"id": "second", "text": "Score never moves", "place": "bottom_right", "effect": "slide"},
                 {"id": "third", "text": "Typed in", "place": "middle", "effect": "type"}]
    data = {**example["data"], "texts": text_list}
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "text", "targets": ["first", "second", "third"]},
              {"animation": 3, "action": "clear", "targets": ["first"]}]

    before, after, cleared = _probe([_build_job(data=data, events=events, seek=seek, expression=WORDS_STATE)
                                     for seek in (1.0, 5.9, 8.9)])

    assert [words["opacity"] for words in before] == [0, 0, 0], f"no words before their event: {before}"
    assert [words["opacity"] for words in after] == [1, 1, 1] and all(words["inside"] for words in after), after
    assert after[2]["letters"] and set(after[2]["letters"]) == {1}, f"the typed words are typed out whole: {after[2]}"
    assert after[0]["left"] < after[1]["left"] and after[0]["top"] < after[1]["top"], "top left lies above and left of bottom right"
    assert [words["opacity"] for words in cleared] == [0, 1, 1], f"clear takes only the named words away: {cleared}"


MONTAGE_STATE = ("() => { const stage = document.getElementById('stage').getBoundingClientRect(); "
                 "return [...document.querySelectorAll('.rec-clip')].map((clip) => { const box = clip.getBoundingClientRect(); "
                 "return {covers: box.left <= stage.left + 0.5 && box.top <= stage.top + 0.5 && box.right >= stage.right - 0.5 && box.bottom >= stage.bottom - 0.5, "
                 "left: Math.round(box.left), top: Math.round(box.top), right: Math.round(box.right), bottom: Math.round(box.bottom), "
                 "second: clip.querySelector('video').currentTime}; }); }")


def test_a_montage_slides_each_clip_in_from_its_side_full_screen_at_its_next_event_defect() -> None:
    # The defect: one scene could show only one recording, so a montage of several clips needed a scene each, with a cut
    # between them. The fix adds `clips`: each fills the whole video, waits beyond its own side, slides in over the one
    # before at a `next` event and plays from its start second on.
    example = _read_example()
    clip_list = [{"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 2, "from": "left"},
                 {"id": "third", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "down"}]
    data = {**example["data"], "clips": clip_list}
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "next", "targets": ["second"]},
              {"animation": 3, "action": "next"}]

    waiting, first_in, both_in = _probe([_build_job(data=data, events=events, seek=seek, expression=MONTAGE_STATE)
                                         for seek in (1.0, 5.9, 8.9)])

    assert waiting[0]["right"] <= 0 and waiting[1]["top"] >= 1080, f"each clip waits beyond its own side: {waiting}"
    assert first_in[0]["covers"] and first_in[1]["top"] >= 1080, f"the first clip fills the video, the other still waits: {first_in}"
    assert abs(first_in[0]["second"] - (2 + 2.9)) < 0.15, f"the clip plays from its start second since its event: {first_in[0]}"
    assert both_in[0]["covers"] and both_in[1]["covers"], f"a `next` with no target brings in the next clip: {both_in}"
    assert abs(both_in[1]["second"] - (1 + 2.9)) < 0.15, both_in[1]


FRAMED_CLIP_STATE = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
                     "return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height}; }; "
                     "const main = document.querySelector('.rec-frame'); const clip = document.querySelector('.rec-clip'); "
                     "return {layout: document.body.dataset.layout, stage: box(document.getElementById('stage')), main: box(main), "
                     "clip: box(clip), clipVideo: box(clip.querySelector('video')), "
                     "mainLook: [getComputedStyle(main).borderRadius, getComputedStyle(main).boxShadow], "
                     "clipLook: [getComputedStyle(clip).borderRadius, getComputedStyle(clip).boxShadow]}; }")
MONTAGE_EVENTS = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "next", "targets": ["second"]}]
PHONE_CROP = {"x": 0.375, "y": 0.0, "width": 0.25, "height": 1.0}     # a tall part of the wide sample: 360 x 900, 0.4 as wide as high


def test_a_clip_of_a_framed_scene_is_drawn_in_the_frame_at_its_own_shape_not_stretched_over_the_video_defect() -> None:
    # The defect: in a scene with `layout: framed` every clip of its montage filled the whole video, so a tall phone film
    # (390 x 844) was blown up about five times and blurred. The fix draws a clip in a frame like the scene's own recording
    # (rounded, with the shadow, inside the free area under the title) at the clip's own shape; the full layout still fills
    # the video, and a clip's `crop` still chooses the part that shows.
    example = _read_example()
    tall_clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "left", "crop": PHONE_CROP}
    wide_clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "left"}
    framed = {**example["data"], "layout": "framed"}

    tall, wide, full, tall_frame = _probe([
        _build_job(data={**framed, "clips": [tall_clip]}, events=MONTAGE_EVENTS, seek=5.9, expression=FRAMED_CLIP_STATE),
        _build_job(data={**framed, "clips": [wide_clip]}, events=MONTAGE_EVENTS, seek=5.9, expression=FRAMED_CLIP_STATE),
        _build_job(data={**example["data"], "layout": "full", "clips": [tall_clip]}, events=MONTAGE_EVENTS, seek=5.9,
                   expression=FRAMED_CLIP_STATE),
        _build_job(data={**framed, "clips": [tall_clip]}, events=MONTAGE_EVENTS, seek=5.9, expression=FRAMED_CLIP_STATE,
                   resolution=(1080, 1920))])

    clip = tall["clip"]
    assert tall["layout"] == "framed", tall
    assert abs(clip["width"] / clip["height"] - 0.4) < 0.02, f"the clip keeps the cropped part's own shape, 0.4, not {clip}"
    assert clip["width"] < tall["stage"]["width"] / 2 and clip["height"] < tall["stage"]["height"], f"the clip does not fill the video: {clip}"
    assert abs(clip["height"] - tall["main"]["height"]) <= 2 and abs(clip["top"] - tall["main"]["top"]) <= 2, \
        f"the clip stands in the same free area as the scene's own recording: {clip} against {tall['main']}"
    assert tall["clipLook"] == tall["mainLook"] and tall["clipLook"][1] != "none", f"the clip has the recording's rounded frame and shadow: {tall}"
    video = tall["clipVideo"]
    assert video["left"] >= clip["left"] - 1 and video["right"] <= clip["right"] + 1 and video["top"] >= clip["top"] - 1 and video["bottom"] <= clip["bottom"] + 1, \
        f"the film stays inside its frame: {video} in {clip}"
    assert all(abs(wide["clip"][side] - wide["main"][side]) <= 2 for side in ("left", "top", "right", "bottom")), \
        f"a clip of the recording's own shape fills the very box the recording does: {wide}"
    assert full["layout"] == "full" and full["clip"]["left"] <= full["stage"]["left"] + 0.5 and full["clip"]["right"] >= full["stage"]["right"] - 0.5 \
        and full["clip"]["top"] <= full["stage"]["top"] + 0.5 and full["clip"]["bottom"] >= full["stage"]["bottom"] - 0.5, f"the full layout is as it was: {full}"
    inside = tall_frame["clip"]
    assert inside["left"] >= 0 and inside["right"] <= tall_frame["stage"]["width"] and inside["top"] >= 0 and inside["bottom"] <= tall_frame["stage"]["height"] \
        and abs(inside["width"] / inside["height"] - 0.4) < 0.02, f"in a tall video too the clip stands whole at its own shape: {tall_frame}"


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
