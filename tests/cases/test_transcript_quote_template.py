"""The `transcript_quote` web template: its contract and example hold together, every tool list knows it, and the quote's
words are its data. On the page, the card comes up at `mark` and stands inside the Short's safe frame under the chin; the
words come in on it one by one as they are spoken, all of them in before the last line ends, no smaller than a phone reads;
a quotation too long for the room under the chin is refused by name."""

import re
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "transcript_quote.html"
SAFE_BOTTOM_PX = 420                                          # a Short keeps its content this far above the frame's bottom
LEAST_WORDS_PX = 36                                           # the page's least size for the words; a phone reads 34 px
FACE = {"x": 0.4, "y": 0.12, "w": 0.2, "h": 0.2}              # a head in the upper half of a tall photo
LOW_FACE = {"x": 0.4, "y": 0.45, "w": 0.2, "h": 0.3}          # a chin at 75% of the height, below the safe frame's bottom
TIGHT_FACE = {"x": 0.4, "y": 0.45, "w": 0.2, "h": 0.2}        # a chin at 65% of the height: room for a short quotation only
SAFE_TOP_PX = 240                                             # and this far under its top
WORDS = "It's too late for me. Don't let it happen to anyone else."
ARABIC_WORDS = "السماء جميلة جدًّا ... يكفي أن ترفع عينيك"
TOO_LONG_WORDS =" ".join(["I kept hearing her voice every night, and I could not stop it."] * 3)[:159]
ANIMATION_SECONDS = 3.0
READ_SCRIPT = """
const card = document.getElementById("card");
const words = document.getElementById("words");
const box = card.getBoundingClientRect();
return {state: window.transcriptQuoteState, isCardShown: getComputedStyle(card).visibility === "visible",
        isWordsShown: getComputedStyle(words).visibility === "visible", card: {top: box.top, bottom: box.bottom}, text: words.textContent.trim(), size: parseFloat(getComputedStyle(words).fontSize)};
"""


@lru_cache(maxsize=None)
def _write_photo() -> Path:
    """Give me a folder that holds `photo.png`, a tall picture of 1080 by 1920 pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1080, 1920), color=(90, 110, 140)).save(folder / "photo.png")

    return folder


def _compile(face: dict | None,
             words: str,
             animation_list: list[dict] | None = None,
             mark_share: float = 0.0,
             is_still: bool = False) -> tuple[dict | None, ValidationReport]:
    """Compile a tall `transcript_quote` scene of `animation_list` (two sentences with no voice yet when left out), with
    `mark` at `mark_share` of the first, as the silent still card of the ending when `is_still`."""

    if animation_list is None:
        animation_list = [{"index": number, "start": ANIMATION_SECONDS * (number - 1), "end": ANIMATION_SECONDS * number} for number in (1, 2)]
    mark_event = {"action": "mark", "targets": [], "at": mark_share}
    spec_animation_list = [{"animation": one["index"], "events": [mark_event] if one["index"] == 1 else []} for one in animation_list]
    web_data = {"src": "resource:photo.png", "words": words}
    if face is not None:
        web_data["face"] = face
    if is_still:
        web_data["still"] = True
    spec = {"template": "transcript_quote", "header": "", "web_data": web_data, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="transcript_quote", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo())
    scene = {"slug": "s01-quote", "duration": animation_list[-1]["end"] + 0.6, "animations": animation_list}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, page_probe.TALL, 15, plan)


def _read_pages(face: dict | None,
                words: str,
                time_list: list[float],
                animation_list: list[dict] | None = None,
                mark_share: float = 0.0,
                is_still: bool = False,
                script: str = READ_SCRIPT) -> list[dict]:
    """Open the page on a scene with `face` and `words`, seek to each of `time_list` and give me what `script` reads there, or the page's error."""

    timeline, report = _compile(face=face, words=words, animation_list=animation_list, mark_share=mark_share, is_still=is_still)
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case_list = [{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                  "expression": f"async () => {{{script}}}"} for time in time_list]

    return page_probe.probe_results(case_list)


def test_the_contract_and_example_hold_together_every_tool_list_knows_it_and_the_quotes_words_are_its_data():
    contract = web_template_contract_service.load_web_template_contracts()["transcript_quote"]
    report = ValidationReport(subject="transcript_quote")
    web_template_contract_service.check_scene(template="transcript_quote", scene_data=contract.example["data"],
                                              events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the one action is mark", sorted(contract.actions) == ["mark"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action", all(f"{action}:" in page_text for action in contract.actions), str(contract.actions))
    field_list = sorted(contract.data_schema["properties"])
    harness.check("the data holds the photo, the face and the person's words, and no source label",
                  field_list == ["face", "src", "still", "words"], str(field_list))
    harness.check("the contract tells the scene designer to read the face box off the photo", "photo" in contract.design_notes[0],
                  str(contract.design_notes))
    harness.check("the assembly burns no subtitles over this tool's scenes", "transcript_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    use_case_list = tool_index_service.load_use_cases()
    harness.check("transcript_quote is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "transcript_quote" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("transcript_quote is offered in a tall video", "transcript_quote" in config.settings.render.tall_templates)
    harness.check("the tool index names transcript_quote", "- `transcript_quote`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_card_writes_the_quotes_words_large_one_by_one_as_they_are_spoken_defect():
    # Defect: the opening of a quotation Short showed the person's words only as small subtitles, its card held only
    # "People magazine, 1991", and the owner asked "Where is the quotation in this video?". Fix: the card writes the words
    # themselves, large, each coming in as it is spoken, and holds no source label.
    rising, middle, done = _read_pages(face=FACE, words=WORDS, time_list=[0.1, 3.0, 5.9])
    harness.check("every moment draws", all("value" in result for result in (rising, middle, done)), str([rising, middle, done])[:600])
    done_value = done["value"]
    harness.check("the card holds the person's words and nothing else", done_value["text"] == WORDS, done_value["text"])
    word_count = done_value["state"]["wordCount"]
    harness.check("as the card rises, fewer than a quarter of the words are in", rising["value"]["state"]["shownCount"] < word_count / 4,
                  str(rising["value"]["state"]))
    harness.check("halfway through the speaking, some words are in and some are still to come",
                  0 < middle["value"]["state"]["shownCount"] < word_count, str(middle["value"]["state"]))
    harness.check("before the last line ends, every word is in", done_value["state"]["shownCount"] == word_count, str(done_value["state"]))
    harness.check(f"the words are large, {LEAST_WORDS_PX} px or more", done_value["size"] >= LEAST_WORDS_PX, str(done_value["size"]))
    harness.check("the card stands inside the Short's safe frame", done_value["card"]["bottom"] <= page_probe.TALL[1] - SAFE_BOTTOM_PX + 1,
                  str(done_value["card"]))
    harness.check("the card stands under the chin", done_value["card"]["top"] > done_value["state"]["chinY"], str(done_value))


def test_the_words_stay_hidden_while_the_card_rises_from_below_the_frame_defect():
    # Defect: a closing quote scene was refused as "cut by the frame edge", since the scene check read the card's words
    # while the card was still rising from below the frame. Fix: the words come in only once the card stands.
    rising, standing = _read_pages(face=FACE, words=WORDS, time_list=[0.25, 0.9])
    harness.check("while the card rises, its words are hidden", not rising["value"]["isWordsShown"], str(rising["value"])[:300])
    harness.check("once the card stands, its words are shown", standing["value"]["isWordsShown"], str(standing["value"])[:300])


def test_no_word_comes_in_before_the_voice_says_it_nor_in_the_pause_between_two_lines_defect():
    # Defect: the card shared its words evenly over the whole scene, the pauses included, so in a quotation Short they came
    # in up to a second before the voice said them. Fix: each word comes in inside its own spoken line. The lines are timed
    # as the narration step writes them: a lead-in, then the quote's two lines with a pause of 0.9 s before each.
    line_list = [(0.0, 1.686, 7), (2.586, 4.896, 5), (5.796, 9.101, 7)]
    animation_list = [{"index": number, "start": start, "end": end, "speechStart": start + 0.04, "speechEnd": end - 0.06, "words": count}
                      for number, (start, end, count) in enumerate(line_list, start=1)]
    lead_in, first_line, pause, second_line, done = _read_pages(face=FACE, words=WORDS, time_list=[2.5, 4.85, 5.7, 7.5, 9.1],
                                                                animation_list=animation_list, mark_share=0.95)
    shown_count_list = [result["value"]["state"]["shownCount"] for result in (lead_in, first_line, pause, done)]
    harness.check("no word before its line, the first line's 5 through the pause, all 12 at the end", shown_count_list == [0, 5, 5, 12],
                  str(shown_count_list))
    harness.check("inside the second line its words are still coming in", 5 < second_line["value"]["state"]["shownCount"] < 12,
                  str(second_line["value"]["state"]))
    animation_list[2]["words"] = 9
    wrong = _read_pages(face=FACE, words=WORDS, time_list=[9.1], animation_list=animation_list, mark_share=0.95)[0]
    harness.check("words that are not the ones spoken are refused, and the refusal says to write them as the voice says them",
                  "exactly as the voice says it" in wrong.get("error", ""), str(wrong)[:400])


def test_the_card_comes_up_right_before_its_first_word_and_never_stands_empty_defect():
    # Defect: a video's first line starts two seconds into its opening, and the card came up with the scene, so an empty box stood under
    # the face for almost two seconds. Fix: the card comes up just in time to stand when the first word is spoken.
    animation_list = [{"index": 1, "start": 2.0, "end": 6.0, "speechStart": 2.1, "speechEnd": 4.8, "words": 12}]
    waiting, standing, done = _read_pages(face=FACE, words=WORDS, time_list=[1.4, 2.35, 5.0], animation_list=animation_list)
    harness.check("while nobody speaks yet, no card stands on the photo", not waiting["value"]["isCardShown"], str(waiting["value"])[:300])
    harness.check("as the first word is spoken, the card stands with that word on it", standing["value"]["isCardShown"]
                  and standing["value"]["isWordsShown"] and standing["value"]["state"]["shownCount"] >= 1, str(standing["value"])[:300])
    harness.check("every word is in once the line is spoken", done["value"]["state"]["shownCount"] == 12, str(done["value"])[:300])


def test_the_still_card_of_the_ending_stands_whole_from_the_first_moment_and_the_photo_does_not_move_defect():
    # Defect: the owner asked for the quotation to come back at the end as a very short card with no animation on the
    # opening's photo, and the card could only rise and write its words one by one. Fix: `still` shows the card and
    # every word from the first moment, with no rise and no push in.
    first, last = _read_pages(face=FACE, words=WORDS, time_list=[0.0, 2.9], animation_list=[{"index": 1, "start": 0.0, "end": 3.0}],
                              is_still=True)
    first_state = first["value"]["state"]
    harness.check("at the first moment the card stands and every word is in", first["value"]["isCardShown"]
                  and first_state["shownCount"] == first_state["wordCount"], str(first_state))
    harness.check("the card and the photo stay where they were to the end", last["value"]["card"] == first["value"]["card"]
                  and last["value"]["state"]["scaleNow"] == first_state["scaleNow"], str(last["value"])[:400])


def test_arabic_words_stand_right_to_left_on_the_card_with_their_mark_at_the_right_defect():
    # Defect: an Arabic quotation could not be written on this card, since its words and its mark stood as English ones do: from the left, in
    # slanted letters. Fix: the card takes its direction from its words, so Arabic ones start at the right, upright, under a mark at the right.
    script = """
    const box = (element) => element.getBoundingClientRect();
    const wordList = [...document.querySelectorAll("#words .word")], card = box(document.getElementById("card")), mark = box(document.getElementById("mark"));
    return {first: box(wordList[0]).left, second: box(wordList[1]).left, slant: getComputedStyle(wordList[0]).fontStyle,
            markGap: {left: mark.left - card.left, right: card.right - mark.right},
            isInside: wordList.every((word) => box(word).left >= card.left && box(word).right <= card.right && box(word).bottom <= card.bottom)};
    """
    for words, is_right_to_left in ((ARABIC_WORDS, True), (WORDS, False)):
        drawn = _read_pages(face=FACE, words=words, time_list=[5.9], script=script)[0]
        harness.check("the scene is drawn", "value" in drawn, str(drawn)[:400])
        value = drawn["value"]
        harness.check(f"{words[:12]}: the second word stands on the side the language reads to",
                      (value["second"] < value["first"]) is is_right_to_left, str(value))
        harness.check(f"{words[:12]}: the mark stands at the side the words start from",
                      (value["markGap"]["right"] < value["markGap"]["left"]) is is_right_to_left, str(value))
        harness.check(f"{words[:12]}: the letters are upright in Arabic, slanted in English",
                      value["slant"] == ("normal" if is_right_to_left else "italic"), str(value))
        harness.check(f"{words[:12]}: every word stands inside the card", value["isInside"], str(value))


def test_a_quote_too_long_for_the_room_under_the_chin_is_refused_by_name():
    long_result = _read_pages(face=TIGHT_FACE, words=TOO_LONG_WORDS, time_list=[5.5])[0]
    reason = long_result.get("error", "")
    harness.check("a quotation too long for the room under the chin is refused, and the refusal says to cut it",
                  "Cut the quotation" in reason, str(long_result)[:400])
    found = re.search(r"about (\d+) letters fit", reason)
    harness.check("it names the box and says how many letters fit", "The person's words" in reason and found is not None, reason[:400])
    fitting = TOO_LONG_WORDS[:int(found.group(1))].rsplit(" ", 1)[0] if found else TOO_LONG_WORDS
    again = _read_pages(face=TIGHT_FACE, words=fitting, time_list=[5.5])[0]
    harness.check("words of that length are drawn", "value" in again, str(again)[:400])
    none_result = _read_pages(face=LOW_FACE, words=TOO_LONG_WORDS, time_list=[5.5])[0]
    harness.check("a face with no room under it at all is refused as that", "no room under the face" in none_result.get("error", ""), str(none_result)[:400])


def test_a_long_quote_on_a_photo_without_a_face_takes_the_room_it_needs_defect():
    # Defect: 160 letters, as many as the box takes, stopped the scene on a photo without a face, since room was kept clear for a face that is
    # not there. Fix: the face may be left out, and the card then stands as tall as its words need.
    drawn = _read_pages(face=None, words=TOO_LONG_WORDS, time_list=[5.9])[0]
    harness.check("the scene is drawn", "value" in drawn, str(drawn)[:400])
    value = drawn.get("value") or {"card": {"top": 0, "bottom": 0}, "text": "", "size": 0}
    harness.check("the whole quotation stands on the card", value["text"] == TOO_LONG_WORDS.strip(), value["text"])
    harness.check("the card stands inside the Short's safe frame", value["card"]["top"] >= SAFE_TOP_PX and value["card"]["bottom"] <= page_probe.TALL[1] - SAFE_BOTTOM_PX + 1,
                  str(value["card"]))
