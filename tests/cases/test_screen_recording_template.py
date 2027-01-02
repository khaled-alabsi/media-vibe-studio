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
from models import video_format
from schemas.visual_spec import VisualSpec
from services import subtitle_image_service
from services import timeline_compile_service
from validators import scene_validator

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 3.0
RESOLUTION = (1920, 1080)
TALL_FRAME = (1080, 1920)
VIDEO_SECOND = "() => document.querySelector('video').currentTime"
# the row a tall video's burnt captions start at, less the gap: the band a film is fitted into ends here (a scene with no title
# event has no title strip, so its band starts at the top)
CAPTION_STRIP_TOP = subtitle_image_service.find_caption_strip_top(video_format.SHORTS)


def _read_example() -> dict:
    contract = json.loads((config.WEB_TEMPLATES_DIR / "screen_recording.contract.json").read_text(encoding="utf-8"))

    return copy.deepcopy(contract["example"])


def _build_job(data: dict,
               events: list[dict],
               seek: float,
               expression: str,
               look: str = "dark",
               resolution: tuple[int, int] = RESOLUTION,
               recording_number: int | None = None) -> dict:
    animation_number_list = sorted({event["animation"] for event in events})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in events if event["animation"] == number]}
                           for number in animation_number_list]
    spec = {"template": "screen_recording", "header": "A walk through the app", "web_data": data,
            "animations": animation_spec_list}
    # the line spoken by the person's own recorded voice is marked so, as the narration marks it
    animation_list = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number,
                       **({"isRecording": True} if number == recording_number else {})}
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

    # The sample is 16:10, shown whole at the video's height: 1728 of the 1920 pixels of width, so the form is 0.6 of 0.9.
    assert abs(zoom - 0.96 / (0.6 * 0.9)) < 0.05, f"the form fills almost the frame's width, zoom {zoom}"


def test_a_circle_round_a_place_at_the_recording_edge_shows_whole_defect() -> None:
    # The defect: the circles were drawn inside the recording's frame, so one round a button at the edge of a phone
    # recording was cut by the frame. The pen now lies in a layer a little larger than the frame.
    example = _read_example()
    edge = {"id": "edge", "x": 0.8, "y": 0.4, "width": 0.19, "height": 0.08, "label": "Runs off the screen"}
    # A recording of the video's own shape (16:9) covers the frame, so a circle at its edge runs past the frame.
    data = {**example["data"], "recording_width": 1920, "recording_height": 1080, "marks": [edge]}
    reach =("() => { const pen = document.querySelector('.rec-pen').getBoundingClientRect(); "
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
         "const video = document.querySelector('.rec-view > video').getBoundingClientRect(); "
         "const frame = document.querySelector('.rec-frame'); const frameBox = frame.getBoundingClientRect(); "
         "const style = getComputedStyle(frame); "
         "return {coversStage: video.left <= stage.left + 0.5 && video.top <= stage.top + 0.5 && video.right >= stage.right - 0.5 && video.bottom >= stage.bottom - 0.5, "
         "frameIsStage: Math.abs(frameBox.width - stage.width) < 1 && Math.abs(frameBox.height - stage.height) < 1 && Math.abs(frameBox.left - stage.left) < 1 && Math.abs(frameBox.top - stage.top) < 1, "
         "plain: style.boxShadow === 'none' && style.borderRadius === '0px', layout: document.body.dataset.layout, "
         "zoom: new DOMMatrix(getComputedStyle(document.querySelector('.rec-view')).transform).a}; }")


def test_a_recording_with_no_layout_given_fills_the_whole_wide_frame_edge_to_edge_defect() -> None:
    # The defect: a recording whose `layout` was left out played in a rounded frame with a shadow, in the middle of the
    # video under the title, with the look's paper round it. The fix makes the whole video the default: no frame, and the
    # recording fills the video from edge to edge (the sample is 16:10 in a 16:9 video, so it stands whole at the video's height with
    # a blurred copy of itself in the strips beside it, and covers nothing it would cut).
    example = _read_example()
    data = {key: value for key, value in example["data"].items() if key != "layout"}

    answer, framed = _probe([_build_job(data=data, events=[{"animation": 1, "action": "play"}], seek=1.0, expression=COVER),
                             _build_job(data={**data, "layout": "framed"}, events=[{"animation": 1, "action": "play"}],
                                        seek=1.0, expression=COVER)])

    assert answer == {"coversStage": False, "frameIsStage": True, "plain": True, "layout": "full", "zoom": 1}, answer
    assert framed["frameIsStage"] is False and framed["plain"] is False, "the framed layout stays for a teacher who asks for it"


BAND_COVER = ("() => { const video = document.querySelector('.rec-view > video').getBoundingClientRect(); "
              "const frame = document.querySelector('.rec-frame').getBoundingClientRect(); "
              "const style = getComputedStyle(document.querySelector('.rec-frame')); "
              "return {coversFrame: video.left <= frame.left + 0.5 && video.top <= frame.top + 0.5 && video.right >= frame.right - 0.5 && video.bottom >= frame.bottom - 0.5, "
              "frame: [frame.left, frame.top, frame.right, frame.bottom].map(Math.round), "
              "plain: style.boxShadow === 'none' && style.borderRadius === '0px', layout: document.body.dataset.layout}; }")


def test_a_recording_of_the_shape_of_the_band_between_the_strips_covers_the_band_defect() -> None:
    # The defect: in a tall video (a Short) a phone recording covered the whole 1080 x 1920 frame, so the burnt captions lay on its
    # bottom rows. The fix gives a tall recording the band above the caption strip (here no title event, so no title strip: 1080 x
    # 1674); a recording of that band's shape covers it edge to edge, and a wide recording in a tall frame stays drawn whole on top
    # with its zoom window, as before.
    example = _read_example()
    phone = {key: value for key, value in example["data"].items() if key != "layout"}
    phone.update({"recording_width": 1080, "recording_height": CAPTION_STRIP_TOP})      # a recording of the band's own shape
    events = [{"animation": 1, "action": "play"}]

    tall_phone, wide_in_tall = _probe([
        _build_job(data=phone, events=events, seek=1.0, expression=BAND_COVER, resolution=TALL_FRAME),
        _build_job(data={key: value for key, value in example["data"].items() if key != "layout"}, events=events, seek=1.0,
                   expression=COVER, resolution=TALL_FRAME)])

    assert tall_phone == {"coversFrame": True, "frame": [0, 0, 1080, CAPTION_STRIP_TOP], "plain": True, "layout": "full"}, tall_phone
    assert wide_in_tall["layout"] == "framed" and wide_in_tall["frameIsStage"] is False, wide_in_tall


def test_a_phone_film_with_a_crop_in_a_wide_frame_shows_its_cropped_part_whole_and_its_marks_land_right_defect() -> None:
    # The defect: a tall phone film shown in a wide video sat as a narrow strip in the middle of the video. The fix shows the
    # cropped part of the film (the maker's choice of what to keep) at the video's full height, whole, on a blurred copy of itself,
    # and a mark given as a share of that part is circled where that part shows, and zooms onto where it shows.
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

    assert cover["frameIsStage"] and cover["layout"] == "full", cover
    assert not cover["coversStage"], f"the film's cropped part is shown whole, not cut again to the video's shape: {cover}"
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
    assert at_end["frameIsStage"] and not at_end["coversStage"], "the whole recording stands whole in the video, on its blurred copy"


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


STRIPS_STATE = ("() => { const box = (element) => { if (!element) { return null; } const rect = element.getBoundingClientRect(); "
                "return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height, "
                "colour: getComputedStyle(element).backgroundColor, opacity: parseFloat(getComputedStyle(element).opacity)}; }; "
                "const header = document.querySelector('.d2v-header'); const backdrop = document.querySelector('.rec-frame > .d2v-film-backdrop'); "
                "return {film: box(document.querySelector('.rec-view video')), frame: box(document.querySelector('.rec-frame')), "
                "header: box(header), title: parseFloat(getComputedStyle(header).opacity), titleStrip: box(document.querySelector('.rec-title-strip')), "
                "captionStrip: box(document.querySelector('.rec-caption-strip')), backdrop: box(backdrop), "
                "titleBand: Boolean(document.querySelector('.rec-title-band'))}; }")


def test_a_tall_title_stands_in_a_solid_strip_of_its_own_for_the_whole_scene_and_the_film_is_fitted_under_it_defect() -> None:
    # The defect: in a tall video a phone film filled the whole frame, so for 3 to 4 seconds at the scene's start the title's dark
    # band dimmed the game's top bar (score, timer) and the title was printed over the game's own words. The fix reserves a solid strip
    # at the top for the title (as tall as the title really is) and fits the film whole under it: the film never lies under the title,
    # nothing dims it, and the title stays in its strip to the scene's end. A wide video keeps its title and its band to the scene's end.
    example = _read_example()
    phone = {key: value for key, value in example["data"].items() if key != "layout"}
    phone.update({"recording_width": 390, "recording_height": 844})
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "title"}, {"animation": 3, "action": "pause"}]

    before, shown, late, wide_late = _probe([
        _build_job(data=phone, events=events, seek=1.0, expression=STRIPS_STATE, resolution=TALL_FRAME),
        _build_job(data=phone, events=events, seek=4.5, expression=STRIPS_STATE, resolution=TALL_FRAME),
        _build_job(data=phone, events=events, seek=8.5, expression=STRIPS_STATE, resolution=TALL_FRAME),
        _build_job(data={key: value for key, value in example["data"].items() if key != "layout"}, events=events, seek=8.5,
                   expression=TITLE_STATE)])

    for name, state in (("before the title's word", before), ("just after it", shown), ("at the scene's end", late)):
        strip = state["titleStrip"]
        assert strip is not None and strip["top"] == 0 and strip["left"] == 0 and strip["width"] == 1080, f"{name}: the title strip: {state}"
        assert strip["colour"] == "rgb(8, 10, 16)" and strip["opacity"] == 1, f"{name}: the strip is solid, nothing shows through: {strip}"
        assert state["header"]["bottom"] <= strip["bottom"], f"{name}: the title lies inside its strip: {state}"
        assert state["film"]["top"] >= strip["bottom"] - 0.5, f"{name}: the film starts under the title strip: {state}"
        assert state["titleBand"] is False, f"{name}: a tall video has no dimming band over the film: {state}"
    assert before["title"] == 0, f"the title is not on before its word: {before}"
    assert shown["title"] == 1 and late["title"] == 1, f"the title stays to the scene's end: {shown} {late}"
    assert wide_late["title"] == 1 and wide_late["band"] == 1, f"a wide video keeps its title to the scene's end: {wide_late}"


def test_a_tall_phone_film_is_fitted_whole_between_the_title_strip_and_the_caption_strip_defect() -> None:
    # The defect: the burnt caption (a dark band from row 1690, up to two lines) covered the bottom of a phone film in a Short: a
    # basket, the bottom lane, the game's buttons. The fix reserves a caption strip from the row the assembly's tallest caption band
    # starts at (less a gap) to the bottom, and fits the whole film, with its blurred copy, between the title strip and that strip.
    # With captions off the strip goes and the film uses the height down to the bottom.
    example = _read_example()
    phone = {key: value for key, value in example["data"].items() if key != "layout"}
    phone.update({"recording_width": 390, "recording_height": 844})
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "title"}]
    captions_off = _build_job(data=phone, events=events, seek=4.5, expression=STRIPS_STATE, resolution=TALL_FRAME)
    captions_off["timeline"]["captionStrip"] = None
    no_title = _build_job(data=phone, events=[{"animation": 1, "action": "play"}], seek=1.0, expression=STRIPS_STATE, resolution=TALL_FRAME)

    shown, off, untitled = _probe([_build_job(data=phone, events=events, seek=4.5, expression=STRIPS_STATE, resolution=TALL_FRAME),
                                   captions_off, no_title])

    band_top = shown["titleStrip"]["bottom"]
    film = shown["film"]
    caption = shown["captionStrip"]
    assert caption is not None and caption["top"] == CAPTION_STRIP_TOP and caption["bottom"] == 1920, f"the caption strip: {shown}"
    assert caption["colour"] == "rgb(8, 10, 16)" and caption["opacity"] == 1, f"the caption strip is solid: {caption}"
    caption_band_top, caption_band_bottom = subtitle_image_service.measure_tallest_caption_band(video_format.SHORTS)
    assert caption["top"] <= caption_band_top and caption_band_bottom <= caption["bottom"], \
        f"the tallest caption band the assembly draws, rows {caption_band_top} to {caption_band_bottom}, lies inside the strip: {caption}"
    assert film["top"] >= band_top - 0.5 and film["bottom"] <= CAPTION_STRIP_TOP + 0.5, f"the film lies between the two strips: {film}"
    assert abs(film["height"] - (CAPTION_STRIP_TOP - band_top)) <= 2 and abs(film["width"] - film["height"] * 390 / 844) <= 2, \
        f"the whole film fills the band's height: {film}"
    assert abs((film["left"] + film["right"]) / 2 - 540) <= 2, f"the film stands in the middle: {film}"
    assert shown["frame"]["top"] == band_top and shown["frame"]["bottom"] == CAPTION_STRIP_TOP, f"its window is the band: {shown['frame']}"
    backdrop = shown["backdrop"]
    assert backdrop["top"] >= band_top - 0.5 and backdrop["bottom"] <= CAPTION_STRIP_TOP + 0.5 and backdrop["width"] >= 1079.5, \
        f"the blurred copy fills the sides of the band and no more: {backdrop}"

    assert off["captionStrip"] is None and abs(off["film"]["bottom"] - 1920) <= 2, f"with no captions the film uses the whole height: {off}"
    assert untitled["titleStrip"] is None and untitled["film"]["top"] <= 0.5, \
        f"a scene with no title event has no title strip: {untitled}"


def test_a_place_film_in_a_short_runs_under_the_captions_to_the_frames_bottom_with_no_caption_strip_defect() -> None:
    # The defect: footage of a place in a Short (a satellite film of a sea) stopped at the burnt captions' row and left a solid
    # black strip of about 250 px under it, which a place video's review refuses as a black strip under a clip. The fix:
    # `film_under_captions` lets the film run on to the frame's bottom, under the captions, with no strip; left out, a recording
    # of an app keeps its caption strip, so no caption lies on the app's own words.
    example = _read_example()
    place = {key: value for key, value in example["data"].items() if key not in ("layout", "marks", "texts")}
    place.update({"recording_width": 1080, "recording_height": 1920, "film_under_captions": True})
    app = {key: value for key, value in place.items() if key != "film_under_captions"}
    events = [{"animation": 1, "action": "play"}]

    under, kept = _probe([_build_job(data=place, events=events, seek=1.0, expression=STRIPS_STATE, resolution=TALL_FRAME),
                          _build_job(data=app, events=events, seek=1.0, expression=STRIPS_STATE, resolution=TALL_FRAME)])

    assert under["captionStrip"] is None and under["titleStrip"] is None, f"a place film has no strip: {under}"
    film = under["film"]
    assert abs(film["top"]) <= 2 and abs(film["bottom"] - 1920) <= 2 and abs(film["width"] - 1080) <= 2, \
        f"the place film fills the whole tall frame, down to its bottom: {film}"
    assert under["backdrop"] is None, f"a film of the frame's shape needs no blurred copy: {under}"
    assert kept["captionStrip"] is not None and kept["captionStrip"]["top"] == CAPTION_STRIP_TOP, \
        f"an app's recording keeps its caption strip: {kept}"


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
    # `top_left` draws the place tools' shared tag instead (its own cases are in test_place_tag.py)
    text_list = [{"id": "first", "text": "No approval step", "place": "top_right", "effect": "pop"},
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
    assert after[0]["top"] < after[1]["top"], "top right lies above bottom right"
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


WHOLE_FILM_STATE = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
                    "return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height}; }; "
                    "const stage = document.getElementById('stage').getBoundingClientRect(); "
                    "const film = document.querySelector('.rec-view video'); const backdrop = document.querySelector('.rec-frame > .d2v-film-backdrop video'); "
                    "return {stage: box(document.getElementById('stage')), film: box(film), second: film.currentTime, "
                    "backdrop: backdrop ? {...box(backdrop), filter: getComputedStyle(backdrop).filter, second: backdrop.currentTime} : null}; }")


def test_a_phone_film_of_another_shape_than_a_tall_frame_is_shown_whole_on_a_blurred_copy_of_itself_defect() -> None:
    # The defect: a phone film of 390 x 844 in a 1080 x 1920 Short was scaled to cover the frame (2.77 times, 1080 x 2337), so
    # 417 px of its height were cut off: the game's own top bar and bottom controls were lost. The fix shows the whole film
    # (in the middle, at the band's full height) and fills the side strips with a blurred, darkened copy of the same film playing
    # in sync; a film of the band's own shape (within 5%) still covers the band, as it did the frame.
    example = _read_example()
    base = {key: value for key, value in example["data"].items() if key != "layout"}
    events = [{"animation": 1, "action": "play"}]
    shape_list = [(390, 844), (400, 844), (1080, CAPTION_STRIP_TOP), (1040, CAPTION_STRIP_TOP)]

    phone, wider, same_shape, near_shape = _probe([
        _build_job(data={**base, "recording_width": width, "recording_height": height}, events=events, seek=1.0,
                   expression=WHOLE_FILM_STATE, resolution=TALL_FRAME) for width, height in shape_list])

    film = phone["film"]
    assert abs(film["height"] - CAPTION_STRIP_TOP) <= 2 and abs(film["width"] - CAPTION_STRIP_TOP * 390 / 844) <= 2, \
        f"the whole film stands in the band's height: {film}"
    assert film["top"] >= -1 and film["bottom"] <= CAPTION_STRIP_TOP + 1 and film["left"] >= 0 and film["right"] <= 1080, \
        f"nothing of the film is cut off: {film}"
    assert abs((film["left"] + film["right"]) / 2 - 540) <= 2, f"the film stands in the middle: {film}"
    backdrop = phone["backdrop"]
    assert backdrop is not None, f"the side strips are filled with a copy of the film: {phone}"
    assert backdrop["left"] <= 0.5 and backdrop["top"] <= 0.5 and backdrop["right"] >= 1079.5 and backdrop["bottom"] >= CAPTION_STRIP_TOP - 0.5, \
        f"the copy covers the whole band: {backdrop}"
    assert "blur" in backdrop["filter"] and "brightness" in backdrop["filter"], f"the copy is blurred and darkened: {backdrop['filter']}"
    assert abs(backdrop["second"] - phone["second"]) < 0.05 and abs(phone["second"] - 1.0) < 0.15, f"the copy plays in sync: {phone}"
    assert wider["backdrop"] is not None and abs(wider["film"]["width"] - CAPTION_STRIP_TOP * 400 / 844) <= 2, \
        f"a film 16% off the band's shape is shown whole too: {wider}"
    for covered in (same_shape, near_shape):
        assert covered["backdrop"] is None, f"a film of the band's own shape needs no copy behind it: {covered}"
        assert covered["film"]["left"] <= 0.5 and covered["film"]["right"] >= 1079.5 and covered["film"]["top"] <= 0.5 \
            and covered["film"]["bottom"] >= CAPTION_STRIP_TOP - 0.5, f"it covers the band as before: {covered}"


def test_a_film_of_another_shape_than_a_wide_frame_is_shown_whole_on_a_blurred_copy_of_itself_defect() -> None:
    # The defect: a 16:10 film (1440 x 900) in a 16:9 video (1920 x 1080) was scaled to 1920 x 1200 to cover the frame, so 10% of its
    # height was cut off. The fix shows it whole (1728 x 1080, in the middle) with a blurred, darkened copy of the film playing in sync
    # in the strips beside it; a film within 5% of the video's shape (1900 x 1080) still covers it, and a clip that slides in with
    # `next` follows the same rule.
    example = _read_example()
    base = {key: value for key, value in example["data"].items() if key != "layout"}
    events = [{"animation": 1, "action": "play"}]
    clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "left"}
    clip_state = ("() => { const clip = document.querySelector('.rec-clip'); const film = clip.querySelector(':scope > video').getBoundingClientRect(); "
                  "return {width: film.width, height: film.height, backdrop: Boolean(clip.querySelector('.d2v-film-backdrop video'))}; }")

    sixteen_ten, same_shape, in_clip = _probe([
        _build_job(data=base, events=events, seek=1.0, expression=WHOLE_FILM_STATE),
        _build_job(data={**base, "recording_width": 1900, "recording_height": 1080}, events=events, seek=1.0, expression=WHOLE_FILM_STATE),
        _build_job(data={**base, "clips": [clip]}, events=MONTAGE_EVENTS, seek=5.9, expression=clip_state)])

    film = sixteen_ten["film"]
    assert abs(film["height"] - 1080) <= 2 and abs(film["width"] - 1728) <= 2 and abs(film["left"] - 96) <= 2, f"the film stands whole in the middle: {film}"
    assert sixteen_ten["backdrop"] is not None and "blur" in sixteen_ten["backdrop"]["filter"] \
        and abs(sixteen_ten["backdrop"]["second"] - sixteen_ten["second"]) < 0.05, f"a blurred copy plays in sync behind it: {sixteen_ten}"
    assert same_shape["backdrop"] is None and same_shape["film"]["left"] <= 0.5 and same_shape["film"]["right"] >= 1919.5, f"a film of the video's own shape covers it: {same_shape}"
    assert abs(in_clip["height"] - 1080) <= 2 and abs(in_clip["width"] - 1728) <= 2 and in_clip["backdrop"], f"a clip is shown whole too: {in_clip}"


def test_the_marks_zoom_and_clips_of_a_whole_phone_film_line_up_with_the_film_defect() -> None:
    # The defect: every place on a phone film in a Short was measured on the film's covering size (2337 px high). The fix
    # measures marks, zoom and clips on the whole film (here 774 x 1674, the band above the caption strip), so a circle round a
    # place at 0.2 of the film's width and height stands there, a zoom onto a place leaves the whole film as it is (a Short never
    # shows the film cut or past the frame), and a tall clip coming in is shown whole on a copy of itself.
    example = _read_example()
    mark = {"id": "corner", "x": 0.1, "y": 0.1, "width": 0.2, "height": 0.2, "label": "The corner"}
    middle = {"id": "middle", "x": 0.4, "y": 0.3, "width": 0.2, "height": 0.1}
    data = {"src": example["data"]["src"], "recording_width": 390, "recording_height": 844, "marks": [mark, middle]}
    pen_centre = ("() => { const stage = document.getElementById('stage').getBoundingClientRect(); "
                  "const pen = document.querySelector('.rec-pen').getBoundingClientRect(); "
                  "return [Math.round((pen.left + pen.right) / 2 - stage.left), Math.round((pen.top + pen.bottom) / 2 - stage.top)]; }")
    zoomed_state = ("() => { const band = document.querySelector('.rec-frame').getBoundingClientRect(); "
                    "const film = document.querySelector('.rec-view video').getBoundingClientRect(); "
                    "return {covers: film.left <= band.left + 0.5 && film.top <= band.top + 0.5 && film.right >= band.right - 0.5 && film.bottom >= band.bottom - 0.5, "
                    "place: [Math.round(film.left + 0.5 * film.width), Math.round(film.top + 0.35 * film.height)], zoom: film.height / " + str(CAPTION_STRIP_TOP) + "}; }")
    tall_clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "left", "crop": PHONE_CROP}
    clip_state = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
                  "return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height}; }; "
                  "const clip = document.querySelector('.rec-clip'); const backdrop = clip.querySelector('.d2v-film-backdrop video'); "
                  "return {film: box(clip.querySelector(':scope > video')), backdrop: backdrop ? box(backdrop) : null, "
                  "backdropSecond: backdrop ? backdrop.currentTime : null, second: clip.querySelector(':scope > video').currentTime}; }")

    pen, zoomed, clip = _probe([
        _build_job(data=data, events=[{"animation": 1, "action": "point", "targets": ["corner"]}], seek=2.9, expression=pen_centre,
                   resolution=TALL_FRAME),
        _build_job(data=data, events=[{"animation": 1, "action": "zoom", "targets": ["middle"]}, {"animation": 2, "action": "pause"}],
                   seek=2.9, expression=zoomed_state, resolution=TALL_FRAME),
        _build_job(data={**data, "clips": [tall_clip]}, events=MONTAGE_EVENTS, seek=5.9, expression=clip_state, resolution=TALL_FRAME)])

    film_width = CAPTION_STRIP_TOP * 390 / 844
    whole_left = (1080 - film_width) / 2
    assert abs(pen[0] - (whole_left + 0.2 * film_width)) < 40 and abs(pen[1] - 0.2 * CAPTION_STRIP_TOP) < 40, \
        f"the circle sits round the place on the whole film, at about ({whole_left + 0.2 * film_width:.0f}, {0.2 * CAPTION_STRIP_TOP:.0f}), not at {pen}"
    assert not zoomed["covers"] and abs(zoomed["zoom"] - 1) < 0.01, f"a zoom in a Short keeps the whole film as it is, it does not move in: {zoomed}"
    assert abs(zoomed["place"][0] - 540) < 2 and abs(zoomed["place"][1] - (0.35 * CAPTION_STRIP_TOP)) < 2, f"the place stays where the film shows it: {zoomed}"
    assert abs(clip["film"]["height"] - CAPTION_STRIP_TOP) <= 2 and abs(clip["film"]["width"] - CAPTION_STRIP_TOP * 0.4) <= 2, f"the clip is shown whole: {clip}"
    assert clip["backdrop"] is not None and clip["backdrop"]["width"] >= 1079.5, f"a tall clip has a copy of itself behind it: {clip}"
    assert abs(clip["backdropSecond"] - clip["second"]) < 0.05, f"the clip's copy plays in sync: {clip}"


def test_a_wide_video_that_burns_captions_fits_the_film_above_them_and_one_that_burns_none_is_as_before_defect() -> None:
    # The defect: a wide video that burns its captions (a silent one, or `burnSubtitles` on) drew them from row 839 to 1026 of 1080,
    # over the bottom of a film that stood at the video's full height. The fix has the scene told where the captions start and
    # fits the film above them, on a solid strip; with no captions the film stands at the full height, as it did.
    example = _read_example()
    base = {key: value for key, value in example["data"].items() if key != "layout"}
    events = [{"animation": 1, "action": "play"}]
    wide_caption_top = subtitle_image_service.find_caption_strip_top(video_format.LANDSCAPE)
    burning = _build_job(data=base, events=events, seek=1.0, expression=STRIPS_STATE)
    burning["timeline"]["captionStrip"] = {"top": wide_caption_top}
    silent = _build_job(data=base, events=events, seek=1.0, expression=STRIPS_STATE)
    silent["timeline"]["captionStrip"] = None

    with_captions, without = _probe([burning, silent])

    assert 0.7 * 1080 < wide_caption_top < 1080, f"the wide caption strip starts in the lower part of the video: {wide_caption_top}"
    assert abs(with_captions["film"]["height"] - wide_caption_top) <= 2 and with_captions["film"]["top"] >= -0.5, \
        f"the film is fitted above the captions: {with_captions['film']}"
    assert with_captions["captionStrip"]["top"] == wide_caption_top and with_captions["captionStrip"]["bottom"] == 1080, with_captions["captionStrip"]
    assert with_captions["titleStrip"] is None, "a wide video keeps its title on the soft band, no strip at the top"
    assert without["captionStrip"] is None and abs(without["film"]["height"] - 1080) <= 2, f"with no captions the film stands at the full height: {without}"


def test_low_words_of_a_wide_video_end_above_its_burned_captions_defect() -> None:
    # The defect: "15 megaton" stood at the bottom right of a wide film, and the caption's dark band covered the tail of its "g".
    # The fix ends words at the bottom above the row where the captions start; with no captions they stand where they stood.
    example = _read_example()
    data = {**example["data"], "texts": [{"id": "low", "text": "15 megaton", "place": "bottom_right", "effect": "pop"}]}
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "text", "targets": ["low"]}]
    low_words_state = ("() => { const box = document.querySelector('.rec-text').getBoundingClientRect(); "
                       "return {top: box.top, bottom: box.bottom}; }")
    wide_caption_top = subtitle_image_service.find_caption_strip_top(video_format.LANDSCAPE)
    burning = _build_job(data=data, events=events, seek=5.9, expression=low_words_state)
    burning["timeline"]["captionStrip"] = {"top": wide_caption_top}
    silent = _build_job(data=data, events=events, seek=5.9, expression=low_words_state)
    silent["timeline"]["captionStrip"] = None

    with_captions, without = _probe([burning, silent])

    assert wide_caption_top - 40 <= with_captions["bottom"] <= wide_caption_top, f"the words end above the captions: {with_captions}"
    assert abs(without["bottom"] - 965) <= 2, f"with no captions the words stand at the content's lower edge: {without}"


CLIP_DIP_STATE =("() => { const clip = document.querySelector('.rec-clip'); const dip = document.querySelector('.rec-dip'); "
                  "const band = document.querySelector('.rec-frame').getBoundingClientRect(); const box = clip.getBoundingClientRect(); "
                  "return {clipOpacity: parseFloat(getComputedStyle(clip).opacity), dip: parseFloat(getComputedStyle(dip).opacity), "
                  "clipBox: [box.left, box.top, box.right, box.bottom], band: [band.left, band.top, band.right, band.bottom]}; }")


def test_a_zoom_in_a_short_never_moves_the_film_past_its_band_at_any_second_defect() -> None:
    # The defect: a `zoom` onto the game's top bar (a mark as wide as the film) moved a phone film in by 1.34 times, past the
    # band on both sides, so the film was cut by the strips and the frame, and went back out afterwards. The fix holds a zoom in a
    # Short to what keeps the whole film in its band: a film is fitted whole, so it has no room to grow and the zoom leaves it as
    # it is. (A wide video still zooms.) The film's own box is read at every second of the zoom, in and back out.
    example = _read_example()
    bar = {"id": "bar", "x": 0, "y": 0, "width": 1, "height": 0.07, "kind": "strength", "label": "Combo x5"}
    base = {"src": example["data"]["src"], "recording_width": 390, "recording_height": 844, "marks": [bar]}
    covering = {**base, "recording_width": 600, "recording_height": 930}       # within 5% of the band's shape: it covers the band
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "zoom", "targets": ["bar"], "seconds": 0.6},
              {"animation": 3, "action": "zoom", "seconds": 0.6}, {"animation": 4, "action": "pause"}]
    state = ("() => { const band = document.querySelector('.rec-frame').getBoundingClientRect(); "
             "const film = document.querySelector('.rec-view video').getBoundingClientRect(); "
             "return {band: [band.left, band.top, band.right, band.bottom], film: [film.left, film.top, film.right, film.bottom]}; }")
    seek_list = (1.0, 3.2, 3.6, 4.0, 6.2, 6.6, 7.4, 9.0)

    answer_list = _probe([_build_job(data=data, events=events, seek=seek, expression=state, resolution=TALL_FRAME)
                          for data in (base, covering) for seek in seek_list])

    whole_list, covering_list = answer_list[:len(seek_list)], answer_list[len(seek_list):]
    for seek, answer in zip(seek_list, whole_list):
        left, top, right, bottom = answer["film"]
        band_left, band_top, band_right, band_bottom = answer["band"]
        assert left >= band_left - 0.5 and top >= band_top - 0.5 and right <= band_right + 0.5 and bottom <= band_bottom + 0.5, \
            f"a whole film at {seek} s lies inside its band: {answer}"
        assert all(abs(now - before) <= 0.5 for now, before in zip(answer["film"], whole_list[0]["film"])), \
            f"a whole film at {seek} s stands where it stood before the zoom: {answer} against {whole_list[0]}"
    for seek, answer in zip(seek_list, covering_list):
        assert all(abs(now - before) <= 0.5 for now, before in zip(answer["film"], covering_list[0]["film"])), \
            f"a film that covers the band is not panned by the zoom at {seek} s: {answer} against {covering_list[0]}"


def test_a_clip_comes_into_a_tall_video_in_the_films_own_place_with_never_two_screens_in_view_defect() -> None:
    # The defect: a clip that slid in with `next` crossed the Short from its side, so for about 0.4 s the phone was half cut by the
    # frame's edge, or two screens stood over each other with the page's colour between them. The fix keeps the clip in the film's
    # own place (the band between the strips) and changes the film there by a short dip through black: the film showing goes dark, the
    # clip is put in while it is dark, and it comes up; the clip never moves, so the title and caption strips and the marks and zoom
    # of the first recording stay where they are.
    example = _read_example()
    phone = {"src": example["data"]["src"], "recording_width": 390, "recording_height": 844}
    clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1, "from": "right", "crop": PHONE_CROP}
    seek_list = [round(2.8 + 0.1 * step, 2) for step in range(15)]

    state_list = _probe([_build_job(data={**phone, "clips": [clip]}, events=MONTAGE_EVENTS, seek=seek, expression=CLIP_DIP_STATE,
                                    resolution=TALL_FRAME) for seek in seek_list])

    for seek, state in zip(seek_list, state_list):
        assert all(abs(left - right) <= 0.5 for left, right in zip(state["clipBox"], state["band"])), \
            f"at {seek} s the clip stands in the band, it never slides across the frame: {state}"
    opacity_list = [state["clipOpacity"] for state in state_list]
    assert opacity_list == sorted(opacity_list) and set(opacity_list) == {0, 1}, f"the clip is put in once, not faded over the film: {opacity_list}"
    assert state_list[0]["dip"] == 0 and state_list[-1]["dip"] == 0, f"the picture is clear before and after: {state_list[0]} {state_list[-1]}"
    swap = opacity_list.index(1)
    assert state_list[swap]["dip"] >= 0.6 and state_list[swap - 1]["dip"] >= 0.6, \
        f"the clip is put in while the picture is dark, so the old film and the new one are never seen together: {state_list[swap - 1:swap + 1]}"
    assert max(state["dip"] for state in state_list) >= 0.99, f"the picture goes fully dark between the two films: {state_list}"


FILM_LAYOUT = "() => window.D2V.measureLayout()"
TV_CLIP_STATE = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); return [rect.left, rect.top, rect.right, rect.bottom]; }; "
                 "const clip = document.querySelector('.rec-clip'); "
                 "return {screen: box(document.querySelector('.rec-frame')), clip: box(clip), opacity: parseFloat(getComputedStyle(clip).opacity), "
                 "clipCorner: getComputedStyle(clip).borderRadius, screenCorner: getComputedStyle(document.querySelector('.rec-frame')).borderRadius, "
                 "copies: document.querySelectorAll('.d2v-film-backdrop').length, second: clip.querySelector('video').currentTime, "
                 "layout: window.D2V.measureLayout()}; }")


def test_a_recording_that_follows_on_a_tv_plays_on_the_tvs_screen_defect() -> None:
    # The defect: on a TV (`layout` tv) the film brought in by `next` left the TV: it lay over the whole video with blurred copies
    # of itself above and below, and the scene was refused for a film too small. The fix puts it on the TV's own screen, whole,
    # with no copy behind it, changed there by the dip through black in a wide video and in a Short alike.
    example = _read_example()
    wide = {"src": example["data"]["src"], "layout": "tv", "recording_width": 1280, "recording_height": 720}
    clip = {"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1}
    job_list = [_build_job(data={**wide, "clips": [followed]}, events=MONTAGE_EVENTS, seek=5.9, expression=TV_CLIP_STATE, resolution=frame)
                for frame in (TALL_FRAME, RESOLUTION) for followed in (clip, {**clip, "crop": PHONE_CROP})]

    for state in _probe(job_list):
        assert all(abs(left - right) <= 1 for left, right in zip(state["clip"], state["screen"])), f"the film stands on the TV's screen: {state}"
        assert state["opacity"] == 1 and state["copies"] == 0, f"it is in view with no blurred copy: {state}"
        assert state["clipCorner"] == state["screenCorner"], f"its corners are the screen's: {state}"
        assert _check_films(state["layout"], code="FILM_TOO_SMALL") == [], "a film on a TV is small on purpose"


def test_a_tv_fills_most_of_a_wide_frame_defect() -> None:
    # The defect: in a wide video the TV's screen took 58% of the frame's height, with a dark empty room round it, so the
    # person speaking on it stood small. The fix gives a wide frame's TV its own larger share; a Short's TV is as before.
    data = {"src": _read_example()["data"]["src"], "layout": "tv", "recording_width": 1280, "recording_height": 720}
    set_box = ("() => { const read = (name) => { const rect = document.querySelector(name).getBoundingClientRect(); "
               "return [rect.left, rect.top, rect.right, rect.bottom]; }; return {screen: read('.rec-frame'), set: read('.rec-tv-set')}; }")
    events = [{"animation": 1, "action": "play"}]

    job_list = [_build_job(data=data, events=events, seek=1.0, expression=set_box, resolution=frame) for frame in (RESOLUTION, TALL_FRAME, RESOLUTION)]
    caption_top = subtitle_image_service.find_caption_strip_top(video_format.LANDSCAPE)
    job_list[2]["timeline"]["captionStrip"] = {"top": caption_top}
    wide, tall, captioned = _probe(job_list)

    assert 0.7 * RESOLUTION[1] <= captioned["screen"][3] <= caption_top, f"burnt captions never lie on the TV's screen: {captioned}"
    assert wide["screen"][3] - wide["screen"][1] >= 0.72 * RESOLUTION[1], f"the TV's screen fills the wide frame's height: {wide}"
    assert wide["set"][1] >= 8 and wide["set"][3] <= RESOLUTION[1] - 8, f"the whole set stands inside the frame: {wide}"
    assert abs((tall["screen"][2] - tall["screen"][0]) - 0.86 * TALL_FRAME[0]) <= 2, f"a Short's TV is as wide as before: {tall}"


def test_a_pause_holds_the_recording_that_follows_until_the_next_play_defect() -> None:
    # The defect: a film brought in by `next` ran on from that second whatever `pause` and `play` said, so a person on a TV moved
    # his lips under the narrator and was seconds ahead of his own voice when it came. The fix lets the plays and pauses after
    # the `next` move that film: held at its start second, it starts at the `play`.
    example = _read_example()
    data = {"src": example["data"]["src"], "layout": "tv", "recording_width": 1280, "recording_height": 720,
            "clips": [{"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 1}]}
    events = [{"animation": 1, "action": "pause"}, {"animation": 2, "action": "next", "targets": ["second"], "at": 0},
              {"animation": 2, "action": "pause", "at": 0}, {"animation": 3, "action": "play"}]

    held, playing = _probe([_build_job(data=data, events=events, seek=seek, expression=TV_CLIP_STATE, resolution=TALL_FRAME)
                            for seek in (5.5, 8.0)])

    assert held["opacity"] == 1 and abs(held["second"] - 1) < 0.1, f"it stands on its first picture while it is paused: {held['second']}"
    assert abs(playing["second"] - (1 + 2.0)) < 0.15, f"it plays from its start second at the play: {playing['second']}"


def test_the_tvs_volume_bar_fills_and_empties_its_steps_defect() -> None:
    # The defect: the TV's volume bar showed with every step dark and stayed so until the scene ended, since the bar's starting
    # and lit states were two settings of the same second that undid each other; the owner: "the volume down animation is
    # broken, it is not animated". The fix lights the steps one by one and puts them out one by one.
    example = _read_example()
    data = {"src": example["data"]["src"], "layout": "tv", "recording_width": 1280, "recording_height": 720}
    paused_first = [{"animation": 1, "action": "pause"}, {"animation": 2, "action": "play"}, {"animation": 3, "action": "play"}]
    playing_first = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "play"}, {"animation": 3, "action": "play"}]
    # the runner's own order: it looks at a late second for the layout check, then takes the frames one by one from the first
    lit_count = ("async () => {{ for (let second = 0; second < {second}; second += 1 / 15) await window.D2V.seek(second); "
                 "await window.D2V.seek({second}); return [...document.querySelectorAll('.rec-tv-volume-bar')]"
                 ".filter(bar => parseFloat(getComputedStyle(bar).opacity) > 0.9).length; }}")

    full, half, empty, filling = _probe(
        [_build_job(data=data, events=paused_first, seek=9.3, expression=lit_count.format(second=second), resolution=TALL_FRAME)
         for second in (7.5, 8.25, 9.05)]
        + [_build_job(data=data, events=playing_first, seek=9.3, expression=lit_count.format(second=0.75), resolution=TALL_FRAME)])

    assert full == 14, f"the bar stands full as the turning down starts: {full}"
    assert 4 <= half <= 10, f"half its steps are out in the middle of the turning down: {half}"
    assert empty == 0, f"it is empty when the sound is down: {empty}"
    assert 4 <= filling <= 10, f"it fills step by step as a playing film starts: {filling}"


def test_the_tvs_volume_bar_goes_down_while_the_recorded_voice_fades_out_defect() -> None:
    # The defect: a TV that played a person's own recorded voice (a `recording` line) lost that voice while its volume bar
    # still stood full, since the voice fades out over the 3 s after its chosen words and the bar went down only over the
    # scene's last 1.5 s; the owner: "the sound of the video has been cut off before the sound down animation is shown".
    # The fix empties the bar over the same seconds the recorded voice fades out.
    example = _read_example()
    data = {"src": example["data"]["src"], "layout": "tv", "recording_width": 1280, "recording_height": 720}
    events = [{"animation": 1, "action": "pause"}, {"animation": 2, "action": "play"}, {"animation": 3, "action": "pause"},
              {"animation": 4, "action": "pause"}]
    lit_count = ("async () => {{ await window.D2V.seek({second}); return [...document.querySelectorAll('.rec-tv-volume-bar')]"
                 ".filter(bar => parseFloat(getComputedStyle(bar).opacity) > 0.9).length; }}")
    words_end_s = ANIMATION_S * 2                                # the recorded voice's chosen words end with animation 2

    full, half, empty = _probe([_build_job(data=data, events=events, seek=words_end_s + offset,
                                           expression=lit_count.format(second=words_end_s + offset), resolution=TALL_FRAME,
                                           recording_number=2)
                                for offset in (0.05, 1.5, 3.05)])

    assert full == 14, f"the bar stands full as the recorded voice starts to fade: {full}"
    assert 4 <= half <= 10, f"half its steps are out halfway through the voice's fade: {half}"
    assert empty == 0, f"it is empty when the recorded voice is silent: {empty}"


def _check_films(layout: dict, code: str = "FILM_CUT") -> list:
    """Give me what the scene check finds, of one finding code, in a page's measured layout (a snapshot of the page, no text)."""

    with tempfile.TemporaryDirectory() as folder:
        scene_dir = Path(folder)
        (scene_dir / "timeline.json").write_text(json.dumps({"template": "screen_recording"}), encoding="utf-8")
        (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps({"snapshots": [{"animation": 1, **layout}]}), encoding="utf-8")

        return [finding for finding in scene_validator.validate_layout_file(scene_dir, 24).findings if finding.code == code]


def test_a_film_of_any_shape_in_a_wide_or_tall_video_is_shown_whole_and_the_scene_check_finds_no_cut_defect() -> None:
    # The defect: a 16:10 film in a 16:9 video lost 10% of its height, a square film 44%, a phone film 74%, and the owner saw a
    # zoomed picture, since a wide video covered the frame with the film. The fix shows every film of another shape than the video
    # (more than 5% off) whole, on a blurred copy of itself, so the page's film report lists no film cut and the scene check is silent.
    example = _read_example()
    base = {"src": example["data"]["src"]}
    events = [{"animation": 1, "action": "play"}]
    cases = {"16:10 in 16:9": {**base}, "square in wide": {**base, "recording_width": 1000, "recording_height": 1000},
             "phone in wide": {**base, "recording_width": 390, "recording_height": 844},
             "cropped in wide": {**base, "recording_width": 1000, "recording_height": 1000, "crop": {"x": 0, "y": 0.1, "width": 1, "height": 0.5}}}
    wide_name_list = list(cases)

    wide_layout_list = _probe([_build_job(data=data, events=events, seek=1.0, expression=FILM_LAYOUT) for data in cases.values()])
    phone_in_tall, framed = _probe([
        _build_job(data={**base, "recording_width": 390, "recording_height": 844}, events=events, seek=1.0, expression=FILM_LAYOUT,
                   resolution=TALL_FRAME),
        _build_job(data={**base, "layout": "framed"}, events=events, seek=1.0, expression=FILM_LAYOUT)])

    for name, layout in [*zip(wide_name_list, wide_layout_list), ("phone in tall", phone_in_tall), ("framed", framed)]:
        assert layout["films"], f"{name}: the page reports its film"
        assert _check_films(layout) == [], f"{name}: no film is cut: {layout['films']}"
    sample_film = wide_layout_list[0]["films"][0]
    assert abs(sample_film["recording"][1] - 1080) <= 1 and abs(sample_film["recording"][0] - 1728) <= 1, \
        f"the 16:10 film is drawn whole, 1728 x 1080: {sample_film}"


def test_a_film_cut_by_more_than_5_percent_is_reported_and_one_cut_less_is_not_defect() -> None:
    # The defect: no check read how much of a film is shown. The fix reads each snapshot's `films` (the film's own size and the
    # box of its shown part) and reports a film cut by more than 5% on either axis, once, with the numbers.
    def film(shown: list[float], is_cropped: bool = False) -> dict:
        return {"frame": {"width": 1080, "height": 1920}, "texts": [],
                "films": [{"id": "recording", "recording": [1080, 2337], "box": shown, "isCropped": is_cropped}]}

    assert [finding.code for finding in _check_films(film([0, 0, 1080, 1920]))] == ["FILM_CUT"]
    assert [finding.code for finding in _check_films(film([0, 0, 1000, 2337]))] == ["FILM_CUT"]
    assert _check_films(film([0, 0, 1080, 2250])) == []
    assert _check_films(film([0, 0, 1080, 1920], is_cropped=True)) == []


def test_a_film_filling_less_than_half_of_the_video_without_a_crop_is_reported_and_one_filling_more_is_not_defect() -> None:
    # The defect: a wide desktop film (1280 x 800) in a tall Short (1080 x 1920) is shown whole at 1080 x 675, 35% of the video, so
    # the words of a game's result card are too small to read on a phone, and no check said so. The fix reports `FILM_TOO_SMALL` for a
    # film the template means to fill the video, with no `crop`, that shows less than half of the video's area; a phone film in a
    # Short (887 x 1920, 82%) and a 16:10 film in a 16:9 video (90%) pass, and so does a film the maker cropped or framed on purpose.
    def film(shown: list[float], is_cropped: bool = False, is_meant_to_fill: bool = True) -> dict:
        return {"frame": {"width": 1080, "height": 1920}, "texts": [],
                "films": [{"id": "recording", "recording": [shown[2] - shown[0], shown[3] - shown[1]], "box": shown,
                           "isCropped": is_cropped, "isMeantToFill": is_meant_to_fill}]}

    wide_in_tall = film([0, 622.5, 1080, 1297.5])
    assert [finding.code for finding in _check_films(wide_in_tall, code="FILM_TOO_SMALL")] == ["FILM_TOO_SMALL"]
    assert _check_films(wide_in_tall) == [], "a film shown whole is not cut"
    assert "`crop`" in _check_films(wide_in_tall, code="FILM_TOO_SMALL")[0].fix
    assert "35%" in _check_films(wide_in_tall, code="FILM_TOO_SMALL")[0].detail
    assert _check_films(film([96.5, 0, 983.5, 1920]), code="FILM_TOO_SMALL") == [], "a phone film in a Short fills 82%"
    assert _check_films(film([0, 0, 1080, 1920]), code="FILM_TOO_SMALL") == [], "a film covering the frame"
    assert _check_films(film([0, 622.5, 1080, 1297.5], is_cropped=True), code="FILM_TOO_SMALL") == [], "the maker's crop is the maker's choice"
    assert _check_films(film([0, 622.5, 1080, 1297.5], is_meant_to_fill=False), code="FILM_TOO_SMALL") == [], "a framed film is small on purpose"
    wide_frame = {"frame": {"width": 1920, "height": 1080}, "texts": [],
                  "films": [{"id": "recording", "recording": [1728, 1080], "box": [96, 0, 1824, 1080], "isCropped": False, "isMeantToFill": True}]}
    assert _check_films(wide_frame, code="FILM_TOO_SMALL") == [], "a 16:10 film in a 16:9 video fills 90%"
    phone_in_wide = {"frame": {"width": 1920, "height": 1080}, "texts": [],
                     "films": [{"id": "recording", "recording": [499, 1080], "box": [710, 0, 1209, 1080], "isCropped": False, "isMeantToFill": True}]}
    assert [finding.code for finding in _check_films(phone_in_wide, code="FILM_TOO_SMALL")] == ["FILM_TOO_SMALL"], "a tall film in a wide video fills 26%"


def test_a_film_fitted_between_the_strips_is_judged_by_the_size_its_shape_could_have_in_the_whole_video_defect() -> None:
    # The defect: with the title strip and the caption strip taking rows, a phone film fitted between them (774 x 1674) fills 36% of
    # the Short's area, so a check of the shown area would call it too small although no larger film of its shape fits. The fix has
    # the page tell the check that the film is in a band, and the check counts the size its shape would have in the whole video:
    # a phone film 82%, a desktop film still 35%.
    def film(shown: list[float]) -> dict:
        return {"frame": {"width": 1080, "height": 1920}, "texts": [],
                "films": [{"id": "recording", "recording": [shown[2] - shown[0], shown[3] - shown[1]], "box": shown,
                           "isCropped": False, "isMeantToFill": True, "isInBand": True}]}

    assert _check_films(film([153, 0, 927, 1674]), code="FILM_TOO_SMALL") == [], "a phone film in its band is as large as its shape allows"
    desktop = _check_films(film([0, 500, 1080, 1175]), code="FILM_TOO_SMALL")
    assert [finding.code for finding in desktop] == ["FILM_TOO_SMALL"] and "35%" in desktop[0].detail, "a desktop film in a Short is still too small"


def test_the_page_reports_a_wide_film_in_a_tall_video_as_too_small_and_a_cropped_one_is_not_defect() -> None:
    # The defect: see the test above. This one reads the page's own film report, so the flag the page gives a film it means to
    # fill the video is checked end to end: a wide film in a tall video (no crop) is reported, the same film cropped to its app,
    # a phone film in a tall video, a 16:10 film in a wide video and a film the maker framed are not.
    example = _read_example()
    base = {key: value for key, value in example["data"].items() if key != "layout"}
    events = [{"animation": 1, "action": "play"}]
    wide = {**base, "recording_width": 1280, "recording_height": 800}
    crop = {"x": 0.3, "y": 0, "width": 0.4, "height": 1}

    wide_in_tall, cropped_in_tall, phone_in_tall, framed_in_wide, wide_in_wide = _probe([
        _build_job(data=wide, events=events, seek=1.0, expression=FILM_LAYOUT, resolution=TALL_FRAME),
        _build_job(data={**wide, "crop": crop}, events=events, seek=1.0, expression=FILM_LAYOUT, resolution=TALL_FRAME),
        _build_job(data={**base, "recording_width": 390, "recording_height": 844}, events=events, seek=1.0, expression=FILM_LAYOUT,
                   resolution=TALL_FRAME),
        _build_job(data={**wide, "layout": "framed"}, events=events, seek=1.0, expression=FILM_LAYOUT),
        _build_job(data=wide, events=events, seek=1.0, expression=FILM_LAYOUT)])

    found = _check_films(wide_in_tall, code="FILM_TOO_SMALL")
    assert [finding.code for finding in found] == ["FILM_TOO_SMALL"], f"a wide film in a tall video is too small: {wide_in_tall['films']}"
    assert "`crop`" in found[0].fix
    assert phone_in_tall["films"][0]["isInBand"] is True, f"the page says a phone film in a Short is fitted into a band: {phone_in_tall['films']}"
    for name, layout in [("cropped in tall", cropped_in_tall), ("phone in tall", phone_in_tall), ("framed", framed_in_wide),
                         ("16:10 in wide", wide_in_wide)]:
        assert layout["films"], f"{name}: the page reports its film"
        assert _check_films(layout, code="FILM_TOO_SMALL") == [], f"{name}: no finding: {layout['films']}"


def test_a_point_that_keeps_leaves_the_places_pointed_at_before_on_screen_defect() -> None:
    # The defect: a place film pointed at a dam, then the sea behind it, then the sea that did not come back, and each
    # arrow went when the next came, so every place the voice named was gone before the scene ended. The fix: a `point`
    # with `keep` leaves the marks pointed at before on screen and adds its own.
    example = _read_example()
    kept_events = copy.deepcopy(example["events"])
    second_point = [event for event in kept_events if event["action"] == "point"][1]
    second_point["keep"] = True
    expression = "() => [...document.querySelectorAll('.rec-pen')].map((pen) => parseFloat(getComputedStyle(pen).opacity))"

    replaced, kept = _probe([
        _build_job(data=example["data"], events=example["events"], seek=8.9, expression=expression),
        _build_job(data=example["data"], events=kept_events, seek=8.9, expression=expression),
    ])

    assert replaced[0] == 0, "without keep the circle goes when the arrow comes"
    assert kept == [1, 1, 1], f"with keep the circle stays beside the arrow: {kept}"


def test_a_recording_played_past_its_clip_end_is_refused_by_name_and_one_inside_it_draws_defect() -> None:
    # The defect: a place film whose file returns to its first year in its last seconds played on into them, so the screen
    # showed another year than the words. The fix: `clip_end` names the last second the scene may use, and a scene whose
    # recording would play past it is refused by name.
    played_past = _read_example()["data"]
    played_past["clip_end"] = 3.0
    kept_inside = _read_example()["data"]
    kept_inside["clip_end"] = 6.6
    events = [{"animation": 1, "action": "play"}, {"animation": 2, "action": "point", "targets": ["title-box"]}]

    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        job_list = [_build_job(data=played_past, events=events, seek=1.0, expression=VIDEO_SECOND),
                    _build_job(data=kept_inside, events=events, seek=1.0, expression=VIDEO_SECOND)]
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        refused, drawn = json.loads(output_path.read_text(encoding="utf-8"))

    assert "clip_end" in str(refused.get("error", "")), f"a recording played past its clip_end is refused by name: {refused}"
    assert "error" not in drawn, f"a recording that stays inside its clip_end draws: {drawn.get('error')}"


def test_a_recording_replaced_by_the_next_clip_before_its_clip_end_draws_defect() -> None:
    # The defect: a place film of 8.4 s was replaced by the next clip after 4 s, and the scene was refused because the hidden
    # film would have reached second 16.4 by the scene's end. The fix: `clip_end` is compared with the last second the
    # viewer sees the recording, and a recording still on screen past its `clip_end` is refused as before.
    data = {**_read_example()["data"], "clips": [{"id": "second", "src": "sample:screen-recording.mp4", "clip_start": 0}]}
    next_only = [{"animation": 1, "action": "next", "targets": ["second"], "at": 0.3}]
    events = [{"animation": 1, "action": "play"}, *next_only]

    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        job_list = [_build_job(data={**data, "clip_end": 3.0}, events=events, seek=1.0, expression=VIDEO_SECOND),
                    _build_job(data={**data, "clip_end": 0.2}, events=events, seek=1.0, expression=VIDEO_SECOND)]
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        replaced, still_shown = json.loads(output_path.read_text(encoding="utf-8"))

    assert "error" not in replaced, f"a recording no longer on screen at its clip_end draws: {replaced.get('error')}"
    assert "clip_end" in str(still_shown.get("error", "")), f"a recording on screen past its clip_end is refused: {still_shown}"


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
