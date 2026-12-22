"""The places and the words of a screen recording in the studio: seen in a tall video, made, pulled and picked on the picture.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FILM = "sample:screen-recording.mp4"
MARKS = [{"id": "left", "x": 0.05, "y": 0.1, "width": 0.2, "height": 0.2, "kind": "fault", "label": "The list is too narrow"},
         {"id": "right", "x": 0.75, "y": 0.7, "width": 0.2, "height": 0.2, "kind": "strength", "label": "The boxes are easy to find"}]
DATA = {"src": FILM, "marks": MARKS, "texts": [{"id": "said", "text": "Clear at first sight", "place": "bottom_left"}]}
READ = """
  const boxOf = (selector, place = 0) => { const box = document.querySelectorAll(selector)[place]?.getBoundingClientRect(); return box ? {left: box.left, top: box.top, right: box.right, bottom: box.bottom, width: box.width, height: box.height} : null; };
  const opacityOf = (element) => parseFloat(getComputedStyle(element).opacity);
  const at = (x, y) => { for (const element of document.elementsFromPoint(x, y)) { const marked = element.closest("[data-field]"); if (marked && opacityOf(marked) > 0.05) { return [marked.getAttribute("data-field"), marked.getAttribute("data-field-text")]; } } return null; };
  const view = boxOf(".rec-view");
  const spot = (x, y) => ({x: view.left + x * view.width, y: view.top + y * view.height});
  const pull = (field, from, to) => D2V.canDragField(field) ? D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y}) : "not pulled";
"""
LABELS = READ + """
  const shown = [...document.querySelectorAll(".rec-label")].filter((label) => opacityOf(label) > 0.9);
  return {view, window: boxOf(".rec-frame", 1), labels: shown.map((label) => ({...boxOf(".rec-label", [...document.querySelectorAll(".rec-label")].indexOf(label)), words: label.textContent, size: parseFloat(getComputedStyle(label).fontSize)}))};
"""


def test_a_tall_video_writes_the_words_of_each_place_between_the_recording_and_the_window_defect():
    # Defect: a wide recording in a tall video drew no words on its places. Fix: they stand in rows of their own between the recording and the window.
    point_all = [(1, {"action": "point", "targets": ["left"]}), (1, {"action": "zoom", "targets": ["left"]}), (2, {"action": "point", "targets": ["right"], "keep": True})]
    both, one = probe([make_case("screen_recording", DATA, point_all, LABELS, resolution=TALL), make_case("screen_recording", DATA, point_all, LABELS, time=2.9, resolution=TALL)])
    harness.check("the words of the first place are shown alone at first", [label["words"] for label in one["labels"]] == ["The list is too narrow"], str(one["labels"]))
    harness.check("the words of both places are shown while both stay", len(both["labels"]) == 2, str(both["labels"]))
    for label in both["labels"]:
        harness.check(f"“{label['words']}” stands between the recording and the window", label["top"] >= both["view"]["bottom"] and label["bottom"] <= both["window"]["top"], str(both))
        harness.check(f"“{label['words']}” is large enough for a phone and stays beside the bands it cuts", label["size"] >= 34 and label["left"] >= 119 and label["right"] <= 961, str(label))
    first, second = both["labels"]
    harness.check("the two do not lie over each other", second["top"] >= first["bottom"] or first["top"] >= second["bottom"], str(both["labels"]))


def test_a_pull_over_the_bare_recording_makes_a_place_there_defect():
    # Defect: a place could be made in the form only. Fix: a pull over the recording gives the new place, the action that points at it and the thing to pick.
    script = READ + 'return {bare: at(spot(0.5, 0.5).x, spot(0.5, 0.5).y), made: pull("src", spot(0.4, 0.4), spot(0.6, 0.7)), back: pull("src", spot(0.6, 0.7), spot(0.4, 0.4)), tiny: pull("src", spot(0.4, 0.4), spot(0.405, 0.405)), isNew: D2V.makesNewPlace("src"), isOld: D2V.makesNewPlace("marks.0")};'
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        with_point, without, full = probe([
            make_case("screen_recording", DATA, [(1, {"action": "play"}), (2, {"action": "point", "targets": ["left"]})], script, time=5.9, resolution=frame),
            make_case("screen_recording", {"src": FILM}, [(1, {"action": "play"}), (2, {"action": "pause"})], script, time=5.9, resolution=frame),
            make_case("screen_recording", {**DATA, "marks": [{**MARKS[0], "id": f"m{number}"} for number in range(6)]}, [(1, {"action": "play"})], script, resolution=frame)])
        harness.check(f"the bare recording is a thing of its own, {frame_name}", with_point["bare"] == ["src", "src"], str(with_point["bare"]))
        place = with_point["made"]["marks"][-1]
        harness.check(f"the place has the size of the pull, {frame_name}", [place[key] for key in ("x", "y", "width", "height")] == [0.4, 0.4, 0.2, 0.3], str(place))
        harness.check(f"a pull the other way makes the same place, {frame_name}", with_point["back"] == with_point["made"], str(with_point["back"]))
        harness.check(f"the action that points already points at it too, {frame_name}", with_point["made"]["animations.1.events.0.targets"] == ["left", place["id"]] and with_point["made"]["picks"] == "marks.2", str(with_point["made"]))
        harness.check(f"with no such action the animation gets one, {frame_name}", without["made"]["animations.1.events.1"] == {"action": "point", "targets": [without["made"]["marks"][0]["id"]]}, str(without["made"]))
        harness.check(f"a pull too small to see says so, {frame_name}", list(with_point["tiny"]) == ["note"], str(with_point["tiny"]))
        harness.check(f"a seventh place is refused in words, {frame_name}", list(full["made"]) == ["note"] and "6" in full["made"]["note"], str(full["made"]))
        harness.check(f"only the recording makes new places, {frame_name}", with_point["isNew"] is True and with_point["isOld"] is False, str(with_point))


def test_a_place_pulled_while_the_view_is_moved_in_follows_the_pointer_defect():
    # Defect: in a view moved in 3 times, a place went 3 times as far as the pointer. Fix: the pull is read in the size the recording is drawn at now.
    script = READ + 'return pull("marks.0", spot(0.1, 0.2), spot(0.15, 0.25));'
    pulled = probe([make_case("screen_recording", DATA, [(1, {"action": "point", "targets": ["left"]}), (1, {"action": "zoom", "targets": ["left"]})], script, time=2.9)])[0]
    harness.check("the place moves as far as the pointer", pulled == {"marks.0.x": 0.1, "marks.0.y": 0.15}, str(pulled))


def test_a_place_out_of_sight_is_moved_into_view_when_it_is_pointed_at_defect():
    # Defect: with the view moved in on one place, the next one pointed at stood outside the picture. Fix: the view goes to it.
    script = READ + """const mark = spot(0.75, 0.7); const end = spot(0.95, 0.9); const frame = boxOf(".rec-frame");
      return {zoom: view.width / boxOf(".rec-pen-window").width, isSeen: mark.x >= frame.left - 1 && mark.y >= frame.top - 1 && end.x <= frame.right + 1 && end.y <= frame.bottom + 1};"""
    events = [(1, {"action": "point", "targets": ["left"]}), (1, {"action": "zoom", "targets": ["left"]}), (2, {"action": "point", "targets": ["right"]}), (3, {"action": "pause"})]
    found = probe([make_case("screen_recording", DATA, events, script, time=5.9)])[0]
    harness.check("the second place is wholly in the picture, still moved in", found["isSeen"] and found["zoom"] > 1.2, str(found))


def test_words_over_the_recording_are_a_thing_that_is_pulled_to_another_corner_defect():
    # Defect: the words had no box of their own and could not be moved. Fix: they are marked, and a pull puts them in the corner they are let go in.
    script = READ + """const box = boxOf(".rec-text"); const middle = {x: box.left + box.width / 2, y: box.top + box.height / 2};
      const to = (x, y) => pull("texts.0", middle, {x: innerWidth * x, y: innerHeight * y});
      return {found: at(middle.x, middle.y), corner: to(0.9, 0.1), middle: to(0.5, 0.5), foot: to(0.5, 0.9), same: to(0.1, 0.9)};"""
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("screen_recording", DATA, [(1, {"action": "text", "targets": ["said"]})], script, resolution=frame)])[0]
        harness.check(f"a press on the words finds them, {frame_name}", found["found"] == ["texts.0", "texts.0.text"], str(found["found"]))
        harness.check(f"the pull names the corner, {frame_name}", [found["corner"], found["middle"], found["foot"]] == [{"texts.0.place": "top_right"}, {"texts.0.place": "middle"}, {"texts.0.place": "bottom"}], str(found))
        harness.check(f"a pull inside the same corner changes nothing, {frame_name}", found["same"] is None, str(found["same"]))
    tag = {**DATA, "texts": [{"id": "said", "text": "1986", "place": "top_left"}]}
    marked = probe([make_case("screen_recording", tag, [(1, {"action": "text", "targets": ["said"]})], 'return [...document.querySelectorAll("[data-field=\\"texts.0\\"]")].length;')])[0]
    harness.check("the tag at the top left is marked too", marked >= 1, str(marked))


def test_the_last_animation_is_shown_moved_in_and_not_after_the_view_went_out_again_defect():
    # Defect: the studio showed the last animation at its end, where the view is out again, so "Zoom in on a place" seemed to do nothing. Fix: the page names the second before.
    script = "return D2V.findAnimationMoment(3, 9);"
    zoomed, still = probe([make_case("screen_recording", DATA, [(1, {"action": "play"}), (3, {"action": "zoom", "targets": ["left"]})], script),
                           make_case("screen_recording", DATA, [(1, {"action": "play"}), (3, {"action": "point", "targets": ["left"]})], script)])
    harness.check("the picture is taken while the view is moved in", 6.5 < zoomed < 7.5, str(zoomed))
    harness.check("a scene with no zoom is shown at its end", still == 9, str(still))
