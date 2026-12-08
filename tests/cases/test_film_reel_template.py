"""The `film_reel` template: the four faults reviewers found on the tall scenes of "Who is Michael Caine" (the next frame of the
strip showed its photo, a face, before the voice named it and the frame before stayed cut off at the top edge; the slow push-in
cut text and faces at the frame's edges; the film frame was narrow for the tall frame; a long dwell on one frame changed
nothing), each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene, seeks through it and reads what the
page drew for every photo: its box, its pixels, its opacity. It starts a real browser, so a unit run lists these cases as
integration cases and stops them. Run them directly (see the end of the report of the change that added them), or set
`D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` (its `kit/` beside it, `node_modules/` two up)
to run the cases against the page as it was before the fix, to see each defect case fail first."""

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
HIDDEN_OPACITY = 0.02                            # a photo drawn at less than this share is not seen
SHOWN_OPACITY = 0.98
MIN_FRAME_WIDTH_SHARE = 0.82                      # the tall frame's film frame is at least this wide as the frame
MIN_FRAME_HEIGHT_SHARE = 0.55                     # and at least this tall
MAX_EMPTY_BAND_SHARE = 1 / 3                      # no band of the tall frame above or below the film frame is as large as a third of the frame
MIN_PHOTO_SHARE_OF_ITS_ROOM = 0.98                # a whole photo, at the end of its time, fills the width or the height its frame gives it
MAX_SOURCE_MAGNIFICATION = 1.25                   # a push-in never draws a source pixel larger than this many output pixels
MIN_VISIBLE_MOTION_PX = 12                        # a photo moves at least this far, in its size or its place, between the start and the end of a long time
TOLERANCE_PX = 1.5

PICTURE_SIZES = {"wide": (1500, 1000), "tall": (700, 1000), "big": (1920, 1280), "small": (300, 420)}
MIXED_FRAMES = [{"id": "a", "year": "1950", "caption": "First"}, {"id": "b", "year": "1960"}, {"id": "c", "fill": True, "focus": 30}]
SMALL_FRAMES = [{"id": "d", "year": "1970", "fill": True, "focus": 20}, {"id": "e", "year": "1980", "caption": "Wide one"}]
PICTURE_OF_FRAME = {"a": "wide", "b": "tall", "c": "big", "d": "small", "e": "wide"}
MIXED_ROLLS = {"a": 0.0, "b": 3.0, "c": 6.0}      # the second each frame's roll starts: the animations start at 0, 3 and 6
SMALL_ROLLS = {"d": 0.0, "e": 3.0}

READ_EVERY_MOMENT = f"""
const effectiveOpacity = (element) => {{
  let share = 1;
  for (let node = element; node && node.nodeType === 1; node = node.parentElement) {{
    share *= Number(getComputedStyle(node).opacity);
  }}
  return share;
}};
const box = (element) => {{ const rect = element.getBoundingClientRect(); return [rect.left, rect.top, rect.right, rect.bottom]; }};
const samples = [];
for (let second = 0; second < {SCENE_SECONDS - 0.2}; second += {SAMPLE_STEP_SECONDS}) {{
  await D2V.seek(second);
  const cells = [...document.querySelectorAll('#reel .fr-frame')].filter((cell) => cell.querySelector('img'));
  samples.push({{second, cells: cells.map((cell) => ({{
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


def _make_case(frame_list: list[dict], roll_dict: dict[str, float]) -> dict:
    """Give me the probe case of a scene whose frames are made pictures; frame `id` rolls in at the second `roll_dict` names."""

    path_dict = _make_pictures()
    data = {"frames": [{**frame, "src": STAND_IN_SOURCE} for frame in frame_list]}
    event_list = [(index + 1, {"action": "roll", "targets": [frame["id"]]}) for index, frame in enumerate(frame_list)]
    case = page_probe.make_case("film_reel", data, event_list, READ_EVERY_MOMENT, resolution=page_probe.TALL)
    for frame in case["timeline"]["data"]["frames"]:
        frame["src"] = path_dict[PICTURE_OF_FRAME[frame["id"]]]
    roll_start_list = [event["start"] for event in case["timeline"]["events"] if event["action"] == "roll"]
    harness.check("the scene's rolls start where the test says they do", roll_start_list == list(roll_dict.values()), str(roll_start_list))

    return case


@functools.cache
def _read_scenes() -> tuple[dict, dict]:
    mixed, small = page_probe.probe([_make_case(MIXED_FRAMES, MIXED_ROLLS), _make_case(SMALL_FRAMES, SMALL_ROLLS)])

    return mixed, small


def _find_settled_samples(value: dict, frame_list: list[dict], roll_dict: dict[str, float]) -> list[tuple[int, dict]]:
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
    """Give me the sharp photo of a frame: the picture that is not its blurred copy."""

    return [image for image in cell["images"] if not image["isBlurred"]][0]


def _measure_content(image: dict) -> tuple[float, float, float]:
    """Give me the width and height the picture's pixels cover on the screen (the box less the bars `contain` leaves, or the whole box
    for `cover`, whose pixels reach past it) and the screen pixels one source pixel is drawn as."""

    left, top, right, bottom = image["rect"]
    natural_width, natural_height = image["natural"]
    ratio_across = (right - left) / natural_width
    ratio_down = (bottom - top) / natural_height
    scale = min(ratio_across, ratio_down) if image["fit"] == "contain" else max(ratio_across, ratio_down)

    return natural_width * scale, natural_height * scale, scale


def test_only_the_frame_in_the_light_shows_its_photo_defect():
    # Defect: the next frame of the strip showed its photo (a prince, a director) in the lower part of the screen, dimmed but
    # whole, before the voice named it, and the frame before it stayed at the top edge, cut off. Fix: a frame's photo comes in
    # as the roll to it starts, at its word, and goes as the next roll starts; every other frame is an empty dark cell.
    for scene_name, value, frame_list, roll_dict in (("mixed", *_read_scenes()[:1], MIXED_FRAMES, MIXED_ROLLS),
                                                      ("small", *_read_scenes()[1:], SMALL_FRAMES, SMALL_ROLLS)):
        harness.check(f"{scene_name}: the page drew a cell for every frame", all(len(sample["cells"]) == len(frame_list) for sample in value["samples"]),
                      str({len(sample["cells"]) for sample in value["samples"]}))
        for position, sample in _find_settled_samples(value, frame_list, roll_dict):
            shown_list = [index for index, cell in enumerate(sample["cells"]) if any(image["opacity"] > HIDDEN_OPACITY for image in cell["images"])]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s only frame {position} shows a photo", shown_list == [position], str(shown_list))
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the frame in the light shows its photo in full",
                          all(image["opacity"] >= SHOWN_OPACITY for image in sample["cells"][position]["images"]),
                          str([image["opacity"] for image in sample["cells"][position]["images"]]))
        for position, start in enumerate(roll_dict.values()):
            early_list = [(sample["second"], image["opacity"]) for sample in value["samples"] if sample["second"] < start
                          for image in sample["cells"][position]["images"] if image["opacity"] > HIDDEN_OPACITY]
            harness.check(f"{scene_name}: frame {position} shows no photo before its roll starts at {start} s", early_list == [], str(early_list[:3]))


def test_a_whole_photo_is_never_cut_at_the_frame_edges_defect():
    # Defect: the slow push-in grew a photo past its frame, so a credit in a film title and a man's head at the right edge were cut.
    # Fix: a whole photo starts a little smaller and grows to its full size, never past it, over a blurred copy that fills the rest.
    mixed, small = _read_scenes()
    for scene_name, value, frame_list, roll_dict in (("mixed", mixed, MIXED_FRAMES, MIXED_ROLLS), ("small", small, SMALL_FRAMES, SMALL_ROLLS)):
        for position, sample in _find_settled_samples(value, frame_list, roll_dict):
            if frame_list[position].get("fill"):
                continue
            cell = sample["cells"][position]
            content_width, content_height, _ = _measure_content(_find_photo(cell))
            cell_width = cell["cell"][2] - cell["cell"][0]
            cell_height = cell["cell"][3] - cell["cell"][1]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s the whole photo lies inside its frame",
                          content_width <= cell_width + TOLERANCE_PX and content_height <= cell_height + TOLERANCE_PX,
                          f"photo {content_width:.0f} x {content_height:.0f} in {cell_width:.0f} x {cell_height:.0f}")
            blur_list = [image for image in cell["images"] if image["isBlurred"]]
            left, top, right, bottom = cell["cell"]
            harness.check(f"{scene_name}: at {sample['second']:.1f} s a blurred copy of the photo fills the frame, so no band is empty",
                          len(blur_list) == 1 and blur_list[0]["rect"][0] <= left + TOLERANCE_PX and blur_list[0]["rect"][1] <= top + TOLERANCE_PX
                          and blur_list[0]["rect"][2] >= right - TOLERANCE_PX and blur_list[0]["rect"][3] >= bottom - TOLERANCE_PX,
                          str(blur_list))


def test_the_film_frame_fills_the_tall_frame_and_the_photo_fills_the_film_frame_defect():
    # Defect: the film frame stood narrow between wide dark strip edges and a photo filled less of it than its shape allows, so the
    # tall frame showed a small photo among dark cells. Fix: the strip's edges are narrower, the film frame is as tall as the content
    # area, and a whole photo ends its time as large as its shape allows in it: its full width or its full height.
    mixed, small = _read_scenes()
    frame = mixed["frame"]
    for scene_name, value, frame_list, roll_dict in (("mixed", mixed, MIXED_FRAMES, MIXED_ROLLS), ("small", small, SMALL_FRAMES, SMALL_ROLLS)):
        settled = _find_settled_samples(value, frame_list, roll_dict)
        for position in range(len(frame_list)):
            last_second, last_sample = [(sample["second"], sample) for index, sample in settled if index == position][-1]
            cell = last_sample["cells"][position]
            left, top, right, bottom = cell["cell"]
            harness.check(f"{scene_name}: frame {position} is at least {MIN_FRAME_WIDTH_SHARE:.0%} as wide as the screen", right - left >= MIN_FRAME_WIDTH_SHARE * frame["width"],
                          f"{right - left:.0f} of {frame['width']}")
            harness.check(f"{scene_name}: frame {position} is at least {MIN_FRAME_HEIGHT_SHARE:.0%} as tall as the screen", bottom - top >= MIN_FRAME_HEIGHT_SHARE * frame["height"],
                          f"{bottom - top:.0f} of {frame['height']}")
            harness.check(f"{scene_name}: no band of the screen above or below frame {position} is a third of it",
                          max(top, frame["height"] - bottom) < MAX_EMPTY_BAND_SHARE * frame["height"], f"above {top:.0f}, below {frame['height'] - bottom:.0f}")
            if frame_list[position].get("fill"):
                continue
            content_width, content_height, _ = _measure_content(_find_photo(cell))
            share = max(content_width / (right - left), content_height / (bottom - top))
            harness.check(f"{scene_name}: at {last_second:.1f} s photo {position} fills the width or the height of its frame", share >= MIN_PHOTO_SHARE_OF_ITS_ROOM, f"{share:.3f}")


def test_a_photo_moves_slowly_while_its_frame_stays_in_the_light_and_is_never_pixelated_defect():
    # Defect: two stills of one frame, seconds apart, looked identical to a reviewer, and where a small photo was cropped to its
    # frame the push-in drew each source pixel 3.2 output pixels wide. Fix: every photo moves from the moment its frame settles to
    # the next roll: a whole photo grows, a cropped photo pushes in only while a source pixel stays under 1.25 output pixels and
    # pans over its spare picture where that leaves no room.
    mixed, small = _read_scenes()
    for scene_name, value, frame_list, roll_dict in (("mixed", mixed, MIXED_FRAMES, MIXED_ROLLS), ("small", small, SMALL_FRAMES, SMALL_ROLLS)):
        settled = _find_settled_samples(value, frame_list, roll_dict)
        for position, frame in enumerate(frame_list):
            photo_list = [(sample["second"], _find_photo(sample["cells"][position])) for index, sample in settled if index == position]
            first_second, first = photo_list[0]
            last_second, last = photo_list[-1]
            first_content = _measure_content(first)
            last_content = _measure_content(last)
            size_change = abs(last_content[0] - first_content[0]) + abs(last_content[1] - first_content[1])
            place_changed = first["position"] != last["position"]
            harness.check(f"{scene_name}: photo {position} moves between {first_second:.1f} s and {last_second:.1f} s of its time",
                          size_change >= MIN_VISIBLE_MOTION_PX or place_changed, f"size change {size_change:.1f} px, place {first['position']} to {last['position']}")
            if frame.get("fill"):
                cell_width = value["samples"][0]["cells"][position]["cell"][2] - value["samples"][0]["cells"][position]["cell"][0]
                cell_height = value["samples"][0]["cells"][position]["cell"][3] - value["samples"][0]["cells"][position]["cell"][1]
                natural_width, natural_height = first["natural"]
                resting_scale = max(cell_width / natural_width, cell_height / natural_height)
                highest = max(_measure_content(photo)[2] for _, photo in photo_list)
                harness.check(f"{scene_name}: cropped photo {position} is drawn at most {MAX_SOURCE_MAGNIFICATION} output pixels to a source pixel, or as it rests",
                              highest <= max(MAX_SOURCE_MAGNIFICATION, resting_scale) * 1.01, f"{highest:.2f} against {resting_scale:.2f}")


def test_the_contract_tells_workers_the_photo_is_whole_and_the_other_frames_are_empty():
    # The instruction a worker reads must match the page: a worker told "cropped at its edges" or "the others lie dim" plans for
    # the page's old look.
    contract_text = (config.WEB_TEMPLATES_DIR / "film_reel.contract.json").read_text(encoding="utf-8")
    contract = json.loads(contract_text)
    harness.check("the contract no longer says a photo is cropped at its edges", "cropped at its edges" not in contract_text)
    harness.check("the contract no longer says the other frames lie dim", "lie dim" not in contract_text)
    harness.check("the contract says every other frame is an empty cell", "empty" in contract["use_for"], contract["use_for"])
    harness.check("the contract says a photo is shown whole", "shown whole" in contract["data_schema"]["properties"]["frames"]["items"]["properties"]["src"]["description"])
