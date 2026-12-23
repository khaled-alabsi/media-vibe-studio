"""The `request_response` page: it marks each party and each message card with its place in the scene's data (list numbers counted
from 0), it draws any number of parties (up to five) with messages from any party to any other, one row under the other in the list's
order, and the contract's actions have menu words a teacher reads. Each case is read from the page's own picture in a wide and in a tall
frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import copy

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

from models.validation_report import ValidationReport
from services import web_template_contract_service

OLD_SCENE = {"client": {"label": "Browser"}, "server": {"label": "Shop API"},
             "exchanges": [{"id": "order", "request": {"method": "POST", "path": "/orders", "body": {"item": "mug"}},
                            "response": {"status": 201, "text": "Created", "body": {"id": 481}}}]}
OLD_EVENTS = [(1, {"action": "send", "targets": ["order"]}), (2, {"action": "reply", "targets": ["order"]})]

THREE_PARTIES = {"parties": [{"id": "web", "label": "Browser"}, {"id": "api", "label": "Shop API"}, {"id": "db", "label": "Database", "icon": "database"}],
                 "messages": [{"id": "m1", "from": "web", "to": "api", "request": {"method": "POST", "path": "/orders", "body": {"item": "mug"}},
                               "response": {"status": 201, "text": "Created", "body": {"id": 481}}},
                              {"id": "m2", "from": "api", "to": "db", "request": {"method": "SQL", "path": "INSERT order"}, "response": {"status": 200, "text": "OK"}},
                              {"id": "m3", "from": "db", "to": "web", "request": {"method": "PUSH", "path": "/stock"}}]}
IN_ORDER = [(1, {"action": "send", "targets": ["m1"]}), (1, {"action": "reply", "targets": ["m1"]}), (2, {"action": "send", "targets": ["m2"]}),
            (2, {"action": "reply", "targets": ["m2"]}), (3, {"action": "send", "targets": ["m3"]})]
# the second message is sent first: the rows still stand in the list's order
OUT_OF_ORDER = [(1, {"action": "send", "targets": ["m2"]}), (2, {"action": "send", "targets": ["m1"]})]

MARKS_SCRIPT = """
  return [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"), text: element.textContent,
    textPath: element.getAttribute("data-field-text"), width: element.getBoundingClientRect().width, isCard: element.classList.contains("message-card"),
    pieces: document.querySelectorAll("[data-piece]").length}));
"""

DRAWN_SCRIPT = """
  const box = (element) => {const rect = element.getBoundingClientRect(); return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
                                                                                  centre: (rect.left + rect.right) / 2, opacity: parseFloat(getComputedStyle(element).opacity)};};
  return {parties: [...document.querySelectorAll(".party.seq")].map((element) => ({...box(element), label: element.textContent.trim()})),
          lines: [...document.querySelectorAll(".lifeline")].map(box),
          cards: [...document.querySelectorAll(".message-card")].map((element) => ({...box(element), head: element.querySelector(".message-head").textContent})),
          arrows: [...document.querySelectorAll(".arrow")].map((element) => ({...box(element), side: element.classList.contains("right") ? "right" : "left"})),
          oldPairs: document.querySelectorAll(".party.client, .party.server").length};
"""


def read(data, events, script, frame):
    return probe([make_case("request_response", data, events, script, resolution=frame)])[0]


def test_the_two_party_page_marks_each_box_and_each_card_with_its_place_in_the_data():
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = read(OLD_SCENE, OLD_EVENTS, MARKS_SCRIPT, frame)
        if found is None:
            continue
        marked = {(entry["path"], entry["textPath"]) for entry in found}
        wanted = {("client", "client.label"), ("server", "server.label"),
                  *(("exchanges.0", f"exchanges.0.{box}") for box in ("request.method", "request.path", "request.body", "response.status", "response.text", "response.body"))}
        harness.check(f"the client, the server, the request card and the response card are marked, each with its words' place, {frame_name} frame",
                      marked == wanted, f"marked {sorted(marked)}, wanted {sorted(wanted)}")
        harness.check(f"a card's top line is marked as well as the card, {frame_name} frame",
                      any(entry["text"] == "POST /orders" and not entry["isCard"] for entry in found)
                      and any(entry["text"] == "201 Created" and not entry["isCard"] for entry in found), str([(e["path"], e["text"]) for e in found]))
        harness.check(f"every marked part has a box and the page does not use data-piece, {frame_name} frame",
                      all(entry["width"] > 0 for entry in found) and found[0]["pieces"] == 0, str(found))


def test_the_page_with_parties_marks_each_party_and_each_message_by_its_list_number():
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = read(THREE_PARTIES, IN_ORDER, MARKS_SCRIPT, frame)
        if found is None:
            continue
        marked = {(entry["path"], entry["textPath"]) for entry in found}
        wanted = {("parties.0", "parties.0.label"), ("parties.1", "parties.1.label"), ("parties.2", "parties.2.label"),
                  *(("messages.0", f"messages.0.{box}") for box in ("request.method", "request.path", "request.body", "response.status", "response.text", "response.body")),
                  *(("messages.1", f"messages.1.{box}") for box in ("request.method", "request.path", "response.status", "response.text")),
                  ("messages.2", "messages.2.request.method"), ("messages.2", "messages.2.request.path")}
        harness.check(f"each party and each message card is marked with its place and its words' place, {frame_name} frame",
                      marked == wanted, f"marked {sorted(marked)}, wanted {sorted(wanted)}")


def test_three_parties_stand_in_a_row_and_each_message_goes_from_its_sender_to_its_receiver():
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = read(THREE_PARTIES, IN_ORDER, DRAWN_SCRIPT, frame)
        if found is None:
            continue
        parties, lines, cards = found["parties"], found["lines"], found["cards"]
        harness.check(f"the page draws a box and a line for each of the three parties, in the list's order, {frame_name} frame",
                      [party["label"] for party in parties] == ["Browser", "Shop API", "Database"] and len(lines) == 3
                      and all(abs(party["centre"] - line["centre"]) < 4 for party, line in zip(parties, lines))
                      and parties[0]["centre"] < parties[1]["centre"] < parties[2]["centre"], str(found))
        harness.check(f"the old client and server boxes are not drawn, {frame_name} frame", found["oldPairs"] == 0, str(found["oldPairs"]))
        heads = [card["head"] for card in cards]
        harness.check(f"the five cards are POST /orders, 201 Created, SQL INSERT order, 200 OK and PUSH /stock in the list's order, answer after message, {frame_name} frame",
                      heads == ["POST /orders", "201 Created", "SQL INSERT order", "200 OK", "PUSH /stock"], str(heads))
        harness.check(f"every card is shown once the messages are sent, {frame_name} frame", all(card["opacity"] > 0.99 for card in cards), str(cards))
        # the card of a message rests between its sender's and its receiver's lines
        between = [(0, 1), (1, 0), (1, 2), (2, 1), (2, 0)]
        harness.check(f"each card rests between the lines of its sender and its receiver, {frame_name} frame",
                      len(lines) == 3 and all(min(lines[a]["centre"], lines[b]["centre"]) < card["centre"] < max(lines[a]["centre"], lines[b]["centre"])
                                              for card, (a, b) in zip(cards, between)), str([(card["centre"], pair) for card, pair in zip(cards, between)]))
        harness.check(f"the database's message to the browser is an arrow pointing left across all three lines, {frame_name} frame",
                      len(found["arrows"]) == 5 and found["arrows"][4]["side"] == "left"
                      and found["arrows"][4]["right"] - found["arrows"][4]["left"] > lines[2]["centre"] - lines[0]["centre"] - 4, str(found["arrows"]))


def test_messages_stand_one_under_the_other_in_the_list_order_whatever_order_they_are_sent_in():
    # the first message of the list is the top row, even when it is sent after the second
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = read(THREE_PARTIES, OUT_OF_ORDER, DRAWN_SCRIPT, frame)
        if found is None:
            continue
        tops = {card["head"]: card["top"] for card in found["cards"]}
        harness.check(f"POST /orders (the first message) stands above SQL INSERT order (the second), {frame_name} frame",
                      len(tops) == 5 and tops["POST /orders"] < tops["SQL INSERT order"] < tops["PUSH /stock"], str(tops))


def test_a_scene_with_parties_is_valid_and_the_actions_have_menu_words():
    contract = web_template_contract_service.load_web_template_contracts()["request_response"]
    harness.check("send, reply and highlight each have the words the action menu shows",
                  [contract.actions[name].get("menu_title") for name in ("send", "reply", "highlight")] == ["Send a request", "Answer it", "Make it stand out"],
                  str({name: action.get("menu_title") for name, action in contract.actions.items()}))
    for name, data, events in (("a scene with parties", THREE_PARTIES, [{"animation": 1, "action": "send", "targets": ["m3"]},
                                                                        {"animation": 2, "action": "highlight", "targets": ["m1.response"]}]),
                               ("the old scene with its client and server", OLD_SCENE, [{"animation": 1, "action": "send", "targets": ["order"]}])):
        report = ValidationReport("request_response")
        web_template_contract_service.check_scene("request_response", copy.deepcopy(data), events, report)
        harness.check(f"{name} passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    report = ValidationReport("request_response")
    web_template_contract_service.check_scene("request_response", {"parties": THREE_PARTIES["parties"]}, [], report)
    harness.check("parties with no messages are refused", not report.ok, "accepted")
    report = ValidationReport("request_response")
    web_template_contract_service.check_scene("request_response", copy.deepcopy(THREE_PARTIES), [{"animation": 1, "action": "send", "targets": ["nope"]}], report)
    harness.check("a message id the scene does not have is refused", not report.ok, "accepted")
    harness.check("the tool's description tells a teacher it holds messages between parties like a sequence chart",
                  "messages" in contract.use_for and "sequence chart" in contract.use_for, contract.use_for)
