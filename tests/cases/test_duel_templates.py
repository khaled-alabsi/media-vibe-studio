"""The web templates of the imagined fight (`duel_poster`, `duel_files`, `duel_strip`, `duel_verdict`): what a viewer must see
stands inside the part a phone shows, a real photo is shown whole, and the strip stands on one drawing at a time."""

from __future__ import annotations

from support import harness
from support import page_probe

SIDE_BAND_PX = 120
SUBTITLE_TOP_PX = 1690                        # the upper edge of a tall video's subtitle

PHOTO = "sample:example-young-tall.jpg"
WIDE_PHOTO = "sample:example-young.jpg"

SHOWN_BOXES_SCRIPT = """
return [...document.querySelectorAll(SELECTOR)].filter((one) => getComputedStyle(one).visibility === "visible" && Number(getComputedStyle(one).opacity) > 0 && one.getClientRects().length > 0)
  .map((one) => { const box = one.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom, width: one.offsetWidth, height: one.offsetHeight,
                                                                  natural: one.naturalWidth ? one.naturalWidth / one.naturalHeight : 0}; });
"""


def _probe_boxes(template: str, data: dict, events: list, selector: str) -> list[dict]:
    script = SHOWN_BOXES_SCRIPT.replace("SELECTOR", f'"{selector}"')
    [found] = page_probe.probe([page_probe.make_case(template, data, events, script, resolution=page_probe.TALL)])

    return found


def test_poster_keeps_frames_and_names_in_the_part_a_phone_shows() -> None:
    data = {"tag": "Imagined fight", "fighters": [{"id": "one", "src": PHOTO, "name": "Alexander Longname", "note": "Real photo"},
                                                  {"id": "two", "src": WIDE_PHOTO, "name": "Bo Tall", "note": "Real photo"}]}
    events = [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "show", "targets": ["two"]}), (1, {"action": "clash", "targets": []})]
    box_list = _probe_boxes("duel_poster", data, events, ".duel-frame, .duel-name")
    harness.check("both frames and both names stand on the poster",
                  len(box_list) == 4 and all(box["left"] >= SIDE_BAND_PX - 30 and box["right"] <= 1080 - SIDE_BAND_PX + 30 for box in box_list), str(box_list))
    name_list = _probe_boxes("duel_poster", data, events, ".duel-name .duel-lettering")
    harness.check("no name's word reaches the band a phone cuts off",
                  bool(name_list) and all(box["left"] >= SIDE_BAND_PX and box["right"] <= 1080 - SIDE_BAND_PX for box in name_list), str(name_list))


def test_the_lower_frame_of_the_poster_ends_above_the_subtitle_defect() -> None:
    # Defect: a tall picture at the bottom right ended a few pixels under the subtitle's upper edge, so the two touched.
    # Fix: the frames are a little lower in height, so the lower one ends above the subtitle at its largest too.
    data = {"fighters": [{"id": "one", "src": PHOTO, "name": "Ada Fast"}, {"id": "two", "src": PHOTO, "name": "Bo Tall"}]}
    events = [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "show", "targets": ["two"]})]
    box_list = _probe_boxes("duel_poster", data, events, ".duel-frame")
    harness.check("the lower frame ends above the subtitle",
                  len(box_list) == 2 and max(box["bottom"] for box in box_list) <= SUBTITLE_TOP_PX - 8, str(box_list))


def test_files_show_a_photo_in_its_own_shape() -> None:
    data = {"tag": "Imagined fight", "pages": [{"id": "one", "name": "Ada Fast", "side": "first", "photos": [{"id": "a", "src": WIDE_PHOTO}], "facts": []}]}
    box_list = _probe_boxes("duel_files", data, [(1, {"action": "open", "targets": ["one"]})], ".duel-frame img")
    harness.check("a wide photo keeps its own shape, so nothing of it is cut",
                  len(box_list) == 1 and abs(box_list[0]["width"] / box_list[0]["height"] - box_list[0]["natural"]) < 0.03, str(box_list))


def test_a_page_not_opened_yet_shows_none_of_its_photos_defect() -> None:
    # Defect: each time a page turned, the photo of a page still to come lay over the one that left: a boxer's photo under another man's name.
    # Fix: a photo and a plate show only while their own page does.
    page_list = [{"id": name, "name": name.title(), "side": side, "photos": [{"id": f"{name}-photo", "src": PHOTO}], "facts": []}
                 for name, side in (("one", "first"), ("two", "second"), ("three", "evidence"))]
    data = {"tag": "Imagined fight", "pages": page_list}
    box_list = _probe_boxes("duel_files", data, [(1, {"action": "open", "targets": ["one"]})], ".duel-frame")
    harness.check("the open page's photo is the only one that shows", len(box_list) == 1, str(box_list))


def test_the_pages_of_real_people_say_the_fight_is_imagined() -> None:
    data = {"tag": "Imagined fight", "pages": [{"id": "one", "name": "Ada Fast", "side": "first", "photos": [{"id": "a", "src": PHOTO}], "facts": []}]}
    box_list = _probe_boxes("duel_files", data, [(1, {"action": "open", "targets": ["one"]})], "#tag span")
    harness.check("the line that says the fight is imagined stands over a real person's page", len(box_list) == 1, str(box_list))


NAMES = [{"id": "fast", "text": "Fast"}, {"id": "tall", "text": "Tall"}]


def test_a_name_on_the_bar_waits_for_its_word() -> None:
    panels = [{"id": name, "src": PHOTO, "label": name.title(), "lead": 0} for name in ("one", "two", "three")]
    data = {"names": NAMES, "panels": panels}
    silent = _probe_boxes("duel_strip", data, [(1, {"action": "show", "targets": ["one"]})], ".duel-end")
    said = _probe_boxes("duel_strip", data, [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "name", "targets": ["fast"]})], ".duel-end")
    harness.check("the bar shows no name before its own event, and then that one alone", not silent and len(said) == 1, f"{silent} / {said}")


def test_the_line_under_other_rules_waits_for_its_word() -> None:
    data = {"title": "Fast wins", "winner": {"src": PHOTO}, "reasons": [{"id": "a", "text": "Kicks"}], "other_title": "In a ring",
            "other": {"src": PHOTO}, "other_text": "Tall wins"}
    events = [(1, {"action": "crown", "targets": []}), (1, {"action": "turn", "targets": []})]
    turned = _probe_boxes("duel_verdict", data, events, ".duel-reason")
    said = _probe_boxes("duel_verdict", data, events + [(1, {"action": "result", "targets": []})], ".duel-reason")
    harness.check("the turned card shows no result before the word that says it", not turned and len(said) == 1, f"{turned} / {said}")


def test_a_beats_label_waits_for_its_word() -> None:
    panels = [{"id": name, "src": PHOTO, "label": name.title(), "lead": 0} for name in ("one", "two", "three")]
    data = {"names": NAMES, "panels": panels}
    silent = _probe_boxes("duel_strip", data, [(1, {"action": "show", "targets": ["one"]})], ".duel-label span")
    said = _probe_boxes("duel_strip", data, [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "label", "targets": ["one"]})], ".duel-label span")
    harness.check("a label stays hidden until its own event", not silent and len(said) == 1, f"{silent} / {said}")


def test_strip_rests_on_one_drawing_inside_the_part_a_phone_shows() -> None:
    panels = [{"id": name, "src": PHOTO, "label": name.title(), "lead": 0} for name in ("one", "two", "three")]
    events = [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "show", "targets": ["two"]})]
    box_list = _probe_boxes("duel_strip", {"names": NAMES, "panels": panels}, events, ".duel-panel")
    harness.check("one drawing stands alone once the camera rests",
                  len(box_list) == 1 and box_list[0]["left"] >= SIDE_BAND_PX - 25 and box_list[0]["right"] <= 1080 - SIDE_BAND_PX + 25, str(box_list))


TURNING_POSTER = {"tag": "Imagined fight", "fighters": [{"id": "one", "src": PHOTO, "name": "Ada Fast"}, {"id": "two", "src": WIDE_PHOTO, "name": "Bo Tall"}],
                  "back": {"src": PHOTO, "names": [{"id": "quick", "text": "Sparrow"}, {"id": "high", "text": "Tower"}], "rule": "Open yard, kicks allowed"}}
BOTH_SHOWN = [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "show", "targets": ["two"]})]


def test_a_turned_poster_shows_its_drawing_and_no_real_photo() -> None:
    before = _probe_boxes("duel_poster", TURNING_POSTER, BOTH_SHOWN, ".duel-frame, #drawn img")
    after = _probe_boxes("duel_poster", TURNING_POSTER, BOTH_SHOWN + [(2, {"action": "turn", "targets": []})], ".duel-frame, #drawn img")
    harness.check("the first side holds the two real photos, the turned side the drawing alone, across the whole width",
                  len(before) == 2 and len(after) == 1 and after[0]["width"] == 1080, f"{before} / {after}")
    tag = _probe_boxes("duel_poster", TURNING_POSTER, BOTH_SHOWN + [(2, {"action": "turn", "targets": []})], "#tag span")
    harness.check("the line that says the fight is imagined stays on the turned side", len(tag) == 1, str(tag))


def test_the_turned_poster_brings_names_rule_and_winner_at_their_words() -> None:
    turned = BOTH_SHOWN + [(2, {"action": "turn", "targets": []})]
    silent = _probe_boxes("duel_poster", TURNING_POSTER, turned, ".side-name, .side-rule")
    named = turned + [(2, {"action": "name", "targets": ["quick"]}), (2, {"action": "name", "targets": ["high"]})]
    said = _probe_boxes("duel_poster", TURNING_POSTER, named, ".side-name, .side-rule")
    harness.check("the turned side shows no name and no rule before their words, then the two names", not silent and len(said) == 2, f"{silent} / {said}")
    won = named + [(2, {"action": "rule", "targets": []}), (3, {"action": "win", "targets": ["quick"]})]
    box_list = _probe_boxes("duel_poster", TURNING_POSTER, won, ".side-name, .side-rule span, #tag span")
    harness.check("the rule comes at its own event, the winner's name grows past the other's, all inside the part a phone shows",
                  len(box_list) == 4 and box_list[0]["right"] - box_list[0]["left"] > (box_list[1]["right"] - box_list[1]["left"]) * 1.3
                  and all(box["left"] >= SIDE_BAND_PX and box["right"] <= 1080 - SIDE_BAND_PX for box in box_list), str(box_list))


def test_the_turned_card_says_the_rule_there_before_who_wins() -> None:
    data = {"title": "Fast wins", "winner": {"src": PHOTO}, "reasons": [{"id": "a", "text": "Kicks"}], "other_title": "In a ring",
            "other": {"src": PHOTO}, "other_rule": "No kicks", "other_text": "Tall wins"}
    turned = [(1, {"action": "crown", "targets": []}), (1, {"action": "turn", "targets": []})]
    silent = _probe_boxes("duel_verdict", data, turned, ".duel-reason")
    ruled = _probe_boxes("duel_verdict", data, turned + [(1, {"action": "rule", "targets": []})], ".duel-reason")
    harness.check("the rule there waits for its words, and comes without the result", not silent and len(ruled) == 1, f"{silent} / {ruled}")


def test_a_drawing_at_its_closest_leaves_its_label_whole_defect() -> None:
    # Defect: the drawing's slow zoom grew it down over the top of its own label, whose round corners were gone.
    # Fix: the label stands lower than the drawing reaches at its closest.
    panels = [{"id": name, "src": PHOTO, "label": name.title(), "lead": 0} for name in ("one", "two", "three")]
    events = [(1, {"action": "show", "targets": ["one"]}), (1, {"action": "label", "targets": ["one"]})]
    box_list = _probe_boxes("duel_strip", {"names": NAMES, "panels": panels}, events, ".duel-panel, .duel-label span")
    harness.check("the label starts below the drawing's lower edge", len(box_list) == 2 and box_list[1]["top"] >= box_list[0]["bottom"], str(box_list))


def test_verdict_keeps_its_title_and_reasons_in_the_part_a_phone_shows() -> None:
    data = {"title": "The quick one wins it", "winner": {"src": PHOTO}, "reasons": [{"id": "a", "text": "A kick that reaches further"}],
            "other_title": "In a boxing ring", "other": {"src": PHOTO}, "other_text": "Tall wins"}
    events = [(1, {"action": "crown", "targets": []}), (1, {"action": "reason", "targets": ["a"]})]
    box_list = _probe_boxes("duel_verdict", data, events, ".duel-title, .duel-reason")
    harness.check("the title and the reason stand inside the part a phone shows",
                  bool(box_list) and all(box["left"] >= SIDE_BAND_PX and box["right"] <= 1080 - SIDE_BAND_PX for box in box_list), str(box_list))
