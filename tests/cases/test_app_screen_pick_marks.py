"""The `app_screen` page marks each thing it draws with its place in the scene's data (`elements.2`, its words
`elements.2.text`), so a tap on a heading, a field, a button, a chat message or a notice opens that thing in the studio's
form, and a thing dragged up or down stands where it is dropped among the others. The contract names a thing by its words,
numbers the things a `show` makes appear, and the tool search finds the tool by "login", "website" and "sign in". Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

import config
from services import web_template_contract_service
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

LOGIN = {"device": "browser", "url": "shop.example/login",
         "elements": [{"id": "h", "kind": "heading", "text": "Welcome back"},
                      {"id": "email", "kind": "input", "placeholder": "Email", "text": "sam@example.com"},
                      {"id": "go", "kind": "button", "text": "Sign in"},
                      {"id": "ok", "kind": "notice", "tone": "success", "text": "Signed in"}]}
EVENTS = [(1, {"action": "show", "targets": ["h", "email", "go"]}), (2, {"action": "type", "targets": ["email"]}),
          (3, {"action": "click", "targets": ["go"]}), (3, {"action": "show", "targets": ["ok"]})]

SCRIPT = """
  const marks = [...document.querySelectorAll("[data-field]")].map((element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")]);
  const middleOf = (field) => {
    const box = document.querySelector(`[data-field="${field}"]`).getBoundingClientRect();
    return {x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drop = (field, onField) => {
    const from = middleOf(field);
    const to = middleOf(onField);
    return window.D2V.canDrag() ? window.D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y}) : "no drag";
  };
  const ids = (values) => (values && values.elements ? values.elements.map((element) => element.id) : values);
  return {marks, pieceCount: document.querySelectorAll("[data-piece]").length,
          headingOnButton: ids(drop("elements.0", "elements.2")), noticeOnHeading: ids(drop("elements.3", "elements.0")),
          buttonOnItself: drop("elements.2", "elements.2")};
"""


def test_each_thing_is_marked_and_a_thing_dropped_at_another_height_moves_there():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("app_screen", LOGIN, EVENTS, SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        marks = sorted(tuple(mark) for mark in found["marks"])
        harness.check(f"each thing is marked with its place and its words, {frame_name} frame",
                      marks == [*((f"elements.{index}", f"elements.{index}.text") for index in range(4)), ("url", "url")], str(marks))
        harness.check(f"the app screen does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))
        harness.check(f"the heading dropped at the button's height stands third, {frame_name} frame",
                      found["headingOnButton"] == ["email", "go", "h", "ok"], str(found["headingOnButton"]))
        harness.check(f"the notice dropped at the heading's height stands first, {frame_name} frame",
                      found["noticeOnHeading"] == ["ok", "h", "email", "go"], str(found["noticeOnHeading"]))
        harness.check(f"a thing dropped at its own height changes nothing, {frame_name} frame", found["buttonOnItself"] is None,
                      str(found["buttonOnItself"]))


def test_a_button_and_a_message_have_a_colour_with_words_that_can_be_read_defect():
    # Defect: every button was blue and no box changed it. Fix: a button and a message take a colour, and dark or white words on it.
    data = {"device": "phone", "elements": [{"id": "go", "kind": "button", "text": "Order", "colour": "#ffe14d"},
                                            {"id": "hi", "kind": "message", "side": "right", "text": "Hello", "colour": "#14532d"}, {"id": "plain", "kind": "button", "text": "Back"}]}
    script = """const read = (selector, at = 0) => { const style = getComputedStyle(document.querySelectorAll(selector)[at]); return [style.backgroundColor, style.color]; };
                return [read(".el-button"), read(".el-message"), read(".el-button", 1)];"""
    found = probe([make_case("app_screen", data, [(1, {"action": "show", "targets": ["go", "hi", "plain"]})], script)])[0]
    harness.check("the colours are drawn, the words on them readable, and a button without one stays blue",
                  found == [["rgb(255, 225, 77)", "rgb(15, 23, 42)"], ["rgb(20, 83, 45)", "rgb(255, 255, 255)"], ["rgb(37, 99, 235)", "rgb(255, 255, 255)"]], str(found))


def test_the_app_screen_contract_names_a_thing_by_its_words_and_numbers_what_shows_in_order():
    # Defect: the form headed each thing "Things on the screen 3", and the buttons of "show" carried no order numbers.
    contract = web_template_contract_service.load_web_template_contracts()["app_screen"]
    elements = contract.data_schema["properties"]["elements"]
    harness.check("a thing is named by its text in the studio", elements.get("shown_text") == "text", str(elements.get("shown_text")))
    harness.check("the things a show makes appear are numbered in order", contract.actions["show"].get("ordered_targets") is True,
                  str(contract.actions["show"]))


def test_the_tool_search_finds_the_app_screen_by_login_website_and_sign_in():
    # Defect: "login form" and "website" found no tool, though the app screen draws exactly that.
    raw = json.loads((config.WEB_TEMPLATES_DIR / "app_screen.contract.json").read_text(encoding="utf-8"))
    searchable = f"{raw['hint']} {raw['use_for']}".lower()
    for words in ("login", "login form", "website", "sign in"):
        harness.check(f"the app screen's searchable text holds '{words}'", words in searchable, searchable)
