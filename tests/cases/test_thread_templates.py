"""The red-thread look's web templates (`thread_quote`, `thread_cloth`), read off the drawn pages: the words are stitched as they are
spoken and stay inside a phone's picture, the thread keeps off every face, a thing is sewn only while its photo is on the screen, and any
number of photos hangs together. The contract, list and room cases need no page."""

import tempfile
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import photo_face_service
from services import quote_face_service
from services import studio_project_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

THREAD_TOOL_LIST = ["thread_quote", "thread_cloth"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # the subtitles' and buttons' room starts here
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}               # its chin at 0.4 of the photo's height
QUOTE = "Every time I tried to do anything for myself it was a failure and every time I tried to do something for others it was a success."
ARABIC_QUOTE = "كُنْتُ فِي الخَامِسَةِ أَكْثَرَ ثِقَةً بِنَفْسِي مِمَّا أَنَا عَلَيْهِ اليَوْم. يَبْدُو أَنَّ التَّجْرِبَةَ هِيَ الَّتِي تُعَلِّمُنَا الخَوْفَ."
READ_QUOTE = ("return {state: window.threadQuoteState, boxes: [...document.querySelectorAll('#words > div')].filter((one) => getComputedStyle(one).visibility === 'visible')"
              ".map((one) => one.getBoundingClientRect()).map(({left, right, top, bottom}) => ({left, right, top, bottom}))};")
READ_CLOTH = "return {state: window.threadClothState, shown: D2V.listShownTexts()};"


@lru_cache(maxsize=None)
def _write_photo(shade: int = 90) -> str:
    """Give me the path of a plain tall picture."""

    path = Path(tempfile.mkdtemp()) / f"photo-{shade}.png"
    Image.new(mode="RGB", size=(1080, 1920), color=(shade, shade, shade)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], script: str, time: float = page_probe.LATE, face: dict | None = FACE) -> dict:
    """Give me a probe case of the tall frame, the same face on each of its photos."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    source_list = [data["src"]] if "src" in data else [photo["src"] for photo in data["photos"]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [face]} for source in dict.fromkeys(source_list)] if face else []

    return case


def _make_cloth(*item_list: dict, photo_count: int = 1) -> dict:
    """Give me a cloth of `photo_count` photos, the items on its first one."""

    photo_list = [{"id": f"photo-{number}", "src": _write_photo()} for number in range(photo_count)]
    if item_list:
        photo_list[0]["items"] = list(item_list)

    return {"photos": photo_list}


def test_each_thread_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in THREAD_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        render = config.settings.render
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
    harness.check("the stitched words get no subtitles over them", "thread_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the stitched words come when they are spoken", "thread_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the stitched words change the picture all the while", "thread_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)


def test_a_long_quotation_under_a_low_chin_is_refused_before_the_voice():
    with tempfile.TemporaryDirectory() as folder:
        Image.new(mode="RGB", size=(1080, 1920)).save(Path(folder) / "portrait.jpg")
        scene = {"id": "s01-words", "template": "thread_quote", "data": {"src": "resource:portrait.jpg", "words": QUOTE}}
        found_dict = {}
        find_faces = photo_face_service.find_photo_faces
        try:
            for name, face in {"high": FACE, "low": {"x": 0.1, "y": 0.2, "w": 0.8, "h": 0.5}}.items():
                photo_face_service.find_photo_faces = lambda photo, face=face: [face]
                found_dict[name] = quote_face_service.list_linen_room_refusals(scene_list=[scene], media_dir=Path(folder), frame_width=1080, frame_height=1920)
        finally:
            photo_face_service.find_photo_faces = find_faces
    harness.check("words with room under the chin pass", found_dict["high"] == [], str(found_dict["high"]))
    harness.check("words with no room are refused, naming the scene and the photo", len(found_dict["low"]) == 1 and "'s01-words'" in found_dict["low"][0]
                  and "'portrait.jpg'" in found_dict["low"][0], str(found_dict["low"]))


def test_the_linen_room_check_measures_with_the_pages_own_numbers():
    page_text = (config.WEB_TEMPLATES_DIR / "thread_quote.html").read_text(encoding="utf-8")
    for name, line in {"LINEN_SIDE_PX": "const SIDE_PX = {};", "LINEN_WORDS_BOTTOM_PX": "const WORDS_BOTTOM_PX = {};", "LINEN_LOWEST_CHIN_PX": "const LOWEST_CHIN_Y = {};",
                       "LINEN_CHIN_GAP_PX": "const LINE_UNDER_CHIN_PX = {};", "LINEN_LEAST_WORDS_PX": "least: {}}};", "LINEN_LINE_STEP": "const LINE_STEP = {};",
                       "LINEN_ARABIC_LINE_STEP": "const ARABIC_LINE_STEP = {};",
                       "LINEN_CAPITAL_SHARE": "const CAPITAL_SHARE = {};"}.items():
        harness.check(f"{name} is the page's", line.format(getattr(quote_face_service, name)) in page_text)


def test_the_words_are_stitched_as_they_are_spoken_inside_a_phones_picture():
    data = {"src": _write_photo(), "words": QUOTE, "torn_word": "failure", "held_word": "success"}
    case_list = [_make_case("thread_quote", data, [(1, _event("sew"))], READ_QUOTE, time=time) for time in (0.05, 4.0, 8.9)]
    [first, middle, last] = page_probe.probe(case_list)
    harness.check("the words come one after the other", first["state"]["shownCount"] == 0 < middle["state"]["shownCount"] < 27 == last["state"]["shownCount"], str(middle["state"])[:200])
    harness.check("the line under the failed word is torn at the end", last["state"]["isTorn"])
    harness.check("no word is stitched on the chin", min(box["top"] for box in last["boxes"]) > last["state"]["chin"], str(last["boxes"][:2]))
    harness.check("every word stands inside a phone's picture, also when the camera is closest",
                  all(box["left"] >= SIDE_MARGIN and box["right"] <= 1080 - SIDE_MARGIN + 25 and box["bottom"] <= LOWEST_LINE + 45 for box in last["boxes"]), str(last["boxes"])[:500])


def test_the_needle_comes_out_of_the_cloth_and_dives_into_it_again_at_every_pull_defect():
    # The defect: the needle slid along the cloth beside the letters, never came out of it and pulled no thread, so nothing looked sewn.
    # The fix: at every pull it comes up at one hole, goes over with its thread and dives into the next one, and that hole is where the next pull begins.
    data = {"src": _write_photo(), "words": QUOTE}
    second_list = [round(2.0 + 0.1 * step, 2) for step in range(24)]
    found_list = page_probe.probe([_make_case("thread_quote", data, [(1, _event("sew"))], READ_QUOTE, time=time) for time in second_list])
    phase_list = [found["state"]["needle"] for found in found_list]
    way_list = [phase for number, phase in enumerate(phase_list) if phase and (number == 0 or phase != phase_list[number - 1])]
    harness.check("the needle rises, goes over and dives, again and again", min(way_list.count(phase) for phase in ("rise", "over", "dive")) >= 3, str(phase_list))
    pose_script = ("const look = (u) => ThreadKit.findNeedlePose([200, 1000], [380, 1000], u, 190); return [0.1, 0.34, 0.5, 0.64, 0.9, 1].map((u) => { const pose = look(u);"
                   " return {phase: pose.phase, shown: pose.to - pose.from, tip: [pose.eye[0] + pose.ux * pose.to, pose.eye[1] + pose.uy * pose.to],"
                   " start: [pose.eye[0] + pose.ux * pose.from, pose.eye[1] + pose.uy * pose.from]}; });")
    [[rising, out, over, diving, under, gone]] = page_probe.probe([_make_case("thread_quote", data, [(1, _event("sew"))], pose_script)])
    harness.check("it comes out of the first hole, tip first", rising["phase"] == "rise" and abs(rising["start"][0] - 200) < 1 and rising["tip"][1] < 1000 and rising["shown"] < 190, str(rising))
    harness.check("it is whole over the cloth between the two holes", out["shown"] == over["shown"] == 190 and over["start"][1] < 1000, str(over))
    harness.check("it dives into the second hole, tip first", abs(diving["tip"][0] - 380) < 1 and abs(diving["tip"][1] - 1000) < 1 and under["shown"] < 190, str([diving, under]))
    harness.check("and is gone under the cloth", gone["shown"] == 0, str(gone))


def test_the_needle_stands_below_a_seam_that_runs_under_a_chin_defect():
    # The defect: the needle that sewed along a collar rose over the person's mouth.
    # The fix: a pull that would lie over a face stands on the seam's other side.
    script = ("const face = [{left: 200, right: 600, top: 300, bottom: 900}];"
              "return [ThreadKit.findFreeSide([300, 980], [440, 980], 190, face), ThreadKit.findFreeSide([300, 1400], [440, 1400], 190, face)];")
    [[under_chin, far_below]] = page_probe.probe([_make_case("thread_quote", {"src": _write_photo(), "words": QUOTE}, [(1, _event("sew"))], script)])
    harness.check("under a chin the needle stands below the seam, off the face", under_chin == {"over": -1, "count": 0}, str(under_chin))
    harness.check("far from a face it stands above the seam", far_below == {"over": 1, "count": 0}, str(far_below))


def test_the_still_cloth_shows_every_word_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "still": True}
    [first, last] = page_probe.probe([_make_case("thread_quote", data, [(1, _event("sew"))], READ_QUOTE, time=time) for time in (0.0, 8.0)])
    harness.check("all 27 words stand there at once", first["state"]["shownCount"] == 27)
    harness.check("nothing moves", first["boxes"] == last["boxes"])


def test_an_arabic_quotation_is_sewn_from_the_right_defect():
    # The defect: the words of an Arabic quotation were placed and sewn left to right, in letters the linen's type does not have. The fix:
    # each line starts at the linen's right edge, and the needle goes to the left (`renderer_web/kit/right_to_left.mjs`).
    data = {"src": _write_photo(), "words": ARABIC_QUOTE, "torn_word": "الخَوْفَ", "held_word": "بِنَفْسِي"}
    word_count = len(ARABIC_QUOTE.split())
    [sewn] = page_probe.probe([_make_case("thread_quote", data, [(1, _event("sew"))], READ_QUOTE)])
    word_list = sewn["state"]["words"]
    row_list = [[word for word in word_list if word["bottom"] == bottom] for bottom in sorted({word["bottom"] for word in word_list})]
    harness.check("every word is sewn", sewn["state"]["shownCount"] == word_count and len(row_list) > 1, str(sewn["state"])[:300])
    harness.check("each word stands to the left of the one before it",
                  all(after["right"] < before["left"] for row in row_list for before, after in zip(row, row[1:])), str(row_list))
    harness.check("every line starts at the linen's right edge", all(abs(row[0]["right"] - (1080 - 140)) < 2 for row in row_list), str(row_list))
    harness.check("no word leaves a phone's picture", all(word["left"] >= SIDE_MARGIN for word in word_list), str(word_list))

    # half way through the first word of the voice its right half is thread and its left half is still linen
    script = ("const word = window.threadQuoteState.words[0]; const pen = document.getElementById('picture').getContext('2d'); const half = (word.right - word.left) / 2;"
              "const read = (time) => { D2V.seek(time); return [0, 1].map((side) => pen.getImageData(Math.round(word.left + half * side), Math.round(word.top),"
              " Math.round(half), Math.round(word.bottom - word.top)).data); };"
              "const bare = read(0), sewn = read((word.from + word.to) / 2);"
              "return bare.map((data, side) => { let changed = 0; for (let at = 0; at < data.length; at += 4) changed += Math.abs(data[at] - sewn[side][at]) > 60;"
              " return 4 * changed / data.length; });")
    [[left_share, right_share]] = page_probe.probe([_make_case("thread_quote", {"src": _write_photo(), "words": ARABIC_QUOTE}, [(1, _event("sew"))], script)])
    harness.check("the first word is sewn from its right", right_share > 0.03 and right_share > 1.5 * left_share,   # the needle and its thread already lie over the left half
 f"left {left_share}, right {right_share}")
    harness.check("the build takes Arabic words in both tools", set(THREAD_TOOL_LIST) <= set(studio_project_service.RIGHT_TO_LEFT_TOOLS))


def test_the_cloth_stitches_arabic_words_and_refuses_them_in_the_one_line_script():
    item_list = [{"id": "it", "kind": kind, "text": "القاهرة"} for kind in ("stitched", "band", "written")]
    [stitched, band, written] = page_probe.probe_results([_make_case("thread_cloth", _make_cloth(item), [(1, _event("sew", "it", at=0.2))], READ_CLOTH) for item in item_list])
    harness.check("stitched and on a band the word stands whole", "error" not in stitched and "error" not in band, str([stitched, band])[:400])
    harness.check("the script that has no Arabic letters names the kind to take", "stitched" in written.get("error", ""), str(written)[:300])


def test_the_vowel_marks_of_arabic_words_take_no_room_on_the_linen_defect():
    # Defect: the check before the voice counted each vowel mark as a letter, so it refused a quotation that fits. Fix: a mark takes no width.
    plain = "".join(letter for letter in ARABIC_QUOTE if not unicodedata.combining(letter))
    harness.check("words with and without their marks need the same lines", quote_face_service.count_linen_lines(words=ARABIC_QUOTE, frame_width=1080)
                  == quote_face_service.count_linen_lines(words=plain, frame_width=1080))


def test_a_word_that_is_not_in_the_quotation_is_refused():
    [result] = page_probe.probe_results([_make_case("thread_quote", {"src": _write_photo(), "words": QUOTE, "torn_word": "money"}, [(1, _event("sew"))], READ_QUOTE)])
    harness.check("the page names the word it does not find", "money" in result.get("error", ""), str(result)[:300])


def test_any_number_of_photos_hangs_together_and_each_is_shown_at_its_word():
    for count in (1, 2, 5, 16):
        data = _make_cloth(photo_count=count)
        event_list = [(1 + 3 * number // count, _event("show", f"photo-{number}", at=round(3 * number / count % 1, 3))) for number in range(count)]
        [found] = page_probe.probe([_make_case("thread_cloth", data, event_list, READ_CLOTH)])
        harness.check(f"{count} photos: the camera ends on the last one", found["state"]["shown"] == f"photo-{count - 1}", str(found["state"])[:200])
        harness.check(f"{count} photos: it stands still there", count > 9 or not found["state"]["isMoving"], str(found["state"])[:200])


def test_no_thread_lies_over_a_face_and_no_word_in_the_strip_a_phone_cuts():
    refused_dict = {"a name over the face": ({"id": "it", "kind": "written", "text": "Ada Example", "y": 0.3}, "face"),
                    "a heart over the face": ({"id": "it", "kind": "heart", "y": 0.3}, "face"),
                    "a tight thread over the face": ({"id": "it", "kind": "tear", "y": 0.3}, "face"),
                    "a year at the frame's edge": ({"id": "it", "kind": "stitched", "text": "1924", "x": 0.95}, "phone"),
                    "a word with no text": ({"id": "it", "kind": "stitched"}, "text")}
    event_list = [(1, _event("sew", "it", at=0.2))]
    result_list = page_probe.probe_results([_make_case("thread_cloth", _make_cloth(item), event_list, READ_CLOTH) for item, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name} is refused, naming the item", '"it"' in result.get("error", "") and word in result["error"], str(result)[:300])


def test_every_kind_is_sewn_whole_beside_the_face():
    kind_dict = {"stitched": {"text": "1924"}, "written": {"text": "Ada Example"}, "band": {"text": "Twenty Minutes in Shirt-waists"}, "person": {}, "pair": {}, "heart": {}, "star": {},
                 "bow": {}, "ring": {}, "cross": {}, "envelope": {}, "rays": {"y": 0.35}, "line": {"points": [{"x": 0.2, "y": 0.6}, {"x": 0.5, "y": 0.7}, {"x": 0.8, "y": 0.6}]}, "rain": {}, "tear": {}}
    schema = web_template_contract_service.load_web_template_contracts()["thread_cloth"].data_schema
    offered_list = schema["properties"]["photos"]["items"]["properties"]["items"]["items"]["properties"]["kind"]["enum"]
    harness.check("this test draws every kind the contract offers", sorted(kind_dict) == sorted(offered_list), str(offered_list))
    case_list = [_make_case("thread_cloth", _make_cloth({"id": "it", "kind": kind, **more}), [(1, _event("sew", "it", at=0.2))], READ_CLOTH) for kind, more in kind_dict.items()]
    for kind, found in zip(kind_dict, page_probe.probe(case_list)):
        harness.check(f"{kind}: it stands whole at the end", found is not None and found["state"]["items"][0]["share"] == 1, str(found)[:300])
        text = kind_dict[kind].get("text")
        shown_text = " ".join(one["text"] for one in found["shown"]) if found else ""
        harness.check(f"{kind}: the page's checks see its words", shown_text == (text or ""), shown_text)


def test_only_a_heart_that_is_filled_is_filled_defect():
    # Defect: a person's body and a bow's loop were filled with thread as soon as they were sewn. Fix: only a heart with a `fill` is.
    script = ("const pen = document.getElementById('picture').getContext('2d'); const {box} = window.threadClothState.items[0];"
              "return [...pen.getImageData(Math.round((box.left + box.right) / 2), Math.round(box.top + 0.65 * (box.bottom - box.top)), 1, 1).data].slice(0, 3);")   # under the heart's notch
    fill_list = [(1, _event("sew", "it", at=0.2)), (2, _event("fill", "it"))]
    [person, heart, filled] = page_probe.probe([_make_case("thread_cloth", _make_cloth({"id": "it", "kind": "person"}), fill_list[:1], script),
                                                _make_case("thread_cloth", _make_cloth({"id": "it", "kind": "heart"}), fill_list[:1], script),
                                                _make_case("thread_cloth", _make_cloth({"id": "it", "kind": "heart"}), fill_list, script)])
    harness.check("a person's body shows the photo", person[0] < 120, str(person))
    harness.check("a heart with no fill shows the photo", heart[0] < 120, str(heart))
    harness.check("a filled heart is red thread", filled[0] > 120 and filled[0] > 2 * filled[1], str(filled))


def test_rain_falls_on_its_own_photo_only_defect():
    # Defect: a photo's rain went on over the left side of the next photo, whose sentence speaks of no rain. Fix: it ends at its photo's edge.
    script = ("const pen = document.getElementById('picture').getContext('2d'); const {data} = pen.getImageData(60, 100, 300, 1300);"
              "let sum = 0; for (let at = 0; at < data.length; at += 4) sum += data[at] + data[at + 1] + data[at + 2]; return sum;")
    show_list = [(1, _event("show", "photo-0")), (2, _event("show", "photo-1"))]
    rain_list = [show_list[0], (1, _event("sew", "it", at=0.2)), show_list[1]]
    [dry, wet, falling] = page_probe.probe([_make_case("thread_cloth", _make_cloth(photo_count=2), show_list, script),
                                            _make_case("thread_cloth", _make_cloth({"id": "it", "kind": "rain"}, photo_count=2), rain_list, script),
                                            _make_case("thread_cloth", _make_cloth({"id": "it", "kind": "rain"}), rain_list[1:2], script)])
    harness.check("the next photo looks the same with rain on the one before it", dry == wet, f"{dry} and {wet}")
    harness.check("rain does fall on its own photo", falling != dry, str(falling))


def test_a_thing_is_sewn_only_while_its_photo_is_on_the_screen():
    data = _make_cloth({"id": "it", "kind": "star"}, photo_count=2)
    late_list = [(1, _event("show", "photo-0")), (2, _event("show", "photo-1")), (3, _event("sew", "it"))]
    [result] = page_probe.probe_results([_make_case("thread_cloth", data, late_list, READ_CLOTH)])
    harness.check("a thing sewn after its photo has left is refused", '"it"' in result.get("error", "") and "not on the screen" in result["error"], str(result)[:300])


def test_stitched_letters_stand_out_from_a_dark_and_from_a_light_photo_defect():
    # Defect: letters with no colour given were cream on every photo and could not be read on a light one. Fix: they are navy there.
    script = ("const pen = document.getElementById('picture').getContext('2d'); const {box} = window.threadClothState.items[0];"
              "const {data} = pen.getImageData(Math.round(box.left), Math.round(box.top), Math.round(box.right - box.left), Math.round(box.bottom - box.top));"
              "let dark = 0, light = 0; for (let at = 0; at < data.length; at += 4) { if (data[at] < 70 && data[at + 2] > data[at]) dark += 1; if (data[at] > 215) light += 1; }"
              "return {dark: dark * 4 / data.length, light: light * 4 / data.length};")
    found_list = []
    for shade in (60, 200):
        data = {"photos": [{"id": "photo-0", "src": _write_photo(shade), "items": [{"id": "it", "kind": "stitched", "text": "1924"}]}]}
        found_list += page_probe.probe([_make_case("thread_cloth", data, [(1, _event("sew", "it", at=0.2))], script)])
    [on_dark, on_light] = found_list
    harness.check("light letters on a dark photo", on_dark["light"] > 0.15, str(on_dark))
    harness.check("dark letters on a light photo", on_light["dark"] > 0.15, str(on_light))
