"""The `request_response` and `terminal` pages as a person builds with them: a second request makes the first pair go, the arrow of a message
is seen beside its card, each word of a card is marked with its own box, and a terminal's few lines are large. Set `D2V_PAGES_UNDER_TEST` to
a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

PAIRS = {"client": {"label": "Browser"}, "server": {"label": "Shop API"},
         "exchanges": [{"id": "a", "request": {"method": "POST", "path": "/orders", "body": {"item": "mug", "count": 2, "gift": True}},
                        "response": {"status": 201, "text": "Created", "body": {"id": 481}}},
                       {"id": "b", "request": {"path": "/new"}, "response": {"status": 200, "text": "OK"}}]}
ONE_BY_ONE = [(1, {"action": "send", "targets": ["a"]}), (1, {"action": "reply", "targets": ["a"]}), (2, {"action": "send", "targets": ["b"]}),
              (2, {"action": "reply", "targets": ["b"]}), (3, {"action": "highlight", "targets": ["a.response"]})]
SHOWN_SCRIPT = """
  return [...document.querySelectorAll(".message-card")].map((card) => ({head: card.querySelector(".message-head").textContent.trim(),
    isShown: parseFloat(getComputedStyle(card).opacity) > 0.9, isGone: parseFloat(getComputedStyle(card).opacity) < 0.05}));
"""

LABELS = ["Browser", "Shop API", "Cache", "Database", "Log"]
ROWS_SCRIPT = """
  const box = (element) => {const rect = element.getBoundingClientRect(); return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom};};
  return {cards: [...document.querySelectorAll(".message-card")].map((card) => ({...box(card), letter: parseFloat(getComputedStyle(card.querySelector(".message-head")).fontSize),
                                                                                isCut: card.querySelector(".message-head").scrollWidth > card.querySelector(".message-head").clientWidth + 1})),
          arrows: [...document.querySelectorAll(".arrow")].map(box), lines: [...document.querySelectorAll(".lifeline")].map(box)};
"""

MARKS_SCRIPT = """
  return Object.fromEntries([...document.querySelectorAll("[data-field-text]")].map((element) => [element.getAttribute("data-field-text"), element.textContent.trim()]));
"""

LINES = {"title": "bash", "lines": [{"id": "c1", "kind": "command", "text": "npm test"}, {"id": "o1", "kind": "output", "text": "12 passed"}]}
LONG_LINES = {"title": "bash", "lines": [{"id": f"l{place}", "kind": "command", "text": "x" * 60} for place in range(10)]}
LETTER_SCRIPT = """
  const body = document.querySelector(".terminal-body");
  const [first, last] = [document.querySelector(".terminal-line"), [...document.querySelectorAll(".terminal-line")].pop()];
  return {letter: parseFloat(getComputedStyle(body).fontSize), field: first.getAttribute("data-field-text"), lineHeight: first.getBoundingClientRect().height,
          isInside: last.getBoundingClientRect().bottom <= document.querySelector(".terminal").getBoundingClientRect().bottom,
          isWide: last.scrollWidth > last.clientWidth + 1};
"""


def make_party_scene(count):
    """Give me the data of `count` parties with one message and its answer between the first two, and its actions."""

    parties = [{"id": f"p{place}", "label": label} for place, label in enumerate(LABELS[:count])]
    data = {"parties": parties, "messages": [{"id": "m", "from": "p0", "to": "p1", "request": {"method": "POST", "path": "/orders", "body": {"item": "mug"}},
                                              "response": {"status": 201, "text": "Created"}}]}
    return data, [(1, {"action": "send", "targets": ["m"]}), (2, {"action": "reply", "targets": ["m"]})]


def test_the_first_request_and_its_answer_go_when_the_second_is_sent_defect():
    # Defect: both requests came to rest on one place, and both answers on another, so the second pair covered the first one.
    # Fix: the first pair goes as the second is sent, and comes back when an action names it again.
    first, second, third = probe([make_case("request_response", PAIRS, ONE_BY_ONE, SHOWN_SCRIPT, time=time) for time in (2.9, 5.9, 8.9)])
    for name, found, shown in (("after the first pair", first, ["POST /orders", "201 Created"]), ("after the second pair", second, ["/new", "200 OK"]),
                               ("once the first answer is lit up", third, ["POST /orders", "201 Created"])):
        if not found:
            continue
        harness.check(f"{name}, only {' and '.join(shown)} are seen", [card["head"] for card in found if card["isShown"]] == shown
                      and all(card["isShown"] or card["isGone"] for card in found), str(found))


def test_the_arrow_of_a_message_is_seen_beside_its_card_and_its_words_are_large_defect():
    # Defect: the card covered its arrow but for a few pixels, and with four parties in a tall frame the words were 16 px high in the upper half.
    # Fix: the arrow runs under its card, a card may reach over the lines beside it, and the rows take the height there is.
    case_list = [(count, name, frame) for count in (3, 4, 5) for name, frame in (("wide", WIDE), ("tall", TALL))]
    found_list = probe([make_case("request_response", *make_party_scene(count), ROWS_SCRIPT, resolution=frame) for count, _, frame in case_list])
    for (count, name, _), found in zip(case_list, found_list):
        if not found:
            continue
        cards, arrows = found["cards"], found["arrows"]
        case = f"{count} parties, {name} frame"
        harness.check(f"each arrow runs clear under its card, {case}", all(arrow["top"] >= card["bottom"] + 8 for card, arrow in zip(cards, arrows)), str(found))
        harness.check(f"no card covers another row's arrow, {case}", cards[1]["top"] >= arrows[0]["top"] + 8, str(found))
        harness.check(f"no first line of a card is cut, {case}", not any(card["isCut"] for card in cards), str(cards))
        harness.check(f"the words are at least {30 if name == 'wide' else 36} px high, {case}", all(card["letter"] >= (30 if name == "wide" else 36) for card in cards), str(cards))
        if name == "tall":
            line = found["lines"][0]
            harness.check(f"the two rows reach over half of the lines' height, {case}", arrows[-1]["top"] - line["top"] > 0.5 * (line["bottom"] - line["top"]), str(found))


def test_sixteen_rows_still_fit_between_the_lines():
    # Guard: eight messages with their answers leave no room under a card, so the arrow runs through the row as before.
    parties = [{"id": f"p{place}", "label": label} for place, label in enumerate(LABELS[:3])]
    data = {"parties": parties, "messages": [{"id": f"m{place}", "from": "p0", "to": "p1", "request": {"path": f"step {place}"}, "response": {"status": 200}} for place in range(8)]}
    events = [(1, {"action": "send", "targets": [f"m{place}"]}) for place in range(8)] + [(2, {"action": "reply", "targets": [f"m{place}"]}) for place in range(8)]
    for name, found in zip(("wide", "tall"), probe([make_case("request_response", data, events, ROWS_SCRIPT, resolution=frame) for frame in (WIDE, TALL)])):
        if not found:
            continue
        cards = found["cards"]
        harness.check(f"no row lies on another and the last one ends inside the lines, {name} frame",
                      all(cards[place + 1]["top"] >= cards[place]["bottom"] - 1 for place in range(15)) and cards[-1]["bottom"] <= found["lines"][0]["bottom"] + 1, str(cards))


def test_each_word_of_a_card_is_marked_with_its_own_box_defect():
    # Defect: a card was marked with its path alone, so a tap on the method, the status number or the data typed another box.
    both = probe([make_case("request_response", PAIRS, ONE_BY_ONE, MARKS_SCRIPT, time=2.9), make_case("request_response", *make_party_scene(3), MARKS_SCRIPT)])
    for owner, found in zip(("exchanges.0", "messages.0"), both):
        if not found:
            continue
        wanted = {"request.method": "POST", "request.path": "/orders", "response.status": "201", "response.text": "Created"}
        harness.check(f"the method, the path, the status and its words are marked, {owner}",
                      all(found.get(f"{owner}.{box}") == words for box, words in wanted.items()), str(found))
        harness.check(f"the data is marked, {owner}", "mug" in found.get(f"{owner}.request.body", ""), str(found))


def test_all_lines_of_an_animation_are_typed_before_it_ends_defect():
    # Defect: with several lines in one animation the last ones were still coming when it ended, so a line that was added stood half faded or not at all.
    # Fix: the lines are typed faster, as much as the animation needs, unless their own seconds are set.
    script = """return [...document.querySelectorAll(".terminal-line")].map((row) => ({opacity: parseFloat(getComputedStyle(row).opacity), letters: row.textContent.length}));"""
    lines = [{"id": f"l{place}", "kind": "output" if place % 3 == 2 else "command", "text": "x" * 40} for place in range(10)]
    found, = probe([make_case("terminal", {"lines": lines}, [(1, {"action": "type", "targets": [line["id"] for line in lines]})], script, time=2.95)])
    if found:
        harness.check("all ten lines stand whole at the end of their animation of three seconds", all(row["opacity"] > 0.98 and row["letters"] >= 40 for row in found), str(found))


def test_a_terminal_with_few_lines_writes_them_large_and_a_whole_row_opens_its_words_defect():
    # Defect: two short lines were as small as ten long ones in a wide frame, and the ground right of a command's words opened nothing.
    # Fix: the letters are as large as the lines leave room for, and the row is marked with its words' box.
    wide, tall, full = probe([make_case("terminal", LINES, [(1, {"action": "type", "targets": ["c1", "o1"]})], LETTER_SCRIPT, resolution=frame) for frame in (WIDE, TALL)]
                             + [make_case("terminal", LONG_LINES, [(1, {"action": "type", "targets": [f"l{place}" for place in range(10)]})], LETTER_SCRIPT)])
    if wide:
        harness.check("two short lines are 56 px high in a wide frame", wide["letter"] >= 56, str(wide))
        harness.check("the row itself is marked with the box of its words", wide["field"] == "lines.0.text", str(wide))
    if tall:
        harness.check("and at least 70 px in a tall one", tall["letter"] >= 70, str(tall))
    if full:
        harness.check("ten lines of 60 letters stay inside the window, each on one row",
                      full["isInside"] and not full["isWide"] and full["lineHeight"] < 2 * full["letter"], str(full))
