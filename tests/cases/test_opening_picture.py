"""A video opens on a generated picture of its topic, and its title comes after it: the title card's `image_prompt`, the
designer's brief for the intro, and the first animation that may be empty. The image model is faked."""

import json
from pathlib import Path
import tempfile
from types import SimpleNamespace

import numpy as np
from PIL import Image

from support import harness

import config
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import GeneratedPictureResult
from models.validation_report import ValidationReport
from prompts import review_messages
from prompts import visual_messages
from schemas.visual_spec import VisualSpec
from services import image_generation_service
from services import image_search_service
from services import media_probe_service
from services import scene_render_service
from services import video_format_service
from services import template_data_service
from services import timeline_compile_service
from validators import scene_validator

TIMING = {"slug": "s01-intro", "animations": [{"index": number, "start": number * 4.0, "end": number * 4.0 + 4.0,
                                          "seconds": 4.0, "text": f"Words {number}."} for number in range(1, 5)],
          "duration": 20.0}


def _title_spec(image_prompt: str, events_in_animation_3: bool = True) -> VisualSpec:
    animations = [{"animation": 1, "events": []}, {"animation": 2, "events": []},
             {"animation": 3, "events": [{"action": "show", "targets": ["title", "rule", "subtitle"]}] if events_in_animation_3
             else []}, {"animation": 4, "events": []}]

    return VisualSpec.model_validate({"template": "title", "header": "Leaks",
                                      "title_card": {"title": "How a leak spreads", "subtitle": "and where it ends",
                                                     "image_prompt": image_prompt}, "animations": animations})


def _fake_scene(words: str) -> GeneratedPictureResult:
    path = Path(tempfile.mkdtemp()) / "scene.png"
    Image.new("RGB", (64, 64), "#336699").save(path)

    return GeneratedPictureResult(path=str(path), credit="Picture made by Iris-3B Turbo")


def _with_scene_maker(maker, run):
    original = image_generation_service.build_generated_scene
    image_generation_service.build_generated_scene = maker
    try:
        return run()
    finally:
        image_generation_service.build_generated_scene = original


def test_a_title_with_an_image_prompt_opens_on_the_drawn_picture():
    spec = _title_spec("a flooded kitchen floor under a dripping ceiling")
    report = ValidationReport("title")
    built = _with_scene_maker(_fake_scene, lambda: template_data_service.build_template_data(spec, 4, report, {}))
    data = built[0]
    # Defect: the drawn opening picture carried "Picture made by Iris-3B Turbo (Speridlabs), Apache 2.0" in its corner,
    # a line its licence never asked for; the owner asked why and wanted it gone. Fix: a drawn picture shows no credit.
    harness.check("the picture and the opening mark are in the card's data, and no credit line",
                  report.ok and Path(data["image"]).is_file() and data["opening"] is True
                  and data["credit"] == "", report.render_summary() + str(data))


def _unable_to_draw(words):
    raise PictureNotMadeError(detail="no image model can draw it now", fix="leave it out")


def _build_with_photo_search(spec: VisualSpec,
                             found_words: str) -> tuple[dict | None, ValidationReport, list[str]]:
    """The title's data with no picture drawn and a photo search that finds only `found_words`; gives me the data,
    the report and every query the search was asked."""

    asked: list[str] = []
    photo_path = Path(tempfile.mkdtemp()) / "photo.jpg"
    Image.new("RGB", (64, 64), "#996633").save(photo_path)

    def fake_find(words: str, is_place: bool = False):
        asked.append(words)
        return SimpleNamespace(path=str(photo_path)) if words == found_words else None

    report = ValidationReport("title")
    real_find, real_credit = image_search_service.find_picture, image_search_service.build_credit
    image_search_service.find_picture = fake_find
    image_search_service.build_credit = lambda picture: "Photo: Example Author, CC BY 4.0"
    try:
        built = _with_scene_maker(_unable_to_draw, lambda: template_data_service.build_template_data(spec, 4, report, {}))
    finally:
        image_search_service.find_picture, image_search_service.build_credit = real_find, real_credit

    return (built[0] if built else None), report, asked


def test_an_opening_neither_drawn_nor_found_stands_on_a_drawn_backdrop_with_its_words_at_once_defect():
    # Defect: a long video opened on 12 s of an empty page: its opening picture could not be drawn, its backup photo
    # search found nothing, and the title's words were timed for after the picture. Fix: a backdrop drawn in the
    # video's colours; the words stand from the first frame.
    spec = _title_spec("a flooded kitchen floor")
    data, report, asked = _build_with_photo_search(spec, found_words="nothing at all")
    harness.check("the scene stays accepted, on the drawn backdrop with its words from the start",
                  report.ok and data is not None and "image" not in data
                  and data["backdrop"] == template_data_service.DRAWN_BACKDROP and data["isShownAtStart"] is True,
                  report.render_summary() + str(data))

    # rendered: the first animation, which the designer left for the picture, shows the title over the drawn backdrop
    timing = {"slug": "s01-intro", "duration": 3.0,
              "animations": [{"index": number, "start": (number - 1) * 0.6, "end": number * 0.6} for number in range(1, 5)]}
    real_find = image_search_service.find_picture
    image_search_service.find_picture = lambda words, is_place=False: None
    try:
        timeline, compiled = _with_scene_maker(_unable_to_draw, lambda: timeline_compile_service.compile_timeline(
            spec, timing, (960, 540), 15))
    finally:
        image_search_service.find_picture = real_find
    harness.check("it compiles", compiled.ok, compiled.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("it renders", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    first_texts = {text["id"] for text in layout["snapshots"][0]["texts"]}
    harness.check("the title stands at the end of animation 1", "title" in first_texts, str(first_texts))
    frame = media_probe_service.extract_frames(scene_dir / "video.mp4", [0.3], scene_dir / "frames", width=960)[0]
    colours = np.asarray(Image.open(frame).convert("RGB"), dtype=float)
    harness.check("the first animation's frame is no plain page", colours.std(axis=(0, 1)).max() > 8,
                  str(colours.std(axis=(0, 1))))


def test_an_opening_whose_picture_is_not_drawn_never_stands_on_a_photo_of_its_titles_words_defect():
    # Defect: the title "A video, written by your agent" opened on a music poster ("Chapter 1 ... Cine"): with no
    # picture drawn, a photo was searched by the title's own words, and nobody judged it. Fix: no photo is searched by
    # the title's words; the opening stands on the backdrop drawn in the video's colours.
    data, report, asked = _build_with_photo_search(_title_spec("a flooded kitchen floor"), found_words="leak spreads")
    harness.check("the opening stands on the drawn backdrop, the words from the start",
                  report.ok and data is not None and "image" not in data and data["isShownAtStart"] is True
                  and data["backdrop"] == template_data_service.DRAWN_BACKDROP, report.render_summary() + str(data))
    harness.check("no photo was searched by the title's words", "How a leak spreads" not in asked, str(asked))


def test_a_backup_photo_found_for_a_missing_opening_picture_is_seen_as_the_opening():
    spec = VisualSpec.model_validate({**_title_spec("a flooded kitchen floor").model_dump(),
                                      "title_card": {"title": "How a leak spreads", "subtitle": "and where it ends",
                                                     "image_prompt": "a flooded kitchen floor",
                                                     "picture_query": "kitchen floor water"}})
    data, report, _ = _build_with_photo_search(spec, found_words="kitchen floor water")
    harness.check("the backup photo plays the opening's part, under the light veil, the title coming later",
                  report.ok and data is not None and data["opening"] is True and "isShownAtStart" not in data,
                  report.render_summary() + str(data))


def test_the_first_animation_may_hold_only_the_picture_when_the_title_opens_on_one():
    report = ValidationReport("title")
    timeline_compile_service._check_animations(_title_spec("a flooded kitchen floor"), 4, report)
    plain = ValidationReport("title")
    timeline_compile_service._check_animations(_title_spec(""), 4, plain)
    harness.check("an opening picture needs no event in animation 1", report.ok, report.render_summary())
    harness.check("a plain title with no event in animation 1 is still refused", "ANIMATION_MISSING" in harness.codes(plain),
                  plain.render_summary())


def test_the_designer_is_given_the_opening_picture_for_the_intro_only():
    from models.attempt_request import AttemptRequest

    def build(template: str, opening: str, style: str = "dark"):
        request = type("R", (), {})()
        request.inputs = {"slug": "s01-intro", "item": {"title": "Leaks", "role": "intro", "goal": "g"},
                          "plan": {"template": template, "cast": [], "shots": [
                              {"animation": n, "on_screen": [], "action": "a"} for n in range(1, 5)], "agenda_stops": []},
                          "timing": TIMING, "output_kind": "video", "video_title": "Leaks", "opening_image": opening,
                          "style": style}
        return visual_messages.render_scene_brief(request)

    text = build("title", "a flooded kitchen floor under a dripping ceiling")
    harness.check("the intro's brief gives the picture and the animation the title comes at",
                  "a flooded kitchen floor under a dripping ceiling" in text and "at animation 3" in text, text[-500:])
    # an English video's opening picture could not be drawn (another program held the GPU) and its intro opened on a
    # blank page: the designer is asked for a photo of the same moment, which the title shows in its place
    harness.check("the brief asks for a backup photo", "Give `picture_query` too" in text, text[-500:])
    # Defect: an intro that was not a title card got no word of the opening picture, and a video about an actor opened
    # with no photo of him. Fix: a moving intro is given the picture, from its first animation, the face, and a change
    # in every animation
    moving = build("motion", "a flooded kitchen floor")
    harness.check("a moving intro's brief gives the picture from the first animation and asks for change",
                  "a flooded kitchen floor" in moving and "from the first animation" in moving
                  and "face is on screen" in moving and "never let the picture stand still" in moving
                  and "Give `picture_query` too" not in moving, moving[-600:])
    harness.check("no planned picture, no block", "opening picture" not in build("title", ""))
    # a chalkboard video opened with its title written on the board; the owner: "the board is for work, not for
    # introductions". Then a lesson opened on a photo of a laptop, where the owner had accepted the grid page with its
    # turning axes (demo 7): "For this style ... it's the default"
    chalk = build("title", "a flooded kitchen floor", style="chalkboard")
    harness.check("a chalkboard video's title is asked for the grid page with the axes, not a picture or the board",
                  '`backdrop: "grid"`' in chalk and '`motif: "axes"`' in chalk
                  and "leave `image_prompt` and `picture_query` empty" in chalk and "at animation 1" in chalk
                  and "written in chalk" not in chalk, chalk[-700:])


def test_a_title_on_the_grid_page_draws_no_picture_and_carries_its_motif_defect():
    # Defect: a chalkboard lesson opened on a photo of a laptop instead of the opening the owner accepted (a grid page,
    # 3D axes turning under the title). Fix: the title card's `backdrop: "grid"` makes the scene draw that page itself;
    # no picture is drawn or searched for it
    spec = VisualSpec.model_validate({"template": "title", "header": "Matrices",
                                      "title_card": {"title": "Matrix operations", "subtitle": "Add, scale, multiply",
                                                     "backdrop": "grid", "motif": "axes"},
                                      "animations": [{"animation": 1, "events": [{"action": "show",
                                                                         "targets": ["title", "rule", "subtitle"]}]}]})
    asked: list[str] = []
    report = ValidationReport("title")
    built = _with_scene_maker(lambda words: asked.append(words),
                              lambda: template_data_service.build_template_data(spec, 1, report, {}))
    data = built[0]
    harness.check("the card's data is the grid page with the axes, as the opening, and no picture",
                  report.ok and data["backdrop"] == "grid" and data["motif"] == "axes" and data["opening"] is True
                  and "image" not in data and not asked, report.render_summary() + str(data))
    harness.check("a title card left as it was keeps the picture backdrop and no motif",
                  _title_spec("a kitchen").title_card.backdrop == "picture"
                  and _title_spec("a kitchen").title_card.motif == "none")


def test_the_reviewer_is_told_beside_an_intros_stills_what_they_show_defect():
    # Defect: the reviewer refused an intro for its unchanging opening picture and for the title card under the sentence
    # naming the stops; it was told both only in its instruction and never which scene was the intro. Fix: the review
    # request of an intro says so beside its stills; a body scene's request does not.
    still = Path(tempfile.mkdtemp()) / "still.png"
    Image.new("RGB", (8, 8), "#203040").save(still)

    def build_review_text(role: str) -> str:
        request = type("R", (), {})()
        request.inputs = {"slug": "s01-intro", "role": role, "output_kind": "video", "frames": [str(still)],
                          "animations": [{"index": 1, "text": "Have you ever missed a launch?"}], "shots": []}
        human = review_messages.build_review_messages(request)[1]
        return " ".join(part["text"] for part in human.content if part["type"] == "text")

    harness.check("an intro's review request names the opening picture and the stops sentence",
                  review_messages.INTRO_NOTE in build_review_text("intro"), build_review_text("intro"))
    harness.check("a body scene's request does not", review_messages.INTRO_NOTE not in build_review_text("body"))
    # Defect: said once above the stills, the note was missed, and an opening picture was refused for not showing what
    # animation 2's words describe. Fix: an intro's every animation repeats it.
    harness.check("an intro's animation repeats the note beside its words",
                  review_messages.INTRO_ANIMATION_NOTE in build_review_text("intro")
                  and review_messages.INTRO_ANIMATION_NOTE not in build_review_text("body"))


def test_a_moving_intro_is_never_excused_for_a_picture_that_holds_defect():
    # Defect: an intro held one card with no photo of the actor for 20 seconds and passed review, because the reviewer was
    # told every intro's picture holds. Fix: only a title intro gets that note; any other intro is judged for change
    still = Path(tempfile.mkdtemp()) / "still.png"
    Image.new("RGB", (8, 8), "#203040").save(still)

    def build_review_text(template: str) -> str:
        request = type("R", (), {})()
        request.inputs = {"slug": "s01-intro", "role": "intro", "template": template, "output_kind": "video",
                          "frames": [str(still)], "animations": [{"index": 1, "text": "He was a porter."}], "shots": []}
        human = review_messages.build_review_messages(request)[1]
        return " ".join(part["text"] for part in human.content if part["type"] == "text")

    moving = build_review_text("motion")
    harness.check("a motion intro is told to change and to show its subject, with no excuse",
                  review_messages.MOVING_INTRO_NOTE in moving and review_messages.INTRO_NOTE not in moving
                  and review_messages.INTRO_ANIMATION_NOTE not in moving, moving)
    harness.check("a title intro keeps its note", review_messages.INTRO_NOTE in build_review_text("title"))


def test_the_reviewer_sees_each_animation_halfway_as_well_as_at_its_end_defect():
    # Defect: a packet sent along a link travelled during its animation and had arrived when the animation's only still was cut,
    # so the reviewer refused the scene: "the picture shows no data packets moving". Fix: each animation is shown halfway
    # through, where a thing in flight is seen, and as it ends.
    with tempfile.TemporaryDirectory() as work_dir:
        end_still, mid_still = Path(work_dir) / "end.png", Path(work_dir) / "mid.png"
        Image.new("RGB", (8, 8), (0, 0, 0)).save(end_still)
        Image.new("RGB", (8, 8), (255, 255, 0)).save(mid_still)
        request = type("R", (), {})()
        request.inputs = {"slug": "s03-a", "role": "body", "output_kind": "video", "frames": [str(end_still)],
                          "mid_frames": [str(mid_still)], "shots": [],
                          "animations": [{"index": 1, "text": "Packets travel along the link."}]}
        human = review_messages.build_review_messages(request)[1]
    order = [part["text"] if part["type"] == "text" else "IMAGE" for part in human.content]
    harness.check("the animation's words, then the halfway still, then the end still, each named",
                  order[-4:] == ["Halfway through the animation:", "IMAGE", "As the animation ends:", "IMAGE"]
                  and "two stills per animation" in order[0], str(order))


def test_a_title_with_no_subtitle_is_not_refused_for_showing_one_defect():
    # Defect: the designer was told to show the title and the subtitle at the topic animation, and a card with no subtitle was
    # refused four times for a `show` of a target that is not there. Fix: the compile step drops that target.
    spec = VisualSpec.model_validate({"template": "title", "header": "x", "title_card": {"title": "A title"}, "animations": [
        {"animation": 1, "events": [{"action": "show", "targets": ["title", "rule", "subtitle"]}]}]})
    scene = {"slug": "s01-intro", "animations": [{"index": 1, "start": 0.0, "end": 4.0}], "duration": 4.0}
    timeline, report = timeline_compile_service.compile_timeline(spec, scene, (1920, 1080), 30)
    shown = [event["targets"] for event in (timeline or {}).get("events", []) if event.get("action") == "show"]
    harness.check("the subtitle is left out and the title and rule are shown",
                  report.ok and shown == [["title", "rule"]], report.render_summary() + str(shown))


def test_a_tall_motion_scenes_brief_gives_its_frame_and_a_wide_ones_does_not():
    # The owner (2026-11-15): the tall format's scenes were the wide picture in the middle of the canvas. Fix: a tall motion
    # scene is drawn at 1080 x 1040 and its designer is told that frame, since every number it knows is for 1920 x 1080.
    def build(video_format: str, template: str, kind_name: str = "video"):
        request = type("R", (), {})()
        request.inputs = {"slug": "s01-a", "item": {"title": "Leaks", "role": "body", "goal": "g"},
                          "plan": {"template": template, "cast": [], "shots": [
                              {"animation": n, "on_screen": [], "action": "a"} for n in range(1, 5)], "agenda_stops": []},
                          "timing": TIMING, "output_kind": kind_name, "video_title": "Leaks", "video_format": video_format}
        return visual_messages.render_scene_brief(request)

    tall = build("shorts", "motion")
    scene_width, scene_height = video_format_service.read_scene_canvas("shorts", "video")
    scene_size = f"{scene_width} x {scene_height}"
    harness.check("the tall brief names the tall scene's size and asks for its whole height",
                  scene_size in tall and "the whole screen" in tall, tall[-400:])
    # Defect: a tall scene's picture was placed over the title, since the brief said "the title at the top left" and
    # never how far down it reaches. Fix: the brief names the title's rows and where pictures start below it; the
    # scene now fills the screen, so the title stands under the route strip and pictures stop above the captions.
    harness.check("the tall brief says where pictures start below the title and stop above the captions",
                  "from y 220 to y 280" in tall
                  and f"between y {visual_messages.TALL_TITLE_CLEAR_Y} and y "
                      f"{config.settings.video.shorts_caption_top_px - 40}" in tall, tall[-700:])
    harness.check("a wide brief and a tall non-motion brief do not",
                  scene_size not in build("landscape", "motion") and scene_size not in build("shorts", "diagram"))
    # The owner (2026-11-15): a lone tall animation was the 1080 x 1040 scene with blurred grey bands above and below.
    # Fix: its scene is the whole 1080 x 1920 canvas, and its designer keeps things inside the feeds' safe space.
    animation = build("shorts", "motion", "animation")
    harness.check("a tall animation's brief names the whole 1080 x 1920 screen and its safe space",
                  "1080 x 1920" in animation and "between y 240 and y 1500" in animation, animation[-500:])
    harness.check("its scene is drawn at 1080 x 1920 and a tall video's at the tall scene size",
                  video_format_service.read_scene_canvas("shorts", "animation") == (1080, 1920)
                  and video_format_service.read_scene_canvas("shorts", "video")
                  == (config.settings.video.shorts_scene_width, config.settings.video.shorts_scene_height))


def test_a_scene_designer_is_told_the_videos_language_defect():
    # Defect: round 17's Turkish video had the header "The Big Five" and the unit "million people" in English, because the
    # designer's brief never named the video's language. Fix: the brief says it, and that every word on screen is in it.
    request = type("R", (), {})()
    request.inputs = {"slug": "s01-a", "item": {"title": "Kentler", "role": "body", "goal": "g"},
                      "plan": {"template": "custom", "cast": [], "shots": [
                          {"animation": n, "on_screen": [], "action": "a"} for n in range(1, 5)], "agenda_stops": []},
                      "timing": TIMING, "output_kind": "video", "video_title": "Kentler", "video_format": "landscape",
                      "language": "tr"}
    brief = visual_messages.render_scene_brief(request)
    harness.check("a Turkish video's brief names Turkish for every word on screen",
                  "The video is in Turkish" in brief and "written in Turkish" in brief, brief[-400:])


def test_a_tall_custom_scenes_brief_gives_its_own_x_range_defect():
    # Defect: a tall run could not use `custom`: its writer was told only the wide frame (keep x from -6.5 to 6.5), and in
    # the tall frame, 8.31 units wide, everything past x 3.6 is off the screen. Fix: a tall custom scene's brief names
    # the frame's own width and x range.
    request = type("R", (), {})()
    request.inputs = {"slug": "s01-a", "item": {"title": "Leaks", "role": "body", "goal": "g"},
                      "plan": {"template": "custom", "cast": [], "shots": [
                          {"animation": n, "on_screen": [], "action": "a"} for n in range(1, 5)], "agenda_stops": []},
                      "timing": TIMING, "output_kind": "video", "video_title": "Leaks", "video_format": "shorts"}
    tall = visual_messages.render_scene_brief(request)
    scene_width, scene_height = video_format_service.read_scene_canvas("shorts", "video")
    frame_units = scene_width / visual_messages.CUSTOM_TALL_PX_PER_UNIT
    half_units = round(frame_units / 2 - visual_messages.CUSTOM_SIDE_MARGIN, 1)
    harness.check(f"the tall custom brief names the frame's {frame_units:.2f} units and x from -{half_units} to "
                  f"{half_units}", f"{frame_units:.2f} units wide" in tall and f"x from -{half_units} to {half_units}"
                  in tall, tall[-500:])
    request.inputs["video_format"] = "landscape"
    harness.check("a wide custom brief keeps the catalogue's frame", "units wide" not in
                  visual_messages.render_scene_brief(request))


def test_a_worker_is_never_offered_the_title_card_unless_the_owners_request_names_it_defect():
    # Defect: a Short opened on the `title` card, a slide of words on a plain backdrop for 20 s; the owner: "never use
    # this in any style ... Do not ever use by worker. If a human want to use it itself or ask for it, then be it".
    # Fix: the planner and the director are offered every template but the ones a worker never chooses, unless the
    # owner's request names one; the Studio, where a person picks the tool, still offers it.
    plain_run = {"videoFormat": "shorts", "request": {"sections": {"video": "Idea: who is a famous actor"}}}
    asked_run = {"videoFormat": "shorts",
                 "request": {"sections": {"director": "Open on the `title` card with his name."}}}
    harness.check("a worker is not offered the title card", "title" not in
                  video_format_service.find_worker_templates(plain_run),
                  str(video_format_service.find_worker_templates(plain_run)))
    harness.check("a worker is still offered every other template", "motion" in
                  video_format_service.find_worker_templates(plain_run) and "kinetic_text" in
                  video_format_service.find_worker_templates(plain_run), "")
    harness.check("a request that names the title card gets it", "title" in
                  video_format_service.find_worker_templates(asked_run), "")
    harness.check("a run with no request at all is a worker's run too", "title" not in
                  video_format_service.find_worker_templates({"videoFormat": "landscape"}), "")
    harness.check("the Studio, where a person picks the tool, still offers the title card", "title" in
                  video_format_service.find_allowed_templates({"videoFormat": "shorts"}), "")


def test_a_tall_run_offers_only_the_templates_that_draw_whole_in_the_tall_frame():
    # The owner (2026-11-15): the tools must support the tall format. A sweep that rendered every template's own example at
    # 1080 x 1040 found 29 of 41 web templates with texts outside the frame. Fix: until each is made tall, a tall run's
    # planner and director choose only among the templates that fit it.
    wide = video_format_service.find_allowed_templates({"videoFormat": "landscape"})
    tall = video_format_service.find_allowed_templates({"videoFormat": "shorts"})
    # some are drawn for the tall frame alone (a strip in the middle of a wide one, a design of a Short): the program names them in one list,
    # which each new design joins, so this test reads that list and never keeps a copy of it
    tall_only = set(config.settings.render.tall_only_templates)
    harness.check("the list of templates for the tall frame alone holds the first five", {"set_take", "stage_bar", "video_shelf", "film_cans",
                                                                                          "gold_disc_wall"} <= tall_only, str(tall_only))
    harness.check("a wide run offers the templates drawn for both frames, and none drawn for the tall frame alone",
                  "hash_table" in wide and "picture" in wide and "motion" in wide and not tall_only & set(wide), str(wide))
    # every template now draws for the tall frame: picture, hosts and custom were the last three
    # the exceptions are decisions: these templates have no tall layout yet
    wide_only = {"retro_dialogue", "board_path", "pc_build"}
    harness.check("a tall run offers those for the tall frame alone and every template a wide run offers but the ones with no tall layout",
                  set(tall) == (set(wide) - wide_only) | tall_only, str(set(wide) ^ set(tall)))
    harness.check("a tall run offers the screen recording, drawn as the whole recording above and a zoom window below", "screen_recording" in tall, str(tall))


def test_the_designer_is_told_the_videos_language_in_words_that_fit_it_defect():
    # Defect: an English video's designer was told "written in English, never in English unless the video is English".
    # Fix: only a video in another language is told to keep English off the screen.
    request = type("R", (), {})()
    request.inputs = {"slug": "s02-a", "item": {"title": "Shops", "role": "body", "goal": "g"},
                      "plan": {"template": "bars", "cast": [], "shots": [
                          {"animation": 1, "on_screen": [], "action": "a"}], "agenda_stops": []},
                      "timing": {"slug": "s02-a", "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                             "text": "Words."}], "duration": 3.5},
                      "output_kind": "video", "video_title": "Shops", "language": "en"}
    english = visual_messages.render_scene_brief(request)
    harness.check("an English brief says English and nothing against it",
                  "is written in English." in english and "never in English" not in english, english[-300:])
    request.inputs["language"] = "tr"
    turkish = visual_messages.render_scene_brief(request)
    harness.check("a Turkish brief keeps English off the screen", "is written in Turkish, never in English." in turkish,
                  turkish[-300:])


def test_a_title_photo_its_words_cannot_find_is_searched_with_fewer_words_defect():
    # Defect: an opening photo of `puzzled woman kitchen table` found nothing, since a photo search matches every word,
    # and the intro opened on a blank page while `woman kitchen table` finds twenty. Fix: the title tries again without
    # the first word, down to two words.
    from services import image_search_service
    from services import template_data_service

    asked: list[str] = []
    found = object()

    def fake_find(words: str, is_place: bool = False):
        asked.append(words)
        return found if words == "kitchen table" else None

    real_find = image_search_service.find_picture
    image_search_service.find_picture = fake_find
    try:
        picture = template_data_service._find_title_photo("puzzled woman kitchen table")
        none_found = template_data_service._find_title_photo("blue moon")
    finally:
        image_search_service.find_picture = real_find
    harness.check("fewer words are tried until a photo is found", picture is found
                  and asked[:3] == ["puzzled woman kitchen table", "woman kitchen table", "kitchen table"], asked)
    harness.check("two words that find nothing are not cut to one", none_found is None and asked[-1] == "blue moon",
                  asked)
