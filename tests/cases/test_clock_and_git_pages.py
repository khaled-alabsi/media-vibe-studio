"""What the clock (`clock`) and the git history (`git_history`) mark, draw and answer for the studio: the digits of every kind of clock open the box of the
time, HEAD and the branch tags are pulled to a commit by an action, and no tag hides another. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were
to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, probe_results

FRAMES = (("wide", WIDE), ("tall", TALL))
SHOW = (1, {"action": "show"})
HISTORY = {"branches": ["main", "search"],
           "commits": [{"id": "c1", "branch": "main", "message": "first page"},
                       {"id": "c2", "branch": "search", "message": "add search box", "parents": ["c1"]},
                       {"id": "c3", "branch": "search", "message": "larger letters"}]}
START = [(1, {"action": "show", "targets": ["c1"]}), (1, {"action": "branch", "targets": ["main", "c1"]}), (1, {"action": "head", "targets": ["c1"]}),
         (2, {"action": "show", "targets": ["c2", "c3"]})]
TAG_SCRIPT = """
  const tagOf = (words) => [...document.querySelectorAll(".tag")].find((tag) => tag.textContent === words);
  const readBox = (words) => { const box = tagOf(words).getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
  const middleOf = (element) => { const box = element.getBoundingClientRect(); return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  // a pull of a tag onto the dot of a commit, by the commit's place in the list
  const pull = (words, place) => {
    const from = middleOf(tagOf(words));
    const to = middleOf(document.querySelector(`circle[data-field="commits.${place}"]`));
    return window.D2V.readDrag(tagOf(words).dataset.field, {dx: to.x - from.x, dy: to.y - from.y, ...to});
  };
"""


def _probe_history(script: str, event_list: list, data: dict | None = None, time: float = 8.7) -> list:
    """Give me what the script reads from the git history in a wide and in a tall frame."""

    return probe([make_case("git_history", data or HISTORY, event_list, TAG_SCRIPT + script, time=time, resolution=frame) for _, frame in FRAMES])


def test_the_digits_of_every_clock_open_the_box_of_the_time_defect():
    # Defect: a double-click on the digits of a countdown and a stopwatch named no box. Fix: they are marked with the time that stands there.
    script = "const readout = document.querySelector('.readout'); return [readout.textContent, readout.dataset.field ?? null, readout.dataset.fieldText ?? null];"
    for mode, start, stop, start_words, stop_words in (("countdown", 300, 90, "05:00", "01:30"), ("stopwatch", 0, 75, "00:00", "01:15"), ("clock", "09:00", "10:30", "09:00", "10:30")):
        data, run = {"mode": mode, "start": start}, (2, {"action": "run", "targets": [stop]})
        first, last = probe([make_case("clock", data, [SHOW, run], script, time=moment) for moment in (2.9, 8.7)])
        harness.check(f"the digits of a {mode} open the start", first == [start_words, "start", "start"], str(first))
        harness.check(f"after a run they open where it runs to, {mode}", last == [stop_words, "animations.1.events.0", "animations.1.events.0.targets.0"], str(last))


def test_no_tag_hides_another_one_defect():
    # Defect: a tag that came onto a commit at the moment another one did was written over it, so HEAD was gone at the end of a tall scene.
    # Fix: a tag's moves are played one after another, and the last one says where it stands.
    event_list = [*START[:3], (2, {"action": "branch", "targets": ["search", "c1"]}), (3, {"action": "show", "targets": ["c2"], "at": 0.3}), (3, {"action": "head", "targets": ["c2"], "at": 0.32})]
    script = "return {head: readBox('HEAD'), search: readBox('search'), opacity: [tagOf('HEAD'), tagOf('search')].map((tag) => Number(getComputedStyle(tag).opacity))};"
    for (name, _), found in zip(FRAMES, _probe_history(script, event_list)):
        head, search = found["head"], found["search"]
        is_apart = head["right"] <= search["left"] or search["right"] <= head["left"] or head["bottom"] <= search["top"] or search["bottom"] <= head["top"]
        harness.check(f"HEAD and the branch's tag stand beside each other, {name}", is_apart, str(found))
        harness.check(f"both are seen, {name}", min(found["opacity"]) > 0.99, str(found))


def test_a_commit_shown_later_never_takes_a_tag_back_defect():
    # Defect: a commit added to the branch before the one its tag stood on took the tag back. Fix: the tag goes forward only.
    data = {**HISTORY, "commits": [*HISTORY["commits"][:1], {"id": "c4", "branch": "main", "message": "New"}, *HISTORY["commits"][1:]]}
    event_list = [(1, {"action": "show", "targets": ["c1", "c2", "c3"]}), (1, {"action": "branch", "targets": ["main", "c1"]}), (2, {"action": "fast_forward", "targets": ["main", "c3"]}),
                  (3, {"action": "show", "targets": ["c4"]})]
    script = """
      const across = innerWidth > innerHeight ? "x" : "y";
      const placeOf = (at) => middleOf(document.querySelector(`circle[data-field="commits.${at}"]`))[across];
      const tag = middleOf(tagOf("main"))[across];
      return [0, 1, 2, 3].map((at) => Math.abs(placeOf(at) - tag));
    """
    for (name, _), away_list in zip(FRAMES, _probe_history(script, event_list, data=data)):
        harness.check(f"the tag stays on the last commit, {name}", away_list.index(min(away_list)) == 3, str(away_list))


def test_head_and_a_branch_tag_are_pulled_to_another_commit_defect():
    # Defect: a pull of the "main" tag pulled the commit under it, and HEAD did not move. Fix: each is a thing of its own, moved by an action of the animation on
    # the screen: the one that put it there, or a new one.
    script = """
      return {fields: ["HEAD", "main"].map((words) => tagOf(words).dataset.field ?? null), text: tagOf("main").dataset.fieldText ?? null,
              canPull: ["HEAD", "main"].map((words) => window.D2V.canDragField(tagOf(words).dataset.field ?? "")),
              head: pull("HEAD", 1), main: pull("main", 2), stays: pull("HEAD", 0)};
    """
    for (name, _), found in zip(FRAMES, _probe_history(script, START, time=5.9)):
        harness.check(f"each tag is a thing of its own, {name}", found["fields"] == ["animations.0.events.2", "animations.0.events.1"], str(found))
        harness.check(f"a double-click on the tag names the branch, {name}", found["text"] == "branches.0", str(found))
        harness.check(f"both can be pulled, {name}", found["canPull"] == [True, True], str(found))
        head, main = found["head"] or {}, found["main"] or {}
        harness.check(f"HEAD goes there in the animation on the screen, {name}",
                      head.get("animations.1.events.1") == {"action": "head", "targets": ["c2"]} and head.get("picks") == "animations.1.events.1", str(found))
        harness.check(f"the note says where and when, {name}", head.get("note") == "HEAD moves to “add search box” in animation 2", str(found))
        harness.check(f"the branch goes there by a fast-forward, {name}", main.get("animations.1.events.1") == {"action": "fast_forward", "targets": ["main", "c3"]}, str(found))
        harness.check(f"let go on its own commit it stays, {name}", found["stays"] is None, str(found))
    for (name, _), found in zip(FRAMES, _probe_history("return {head: pull('HEAD', 1), main: pull('main', 1)};", [(1, {"action": "show"}), *START[1:3]], time=2.9)):
        harness.check(f"the action that put HEAD there is changed, {name}", (found["head"] or {}).get("animations.0.events.2.targets.0") == "c2", str(found))
        harness.check(f"so is the branch's, {name}", (found["main"] or {}).get("animations.0.events.1.targets.1") == "c2", str(found))


def test_a_refusal_names_the_commits_by_their_messages_defect():
    # Defect: "commit c4 names parent c2, which does not come before it": the person never saw these names. Fix: it says the messages and what to do.
    data = {**HISTORY, "commits": [HISTORY["commits"][1], HISTORY["commits"][0]]}
    [found] = probe_results([make_case("git_history", data, [(1, {"action": "show"})], "return true;")])
    words = str(found.get("error"))
    harness.check("the refusal names both messages", "“add search box”" in words and "“first page”" in words and "c1" not in words, words)
