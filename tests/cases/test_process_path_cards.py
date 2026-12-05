"""How the process path and the breakdown draw their cards: a path with no side paths uses the room it has, and a card with
no icon keeps no room for one. Each case opens the tool's page in a browser through the page probe
(`support/page_probe.py`) and reads the cards' sizes and places."""

from support import harness
from support import page_probe

STEP_WORDS = [("ask", "Request", "a person asks"), ("plan", "Plan", "by amount"), ("build", "Build", "the app"),
              ("film", "Film", "the screen")]
PATH_WITHOUT_BRANCHES = {"steps": [{"id": step_id, "title": title, "note": note} for step_id, title, note in STEP_WORDS],
                         "camera_zoom": 0}
PATH_WITH_BRANCH = {**PATH_WITHOUT_BRANCHES, "branches": [{"id": "no", "from": "plan", "title": "Rejected", "label": "no", "kind": "bad"}]}
SHOW_EVERY_STEP = [(1, {"action": "show", "targets": [step_id for step_id, _title, _note in STEP_WORDS]})]
SHOW_EVERY_STEP_OF_COUNT = {count: [(1, {"action": "show", "targets": [f"s{index}" for index in range(count)]})] for count in (3, 4, 6)}
READ_PATH_CARDS = """
const toBox = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
return [...document.querySelectorAll('.pp-card:not(.is-branch)')].map((card) => {
  const title = card.querySelector('.pp-title');
  const note = card.querySelector('.pp-note');
  const cardBox = toBox(card);
  const lastBox = toBox(note || title);
  return {width: cardBox.right - cardBox.left, height: cardBox.bottom - cardBox.top, titleSize: parseFloat(getComputedStyle(title).fontSize),
          noteSize: note ? parseFloat(getComputedStyle(note).fontSize) : 0, iconCount: card.querySelectorAll('.pp-icon').length,
          spaceAbove: toBox(title).top - cardBox.top, spaceBelow: cardBox.bottom - lastBox.bottom};
});
"""
PARTS_WITHOUT_ICONS = {"whole": {"id": "app", "title": "Build an app"},
                       "parts": [{"id": "one", "title": "The process", "note": "many steps"}, {"id": "two", "title": "The API", "note": "the back end"},
                                 {"id": "three", "title": "The UI", "note": "the pages"}]}
READ_PART_CARDS = """
const cards = [...document.querySelectorAll('.bd-card:not(.whole)')];
return cards.map((card) => ({iconCount: card.querySelectorAll('.bd-icon').length,
                             titleOffset: card.querySelector('.bd-title').getBoundingClientRect().left - card.getBoundingClientRect().left}));
"""


def test_a_path_with_no_side_paths_draws_big_cards_with_large_words_defect() -> None:
    # The defect: a path of four or six steps with no side paths drew a thin row of 250 px cards in the middle of an
    # empty screen, with words the size of a path with side paths. The fix: with no side paths the cards are as wide as
    # the room allows (up to 360 px) and up to 440 px tall, and their words grow with the width.
    bare_case = page_probe.make_case(template="process_path", data=PATH_WITHOUT_BRANCHES, event_list=SHOW_EVERY_STEP, script=READ_PATH_CARDS)
    branch_case = page_probe.make_case(template="process_path", data=PATH_WITH_BRANCH, event_list=SHOW_EVERY_STEP, script=READ_PATH_CARDS)

    bare_cards, branch_cards = page_probe.probe([bare_case, branch_case])

    harness.check("with no side paths each of four cards is at least 330 px wide",
                  bare_cards is not None and all(card["width"] >= 330 for card in bare_cards), str(bare_cards))
    harness.check("with no side paths each card is at least 400 px tall",
                  bare_cards is not None and all(card["height"] >= 400 for card in bare_cards), str(bare_cards))
    harness.check("with no side paths the name is at least 48 px and the note at least 34 px",
                  bare_cards is not None and all(card["titleSize"] >= 48 and card["noteSize"] >= 34 for card in bare_cards), str(bare_cards))
    harness.check("with a side path the main cards stay 250 px tall and keep the usual words",
                  branch_cards is not None and all(card["height"] == 250 and card["titleSize"] == 36 for card in branch_cards), str(branch_cards))


def test_a_path_card_with_no_icon_keeps_no_room_for_one_defect() -> None:
    # The defect: a card with no icon still left the gap an icon's name sits under, so its words stood at the top of
    # the card with the empty part below. The fix: the card has no icon block and its words stand in the middle.
    case = page_probe.make_case(template="process_path", data=PATH_WITHOUT_BRANCHES, event_list=SHOW_EVERY_STEP, script=READ_PATH_CARDS)

    card_list, = page_probe.probe([case])

    harness.check("no card has an icon block", card_list is not None and all(card["iconCount"] == 0 for card in card_list), str(card_list))
    harness.check("the words stand in the middle: the space above and below them differs by at most 6 px",
                  card_list is not None and all(abs(card["spaceAbove"] - card["spaceBelow"]) <= 6 for card in card_list), str(card_list))


def test_a_part_card_of_a_tall_breakdown_with_no_icon_starts_its_words_at_the_card_edge_defect() -> None:
    # The defect: a part with no icon still had an icon column and the gap after it, so its words started 28 px further in
    # than the card's own edge needs. The fix: with no icon the words use the whole card.
    case = page_probe.make_case(template="breakdown", data=PARTS_WITHOUT_ICONS, resolution=page_probe.TALL,
                                event_list=[(1, {"action": "show", "targets": ["app", "one", "two", "three"]})], script=READ_PART_CARDS)

    card_list, = page_probe.probe([case])

    harness.check("no part card has an icon block", card_list is not None and all(card["iconCount"] == 0 for card in card_list), str(card_list))
    harness.check("the words start within 40 px of the card's left edge",
                  card_list is not None and len(card_list) == 3 and all(card["titleOffset"] <= 40 for card in card_list), str(card_list))


def _make_steps(count: int) -> dict:
    return {"steps": [{"id": f"s{index}", "title": f"Step {index}", "note": "a short note"} for index in range(count)], "arcade": True}


READ_CARD_BOXES = """
const area = D2V.contentArea();
return {area: {left: area.left, right: area.right, top: area.top, bottom: area.bottom, height: area.height, width: area.width},
        cards: [...document.querySelectorAll('.pp-card:not(.is-branch)')].map((card) => {
  const box = card.getBoundingClientRect();
  return {left: box.left, right: box.right, top: box.top, bottom: box.bottom, opacity: Number(getComputedStyle(card).opacity)};
})};
"""


def test_a_path_of_few_steps_grows_its_cards_to_fill_the_picture_defect() -> None:
    # The defect: a path of three steps drew cards of 360 x 440 px in a row 1320 px wide inside a content area 1722 px
    # wide, and four steps drew cards 440 px tall in an area 823 px tall, so the zoomed-out end picture left a third of
    # the width or half of the height empty. The fix: the cards grow until the row is as wide as the area (arrows 60 px
    # long) and up to three quarters as tall as the area, centred up and down.
    case_list = [page_probe.make_case(template="process_path", data=_make_steps(count), event_list=SHOW_EVERY_STEP_OF_COUNT[count],
                                      script=READ_CARD_BOXES) for count in (3, 4, 6)]

    three, four, six = page_probe.probe(case_list)

    for name, picture in (("three", three), ("four", four), ("six", six)):
        card_list = picture["cards"]
        area = picture["area"]
        row_width = max(card["right"] for card in card_list) - min(card["left"] for card in card_list)
        harness.check(f"the end picture of {name} steps is as wide as the content area (at least 95%)", row_width >= 0.95 * area["width"],
                      f"row {row_width} of {area['width']}")
    for name, picture in (("three", three), ("four", four)):
        card_list = picture["cards"]
        area = picture["area"]
        centre = (card_list[0]["top"] + card_list[0]["bottom"]) / 2
        harness.check(f"the cards of {name} steps are at least 55% as tall as the content area", all(card["bottom"] - card["top"] >= 0.55 * area["height"] for card in card_list),
                      str([card["bottom"] - card["top"] for card in card_list]))
        harness.check(f"the cards of {name} steps are centred up and down in the content area", abs(centre - (area["top"] + area["bottom"]) / 2) <= 4,
                      f"centre {centre}")


def test_a_tall_path_of_few_steps_fills_the_content_height_defect() -> None:
    # The defect: a tall video with three steps drew cards 210 px tall, a column 810 px high in a content area 1160 px
    # high. The fix: the cards of a tall column grow (up to 300 px) until the column fills most of the area.
    case = page_probe.make_case(template="process_path", data=_make_steps(3), event_list=SHOW_EVERY_STEP_OF_COUNT[3],
                                script=READ_CARD_BOXES, resolution=page_probe.TALL)

    picture, = page_probe.probe([case])

    card_list = picture["cards"]
    area = picture["area"]
    column_height = card_list[-1]["bottom"] - card_list[0]["top"]
    harness.check("the column of three steps is at least 80% as high as the content area", column_height >= 0.8 * area["height"],
                  f"column {column_height} of {area['height']}")


READ_CARD_CUTS = """
const area = D2V.contentArea();
const isCut = (card) => {
  const box = card.getBoundingClientRect();
  return [area.left, area.right].some((edge) => box.left < edge - 1 && box.right > edge + 1);
};
return {area: {left: area.left, right: area.right},
        cut: [...document.querySelectorAll('.pp-card')].filter((card) => Number(getComputedStyle(card).opacity) > 0.01 && isCut(card))
             .map((card) => card.querySelector('.pp-title').textContent)};
"""
ONE_STEP_PER_ANIMATION = [(1, {"action": "show", "targets": ["s0"]}), (2, {"action": "show", "targets": ["s1"]}), (3, {"action": "show", "targets": ["s2"]})]


def test_the_camera_zoomed_in_on_a_step_cuts_no_card_by_the_edge_of_its_view_defect() -> None:
    # The defect: with the camera zoomed in on the second of three steps, the first card stood half out of the frame at
    # its left edge (and with four steps the last cards were cut the same way). The fix: the camera view shows the cards
    # it looks at whole, with the steps next to them, zooming out as far as that needs, and its view ends at the content
    # area's sides.
    case_list = [page_probe.make_case(template="process_path", data=_make_steps(count), event_list=ONE_STEP_PER_ANIMATION, script=READ_CARD_CUTS, time=seek)
                 for count in (3, 4, 6) for seek in (2.2, 5.2, 7.2)]

    result_list = page_probe.probe(case_list)

    for (count, seek), result in zip([(count, seek) for count in (3, 4, 6) for seek in (2.2, 5.2, 7.2)], result_list):
        harness.check(f"with {count} steps at second {seek} no card is cut at the view's edge", result["cut"] == [], str(result))


READ_SHOWN_CARDS = """
const area = D2V.contentArea();
const standsInView = (box) => box.right > area.left && box.left < area.right;       // a card wholly outside the view is not on the screen
return {area: {left: area.left, right: area.right},
        cards: [...document.querySelectorAll('.pp-card')].filter((card) => Number(getComputedStyle(card).opacity) > 0.5)
               .map((card) => ({title: card.querySelector('.pp-title').textContent, ...card.getBoundingClientRect().toJSON()}))
               .filter(standsInView)};
"""
FOUR_STEPS_ONE_AFTER_ANOTHER = [(1, {"action": "show", "targets": ["s0"]}), (2, {"action": "show", "targets": ["s1"]}),
                                (2, {"action": "show", "targets": ["s2"]}), (3, {"action": "show", "targets": ["s3"]})]
SECONDS_AT_REST = [(2.5, 1), (4.4, 2), (5.5, 3), (7.2, 3)]       # (second, how many cards stand in the view: at 7.2 the first has left it)
CENTRE_TOLERANCE_PX = 40


def test_the_zoomed_camera_keeps_the_cards_that_came_in_in_the_middle_of_the_frame_defect() -> None:
    # The defect: with four steps and the camera zoomed in, the first step stood alone in the top left corner of an empty
    # page, and the second step stood with the first in the left 60% of the frame, the right 40% empty, because the
    # camera kept inside the room of all four cards, the three not yet shown included. The fix: the camera keeps inside the
    # room of the cards that have come in, so what is shown stands in the middle of the frame (the first step alone in the
    # middle, two steps side by side in the middle) and the last steps fill the frame to its right edge.
    case_list = [page_probe.make_case(template="process_path", data=_make_steps(4), event_list=FOUR_STEPS_ONE_AFTER_ANOTHER,
                                      script=READ_SHOWN_CARDS, time=seek) for seek, _count in SECONDS_AT_REST]

    result_list = page_probe.probe(case_list)

    for (seek, count), result in zip(SECONDS_AT_REST, result_list):
        card_list = result["cards"]
        area = result["area"]
        harness.check(f"at second {seek} {count} cards stand in the view", len(card_list) == count, str(card_list))
        shown_centre = (min(card["left"] for card in card_list) + max(card["right"] for card in card_list)) / 2
        harness.check(f"at second {seek} the cards that came in stand in the middle of the frame (within {CENTRE_TOLERANCE_PX} px)",
                      abs(shown_centre - (area["left"] + area["right"]) / 2) <= CENTRE_TOLERANCE_PX,
                      f"middle of the cards {shown_centre}, middle of the frame {(area['left'] + area['right']) / 2}")
        harness.check(f"at second {seek} no card is cut at the view's side",
                      all(card["left"] >= area["left"] - 1 and card["right"] <= area["right"] + 1 for card in card_list), str(result))


READ_TITLE = """
const header = document.querySelector('.d2v-header');
const look = getComputedStyle(header);
return {font: look.fontFamily, size: parseFloat(look.fontSize), transform: look.textTransform};
"""


def test_the_arcade_path_draws_its_scene_title_in_the_pixel_letters_of_the_arcade_look_defect() -> None:
    # The defect: a path asked to draw in the arcade skin on another look (the whiteboard) drew pixel cards under a
    # plain 48 px bold title, so the title read as small and out of place beside them. The fix: the arcade skin sets the
    # scene title in the pixel letters at the size the arcade look gives every title (30 px, capitals).
    arcade_data = _make_steps(4)
    plain_data = {**_make_steps(4), "arcade": False}
    case_list = [page_probe.make_case(template="process_path", data=data, event_list=SHOW_EVERY_STEP_OF_COUNT[4], script=READ_TITLE)
                 for data in (arcade_data, plain_data)]

    arcade_title, plain_title = page_probe.probe(case_list)

    harness.check("the arcade skin sets the title in the pixel font, 30 px, in capitals",
                  "Press Start 2P" in arcade_title["font"] and arcade_title["size"] == 30 and arcade_title["transform"] == "uppercase", str(arcade_title))
    harness.check("without the arcade skin the title keeps the plain 48 px type",
                  "Press Start 2P" not in plain_title["font"] and plain_title["size"] == 48 and plain_title["transform"] == "none", str(plain_title))
