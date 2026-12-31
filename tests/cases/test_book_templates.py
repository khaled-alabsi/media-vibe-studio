"""The book look's web templates (`book_quote`, `book_pages`), read off the drawn pages: the pencil runs under the person's own words while they
are spoken and under nothing else, every printed line stands inside a phone's picture, a page is turned and torn only when the paper can
follow, and the stored movement of the paper is the one the code works out. The contract and list cases need no page."""

import subprocess
import tempfile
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
from services import scene_render_service
from services import studio_project_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

BOOK_TOOL_LIST = ["book_quote", "book_pages"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # the subtitles' and buttons' room starts here
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "It has always been my fate or my nature, perhaps they are really the same thing, to be very happy or very miserable."
ARABIC_QUOTE = "نسلب الطفل أرضه لنعلمه الجغرافيا، ونسلبه لغته لنعلمه النحو. إنه يتوق إلى الملاحم."
READ_STATE = "return window.bookState;"
LONG_TEXT = "In 1868 a drowned young woman was found, tall and fair like Ellen, and her own father said that it was Ellen, but her mother saw that her mark was not there."


@lru_cache(maxsize=None)
def _write_photo(width: int = 1080, height: int = 1920) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(action: str, *target_list: str, at: float = 0.0) -> dict:
    return {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE, script: str = READ_STATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, script, time=time, resolution=page_probe.TALL)
    source_list = [data.get("src"), *[one.get("src") for page in data.get("pages", []) for one in (page, page.get("beside", {}))]]
    case["timeline"]["data"]["photo_faces"] = [{"src": source, "faces": [FACE]} for source in dict.fromkeys(filter(None, source_list))]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_book(*page_list: dict) -> dict:
    return {"title": "Ada Example", "pages": [{"id": f"page-{number}", "src": _write_photo(), "text": "She left home.", **page} for number, page in enumerate(page_list)]}


def _is_inside_phone(row: dict) -> bool:
    return row["x"] >= SIDE_MARGIN and row["x"] + row["width"] <= 1080 - SIDE_MARGIN and row["y"] <= LOWEST_LINE


def test_each_book_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in BOOK_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: its photos come with the faces found on them", tool in photo_face_service.FACE_READING_TOOLS)
        render = config.settings.render
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
        harness.check(f"{tool}: its page holds the words, so no subtitles stand over them", tool in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the pencil follows the voice", "book_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the pencil changes the picture all the while", "book_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the still page at the end is no second quotation", "book_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)


def test_a_long_book_scene_gets_the_time_it_needs_to_draw():
    with tempfile.TemporaryDirectory() as folder:
        limit_dict = {}
        for name, text in {"book": '{"template": "book_pages", "duration": 130}', "plain": '{"template": "footage_mix", "duration": 130}'}.items():
            timeline_file = Path(folder) / f"{name}.json"
            timeline_file.write_text(text, encoding="utf-8")
            limit_dict[name] = scene_render_service._find_time_limit(timeline_file)
    harness.check("a scene of 130 s of the book may take longer than the run's limit", limit_dict["book"] == 130 * 60, str(limit_dict))
    harness.check("any other tool keeps the run's limit", limit_dict["plain"] == config.settings.render.timeout_s, str(limit_dict))


def test_the_pencil_runs_under_the_words_while_they_are_spoken():
    data = {"src": _write_photo(), "words": QUOTE, "title": "Ada Example", "marked_words": ["happy", "miserable"]}
    [first, middle, last] = page_probe.probe([_make_case("book_quote", data, [(1, _event("mark"))], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words are underlined one after the other", first["markedCount"] == 0 < middle["markedCount"] < last["markedCount"] == last["wordCount"], str(middle)[:200])
    harness.check("every line stands inside a phone's picture", all(_is_inside_phone(row) for row in last["rowList"]), str(last["rowList"]))
    harness.check("the whole quotation is printed", " ".join(row["text"] for row in last["rowList"]) == QUOTE)
    [photo] = last["photoList"]
    harness.check("the photo is large and over the words", photo["bottom"] - photo["top"] > 600 and photo["bottom"] < last["rowList"][0]["y"], str(photo))


def test_the_still_page_is_underlined_from_its_first_moment():
    data = {"src": _write_photo(), "words": QUOTE, "still": True}
    [first, last] = page_probe.probe([_make_case("book_quote", data, [(1, _event("mark"))], time=time) for time in (0.0, 8.0)])
    harness.check("all words are underlined at once and nothing changes", first["markedCount"] == first["wordCount"] and first == last, str(first)[:200])


def test_an_arabic_page_is_read_and_underlined_from_the_right_defect():
    # The defect: the words of an Arabic page were placed left to right, so each line read from its last word to its first. The fix: an Arabic
    # page is laid from its right edge, and its pencil runs from the right (`renderer_web/kit/right_to_left.mjs`).
    script = ("const pen = document.createElement('canvas'); Object.assign(pen, {width: 1080, height: 1920}); const context = pen.getContext('2d', {willReadFrequently: true});"
              "const readHalves = (time) => { D2V.seek(time); context.drawImage(document.getElementById('picture'), 0, 0); const row = window.bookState.rowList[0];"
              " return [0, 0.5].map((from) => { const {data} = context.getImageData(Math.round(row.x + row.width * from), Math.round(row.y + row.size * 0.2), Math.round(row.width / 2), Math.round(row.size * 0.16));"
              " let light = 0; for (let at = 0; at < data.length; at += 4) light += data[at]; return 4 * light / data.length; }); };"
              "const steps = []; for (let time = 1.5; time < 4.5; time += 0.05) steps.push(readHalves(time));"
              "return {rowList: window.bookState.rowList, steps};")
    data = {"src": _write_photo(), "words": ARABIC_QUOTE, "title": "آدا"}
    [state, unmarked] = page_probe.probe([_make_case("book_quote", data, [(1, _event("mark", at=start))], script=script) for start in (0.0, 0.95)])
    row_list = state["rowList"]
    harness.check("the whole quotation is printed", " ".join(row["text"] for row in row_list) == ARABIC_QUOTE, str(row_list))
    harness.check("every line stands inside a phone's picture", all(_is_inside_phone(row) for row in row_list), str(row_list))
    right_edge_list = [row["x"] + row["width"] for row in row_list]
    harness.check("the short last line starts at the right edge, as the others do",
                  len(row_list) > 1 and row_list[-1]["width"] < 0.8 * row_list[0]["width"] and abs(right_edge_list[-1] - right_edge_list[0]) < 20, str(row_list))
    # the camera moves all the while, so each moment is compared with the same moment of a page whose pencil has not started yet
    darkened_list = [[bare - marked for bare, marked in zip(bare_step, step)] for bare_step, step in zip(unmarked["steps"], state["steps"])]
    first_marked = next((step for step in darkened_list if max(step) > 5), [0, 0])
    harness.check("the pencil starts under the right half of the first line", first_marked[1] > 5 and first_marked[1] > 3 * first_marked[0], str(darkened_list))
    book = _make_book({"text": ARABIC_QUOTE})
    [story] = page_probe.probe([_make_case("book_pages", book, [(1, _event("turn", "page-0"))])])
    story_edge_list = [row["x"] + row["width"] for row in story["rowList"]]
    harness.check("a page of the story starts at its right edge too", max(story_edge_list) - min(story_edge_list) < 20, str(story["rowList"]))
    harness.check("the build takes Arabic words in both tools", set(BOOK_TOOL_LIST) <= set(studio_project_service.RIGHT_TO_LEFT_TOOLS))


def test_nothing_is_underlined_on_a_page_of_the_story_defect():
    # The defect: the pencil went on under every sentence of the story. The owner: "This underlining is okay at the start, but it should not
    # continue, because it will be boring." The fix: only the person's own words have a pencil; a story page looks the same all the while.
    script = ("const pen = document.createElement('canvas'); Object.assign(pen, {width: 1080, height: 1920}); const context = pen.getContext('2d');"
              "const read = (time) => { D2V.seek(time); context.drawImage(document.getElementById('picture'), 0, 0); const row = window.bookState.rowList[0];"
              " const {data} = context.getImageData(Math.round(row.x), Math.round(row.y + row.size * 0.16), Math.round(row.width), Math.round(row.size * 0.16));"
              " let dark = 0; for (let at = 0; at < data.length; at += 4) dark += data[at] < 110; return 4 * dark / data.length; };"
              "return [read(4.0), read(8.8)];")                  # from the moment the reader has bent near enough for the lines to stand where the page says
    [[early, late]] = page_probe.probe([_make_case("book_pages", _make_book({"text": "She ran on, as soon as we saw our own ocean"}), [(1, _event("turn", "page-0"))], script=script)])
    harness.check("no line stands under the words at the start and at the end", early < 0.03 and late < 0.03, f"{early} and {late}")


def test_pages_are_turned_to_in_their_order_and_only_as_fast_as_paper_moves():
    book = _make_book({}, {}, {})
    event_list = [(1, _event("turn", "page-0")), (2, _event("turn", "page-1")), (3, _event("turn", "page-2"))]
    [first, turning, second, third] = page_probe.probe([_make_case("book_pages", book, event_list, time=time) for time in (1.0, 2.6, 4.5, 8.7)])
    harness.check("each page lies open after its word", [first["id"], second["id"], third["id"]] == ["page-0", "page-1", "page-2"], str([first, second, third])[:300])
    harness.check("the page is on its way just before the word", turning["isMoving"] and turning["id"] == "page-1", str(turning)[:200])
    refused_dict = {"a page turned to too soon": ([event_list[0], (2, _event("turn", "page-1")), (2, _event("turn", "page-2", at=0.4))], "needs at least"),
                    "a page out of its order": ([event_list[0], (2, _event("turn", "page-2")), (3, _event("turn", "page-1"))], "in the order")}
    result_list = page_probe.probe_results([_make_case("book_pages", book, events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name} is refused by name", "page-" in result.get("error", "") and word in result["error"], str(result)[:300])


def test_a_page_is_torn_only_when_it_was_seen_and_another_lies_under_it():
    pair = _make_book({"beside": {"src": _write_photo()}},{"src": _write_photo(1600, 900)})
    good_list = [(1, _event("tear", "page-0", at=0.6)), (3, _event("turn", "page-1"))]
    [torn] = page_probe.probe([_make_case("book_pages", pair, good_list, time=4.2)])
    harness.check("the page is torn, and it stays so until the next turn", torn["isTorn"] and torn["id"] == "page-0" and not torn["isMoving"], str(torn)[:200])
    first_turn = (1, _event("turn", "page-0"))
    refused_dict = {"torn before it was seen": (pair, [(1, _event("tear", "page-0", at=0.1)), good_list[1]], "seen it whole"),
                    "torn while the next page is turned to": (pair, [first_turn, (2, _event("tear", "page-0", at=0.6)), good_list[1]], "still being torn"),
                    "torn with no page under it": (_make_book({}), [good_list[0]], "no page follows")}
    result_list = page_probe.probe_results([_make_case("book_pages", data, events) for data, events, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", '"page-0"' in result.get("error", "") and word in result["error"], str(result)[:300])


def test_a_long_sentence_a_wide_photo_and_an_empty_page_find_their_place():
    book = _make_book({"text": LONG_TEXT}, {"src": _write_photo(1600, 900)}, {"src": "", "text": ""})
    del book["pages"][2]["src"], book["pages"][2]["text"]
    event_list = [(1, _event("turn", "page-0")), (2, _event("turn", "page-1")), (3, _event("turn", "page-2"))]
    [long_page, wide_page, empty_page] = page_probe.probe([_make_case("book_pages", book, event_list, time=time) for time in (1.0, 4.5, 8.7)])
    harness.check("the long sentence stands inside a phone's picture", all(_is_inside_phone(row) for row in long_page["rowList"]), str(long_page["rowList"]))
    [wide] = wide_page["photoList"]
    harness.check("a wide photo keeps its shape", 1.5 < (wide["right"] - wide["left"]) / (wide["bottom"] - wide["top"]) < 1.9, str(wide))
    harness.check("the empty page holds nothing", empty_page["rowList"] == [] and empty_page["photoList"] == [], str(empty_page))
    [result] = page_probe.probe_results([_make_case("book_pages", _make_book({"src": _write_photo(200, 300)}), [(1, _event("turn", "page-0"))])])
    harness.check("a tiny photo is refused", "too small" in result.get("error", ""), str(result)[:300])


def test_the_stored_movement_of_the_paper_is_the_one_the_code_works_out():
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["node", str(config.PLAYBOOK_ROOT / "renderer_web" / "make_book_moves.mjs"), folder], check=True, capture_output=True)
        for name in ("page-turn.bin", "page-tear.bin"):
            is_same = (Path(folder) / name).read_bytes() == (config.PLAYBOOK_ROOT / "assets" / "book" / name).read_bytes()
            harness.check(f"{name} is made from the code as it is: run `node renderer_web/make_book_moves.mjs`", is_same)
