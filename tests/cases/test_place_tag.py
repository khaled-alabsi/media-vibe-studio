"""The place tools' shared tag (`renderer_web/kit/place_tag_kit.js`): every year, date and name tag of `footage_mix` (a `text`),
`spotlight_photo` (a `label` with `place` `top_left`), `place_dive` (the place's name) and `screen_recording` (a `text` with
`place` `top_left`) has one look and stands in the top
left corner. In a tall frame its left and top edges are 120 px from the frame's left and top, the corner with a small equal
margin (constitution rule 8 lets it stand above row 240), and it is as tall in all three tools. The unit cases read the contracts and the
pages; the page cases open a browser, so the unit run stops them as integration cases: `--integration` runs them."""

import json
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import web_template_contract_service

KIT_FILE = config.WEB_TEMPLATES_DIR.parent / "kit" / "place_tag_kit.js"
TOOL_LIST = ["footage_mix", "spotlight_photo", "place_dive"]
TAG_LEFT_PX = 120                       # the Short's safe frame: 120 px from each side
TAG_TOP_PX = 120                        # and as far from the top: the owner wants it in the corner with a small margin
EDGE_TOLERANCE_PX = 2
STYLE_TAG = {"look": "line", "left": 120, "top": 90}  # the who-is-place style's tag setting (agent-context/styles/who-is-place.md)
ALL_TAG_TOOLS = TOOL_LIST + ["screen_recording"]   # every tool whose contract carries the shared `tag` setting
TAG_HEIGHT_PX = 56 * 1.15 + 12 + 14     # the kit's 56 px words at 1.15 line height, and its plate's padding above and below
HEIGHT_TOLERANCE_PX = 1
SECONDS_PER_ANIMATION = 3.0
SCAN_STEP_SECONDS = 0.1
# the first moment a tag stands whole: seek on from the tag's animation until one shows fully, then read its box on the screen
READ_SCRIPT = """
  for (let time = %(from)s; time < %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const shown = [...document.querySelectorAll(".place-tag")]
      .filter((element) => element.style.display !== "none" && Number(element.style.opacity) >= 0.999
                           && ["", "1"].includes(element.style.getPropertyValue("--place-tag-drawn"))
                           && (element.style.transform === "" || element.style.transform === "translateY(0px)"));
    if (shown.length) {
      const box = shown[0].getBoundingClientRect();
      const line = getComputedStyle(shown[0], "::after");
      const glow = getComputedStyle(shown[0], "::before");
      return {time, text: shown[0].textContent, shownText: shown[0].innerText, left: box.left, top: box.top, width: box.width, height: box.height,
              fontPx: parseFloat(getComputedStyle(shown[0]).fontSize), count: shown.length, look: shown[0].dataset.look,
              classes: shown[0].className, color: getComputedStyle(shown[0]).color,
              background: getComputedStyle(shown[0]).backgroundColor, lineWidth: parseFloat(line.width) || 0,
              textTransform: getComputedStyle(shown[0]).textTransform, glowImage: glow.backgroundImage,
              direction: getComputedStyle(shown[0]).direction,
              face: getComputedStyle(shown[0]).fontFamily, isFaceLoaded: document.fonts.check(`56px "Limelight"`),
              backgroundImage: getComputedStyle(shown[0]).backgroundImage, beforeContent: glow.content, afterContent: line.content,
              glowWidth: parseFloat(glow.width) || 0, clipPath: shown[0].style.clipPath};
    }
  }
  return null;
"""


@lru_cache(maxsize=None)
def _write_pictures() -> Path:
    """Give me a folder holding a tall photo and a picture from space, each a plain colour of its own size."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1600, 2880), color=(120, 90, 160)).save(folder / "photo.png")
    Image.new(mode="RGB", size=(2700, 4800), color=(40, 70, 100)).save(folder / "region.png")

    return folder


def _build_scene(tool: str,
                 tag_setting: dict | None = None,
                 tag_words: str | None = None) -> tuple[dict, list[list[dict]], int]:
    """Give me a tall scene of `tool` that shows one tag, with the scene's `tag` setting and the tag's words when they are
    given: its data, its animations' events, and the number of the animation the tag comes in at."""

    data, event_list, tag_animation = _build_plain_scene(tool=tool)
    if tag_setting is not None:
        data["tag"] = tag_setting
    if tag_words is not None and tool == "spotlight_photo":
        data["spots"][0]["note"] = tag_words
    elif tag_words is not None and tool == "place_dive":
        data["name"] = tag_words
    elif tag_words is not None:
        data["texts"][0]["text"] = tag_words
    return data, event_list, tag_animation


def _build_plain_scene(tool: str) -> tuple[dict, list[list[dict]], int]:
    if tool == "footage_mix":
        data = {"footage": [{"id": "clip-a", "kind": "clip", "src": "sample:footage-clip.mp4", "clip_start": 0}],
                "texts": [{"id": "year", "text": "1600 BC"}]}
        return data, [[{"action": "show", "targets": ["clip-a"]}, {"action": "text", "targets": ["year"], "at": 0.2}]], 1
    if tool == "screen_recording":
        data = {"src": "sample:screen-recording.mp4", "texts": [{"id": "year", "text": "1600 BC", "place": "top_left"}]}
        return data, [[{"action": "play", "targets": []}, {"action": "text", "targets": ["year"], "at": 0.2}]], 1
    if tool == "spotlight_photo":
        data = {"src": "resource:photo.png", "spots": [{"id": "oia", "x": 0.3, "y": 0.3, "w": 0.3, "h": 0.15, "note": "Oia, 1956"}]}
        return data, [[{"action": "light_up", "targets": []}], [{"action": "label", "targets": ["oia"], "place": "top_left"}]], 2
    data = {"name": "Santorini", "country": "Greece", "lat": 36.4, "lon": 25.43,
            "pictures": [{"id": "region", "src": "resource:region.png", "width_km": 150}]}
    event_list = [[{"action": "country", "targets": []}], [{"action": "map", "targets": []}],
                  [{"action": "zoom", "targets": ["region"]}], [{"action": "name", "targets": []}]]
    return data, event_list, 4


def _read_tag(tool: str,
              tag_setting: dict | None = None,
              tag_words: str | None = None) -> dict | None:
    """Open a tall scene of `tool` and give me the first tag that stands whole: its box on the screen, its words and their size."""

    data, event_list, tag_animation = _build_scene(tool=tool, tag_setting=tag_setting, tag_words=tag_words)
    animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                      for number in range(1, len(event_list) + 1)]
    spec = {"template": tool, "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(event_list, start=1)]}
    plan = ScenePlanRequest(template=tool, cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures())
    duration = SECONDS_PER_ANIMATION * len(event_list)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-tag", "duration": duration, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check(f"{tool}: the tag scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    if timeline is None:
        return None
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    script = READ_SCRIPT % {"from": SECONDS_PER_ANIMATION * (tag_animation - 1), "end": duration, "step": SCAN_STEP_SECONDS}
    (value,) = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                  "expression": f"async () => {{{script}}}"}])

    return value


def _check_tag_corner(tool: str) -> None:
    tag = _read_tag(tool=tool)
    harness.check(f"{tool}: a tag stands whole on the screen", bool(tag), str(tag))
    if not tag:
        return
    harness.check(f"{tool}: the tag's left edge is {TAG_LEFT_PX} px from the frame's left", abs(tag["left"] - TAG_LEFT_PX) <= EDGE_TOLERANCE_PX,
                  f"{tag['left']:.1f}")
    harness.check(f"{tool}: the tag's top edge is {TAG_TOP_PX} px from the frame's top", abs(tag["top"] - TAG_TOP_PX) <= EDGE_TOLERANCE_PX,
                  f"{tag['top']:.1f}")
    harness.check(f"{tool}: the tag is {TAG_HEIGHT_PX:.1f} px tall, as in the other place tools", abs(tag["height"] - TAG_HEIGHT_PX) <= HEIGHT_TOLERANCE_PX,
                  f"{tag['height']:.1f}")
    harness.check(f"{tool}: the tag's words are at least 34 px", tag["fontPx"] >= 34, f"{tag['fontPx']}")
    harness.check(f"{tool}: with no tag setting the tag is the dark plate", tag["look"] == "plate" and tag["background"] != "rgba(0, 0, 0, 0)",
                  f"{tag['look']} {tag['background']}")


def _check_style_tag(tool: str) -> None:
    # Defect: the tag's place was fixed in the kit, so a style could not set it, and it had one look. Fix: a scene's `tag`
    # setting picks the look and the tall frame's corner, the same in every place tool.
    tag = _read_tag(tool=tool, tag_setting=STYLE_TAG)
    harness.check(f"{tool}: a tag with the style's setting stands whole on the screen", bool(tag), str(tag))
    if not tag:
        return
    harness.check(f"{tool}: the tag stands where the setting says, {STYLE_TAG['left']} from the left and {STYLE_TAG['top']} from the top",
                  abs(tag["left"] - STYLE_TAG["left"]) <= EDGE_TOLERANCE_PX and abs(tag["top"] - STYLE_TAG["top"]) <= EDGE_TOLERANCE_PX,
                  f"{tag['left']:.1f}, {tag['top']:.1f}")
    harness.check(f"{tool}: the line look has no plate, capital words and its accent line drawn under the whole tag",
                  tag["look"] == "line" and tag["background"] == "rgba(0, 0, 0, 0)" and tag["textTransform"] == "uppercase"
                  and tag["lineWidth"] >= tag["width"] - EDGE_TOLERANCE_PX,
                  f"{tag['look']} {tag['background']} {tag['textTransform']} line {tag['lineWidth']:.1f} of {tag['width']:.1f}")
    # Defect: the line look's white year was hard to read over a white sky. Fix: a soft dark glow lies behind the words,
    # wider than they are.
    harness.check(f"{tool}: the line look lays a soft dark glow wider than its words behind them",
                  tag["glowImage"].startswith("radial-gradient") and tag["glowWidth"] > tag["width"],
                  f"{tag['glowImage'][:60]} {tag['glowWidth']:.1f} of {tag['width']:.1f}")
    # Defect: the wipe's clip stayed on the whole tag and cut its glow into a hard-edged dark box. Fix: once the tag is
    # whole nothing is clipped.
    harness.check(f"{tool}: a whole line tag is not clipped, so its glow keeps soft edges", tag["clipPath"] in ("", "none"), tag["clipPath"])


def _check_sign_tag(tool: str) -> None:
    # Defect: a name over a full screen photo of a night train video stood beside a yellow bar, which the actor style forbids for
    # words over a picture, and looked like another video than the train's signs. Fix: the look `sign` draws the tag as the
    # train's enamel station sign, with no bar and no line.
    tag = _read_tag(tool=tool, tag_setting={"look": "sign"}, tag_words="Denise Crosby")
    harness.check(f"{tool}: a sign tag stands whole on the screen", bool(tag), str(tag))
    if not tag:
        return
    harness.check(f"{tool}: the sign has the enamel's blue ground and the sign's letters, loaded before it is shown",
                  tag["look"] == "sign" and "linear-gradient" in tag["backgroundImage"] and "Limelight" in tag["face"] and tag["isFaceLoaded"],
                  f"{tag['look']} {tag['face']} loaded {tag['isFaceLoaded']} {tag['backgroundImage'][:80]}")
    harness.check(f"{tool}: the sign has no accent bar beside it and no line under it", tag["beforeContent"] == "none" and tag["afterContent"] == "none",
                  f"before {tag['beforeContent']}, after {tag['afterContent']}")
    harness.check(f"{tool}: the sign stands in the tag's corner", abs(tag["left"] - TAG_LEFT_PX) <= EDGE_TOLERANCE_PX
                  and abs(tag["top"] - TAG_TOP_PX) <= EDGE_TOLERANCE_PX, f"{tag['left']:.1f}, {tag['top']:.1f}")


PLACE_TAG_SCAN = """
  for (let time = %(from)s; time < %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const shown = [...document.querySelectorAll(".pd-tag")]
      .filter((element) => element.textContent && element.style.display !== "none" && Number(element.style.opacity) >= 0.999);
    if (shown.length) {
      const box = shown[0].getBoundingClientRect();
      const style = getComputedStyle(shown[0]);
      return {time, text: shown[0].textContent, left: box.left, top: box.top, width: box.width, height: box.height,
              fontPx: parseFloat(style.fontSize), classes: shown[0].className, color: style.color,
              background: style.backgroundColor, borderRadius: style.borderRadius,
              beforeContent: getComputedStyle(shown[0], "::before").content, boxShadow: style.boxShadow};
    }
  }
  return null;
"""


def _read_place_dive_tag(window_seconds: tuple[float, float], city: dict | None) -> dict | None:
    """Open a tall place_dive scene with a country and (when given) a city, and give me the first of the template's own
    tags (the country's or the city's) that stands whole between these seconds: its words, its classes and its box."""

    data, _, _ = _build_plain_scene(tool="place_dive")
    data["tag"] = {"look": "bare"}
    event_list = [[{"action": "country", "targets": []}]]
    if city:
        data["city"] = city
        event_list.append([{"action": "city", "targets": []}])
    event_list += [[{"action": "map", "targets": []}], [{"action": "zoom", "targets": ["region"]}], [{"action": "name", "targets": []}]]
    animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                      for number in range(1, len(event_list) + 1)]
    spec = {"template": "place_dive", "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(event_list, start=1)]}
    plan = ScenePlanRequest(template="place_dive", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures())
    duration = SECONDS_PER_ANIMATION * len(event_list)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-bare", "duration": duration, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the place_dive scene with a bare tag setting compiles", report.ok,
                  str([finding.as_dict() for finding in report.findings]))
    if timeline is None:
        return None
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    script = PLACE_TAG_SCAN % {"from": window_seconds[0], "end": window_seconds[1], "step": SCAN_STEP_SECONDS}
    (value,) = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                  "expression": f"async () => {{{script}}}"}])
    return value


def test_a_place_dive_country_and_city_tag_bare_stands_with_no_pill_defect():
    # Defect: fire version 5 showed "England" in a white pill, since place_dive draws its country's and city's tags in the
    # template's own `pd-tag` pill whatever the scene's tag look says. Fix: a `bare` look gives those tags no plate, large
    # white letters and a soft shadow, the same words as the place's name.
    country_tag = _read_place_dive_tag(window_seconds=(2.4, 2.95), city=None)
    harness.check("the country's tag stands whole", bool(country_tag) and country_tag["text"] == "Greece", str(country_tag))
    if country_tag:
        harness.check("the country's bare tag wears the bare class, has no plate behind it and its dark letters are gone",
                      "pd-tag-bare" in country_tag["classes"] and country_tag["background"] == "rgba(0, 0, 0, 0)"
                      and country_tag["beforeContent"] == "none" and country_tag["color"] == "rgb(255, 255, 255)"
                      and country_tag["borderRadius"] == "0px" and country_tag["boxShadow"] == "none",
                      f"{country_tag['classes']} {country_tag['background']} {country_tag['beforeContent']} {country_tag['color']} {country_tag['borderRadius']} {country_tag['boxShadow']}")
        harness.check("the country's bare tag keeps the name's letter size, at least 60 px", country_tag["fontPx"] >= 60,
                      str(country_tag["fontPx"]))
    city_tag = _read_place_dive_tag(window_seconds=(4.1, 5.9), city={"name": "Athens", "lat": 37.98, "lon": 23.73})
    harness.check("the city's tag stands whole", bool(city_tag) and city_tag["text"] == "Athens", str(city_tag))
    if city_tag:
        harness.check("the city's bare tag wears the bare class with no plate and white letters",
                      "pd-tag-bare" in city_tag["classes"] and city_tag["background"] == "rgba(0, 0, 0, 0)"
                      and city_tag["beforeContent"] == "none" and city_tag["color"] == "rgb(255, 255, 255)"
                      and city_tag["borderRadius"] == "0px" and city_tag["boxShadow"] == "none",
                      f"{city_tag['classes']} {city_tag['background']} {city_tag['beforeContent']} {city_tag['color']} {city_tag['borderRadius']} {city_tag['boxShadow']}")


# ---- the contracts and the pages (unit cases) ----------------------------------------------------------------------------

def test_footage_mix_words_stand_top_left_unless_their_place_says_otherwise():
    contract = web_template_contract_service.load_web_template_contracts()["footage_mix"]
    place = contract.data_schema["properties"]["texts"]["items"]["properties"]["place"]
    harness.check("a text's place is top_left by default, and bottom and top still work",
                  place["default"] == "top_left" and place["enum"] == ["top_left", "bottom", "top"], json.dumps(place))
    page_text = (config.WEB_TEMPLATES_DIR / "footage_mix.html").read_text(encoding="utf-8")
    harness.check("the page treats a text with no place as top_left", 'entry.text.place ?? "top_left"' in page_text, "")


def test_a_spotlight_label_can_stand_top_left_and_keeps_its_band_by_default():
    contract = web_template_contract_service.load_web_template_contracts()["spotlight_photo"]
    place = contract.actions["label"]["event_fields"]["place"]
    harness.check("a label's place is beside by default, or top_left", place["default"] == "beside" and place["enum"] == ["beside", "top_left"],
                  json.dumps(place))
    page_text = (config.WEB_TEMPLATES_DIR / "spotlight_photo.html").read_text(encoding="utf-8")
    harness.check("the page treats a label with no place as beside", 'entry.event.place ?? "beside"' in page_text, "")
    harness.check("a scene's label event takes the place top_left",
                  VisualSpec.model_validate({"template": "spotlight_photo", "header": "", "web_data": {},
                                             "animations": [{"animation": 1, "events": [{"action": "label", "targets": ["oia"], "place": "top_left"}]}]})
                  .animations[0].events[0].place == "top_left", "")


SHOWN_SCRIPT = """
  const shownList = [];
  for (const time of %(times)s) {
    await window.D2V.seek(time);
    const shown = [...document.querySelectorAll(".place-tag")]
      .filter((element) => element.style.display !== "none" && Number(element.style.opacity) >= 0.999);
    shownList.push(shown.map((element) => element.textContent).join("|"));
  }
  return shownList;
"""


def _read_spotlight_tags_at(event_list: list[list[dict]], time_list: list[float]) -> list[str] | None:
    """Open a tall spotlight scene with two spots and these animations' events, and give me the words of the tags that stand
    whole at each of these seconds ("" when none does)."""

    data = {"src": "resource:photo.png", "spots": [{"id": "oia", "x": 0.3, "y": 0.3, "w": 0.3, "h": 0.15, "note": "1956"},
                                                   {"id": "fira", "x": 0.4, "y": 0.7, "w": 0.3, "h": 0.15}]}
    animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                      for number in range(1, len(event_list) + 1)]
    spec = {"template": "spotlight_photo", "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(event_list, start=1)]}
    plan = ScenePlanRequest(template="spotlight_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-tags", "duration": SECONDS_PER_ANIMATION * len(event_list),
                                                                  "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the spotlight scene with a year tag compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    if timeline is None:
        return None
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    script = SHOWN_SCRIPT % {"times": json.dumps(time_list)}
    (value,) = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                  "expression": f"async () => {{{script}}}"}])

    return value


def test_a_spotlight_year_tag_stays_with_its_photo_through_the_camera_s_moves_defect():
    # Defect: a year tag top left left at the camera's next move, while its picture stayed on screen 9 s longer (a place
    # Short's "1986" over a night drawing). Fix: a top-left tag belongs to its photo, and stays until the photo is crossed
    # over or the next label comes; a card beside its spot still leaves with the camera.
    event_list = [[{"action": "label", "targets": ["oia"], "place": "top_left"}],
                  [{"action": "focus", "targets": ["fira"]}],
                  [{"action": "wide", "targets": []}]]
    shown_list = _read_spotlight_tags_at(event_list=event_list, time_list=[2.5, 5.5, 8.5])
    harness.check("the year tag stands at its label, after a focus on another spot, and after a wide move",
                  shown_list == ["1956", "1956", "1956"], str(shown_list))
    event_list = [[{"action": "label", "targets": ["oia"], "place": "top_left"}],
                  [{"action": "label", "targets": ["fira"], "place": "top_left"}]]
    harness.check("the next label still takes the corner over", (_read_spotlight_tags_at(event_list=event_list, time_list=[5.5]) or [""])[0] == "fira",
                  "")


def test_the_three_place_tools_draw_their_tag_with_the_one_shared_kit():
    kit_text = KIT_FILE.read_text(encoding="utf-8")
    # Defect: the tag stood 240 px down, and the owner read it as not in the top left corner. Fix: 120 px from the top.
    harness.check("the kit puts a tall frame's tag at 120 px from the left and 120 px from the top, in the corner",
                  "TALL_LEFT_PX = 120" in kit_text and "TALL_TOP_PX = 120" in kit_text, "")
    for tool in TOOL_LIST:
        page_text = (config.WEB_TEMPLATES_DIR / f"{tool}.html").read_text(encoding="utf-8")
        harness.check(f"{tool} loads the shared tag kit and makes its tag with it",
                      '<script src="../kit/place_tag_kit.js"></script>' in page_text and "PlaceTagKit.makeTag(" in page_text
                      and "PlaceTagKit.drawTag(" in page_text, tool)


def test_screen_recording_words_at_the_top_left_are_the_shared_tag_and_its_other_places_keep_their_look():
    page_text = (config.WEB_TEMPLATES_DIR / "screen_recording.html").read_text(encoding="utf-8")
    harness.check("screen_recording loads the shared tag kit", '<script src="../kit/place_tag_kit.js"></script>' in page_text, "")
    harness.check("its top_left words are made by the kit and come in with the kit's entrance",
                  '(textData.place ?? "bottom") === "top_left"' in page_text and "PlaceTagKit.makeTag(" in page_text
                  and "PlaceTagKit.IN_SECONDS" in page_text, "")
    harness.check("its other places keep their own plate", 'element.className = look === "plate" ? "rec-text"' in page_text, "")
    contract = web_template_contract_service.load_web_template_contracts()["screen_recording"]
    place = contract.data_schema["properties"]["texts"]["items"]["properties"]["place"]
    harness.check("a text's place still defaults to bottom and offers top_left",
                  place["default"] == "bottom" and "top_left" in place["enum"], json.dumps(place)[:300])


def test_every_place_tool_takes_the_same_tag_setting_with_the_kit_s_looks_and_corner():
    kit_text = KIT_FILE.read_text(encoding="utf-8")
    kit_look_list = json.loads(kit_text.split("const LOOKS = ", 1)[1].split(";", 1)[0])
    for tool in ALL_TAG_TOOLS:
        contract = web_template_contract_service.load_web_template_contracts()[tool]
        tag = contract.data_schema["properties"].get("tag", {})
        properties = tag.get("properties", {})
        harness.check(f"{tool}: its `tag` offers the kit's looks, the first as default",
                      properties.get("look", {}).get("enum") == kit_look_list and properties["look"].get("default") == kit_look_list[0],
                      json.dumps(tag)[:300])
        harness.check(f"{tool}: its `tag` corner defaults to the kit's 120 and 120",
                      properties.get("left", {}).get("default") == TAG_LEFT_PX and properties.get("top", {}).get("default") == TAG_TOP_PX,
                      json.dumps(properties)[:300])
        page_text = (config.WEB_TEMPLATES_DIR / f"{tool}.html").read_text(encoding="utf-8")
        harness.check(f"{tool}: the page hands the scene's `tag` to the kit", "setting: data.tag" in page_text, tool)


def test_a_tag_look_the_kit_does_not_draw_is_refused_and_a_known_one_compiles():
    for look, should_compile in (("boxed", False), ("line", True)):
        data, event_list, _ = _build_scene(tool="spotlight_photo", tag_setting={"look": look, "left": 120, "top": 90})
        spec = {"template": "spotlight_photo", "header": "", "web_data": data,
                "animations": [{"animation": number, "events": events} for number, events in enumerate(event_list, start=1)]}
        animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                          for number in range(1, len(event_list) + 1)]
        plan = ScenePlanRequest(template="spotlight_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures())
        _, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                              {"slug": "s01-tag", "duration": SECONDS_PER_ANIMATION * len(event_list),
                                                               "animations": animation_list}, page_probe.TALL, 15, plan)
        harness.check(f"a tag look `{look}` {'compiles' if should_compile else 'is refused'}", report.ok == should_compile,
                      str([finding.as_dict() for finding in report.findings])[:300])


# ---- the tag on the page (integration cases) -----------------------------------------------------------------------------

def test_a_decade_in_the_line_look_keeps_its_small_s_as_spoken_defect():
    # Defect: the line look set every letter in capitals, so a place Short's tag read "1960S" where the voice says "nineteen
    # sixties" (constitution rule 12: a number on screen is written as spoken). Fix: the s after a year's digits stays small,
    # and every other letter is still a capital.
    for tool in TOOL_LIST:
        tag = _read_tag(tool=tool, tag_setting=STYLE_TAG, tag_words="the 1960s")
        harness.check(f"{tool}: the decade tag reads THE 1960s on the screen", bool(tag) and tag["shownText"] == "THE 1960s",
                      str(tag and tag["shownText"]))


def test_a_tag_that_starts_with_arabic_reads_right_to_left_defect():
    # Defect: an Arabic video's tag "663 مليون دولار" was drawn left to right, so its number stood at the left end and the words
    # read as "million dollars 663". Fix: the kit gives each tag `dir="auto"`, so words that start with Arabic run right to left.
    arabic_tag = _read_tag(tool="spotlight_photo", tag_setting=STYLE_TAG, tag_words="663 مليون دولار")
    english_tag = _read_tag(tool="spotlight_photo", tag_setting=STYLE_TAG, tag_words="the 1960s")
    harness.check("the Arabic tag runs right to left", bool(arabic_tag) and arabic_tag["direction"] == "rtl",
                  str(arabic_tag and arabic_tag["direction"]))
    harness.check("the English tag still runs left to right", bool(english_tag) and english_tag["direction"] == "ltr",
                  str(english_tag and english_tag["direction"]))


def test_a_footage_mix_tag_takes_the_style_s_look_and_corner():
    _check_style_tag(tool="footage_mix")


def test_a_spotlight_photo_tag_takes_the_style_s_look_and_corner():
    _check_style_tag(tool="spotlight_photo")


def test_a_place_dive_name_tag_takes_the_style_s_look_and_corner():
    _check_style_tag(tool="place_dive")


def test_a_screen_recording_tag_takes_the_style_s_look_and_corner():
    _check_style_tag(tool="screen_recording")


def test_a_name_over_a_photo_can_be_the_train_s_enamel_sign_with_no_yellow_bar_defect():
    for tool in ALL_TAG_TOOLS:
        _check_sign_tag(tool=tool)


def test_a_footage_mix_tag_stands_top_left_in_a_tall_frame():
    _check_tag_corner(tool="footage_mix")


def test_a_spotlight_photo_tag_stands_top_left_in_a_tall_frame():
    _check_tag_corner(tool="spotlight_photo")


def test_a_place_dive_name_tag_stands_top_left_in_a_tall_frame():
    _check_tag_corner(tool="place_dive")


def test_a_screen_recording_top_left_tag_stands_top_left_in_a_tall_frame():
    _check_tag_corner(tool="screen_recording")
