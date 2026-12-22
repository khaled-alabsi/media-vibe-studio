"""The `layer_stack` page in the studio: the packet is a thing of its own, a layer has a colour, and the words are large enough.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
STACK = {"layers": [{"id": "app", "name": "Application", "note": "HTTP: GET /home", "style": "#ff8800"}, {"id": "transport", "name": "Transport", "note": "TCP: port 443"},
                    {"id": "internet", "name": "Internet", "note": "IP: 10.0.0.7"}, {"id": "link", "name": "Link", "note": "Ethernet frame"}]}
EVENTS = [(1, {"action": "show"}), (2, {"action": "down", "targets": ["GET /home", "transport"]}), (3, {"action": "down", "targets": ["GET /home", "transport"]})]

SCRIPT = """
  const payload = document.querySelector(".payload");
  const packet = document.querySelector(".packet").getBoundingClientRect();
  const layerList = [...document.querySelectorAll(".layer")];
  const readWords = (element) => { const range = document.createRange(); range.selectNodeContents(element); return range.getBoundingClientRect(); };
  const wordList = [...document.querySelectorAll(".layer-name, .layer-note")].map(readWords);
  const covers = wordList.some((words) => words.right > packet.left && words.left < packet.right && words.bottom > packet.top && words.top < packet.bottom);
  const layer = layerList[1].getBoundingClientRect();
  return {field: payload.getAttribute("data-field"), textField: payload.getAttribute("data-field-text"), covers,
          isAtLayer: Math.abs((packet.top + packet.bottom) / 2 - (layer.top + layer.bottom) / 2) < 3,
          colour: getComputedStyle(layerList[0]).borderLeftColor, notePx: parseFloat(getComputedStyle(document.querySelector(".layer-note")).fontSize), width: layer.width};
"""


def test_the_packet_is_a_thing_of_its_own_defect():
    # Defect: the packet was marked nowhere, so words typed on it named the layer behind it. Fix: it is marked with its action's words.
    for (frame_name, _), found in zip(FRAMES, probe([make_case("layer_stack", STACK, EVENTS, SCRIPT, resolution=frame) for _, frame in FRAMES])):
        read = [found["field"], found["textField"]]
        harness.check(f"the packet opens its own words, {frame_name} frame", read == ["animations.1.events.0", "animations.1.events.0.targets.0"], str(read))
        harness.check(f"the packet lies on no word of a layer, {frame_name} frame", not found["covers"], str(found))
        # a layer taken away can leave two animations stopping at the same one: the second leaves the packet where it stands
        harness.check(f"a packet sent to the layer it is at stays there, {frame_name} frame", found["isAtLayer"], str(found))
        harness.check(f"a layer has the colour given, {frame_name} frame", found["colour"] == "rgb(255, 136, 0)", found["colour"])


def test_one_stack_fills_a_wide_frame_with_words_that_can_be_read_defect():
    # Defect: one stack took under half the frame's width, with notes of 30 px.
    found = probe([make_case("layer_stack", STACK, EVENTS, SCRIPT)])[0]
    harness.check("the stack is 1200 px wide", round(found["width"]) == 1200, str(found["width"]))
    harness.check("a note is 34 px high", found["notePx"] == 34, str(found["notePx"]))
