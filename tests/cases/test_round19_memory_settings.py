"""What a teacher can set on the memory picture: each setting is read from the page's own picture, so a setting the page
ignores fails here. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, EDGE, STROKES, TALL, make_case, probe, rgb

MEMORY_SCRIPT = """
  const px = (value) => parseFloat(value);
  const boxOf = (element) => {
    const rect = element.getBoundingClientRect();
    const style = getComputedStyle(element);
    return {text: element.textContent, left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom, width: rect.width, height: rect.height,
            border: style.borderTopColor, radius: style.borderTopLeftRadius, visibility: style.visibility, fontSize: px(style.fontSize)};
  };
  const frames = [...document.querySelectorAll(".frame")].map(boxOf);
  const objects = [...document.querySelectorAll(".object")].map(boxOf);
  const titles = [...document.querySelectorAll(".area-title")].map(boxOf);
  const arrows = [...document.querySelectorAll("#arrows path.pointer")].map((path) => ({stroke: path.getAttribute("stroke"), width: path.getAttribute("stroke-width"),
    marker: path.getAttribute("marker-end"), d: path.getAttribute("d")}));
  const markers = [...document.querySelectorAll("#arrows marker")].map((marker) => ({id: marker.id, size: marker.getAttribute("markerWidth"), fill: marker.querySelector("path").getAttribute("fill")}));
  const fontOf = (selector) => { const element = document.querySelector(selector); return element ? px(getComputedStyle(element).fontSize) : null; };
  return {frames, objects, titles, arrows, markers, nameSize: fontOf(".frame-name"), slotSize: fontOf(".slot")};
"""

MEMORY = {"frames": [{"id": "main", "name": "main", "slots": [{"id": "count", "name": "count", "value": 3}, {"id": "user", "name": "user", "points_to": "u1"}]},
                     {"id": "greet", "name": "greet", "slots": [{"id": "who", "name": "who", "points_to": "u1"}]}],
          "objects": [{"id": "u1", "text": "User"}, {"id": "u2", "text": "Temp"}, {"id": "u3", "text": "Log"}]}
EVENTS = [(1, {"action": "show", "targets": ["main", "u1", "u2", "u3"]}), (2, {"action": "push", "targets": ["greet"]}),
          (3, {"action": "highlight", "targets": ["u1"]}), (3, {"action": "free", "targets": ["u2"]})]


def read(data, resolution=None):
    return make_case("memory", data, EVENTS, MEMORY_SCRIPT, **({"resolution": resolution} if resolution else {}))


def test_a_memory_picture_with_no_setting_is_drawn_as_it_always_was_defect():
    # Defect guard: the new settings must not change a picture that names none of them.
    (found,) = probe([read(MEMORY)])
    if not found:
        return
    harness.check("the two areas are called Stack and Heap", [title["text"] for title in found["titles"]] == ["Stack", "Heap"], str(found["titles"]))
    harness.check("a frame is 520 px wide and an object 420 px, the stack on the left", found["frames"][0]["width"] == 520 and found["objects"][0]["width"] == 420
                  and found["frames"][0]["right"] < found["objects"][0]["left"], str([found["frames"][0], found["objects"][0]]))
    harness.check("the newest frame stands on top", found["frames"][1]["top"] < found["frames"][0]["top"], str(found["frames"]))
    harness.check("an object has rounded corners", found["objects"][0]["radius"] == "12px", str(found["objects"][0]))
    harness.check("an arrow is the look's grey and 4 px wide", all(arrow["stroke"] == EDGE and arrow["width"] == "4" for arrow in found["arrows"]) and len(found["arrows"]) == 2,
                  str(found["arrows"]))
    harness.check("a lit object is the highlight colour and a freed one red", found["objects"][0]["border"] == rgb(ACCENT) and found["objects"][1]["border"] == rgb(CROSS),
                  str(found["objects"]))


def test_the_memory_words_above_the_areas_can_be_changed_defect():
    # Defect: the words "Stack" and "Heap" were fixed. Fix: `areas.stack_title` and `heap_title`; an empty text hides one.
    named, hidden = probe([read({**MEMORY, "areas": {"stack_title": "Stapel", "heap_title": "Halde"}}), read({**MEMORY, "areas": {"stack_title": "", "heap_title": "Halde"}})])
    if not (named and hidden):
        return
    harness.check("the words above the areas are the teacher's own", [title["text"] for title in named["titles"]] == ["Stapel", "Halde"], str(named["titles"]))
    harness.check("an empty text leaves that area without a title", [title["text"] for title in hidden["titles"]] == ["Halde"], str(hidden["titles"]))


def test_either_memory_area_can_be_hidden_resized_or_put_first_defect():
    # Defect: the stack and the heap were always both drawn, one size, the stack first. Fix: `areas.show_stack`,
    # `show_heap`, `stack_width`, `heap_width`, `heap_side` and `stack_grows`.
    no_stack, no_heap, narrow, wide, left, bottom = probe([read({**MEMORY, "areas": areas}) for areas in
        ({"show_stack": False}, {"show_heap": False}, {"stack_width": "narrow", "heap_width": "narrow"}, {"stack_width": "wide", "heap_width": "wide"},
         {"heap_side": "left"}, {"stack_grows": "bottom"})])
    if not all((no_stack, no_heap, narrow, wide, left, bottom)):
        return
    visible = lambda boxes: [box for box in boxes if box["visibility"] != "hidden"]
    harness.check("with no stack only the heap's title and objects show", visible(no_stack["frames"]) == [] and len(visible(no_stack["objects"])) == 3
                  and [title["text"] for title in no_stack["titles"]] == ["Heap"] and no_stack["arrows"] == [], str(no_stack))
    harness.check("the heap then stands in the middle", abs((no_stack["objects"][0]["left"] + no_stack["objects"][0]["right"]) / 2 - 960) < 5, str(no_stack["objects"][0]))
    harness.check("with no heap only the stack's title and frames show", visible(no_heap["objects"]) == [] and len(visible(no_heap["frames"])) == 2
                  and [title["text"] for title in no_heap["titles"]] == ["Stack"] and no_heap["arrows"] == [], str(no_heap))
    harness.check("the stack then stands in the middle", abs((no_heap["frames"][0]["left"] + no_heap["frames"][0]["right"]) / 2 - 960) < 5, str(no_heap["frames"][0]))
    harness.check("narrow areas are narrower than 520 and 420 px, wide ones wider", narrow["frames"][0]["width"] < 520 < wide["frames"][0]["width"]
                  and narrow["objects"][0]["width"] < 420 < wide["objects"][0]["width"], str([narrow["frames"][0], wide["frames"][0], narrow["objects"][0], wide["objects"][0]]))
    harness.check("the heap can stand left of the stack", left["objects"][0]["right"] < left["frames"][0]["left"], str([left["objects"][0], left["frames"][0]]))
    harness.check("the arrows then run leftwards into the objects' right side", len(left["arrows"]) == 2 and all(
        float(arrow["d"].split(" ")[-2]) < float(arrow["d"].split(" ")[1]) for arrow in left["arrows"]), str(left["arrows"]))
    harness.check("with the newest frame at the bottom the second frame is under the first", bottom["frames"][1]["top"] > bottom["frames"][0]["top"], str(bottom["frames"]))


def test_a_tall_memory_picture_keeps_the_heap_below_whatever_the_teacher_sets_defect():
    # Defect guard: a tall frame stacks the two areas; `heap_side` left must not break that.
    (found,) = probe([read({**MEMORY, "areas": {"heap_side": "left", "stack_width": "wide"}}, TALL)])
    if not found:
        return
    harness.check("the heap stands under the stack in a tall frame", found["objects"][0]["top"] > found["frames"][0]["bottom"], str([found["frames"][0], found["objects"][0]]))


def test_the_memory_colours_shapes_and_widths_can_be_set_defect():
    # Defect: the frames, objects and arrows had one look. Fix: a frame's and an object's `style`, a variable's
    # `arrow_colour`, and `look.object_shape`, `line_width`, `lit_colour` and `freed_colour`.
    coloured = {**MEMORY, "frames": [{**MEMORY["frames"][0], "style": "success"},
                                     {**MEMORY["frames"][1], "slots": [{"id": "who", "name": "who", "points_to": "u1", "arrow_colour": "warning"}]}],
                "objects": [MEMORY["objects"][0], MEMORY["objects"][1], {"id": "u3", "text": "Log", "style": "#112233"}]}
    styled, looked, oval, square, thick, thin = probe([read(coloured), read({**MEMORY, "look": {"lit_colour": "danger", "freed_colour": "#223344"}}),
                                                       read({**MEMORY, "look": {"object_shape": "oval"}}), read({**MEMORY, "look": {"object_shape": "square"}}),
                                                       read({**MEMORY, "look": {"line_width": "thick"}}), read({**MEMORY, "look": {"line_width": "thin"}})])
    if not all((styled, looked, oval, square, thick, thin)):
        return
    harness.check("a frame takes a colour", styled["frames"][0]["border"] == rgb(STROKES["success"]), str(styled["frames"][0]))
    harness.check("an object takes a colour of the teacher's own", styled["objects"][2]["border"] == "rgb(17, 34, 51)", str(styled["objects"][2]))
    arrow_colours = sorted(arrow["stroke"] for arrow in styled["arrows"])
    harness.check("a variable's arrow takes its own colour and the others stay grey", arrow_colours == sorted([EDGE, STROKES["warning"]]), str(styled["arrows"]))
    harness.check("the coloured arrow has a head of its colour", any(marker["fill"] == STROKES["warning"] for marker in styled["markers"]), str(styled["markers"]))
    harness.check("the lit object and the freed object take the colours named", looked["objects"][0]["border"] == rgb(CROSS) and looked["objects"][1]["border"] == "rgb(34, 51, 68)",
                  str(looked["objects"]))
    harness.check("an oval object is an ellipse and a square one has square corners", oval["objects"][0]["radius"] == "50%" and square["objects"][0]["radius"] == "0px",
                  str([oval["objects"][0]["radius"], square["objects"][0]["radius"]]))
    harness.check("a thick arrow is 6 px and a thin one 2 px, the head keeping its size", all(arrow["width"] == "6" for arrow in thick["arrows"])
                  and all(arrow["width"] == "2" for arrow in thin["arrows"]) and abs(float(thick["markers"][0]["size"]) * 6 - 28) < 1e-6, str([thick["arrows"], thick["markers"]]))


def test_the_memory_text_size_changes_its_words_defect():
    # Defect: the memory picture had no size of the words. Fix: `text_size` small, normal or large.
    small, normal, large = probe([read({**MEMORY, "text_size": size}) for size in ("small", "normal", "large")])
    if not (small and normal and large):
        return
    for name, getter in (("frame names", lambda found: found["nameSize"]), ("variables", lambda found: found["slotSize"]),
                         ("objects", lambda found: found["objects"][0]["fontSize"]), ("area titles", lambda found: found["titles"][0]["fontSize"])):
        sizes = [getter(found) for found in (small, normal, large)]
        harness.check(f"the {name} are smaller when small and larger when large", sizes[0] < sizes[1] < sizes[2], str(sizes))
