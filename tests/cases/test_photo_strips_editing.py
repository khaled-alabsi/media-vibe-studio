"""The tools that show one photo after another (`role_run`, `sketch_strip`, `footage_mix`, `film_reel`), as the person who edits them
sees them: a small or tall photo is drawn whole, each photo has a second of its own, and words never lie on other words."""

import copy
import json
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

import config

TEMPLATES = config.WEB_TEMPLATES_DIR
FACE_PHOTO = config.PLAYBOOK_ROOT / "assets" / "samples" / "example-group.jpg"      # 1600 x 1000, one face the program finds, from 144 to 292 px down
READ_MOMENTS = "return window.D2V.listFieldMoments();"
READ_TAGS = """return [...document.querySelectorAll(".place-tag")].filter((one) => getComputedStyle(one).display !== "none" && Number(getComputedStyle(one).opacity) > 0.01)
  .map((one) => { const box = one.getBoundingClientRect(); return {words: one.textContent, top: box.top, bottom: box.bottom}; });"""


@lru_cache(maxsize=None)
def _cut_photo(name: str, box: tuple[int, int, int, int], size: tuple[int, int]) -> str:
    """Give me the path of a photo of its own made of the part `box` of the sample with a face, drawn at `size`."""

    path = Path(tempfile.mkdtemp()) / f"{name}.png"
    Image.open(FACE_PHOTO).crop(box).resize(size).save(path)

    return str(path)


def _read_example(tool: str) -> tuple[dict, list[tuple[int, dict]]]:
    """Give me a copy of the tool's example content and its events as (animation, event) pairs."""

    example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]

    return copy.deepcopy(example["data"]), [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]


def test_a_small_portrait_in_a_wide_role_run_stands_whole_in_a_paper_frame_defect():
    # Defect: a portrait photo in a wide video stopped the whole scene, since it was too small to fill the frame.
    # Fix: such a photo stands whole on a paper frame, as in the other photo tools, and a note says so.
    data, events = _read_example("role_run")
    data["frames"][-1]["src"] = _cut_photo("portrait", (600, 200, 1000, 760), (500, 700))
    script = "return {parts: window.roleRunState.part, notes: window.D2V.listNotes()};"
    [found] = probe([make_case("role_run", data, events, script, resolution=WIDE)])
    part = found["parts"]
    harness.check("the portrait stands whole, in its own shape", part["isPrint"] and abs(part["width"] / part["height"] - 5 / 7) < 0.01, str(part))
    harness.check("it stays inside the frame", part["top"] >= 0 and part["top"] + part["height"] <= WIDE[1], str(part))
    harness.check("a note says why it is not larger", any("500 x 700" in note for note in found["notes"]), str(found["notes"]))


def test_each_picture_of_a_run_has_a_second_of_its_own_defect():
    # Defect: only the last picture of the run and the sketch the strip stops on were ever seen while editing.
    # Fix: the page names the second each picture stands alone in the frame, and the second each sketch passes the middle.
    data, events = _read_example("role_run")
    strip_data, strip_events = _read_example("sketch_strip")
    [run_moments, strip_moments] = probe([make_case("role_run", data, events, READ_MOMENTS), make_case("sketch_strip", strip_data, strip_events, READ_MOMENTS)])
    harness.check("every picture has a moment", [one["field"] for one in run_moments] == ["frames.0", "frames.1", "frames.2"], str(run_moments))
    harness.check("they come one after the other", run_moments[0]["time"] < run_moments[1]["time"] < run_moments[2]["time"], str(run_moments))
    field_list = sorted(one["field"] for one in strip_moments)
    harness.check("every sketch has one, each once", field_list == ["sketches.0", "sketches.1", "sketches.2", "sketches.3"], str(strip_moments))

    # at its second a picture is the one drawn, and a sketch stands in the middle of the strip
    read_middle = "return document.elementsFromPoint(%d, %d).map((one) => one.getAttribute('data-field')).find(Boolean) || '';"
    cases = [make_case("role_run", data, events, "return `frames.${window.roleRunState.number}`;", time=one["time"]) for one in run_moments]
    cases += [make_case("sketch_strip", strip_data, strip_events, read_middle % (WIDE[0] / 2, WIDE[1] * 0.47), time=one["time"]) for one in strip_moments]
    for moment, shown in zip(run_moments + strip_moments, probe(cases)):
        harness.check(f"{moment['field']} is on the picture at its second", shown == moment["field"], f"{shown} at {moment['time']}")


def test_a_tall_sketch_keeps_its_face_and_its_neighbours_are_seen_in_a_wide_frame_defect():
    # Defect: a tall sketch was cut to its middle, through the head, with no way to move it, and in a wide video the strip's frame was
    # larger than the picture, so no other sketch was seen. Fix: the face found on it stays whole, `focus_x` and `focus_y` move the crop,
    # and a wide video's film frame is lower than the picture.
    tall = _cut_photo("tall", (400, 0, 1000, 1000), (600, 1000))                     # the face starts at 143 of 1000 px; the middle square starts at 200
    data, events = _read_example("sketch_strip")
    for sketch in data["sketches"]:
        sketch["src"] = tall
    read = """const image = [...document.querySelectorAll("#strip img")].find((one) => { const box = one.getBoundingClientRect(); return box.top < innerHeight * 0.47 && box.bottom > innerHeight * 0.47; });
      const box = image.getBoundingClientRect(); const place = getComputedStyle(image).objectPosition.split(" ")[1];
      const imageHeight = box.width * image.naturalHeight / image.naturalWidth;
      const top = place.endsWith("%") ? (box.height - imageHeight) * parseFloat(place) / 100 : parseFloat(place);
      const shown = [...document.querySelectorAll("#strip img")].filter((one) => one.getBoundingClientRect().bottom > 60 && one.getBoundingClientRect().top < innerHeight - 60).length;
      return {side: box.height, top: top / imageHeight, shown};"""
    low = copy.deepcopy(data)
    for sketch in low["sketches"]:
        sketch["src"] = str(config.PLAYBOOK_ROOT / "assets" / "samples" / "example-later-tall.jpg")
        sketch["focus_y"] = 0
    [wide, tall_frame, moved] = probe([make_case("sketch_strip", data, events, read, resolution=WIDE), make_case("sketch_strip", data, events, read, resolution=TALL),
                                       make_case("sketch_strip", low, events, read, resolution=WIDE)])
    for name, found in (("wide", wide), ("tall", tall_frame)):
        harness.check(f"{name}: the crop starts above the face", -found["top"] <= 143 / 1000, str(found))
    harness.check("wide: the sketches above and below are seen too", wide["shown"] == 3 and wide["side"] < WIDE[1] * 0.7, str(wide))
    harness.check("a focus at the top shows the sketch from its top", abs(moved["top"]) < 0.005, str(moved))


def test_later_words_over_the_footage_take_the_place_of_the_earlier_ones_defect():
    # Defect: a second line of words came in on top of the first one. Fix: at one place the later words take over; words of one moment stand under each other.
    data = _read_example("footage_mix")[0]
    data["texts"] = [{"id": "a", "text": "First words"}, {"id": "b", "text": "Second words"}, {"id": "c", "text": "Third words"}, {"id": "low", "text": "Low words", "place": "bottom"}]
    show = (1, {"action": "show", "targets": ["region"]})
    one_by_one = [show, (1, {"action": "text", "targets": ["a", "low"]}), (2, {"action": "text", "targets": ["b"]})]
    together = [show, (1, {"action": "text", "targets": ["a", "b", "c"]})]
    [early, late, stacked, stacked_tall] = probe([make_case("footage_mix", data, one_by_one, READ_TAGS, time=2.5), make_case("footage_mix", data, one_by_one, READ_TAGS, time=5.5),
                                                  make_case("footage_mix", data, together, READ_TAGS), make_case("footage_mix", data, together, READ_TAGS, resolution=TALL)])
    harness.check("the first words are there until the second come", sorted(one["words"] for one in early) == ["First words", "Low words"], str(early))
    harness.check("then the second stand in their place, and the low ones stay", sorted(one["words"] for one in late) == ["Low words", "Second words"], str(late))
    for found in (stacked, stacked_tall):
        ordered = sorted(found, key=lambda one: one["top"])
        harness.check("words of one moment stand under each other", [one["words"] for one in ordered] == ["First words", "Second words", "Third words"]
                      and all(upper["bottom"] <= lower["top"] for upper, lower in zip(ordered, ordered[1:])), str(found))


def test_a_long_caption_of_the_reel_stands_on_two_lines_inside_its_frame_defect():
    # Defect: the caption's box stopped at 26 letters, in the middle of a word. Fix: it takes 40, on two lines where one is too short, and a quotation stands above both.
    data, events = _read_example("film_reel")
    data["frames"][1]["caption"] = "His first leading role in a London film"
    events = [*events[:4], (3, {"action": "quote", "targets": ["star"], "text": "I never looked back"})]
    read = """const caption = [...document.querySelectorAll(".fr-caption")].find((one) => one.textContent.startsWith("His first")); const box = caption.getBoundingClientRect();
      const frame = caption.parentElement.getBoundingClientRect(); const quote = document.querySelector(".fr-quote"); const range = document.createRange(); range.selectNodeContents(quote);
      return {left: box.left - frame.left, right: frame.right - box.right, height: box.height, top: box.top, quoteBottom: range.getBoundingClientRect().bottom};"""
    for name, found in zip(("wide", "tall"), probe([make_case("film_reel", data, events, read, resolution=WIDE), make_case("film_reel", data, events, read, resolution=TALL)])):
        harness.check(f"{name}: the caption stays inside its frame", found["left"] >= 0 and found["right"] >= 0, str(found))
        harness.check(f"{name}: the quotation stands above it", found["quoteBottom"] <= found["top"], str(found))


def test_a_marked_thing_takes_the_click_in_every_tool_defect():
    # Defect: words over the footage carried a mark but let every click through to the photo behind them, so they could not be picked or typed on.
    # Fix: the tag of the place tools takes the click, and so does every marked thing of every tool.
    # A thin pen line may have a wide see-through line of its own for the click, with the same mark.
    script = """const markOf = (one) => `${one.getAttribute("data-field")} ${one.getAttribute("data-field-text") || ""}`;
      const seenList = [...document.querySelectorAll("[data-field]")].filter((one) => one.getBoundingClientRect().width > 0);
      const taken = new Set(seenList.filter((one) => getComputedStyle(one).pointerEvents !== "none").map(markOf));
      return seenList.filter((one) => !taken.has(markOf(one))).map((one) => `${markOf(one)} (${one.tagName} ${one.getAttribute("class") || one.id})`);"""
    tool_list, cases = [], []
    for path in sorted(TEMPLATES.glob("*.contract.json")):
        tool = path.name.removesuffix(".contract.json")
        data, events = _read_example(tool)
        tool_list.append(tool)
        cases.append(make_case(tool, data, [pair for pair in events if pair[0] <= 3], script, resolution=TALL if tool in config.settings.render.tall_only_templates else WIDE))
    for tool, found in zip(tool_list, probe(cases)):
        harness.check(f"{tool}: every marked thing takes the click", not found, str(found))
