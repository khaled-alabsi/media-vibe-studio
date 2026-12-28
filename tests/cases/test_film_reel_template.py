"""The `film_reel` template: the faults reviewers found on the tall scenes of "Who is Michael Caine" (the next frame of the strip
showed its photo, a face, before the voice named it and the frame before stayed cut off at the top edge; the slow push-in cut
text and faces at the frame's edges; the film frame was narrow, and once the other frames were empty cells about 40% of the tall
frame was empty dark; a long dwell on one frame changed nothing), each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene, seeks through it and reads what the
page drew for every photo: its box, its pixels, its opacity. It starts a real browser, so a unit run lists these cases as
integration cases and stops them. Run them directly (import the module, call each `test_` function, read `harness.FAILED`), or
set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` (its `kit/` beside it, `node_modules/` and
`assets/` two up) to run the cases against the page as it was before the fix, to see each defect case fail first."""

import functools
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

import config
from support import harness
from support import page_probe

STAND_IN_SOURCE = "sample:screen-recording.mp4"   # a source the compile step accepts; the page's `src` is replaced with a made picture
SAMPLE_STEP_SECONDS = 0.3
SCENE_SECONDS = page_probe.SCENE_SECONDS
SETTLE_SECONDS = 1.2                              # the strip has stopped, the photo is in and the frame before it is gone, this long after a roll starts
TAIL_FADE_SECONDS = 0.6                           # the page's own fade to black at the end of every scene
HIDDEN_OPACITY = 0.02                             # a photo drawn at less than this share is not seen
SHOWN_OPACITY = 0.98
MIN_FRAME_WIDTH_SHARE = 0.85                      # the tall frame's film frame is at least this wide as the width a phone shows (inside both side bands)
PHONE_SIDE_BAND_PX = config.VideoSettings().shorts_safe_side_px   # a phone's player enlarges a tall video and cuts about this much off each side
MIN_FRAME_HEIGHT_SHARE = 0.85                     # and, with no sign above it, a photo taller than wide gets a frame at least this tall
MIN_SQUARE_FRAME_HEIGHT_SHARE = 0.75              # a square photo keeps half of itself in a frame this tall: the frame stands between strips inside the side band
MIN_FRAME_HEIGHT_SHARE_UNDER_SIGN = 0.6           # with a sign above it, the frame shrinks by the sign's height and stays at least this tall
MIN_FRAME_HEIGHT_SHARE_UNDER_TITLE = 0.7          # under a scene's title it starts below the title and stays at least this tall
MAX_EMPTY_DARK_SHARE = 0.15                       # no stretch of the tall frame's height is empty dark (no photo, no sign) over this share
MIN_SLIVER_PX = 55                                # the cells before and after the frame in the light show this much at the top and bottom edges ...
MAX_SLIVER_PX = 95                                # ... and no more
MIN_PHOTO_SHARE_OF_ITS_ROOM = 0.98                # a whole photo, at the end of its time, fills the width or the height its frame gives it
MAX_SOURCE_MAGNIFICATION = 1.25                   # a push-in never draws a source pixel larger than this many output pixels
MIN_VISIBLE_MOTION_PX = 12                        # a photo moves at least this far, in its size or its place, between the start and the end of a long time
LONG_DWELL_SECONDS = 4.5                          # a photo that stays this long in the light must show growth between its middle and its end ...
MIN_LONG_DWELL_GROWTH = 0.05                      # ... at least this share over the whole time ...
MIN_SECOND_HALF_GROWTH = 0.02                     # ... and this share between the middle and the end
TOLERANCE_PX = 1.5
MAX_YEAR_DROP_PX = 40                             # a frame's year stands this close under the top of its picture
MAX_SIGN_SPACE_DIFFERENCE_PX = 16                 # the room above a sign's words and below them differ by at most this
MAX_SIGN_SPACE_PX = 70                            # and neither is larger: a board with room for a line it does not hold is too tall

PICTURE_SIZES = {"wide": (1500, 1000), "tall": (700, 1000), "tallbig": (1200, 1900), "narrow": (600, 1050), "tiny": (320, 560),
                 "square": (1024, 1024), "slightlywide": (1940, 1400)}
PICTURE_OF_FRAME = {"a": "square", "b": "tall", "c": "tallbig", "d": "narrow", "e": "tall", "g": "tall", "w": "wide", "t": "tiny", "s": "slightlywide",
                    "v": "wide"}
# (scene name, its frames, the second each frame's roll starts (the animations start at 0, 3 and 6), its sign if any, whether the
# scene has a title: the "Who is Michael Caine" scenes have none); `fill` is read and changes nothing, as older projects carry it
SCENES = [("mixed", [{"id": "a", "year": "1950", "caption": "First"}, {"id": "b", "year": "1960"}, {"id": "c", "fill": True, "focus": 30}],
           {"a": 0.0, "b": 3.0, "c": 6.0}, None, False),
          ("small", [{"id": "d", "year": "1970", "fill": True, "focus": 20}, {"id": "e", "year": "1980", "caption": "Tall one", "focus": 40}],
           {"d": 0.0, "e": 3.0}, None, False),
          ("sign", [{"id": "g", "year": "1990", "caption": "Under a sign"}], {"g": 0.0}, {"top": "Knighted", "name": "Sir Test"}, False),
          ("namesign", [{"id": "c", "year": "1990", "caption": "Under a one-line sign"}], {"c": 0.0}, {"name": "Sir Test Name"}, False),
          ("signleaves", [{"id": "c", "year": "2010", "caption": "Knighted"}, {"id": "a", "year": "2013", "caption": "Later"}],
           {"c": 0.0, "a": 3.0}, {"name": "Sir Test Name"}, False),
          ("titled", [{"id": "g", "year": "1990", "caption": "Under a title"}], {"g": 0.0}, None, True)]
# frames the page must refuse: a landscape photo the tall frame would crop below the share it keeps, and a photo it would have
# to enlarge more than twice
REFUSED_FRAMES = [("w", "keep only"), ("t", "enlarged 2.27 times")]

READ_EVERY_MOMENT = f"""
const effectiveOpacity = (element) => {{
  let share = 1;
  for (let node = element; node && node.nodeType === 1; node = node.parentElement) {{
    share *= Number(getComputedStyle(node).opacity);
  }}
  return share;
}};
const box = (element) => {{ const rect = element.getBoundingClientRect(); return [rect.left, rect.top, rect.right, rect.bottom]; }};
const sign = document.getElementById('marquee');
const title = document.querySelector('.d2v-header');
const hasTitle = Boolean(title) && getComputedStyle(title).display !== 'none';
const samples = [];
for (let second = 0; second < {SCENE_SECONDS - 0.2}; second += {SAMPLE_STEP_SECONDS}) {{
  await D2V.seek(second);
  const cells = [...document.querySelectorAll('#reel .fr-frame')];
  const signLines = [...sign.querySelectorAll('.fr-marquee-top, .fr-marquee-name')].filter((line) => getComputedStyle(line).position !== 'absolute');
  const edgeParts = [...document.querySelectorAll('.fr-holes, .fr-year, .fr-caption, #marquee')]
    .filter((part) => effectiveOpacity(part) > {HIDDEN_OPACITY}).map((part) => ({{name: part.className || part.id, box: box(part)}}));
  samples.push({{second, edgeParts, allBoxes: cells.map(box), sign: {{box: box(sign), opacity: effectiveOpacity(sign), lines: signLines.map(box)}},
    title: hasTitle ? box(title) : null,
    cells: cells.filter((cell) => cell.querySelector('img')).map((cell) => ({{
      cell: box(cell),
      images: [...cell.querySelectorAll('img')].map((image) => {{
        const style = getComputedStyle(image);
        return {{rect: box(image), natural: [image.naturalWidth, image.naturalHeight], fit: style.objectFit, position: style.objectPosition,
                isBlurred: style.filter.includes('blur'), opacity: effectiveOpacity(image)}};
      }}),
    }}))}});
}}
return {{frame: D2V.measureLayout().frame, samples}};
"""


@functools.cache
def _make_pictures() -> dict[str, str]:
    """Make one picture of each size, a coloured bar down each side and a ring in the middle, so a crop at an edge or a push-in shows."""

    folder = Path(tempfile.mkdtemp(prefix="film-reel-pictures-"))
    path_dict = {}
    for name, (width, height) in PICTURE_SIZES.items():
        picture = Image.new("RGB", (width, height), (70, 110, 150))
        pen = ImageDraw.Draw(picture)
        pen.rectangle([0, 0, width // 25, height], fill=(230, 40, 40))
        pen.rectangle([width - width // 25, 0, width, height], fill=(40, 200, 60))
        pen.ellipse([width * 0.3, height * 0.25, width * 0.7, height * 0.75], fill=(240, 220, 120))
        path_dict[name] = str(folder / f"{name}.png")
        picture.save(path_dict[name])

    return path_dict


def _make_case(frame_list: list[dict], roll_dict: dict[str, float], sign: dict | None, has_title: bool) -> dict:
    """Give me the probe case of a scene whose frames are made pictures; frame `id` rolls in at the second `roll_dict` names, a
    sign, when there is one, drops in with the first animation, and a scene without a title has an empty one."""

    path_dict = _make_pictures()
    data = {"frames": [{**frame, "src": STAND_IN_SOURCE} for frame in frame_list]}
    event_list = [(index + 1, {"action": "roll", "targets": [frame["id"]]}) for index, frame in enumerate(frame_list)]
    if sign is not None:
        data["marquee"] = sign
        event_list.append((1, {"action": "marquee", "targets": []}))
    case = page_probe.make_case("film_reel", data, event_list, READ_EVERY_MOMENT, resolution=page_probe.TALL)
    for frame in case["timeline"]["data"]["frames"]:
        frame["src"] = path_dict[PICTURE_OF_FRAME[frame["id"]]]
    if not has_title:
        case["timeline"]["title"] = ""
    roll_start_list = [event["start"] for event in case["timeline"]["events"] if event["action"] == "roll"]
    harness.check("the scene's rolls start where the test says they do", roll_start_list == list(roll_dict.values()), str(roll_start_list))

    return case


@functools.cache
def _read_scenes() -> dict[str, dict]:
    case_list = [_make_case(frame_list, roll_dict, sign, has_title) for _, frame_list, roll_dict, sign, has_title in SCENES]
    value_list = page_probe.probe(case_list)
    for case, value in zip(case_list, value_list):
        # the second the sign starts to drop in (the page places it at its words), read from the compiled scene
        value["signStart"] = ([event["start"] for event in case["timeline"]["events"] if event["action"] == "marquee"] or [None])[0]

    return {scene[0]: value for scene, value in zip(SCENES, value_list)}


def _find_settled_samples(value: dict, roll_dict: dict[str, float]) -> list[tuple[int, dict]]:
    """Give me (position of the frame in the light, sample) for every sample after the strip has stopped on a frame and before the next roll starts."""

    start_list = list(roll_dict.values())
    settled = []
    for sample in value["samples"]:
        for position, start in enumerate(start_list):
            next_start = start_list[position + 1] if position + 1 < len(start_list) else SCENE_SECONDS - TAIL_FADE_SECONDS
            if start + SETTLE_SECONDS <= sample["second"] < next_start:
                settled.append((position, sample))

    return settled


def _find_photo(cell: dict) -> dict:
    """Give me the photo of a frame: its one picture."""

    return cell["images"][0]


def _measure_content(image: dict) -> tuple[float, float, float]:
    """Give me the width and height the picture's pixels cover on the screen (the box less the bars `contain` leaves, or the whole box
    for `cover`, whose pixels reach past it) and the screen pixels one source pixel is drawn as."""

    left, top, right, bottom = image["rect"]
    natural_width, natural_height = image["natural"]
    ratio_across = (right - left) / natural_width
    ratio_down = (bottom - top) / natural_height
    scale = min(ratio_across, ratio_down) if image["fit"] == "contain" else max(ratio_across, ratio_down)

    return natural_width * scale, natural_height * scale, scale


def _find_largest_empty_run(frame_height: float, covered_list: list[tuple[float, float]]) -> float:
    """Give me the tallest stretch of the frame's height that none of the covered (top, bottom) spans touches."""

    cursor = 0.0
    longest = 0.0
    for top, bottom in sorted(covered_list):
        longest = max(longest, top - cursor)
        cursor = max(cursor, bottom)

    return max(longest, frame_height - cursor)


def test_only_the_frame_in_the_light_shows_its_photo_defect():
    # Defect: the next frame of the strip showed its photo (a prince, a director) in the lower part of the screen, dimmed but
    # whole, before the voice named it, and the frame before it stayed at the top edge, cut off. Fix: a frame's photo comes in
    # as the roll to it starts, at its word, and goes as the next roll starts; every other frame is an empty dark cell.
    scene_dict = _read_scenes()
    for scene_name, frame_list, roll_dict, _, _ in SCENES:
        value = scene_dict[scene_name]
        harness.check(f"{scene_name}: the page drew a cell for every frame", all(len(sample["cells"]) == len(frame_list) for sample in value["samples"]),
                      str({len(sample["cells"]) for sample in value["samples"]}))
        for position, sample in _find_settled_samples(value, roll_dict):
            shown_list = [index for index, cell in enumerate(sample["cells"]) if any(image["opacity"] > HIDDEN_OPACITY for image in cell["images"])]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s only frame {position} shows a photo", shown_list == [position], str(shown_list))
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the frame in the light shows its photo in full",
                          all(image["opacity"] >= SHOWN_OPACITY for image in sample["cells"][position]["images"]),
                          str([image["opacity"] for image in sample["cells"][position]["images"]]))
        for position, start in enumerate(roll_dict.values()):
            early_list = [(sample["second"], image["opacity"]) for sample in value["samples"] if sample["second"] < start
                          for image in sample["cells"][position]["images"] if image["opacity"] > HIDDEN_OPACITY]
            harness.check(f"{scene_name}: frame {position} shows no photo before its roll starts at {start} s", early_list == [], str(early_list[:3]))


def test_every_photo_fills_its_frame_with_no_copy_of_itself_behind_it_defect():
    # Defect: a photo whose shape left part of its frame free was shown whole over a blurred, enlarged copy of itself, a picture
    # on top of a picture, which the constitution forbids. Fix: every photo fills its frame, cropped round its `focus`, and the
    # frame holds no other picture.
    scene_dict = _read_scenes()
    for scene_name, _, roll_dict, _, _ in SCENES:
        for position, sample in _find_settled_samples(scene_dict[scene_name], roll_dict):
            cell = sample["cells"][position]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s frame {position} holds one picture and no blurred copy",
                          len(cell["images"]) == 1 and not cell["images"][0]["isBlurred"], str(cell["images"]))
            photo = _find_photo(cell)
            left, top, right, bottom = cell["cell"]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s photo {position} is cropped to fill its frame", photo["fit"] == "cover", photo["fit"])
            harness.check(f"{scene_name}: at {sample['second']:.1f} s photo {position} covers its whole frame",
                          photo["rect"][0] <= left + TOLERANCE_PX and photo["rect"][1] <= top + TOLERANCE_PX
                          and photo["rect"][2] >= right - TOLERANCE_PX and photo["rect"][3] >= bottom - TOLERANCE_PX,
                          f"photo {photo['rect']} in frame {cell['cell']}")


LONG_REEL_FRAMES = 20                             # a whole life's events on one reel: the time rail the video never leaves (the actor style)
READ_EACH_ROLL = """
const answer = [];
for (const [order, start] of ROLL_STARTS.entries()) {
  const next = order + 1 < ROLL_STARTS.length ? ROLL_STARTS[order + 1] : start + 1.2;
  await D2V.seek(start + 0.9 * (next - start));
  const cells = [...document.querySelectorAll('#reel .fr-frame')].filter((cell) => cell.querySelector('img'));
  answer.push(cells.map((cell) => Number(getComputedStyle(cell.querySelector('.fr-art')).opacity) > 0.5));
}
return answer;
"""


def test_one_reel_holds_every_event_of_a_life_and_shows_each_photo_at_its_word_defect():
    # Defect: a reel took at most 8 photos, so a life's events were cut into several reels with other tools between them, and
    # the video left the time rail and came back to it. Fix: one reel takes up to 30 photos, each rolled in at its own word.
    path_dict = _make_pictures()
    frame_list = [{"id": f"life{number}", "year": str(1940 + 4 * number)} for number in range(LONG_REEL_FRAMES)]
    data = {"frames": [{**frame, "src": STAND_IN_SOURCE} for frame in frame_list]}
    # the probe's scene has 3 sentences: the 20 rolls are spread over them, each at its own share of its sentence
    animation_count = 3
    per_sentence = -(-LONG_REEL_FRAMES // animation_count)
    group_list = [list(range(LONG_REEL_FRAMES))[part * per_sentence:(part + 1) * per_sentence] for part in range(animation_count)]
    event_list = [(part + 1, {"action": "roll", "targets": [frame_list[index]["id"]], "at": round(place / len(group), 3)})
                  for part, group in enumerate(group_list) for place, index in enumerate(group)]
    case = page_probe.make_case("film_reel", data, event_list, "", resolution=page_probe.TALL)
    for frame in case["timeline"]["data"]["frames"]:
        frame["src"] = path_dict["tallbig"]
    roll_start_list = [event["start"] for event in case["timeline"]["events"] if event["action"] == "roll"]
    case["expression"] = f"async () => {{{READ_EACH_ROLL.replace('ROLL_STARTS', json.dumps(roll_start_list))}}}"
    harness.check(f"the reel's contract takes {LONG_REEL_FRAMES} photos",
                  json.loads((config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "film_reel.contract.json").read_text())["data_schema"]["properties"]["frames"]["maxItems"] >= LONG_REEL_FRAMES)
    result = page_probe.probe_results([case])[0]
    harness.check("a reel of 20 photos is built", "value" in result, str(result)[:300])
    shown_list = result.get("value") or []
    harness.check(f"at each of the {LONG_REEL_FRAMES} words the photo it names, and only that one, is in the light",
                  len(shown_list) == LONG_REEL_FRAMES and all(row == [index == position for index in range(LONG_REEL_FRAMES)] for position, row in enumerate(shown_list)),
                  str(shown_list[:3]))


def test_a_photo_that_cannot_fill_its_frame_is_refused_defect():
    # Defect: a landscape photo and a small photo were shown whole in the tall frame over a blurred copy of themselves. Fix: the
    # page refuses a photo whose shape the frame would crop too far, or that it would have to enlarge more than twice, and names it.
    case_list = [_make_case([{"id": frame_id, "year": "2000"}], {frame_id: 0.0}, None, False) for frame_id, _ in REFUSED_FRAMES]
    for (frame_id, words), result in zip(REFUSED_FRAMES, page_probe.probe_results(case_list)):
        error = str(result.get("error", ""))
        harness.check(f"the {PICTURE_OF_FRAME[frame_id]} photo is refused, naming why", "value" not in result and words in error, error[:300])


def test_every_photo_of_the_wrong_shape_is_named_in_one_refusal_defect():
    # Defect: an actor Short's reel held five wide photos, and the page refused only the first it met, so each build
    # found one more and two builds were lost after the voice. Fix: the page checks every frame's shape first and names
    # every photo of the wrong shape in one refusal.
    case = _make_case([{"id": "w", "year": "2000"}, {"id": "a", "year": "2001"}, {"id": "v", "year": "2002"}],
                      {"w": 0.0, "a": 3.0, "v": 6.0}, None, False)
    error = str(page_probe.probe_results([case])[0].get("error", ""))
    harness.check("both wide photos are named in the one refusal",
                  error.count("keep only") == 2 and _make_pictures()["wide"] in error, error[:600])


def test_a_photo_whose_face_cannot_stand_whole_in_its_frame_is_refused_defect():
    # Defect: the strip cropped round the photo's middle, and the owner sent that back: "some images are not well fit in the
    # film strip ... you show half of the first one and you show the second one". Fix: when the faces the program found on a
    # photo cannot stand whole inside the frame, the page refuses that photo by name instead of cutting a person.
    case = _make_case([{"id": "s", "year": "1970"}], {"s": 0.0}, None, False)
    case["timeline"]["data"]["photo_faces"] = [{"src": _make_pictures()["slightlywide"], "faces": [{"x": 0.2, "y": 0.1, "w": 0.6, "h": 0.9}]}]
    result = page_probe.probe_results([case])[0]
    error = str(result.get("error", ""))
    harness.check("a photo whose face cannot stand whole in the frame is refused, naming the photo",
                  "value" not in result and "stand whole" in error and "slightlywide.png" in error, error[:300])
    fits_case = _make_case([{"id": "s", "year": "1970"}], {"s": 0.0}, None, False)
    fits_case["timeline"]["data"]["photo_faces"] = [{"src": _make_pictures()["slightlywide"], "faces": [{"x": 0.3, "y": 0.3, "w": 0.2, "h": 0.2}]}]
    fits_result = page_probe.probe_results([fits_case])[0]
    harness.check("a face that stands whole in the frame is drawn", "value" in fits_result, str(fits_result.get("error", ""))[:300])


def test_a_photo_a_little_wider_than_tall_gets_a_shorter_frame_defect():
    # Defect: every frame of a reel with a sign was as short as the sign's room, and once each frame had its own height a photo
    # a little wider than tall (2907 x 2096) was refused in the full frame. Fix: such a photo gets a frame as tall as it can fill
    # keeping half of itself, standing in the middle of the tall frame. Since the strip stays inside the side band a phone cuts,
    # the film frame is narrower and such a photo's frame is a little over half the screen's height.
    case = _make_case([{"id": "s", "year": "1959"}], {"s": 0.0}, None, False)
    result = page_probe.probe_results([case])[0]
    harness.check("the slightly wide photo is drawn, not refused", "value" in result, str(result.get("error", ""))[:300])
    if "value" not in result:
        return
    value = {**result["value"], "signStart": None}
    height = value["frame"]["height"]
    _, sample = _find_settled_samples(value, {"s": 0.0})[-1]
    left, top, right, bottom = sample["cells"][0]["cell"]
    harness.check("its frame is shorter than the full frame and at least 52% of the screen", 0.52 * height <= bottom - top < MIN_FRAME_HEIGHT_SHARE * height,
                  f"{bottom - top:.0f} of {height}")
    harness.check("its frame stands in the middle of the screen", abs((top + bottom) / 2 - height / 2) <= TOLERANCE_PX, f"{(top + bottom) / 2:.0f}")


def test_the_film_frame_fills_the_tall_frame_and_the_photo_fills_the_film_frame_defect():
    # Defect: the film frame stood narrow between wide dark strip edges and a photo filled less of it than its shape allows, so the
    # tall frame showed a small photo among dark cells. Fix: the strip's edges are narrower, the film frame is as tall as the tall
    # frame allows (less a sign's height when a sign stands above it), and a whole photo ends its time as large as its shape allows
    # in it: its full width or its full height.
    scene_dict = _read_scenes()
    frame = scene_dict["mixed"]["frame"]
    for scene_name, frame_list, roll_dict, sign, has_title in SCENES:
        settled = _find_settled_samples(scene_dict[scene_name], roll_dict)
        for position in range(len(frame_list)):
            picture_width, picture_height = PICTURE_SIZES[PICTURE_OF_FRAME[frame_list[position]["id"]]]
            full_height_share = MIN_FRAME_HEIGHT_SHARE if picture_height > picture_width else MIN_SQUARE_FRAME_HEIGHT_SHARE
            min_height_share = (MIN_FRAME_HEIGHT_SHARE_UNDER_TITLE if has_title else
                                full_height_share if sign is None else MIN_FRAME_HEIGHT_SHARE_UNDER_SIGN)
            last_second, last_sample = [(sample["second"], sample) for index, sample in settled if index == position][-1]
            cell = last_sample["cells"][position]
            left, top, right, bottom = cell["cell"]
            phone_width = frame["width"] - 2 * PHONE_SIDE_BAND_PX
            harness.check(f"{scene_name}: frame {position} is at least {MIN_FRAME_WIDTH_SHARE:.0%} as wide as the width a phone shows",
                          right - left >= MIN_FRAME_WIDTH_SHARE * phone_width, f"{right - left:.0f} of {phone_width}")
            harness.check(f"{scene_name}: frame {position} is at least {min_height_share:.0%} as tall as the screen", bottom - top >= min_height_share * frame["height"],
                          f"{bottom - top:.0f} of {frame['height']}")
            if _find_photo(cell)["fit"] == "cover":
                continue
            content_width, content_height, _ = _measure_content(_find_photo(cell))
            share = max(content_width / (right - left), content_height / (bottom - top))
            harness.check(f"{scene_name}: at {last_second:.1f} s photo {position} fills the width or the height of its frame", share >= MIN_PHOTO_SHARE_OF_ITS_ROOM, f"{share:.3f}")


def test_the_strip_holes_years_captions_and_sign_stay_where_a_phone_shows_them_defect():
    # Defect: TikTok and YouTube enlarge a tall video to fill a taller phone screen and cut about 100 px off each side; the strip
    # ran to the frame's edges, so its holes and the years near them were hardly seen. The owner: "this film strap, left and
    # right in the timeline event, they are hardly seen". Fix: in a tall frame the strip's holes, the years, the captions and the
    # sign stand at least the side band (120 px) in from both sides.
    scene_dict = _read_scenes()
    width = scene_dict["mixed"]["frame"]["width"]
    for scene_name, _, _, _, _ in SCENES:
        part_by_name = {}
        for sample in scene_dict[scene_name]["samples"]:
            for part in sample["edgeParts"]:
                left, _, right, _ = part["box"]
                part_by_name.setdefault(part["name"], [right, left])
                part_by_name[part["name"]] = [min(part_by_name[part["name"]][0], left), max(part_by_name[part["name"]][1], right)]
        harness.check(f"{scene_name}: the strip's holes are drawn", any("fr-holes" in name for name in part_by_name), str(sorted(part_by_name)))
        for name, (left, right) in part_by_name.items():
            harness.check(f"{scene_name}: {name} stands at least {PHONE_SIDE_BAND_PX} px in from both sides",
                          left >= PHONE_SIDE_BAND_PX - TOLERANCE_PX and right <= width - PHONE_SIDE_BAND_PX + TOLERANCE_PX,
                          f"x {left:.0f} to {right:.0f} of {width}")


def test_a_quote_on_a_photo_stands_above_the_subtitles_defect():
    # Defect: in a tall video the words of a `quote` stood at the photo's lower edge, where the subtitles are burned, so a subtitle covered
    # them. Fix: they stand where a caption would, inside the frame a phone shows, above the subtitles.
    read_quote = """
const words = document.createRange();
words.selectNodeContents(document.querySelector('.fr-quote'));
const box = words.getBoundingClientRect();
return {top: box.top, bottom: box.bottom};
"""
    event_list = [(1, {"action": "roll", "targets": ["g"]}), (2, {"action": "quote", "targets": ["g"], "text": "The bank is broken, my fortune is gone, I am a pauper."})]
    data = {"frames": [{"id": "g", "src": STAND_IN_SOURCE}]}
    case = page_probe.make_case("film_reel", data, event_list, read_quote, time=5.0, resolution=page_probe.TALL)
    case["timeline"]["data"]["frames"][0]["src"] = _make_pictures()[PICTURE_OF_FRAME["g"]]
    [box] = page_probe.probe([case])
    lowest = page_probe.TALL[1] - config.VideoSettings().shorts_safe_bottom_px
    harness.check("the quote's words end above the subtitles", box["bottom"] <= lowest + TOLERANCE_PX and box["top"] > 0, str(box))


def test_the_year_stands_at_the_top_of_its_picture_defect():
    # Defect: the year was held below the line where a scene's words start, so on a frame that fills the screen it hung 238 px
    # down the picture, over the drawing; the owner: "The year should be to image top now its bad". Fix: the year stands at the
    # top of its picture, whatever the frame's height.
    scene_dict = _read_scenes()
    for scene_name, frame_list, roll_dict, _, _ in SCENES:
        for position, sample in _find_settled_samples(scene_dict[scene_name], roll_dict):
            if "year" not in frame_list[position]:
                continue
            cell_top = sample["cells"][position]["cell"][1]
            drop_list = [part["box"][1] - cell_top for part in sample["edgeParts"] if part["name"] == "fr-year"]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the year stands within {MAX_YEAR_DROP_PX} px of its picture's top",
                          len(drop_list) == 1 and 0 <= drop_list[0] <= MAX_YEAR_DROP_PX, str(drop_list))


def test_no_large_empty_dark_area_is_left_and_the_cells_beside_the_frame_show_as_thin_slivers_defect():
    # Defect: with the other frames empty, the film frame in the light filled about 60% of the tall frame and the cells above and
    # below it, 40% of the screen, were dead dark space. Fix: the frame in the light runs from a sliver of the cell before it at the
    # top edge to a sliver of the cell after it at the bottom edge, and a sign stands above it, so no stretch of the frame's height
    # holds neither a photo nor the sign for more than 15%.
    # The sign belongs to the frame it drops in over, and lifts away as the next frame rolls in: the owner, of a name sign left
    # over a later photo, "This sir xxx stuck on next image".
    scene_dict = _read_scenes()
    height = scene_dict["mixed"]["frame"]["height"]
    for scene_name, frame_list, roll_dict, sign, has_title in SCENES:
        sign_start = scene_dict[scene_name]["signStart"]
        later_roll_list = [start for start in roll_dict.values() if sign is not None and start > sign_start]
        sign_end = later_roll_list[0] if later_roll_list else SCENE_SECONDS
        for position, sample in _find_settled_samples(scene_dict[scene_name], roll_dict):
            if sign is not None and sample["second"] < sign_start + SETTLE_SECONDS:
                continue                                  # the sign is still dropping in
            is_sign_shown = sign is not None and sample["second"] < sign_end
            if sign is not None and not is_sign_shown:
                harness.check(f"{scene_name}: at {sample['second']:.1f} s, over the next frame, the sign is gone",
                              sample["sign"]["opacity"] <= HIDDEN_OPACITY, str(sample["sign"]["opacity"]))
            cell_box = sample["cells"][position]["cell"]
            covered_list = [(cell_box[1], cell_box[3])]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the page shows a title exactly when the scene has one", (sample["title"] is not None) == has_title)
            if has_title:
                covered_list.append((sample["title"][1], sample["title"][3]))
            if is_sign_shown:
                harness.check(f"{scene_name}: at {sample['second']:.1f} s the sign is shown", sample["sign"]["opacity"] >= SHOWN_OPACITY, str(sample["sign"]["opacity"]))
                harness.check(f"{scene_name}: at {sample['second']:.1f} s the sign stands above the frame", sample["sign"]["box"][3] <= cell_box[1] + TOLERANCE_PX,
                              f"sign ends at {sample['sign']['box'][3]:.0f}, frame starts at {cell_box[1]:.0f}")
                covered_list.append((sample["sign"]["box"][1], sample["sign"]["box"][3]))
            empty_run = _find_largest_empty_run(height, covered_list)
            harness.check(f"{scene_name}: at {sample['second']:.1f} s no stretch of the frame's height is empty dark over {MAX_EMPTY_DARK_SHARE:.0%}",
                          empty_run <= MAX_EMPTY_DARK_SHARE * height, f"{empty_run:.0f} of {height}")
            # a frame shorter than the full height (a square photo's) stands in the middle, and the cells beside it show more
            if is_sign_shown or has_title or cell_box[3] - cell_box[1] < MIN_FRAME_HEIGHT_SHARE * height:
                continue
            above_list = [box for box in sample["allBoxes"] if box != cell_box and box[3] <= cell_box[1] + TOLERANCE_PX]
            below_list = [box for box in sample["allBoxes"] if box != cell_box and box[1] >= cell_box[3] - TOLERANCE_PX]
            sliver_above = max(above_list, key=lambda box: box[3])[3] if above_list else 0
            sliver_below = height - min(below_list, key=lambda box: box[1])[1] if below_list else 0
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the cell before the frame shows {MIN_SLIVER_PX} to {MAX_SLIVER_PX} px at the top edge",
                          MIN_SLIVER_PX <= sliver_above <= MAX_SLIVER_PX, f"{sliver_above:.0f}")
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the cell after the frame shows {MIN_SLIVER_PX} to {MAX_SLIVER_PX} px at the bottom edge",
                          MIN_SLIVER_PX <= sliver_below <= MAX_SLIVER_PX, f"{sliver_below:.0f}")


def test_the_sign_is_as_tall_as_its_lines_defect():
    # Defect: a sign with only a name kept the height of a sign with two lines, so its name sat at the top and an empty band
    # filled the board under it; the owner: "It has 2 lines spacing, but it have only one line". Fix: the board is as tall as
    # the lines it holds, and they stand in its middle.
    scene_dict = _read_scenes()
    for scene_name, _, roll_dict, sign, _ in SCENES:
        if sign is None:
            continue
        value = scene_dict[scene_name]
        sample = [sample for _, sample in _find_settled_samples(value, roll_dict) if sample["second"] >= value["signStart"] + SETTLE_SECONDS][-1]
        board_top, board_bottom = sample["sign"]["box"][1], sample["sign"]["box"][3]
        line_list = sample["sign"]["lines"]
        lines_top = min(line[1] for line in line_list)
        lines_bottom = max(line[3] for line in line_list)
        above = lines_top - board_top
        below = board_bottom - lines_bottom
        harness.check(f"{scene_name}: the sign draws {len([key for key in ('top', 'name') if key in sign])} lines", len(line_list) == len(sign), str(line_list))
        harness.check(f"{scene_name}: the room above and below the sign's words is the same, within {MAX_SIGN_SPACE_DIFFERENCE_PX} px",
                      abs(above - below) <= MAX_SIGN_SPACE_DIFFERENCE_PX, f"above {above:.0f} px, below {below:.0f} px")
        harness.check(f"{scene_name}: the sign keeps at most {MAX_SIGN_SPACE_PX} px of room above and below its words",
                      max(above, below) <= MAX_SIGN_SPACE_PX, f"above {above:.0f} px, below {below:.0f} px")


def test_a_photo_moves_slowly_while_its_frame_stays_in_the_light_and_is_never_pixelated_defect():
    # Defect: two stills of one frame, seconds apart, looked identical to a reviewer, and where a small photo was cropped to its
    # frame the push-in drew each source pixel 3.2 output pixels wide. Fix: every photo moves from the moment its frame settles to
    # the next roll: a whole photo grows by about 7% (its second half grows as much as its first), a cropped photo pushes in only
    # while a source pixel stays under 1.25 output pixels and pans over its spare picture where that leaves no room.
    scene_dict = _read_scenes()
    for scene_name, frame_list, roll_dict, _, _ in SCENES:
        settled = _find_settled_samples(scene_dict[scene_name], roll_dict)
        for position in range(len(frame_list)):
            photo_list = [(sample["second"], _find_photo(sample["cells"][position])) for index, sample in settled if index == position]
            first_second, first = photo_list[0]
            last_second, last = photo_list[-1]
            first_content = _measure_content(first)
            last_content = _measure_content(last)
            size_change = abs(last_content[0] - first_content[0]) + abs(last_content[1] - first_content[1])
            place_changed = first["position"] != last["position"]
            harness.check(f"{scene_name}: photo {position} moves between {first_second:.1f} s and {last_second:.1f} s of its time",
                          size_change >= MIN_VISIBLE_MOTION_PX or place_changed, f"size change {size_change:.1f} px, place {first['position']} to {last['position']}")
            if first["fit"] == "cover":
                cell_box = scene_dict[scene_name]["samples"][0]["cells"][position]["cell"]
                natural_width, natural_height = first["natural"]
                resting_scale = max((cell_box[2] - cell_box[0]) / natural_width, (cell_box[3] - cell_box[1]) / natural_height)
                highest = max(_measure_content(photo)[2] for _, photo in photo_list)
                harness.check(f"{scene_name}: cropped photo {position} is drawn at most {MAX_SOURCE_MAGNIFICATION} output pixels to a source pixel, or as it rests",
                              highest <= max(MAX_SOURCE_MAGNIFICATION, resting_scale) * 1.01, f"{highest:.2f} against {resting_scale:.2f}")
            elif last_second - first_second >= LONG_DWELL_SECONDS:
                middle_second, middle = min(photo_list, key=lambda item: abs(item[0] - (first_second + last_second) / 2))
                whole_growth = (last["rect"][2] - last["rect"][0]) / (first["rect"][2] - first["rect"][0]) - 1
                second_half_growth = (last["rect"][2] - last["rect"][0]) / (middle["rect"][2] - middle["rect"][0]) - 1
                harness.check(f"{scene_name}: photo {position} grows at least {MIN_LONG_DWELL_GROWTH:.0%} over its {last_second - first_second:.1f} s", whole_growth >= MIN_LONG_DWELL_GROWTH,
                              f"{whole_growth:.3f}")
                harness.check(f"{scene_name}: photo {position} still grows at least {MIN_SECOND_HALF_GROWTH:.0%} between {middle_second:.1f} s and {last_second:.1f} s",
                              second_half_growth >= MIN_SECOND_HALF_GROWTH, f"{second_half_growth:.3f}")


READ_ACROSS = """
await D2V.seek(SETTLED_AT);
const box = (element) => { const rect = element.getBoundingClientRect(); return [rect.left, rect.top, rect.right, rect.bottom]; };
const cells = [...document.querySelectorAll('#reel .fr-frame')].filter((cell) => cell.querySelector('img'));
const shown = cells.find((cell) => Number(getComputedStyle(cell.querySelector('.fr-art')).opacity) > 0.5);
return {frame: [innerWidth, innerHeight], cells: cells.map(box), shown: shown ? box(shown) : null,
        holes: [...document.querySelectorAll('.fr-holes')].map(box)};
"""
MIN_ACROSS_FRAME_WIDTH_SHARE = 0.75               # in a wide frame a landscape photo's film frame spans at least this share of the width


def test_the_strip_runs_across_a_wide_frame_and_rolls_sideways_defect():
    # Defect: in a wide video the strip ran down the middle of the frame, a film frame about 840 x 800 px with dark empty sides,
    # "which take only a little bit from the whole screen" (the owner). Fix: in a wide frame the strip runs across the screen,
    # its holes along its top and bottom edges, the next frame stands to the right of the one in the light and the strip rolls
    # sideways; a landscape photo gets a frame most of the screen wide.
    path_dict = _make_pictures()
    frame_list = [{"id": "w", "year": "1946"}, {"id": "s", "year": "1954"}, {"id": "b", "year": "1958"}]
    data = {"frames": [{**frame, "src": STAND_IN_SOURCE} for frame in frame_list]}
    event_list = [(index + 1, {"action": "roll", "targets": [frame["id"]]}) for index, frame in enumerate(frame_list)]
    case = page_probe.make_case("film_reel", data, event_list, "", resolution=page_probe.WIDE)
    for frame in case["timeline"]["data"]["frames"]:
        frame["src"] = path_dict[PICTURE_OF_FRAME[frame["id"]]]
    roll_start_list = [event["start"] for event in case["timeline"]["events"] if event["action"] == "roll"]
    case["expression"] = f"async () => {{{READ_ACROSS.replace('SETTLED_AT', str(roll_start_list[1] + SETTLE_SECONDS))}}}"
    result = page_probe.probe_results([case])[0]
    harness.check("a wide reel with a landscape photo is built", "value" in result, str(result)[:300])
    value = result.get("value") or {}
    if not value:
        return
    width, height = value["frame"]
    first, second, third = value["cells"]
    harness.check("the frames stand side by side, the next one to the right", first[2] <= second[0] and second[2] <= third[0], str(value["cells"]))
    harness.check("the second frame is the one in the light", value["shown"] == second, str(value["shown"]))
    shown_left, shown_top, shown_right, shown_bottom = second
    harness.check("the frame in the light stands in the middle of the width", abs((shown_left + shown_right) / 2 - width / 2) <= TOLERANCE_PX,
                  str(second))
    harness.check(f"the slightly wide photo's frame spans at least {MIN_ACROSS_FRAME_WIDTH_SHARE:.0%} of the width",
                  shown_right - shown_left >= MIN_ACROSS_FRAME_WIDTH_SHARE * width, f"{shown_right - shown_left:.0f} of {width}")
    harness.check("the strip's holes run along its top and bottom edges, across the screen",
                  len(value["holes"]) == 2 and all(box[2] - box[0] >= width and box[3] - box[1] < 60 for box in value["holes"])
                  and value["holes"][0][3] <= shown_top and value["holes"][1][1] >= shown_bottom, str(value["holes"]))


def test_the_contract_tells_workers_the_photo_fills_its_frame_and_the_other_frames_are_empty():
    # The instruction a worker reads must match the page: a worker told "cropped at its edges" or "the others lie dim" plans for
    # the page's old look.
    contract_text = (config.WEB_TEMPLATES_DIR / "film_reel.contract.json").read_text(encoding="utf-8")
    contract = json.loads(contract_text)
    harness.check("the contract no longer says a photo is cropped at its edges", "cropped at its edges" not in contract_text)
    harness.check("the contract no longer says the other frames lie dim", "lie dim" not in contract_text)
    harness.check("the contract says every other frame is an empty cell", "empty" in contract["use_for"], contract["use_for"])
    source_text = contract["data_schema"]["properties"]["frames"]["items"]["properties"]["src"]["description"]
    harness.check("the contract says a photo fills its frame and a landscape photo is refused",
                  "fills its frame" in source_text and "refused" in source_text and "blurred" not in contract_text, source_text)
