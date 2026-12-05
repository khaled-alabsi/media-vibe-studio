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
