"""What the pie and the counted dots (`unit_chart`) draw and mark for the studio: six slices with colours that are seen, shares that add
up to 100, the figure in the centre as a thing of its own, a dot and a legend entry that belong to their group, and a colour of its own for
each group. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import CROSS, STROKES, TALL, WIDE, make_case, probe, rgb

SHOW = [(1, {"action": "show"})]
FRAMES = (("wide", WIDE), ("tall", TALL))

PIE_SCRIPT = """
  const marksOf = (selector) => [...document.querySelectorAll(selector)].map((one) => [one.dataset.field ?? "", one.dataset.fieldText ?? ""]);
  return {
    colours: [...document.querySelectorAll("svg path")].map((one) => getComputedStyle(one).fill),
    shares: [...document.querySelectorAll(".slice-label .share")].map((one) => one.textContent.trim()),
    centre: marksOf(".centre-text span"), caption: marksOf(".centre-text small"),
    beside: [...document.querySelectorAll(".centre-text span, .centre-text small")].map((one) => {
      const box = one.getBoundingClientRect();
      const words = document.createRange();
      words.selectNodeContents(one);
      return Math.round(box.width - words.getBoundingClientRect().width);
    }),
  };
"""

DOTS_SCRIPT = """
  const markOf = (one) => [one.dataset.field ?? "", one.dataset.fieldText ?? ""];
  const hitOf = (one) => {
    const box = one.getBoundingClientRect();
    const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)?.closest("[data-field]");
    return hit ? hit.dataset.field : "";
  };
  const figures = [...document.querySelectorAll("#stage svg circle, #stage svg rect")];
  const entries = [...document.querySelectorAll(".unit-legend-entry")];
  return {
    marks: figures.map(markOf), hits: figures.map(hitOf), fills: figures.map((one) => getComputedStyle(one).fill),
    entries: entries.map(markOf), entryHits: entries.map(hitOf),
    counts: [...document.querySelectorAll(".unit-legend-count")].map(markOf),
    words: entries.map((one) => one.textContent.trim()),
  };
"""


def _slices(value_list: list) -> dict:
    return {"slices": [{"id": f"s{at}", "label": f"Part {at + 1}", "value": value} for at, value in enumerate(value_list)]}


def _dots(**extra) -> dict:
    data = {"total": 10, "icon": "dot", "caption": "**6 of 10** commuters cycle",
            "groups": [{"id": "cycle", "count": 6, "label": "Cycle"}, {"id": "train", "count": 3, "label": "Train"}]}
    data.update(extra)

    return data


def test_the_sixth_slice_is_seen_defect():
    # Defect: the sixth slice asked for a colour no look has, and was drawn black on a dark ground. Fix: it takes the look's red.
    found = probe([make_case("pie", _slices([10] * 6), SHOW, PIE_SCRIPT)])[0]
    if not found:
        return
    expected = [rgb(STROKES[name]) for name in ("primary", "secondary", "success", "warning", "muted")] + [rgb(CROSS)]
    harness.check("the six slices take the look's six colours", found["colours"] == expected, f"{found['colours']} against {expected}")


def test_the_shares_a_pie_shows_make_100_defect():
    # Defect: 31, 19, 15 and 15 read 39%, 24%, 19% and 19%, which is 101. Fix: the slice whose share is hurt least gives the odd percent.
    case_list = [
        ("one too many", _slices([31, 19, 15, 15]), ["38%", "24%", "19%", "19%"]),
        ("one too few", _slices([33.4, 33.3, 33.3]), ["34%", "33%", "33%"]),
        ("two equal slices stay equal", _slices([1, 1, 1]), ["33%", "33%", "33%"]),
        ("shares typed as percents stay as typed", _slices([39, 24, 19, 19]), ["39%", "24%", "19%", "19%"]),
        ("shares that make 100 stay", _slices([52, 21, 27]), ["52%", "21%", "27%"]),
        ("a tiny slice is never nothing", _slices([100000, 1]), ["100%", "<1%"]),
        ("one decimal", {**_slices([31, 19, 15, 15]), "labels": {"percent_decimals": 1}}, None),
    ]
    found_list = probe([make_case("pie", data, SHOW, PIE_SCRIPT) for _, data, _ in case_list])
    for (name, _, expected), found in zip(case_list, found_list):
        if not found:
            continue
        if expected is not None:
            harness.check(name, found["shares"] == expected, str(found["shares"]))
            continue
        number_list = [float(share.rstrip("%")) for share in found["shares"]]
        harness.check(f"{name}: the shares make 100", abs(sum(number_list) - 100) < 0.001, str(found["shares"]))


def test_the_figure_in_the_centre_is_a_thing_of_its_own_defect():
    # Defect: a double-click on the number in the middle of a donut could not be typed, while the words under it could. Fix: each carries its box.
    data = {**_slices([52, 21, 27]), "donut": True, "centre": {"value": "127", "caption": "litres a day"}}
    for (frame_name, _), found in zip(FRAMES, probe([make_case("pie", data, SHOW, PIE_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        if not found:
            continue
        harness.check(f"the number is marked, {frame_name}", found["centre"] == [["centre", "centre.value"]], str(found["centre"]))
        harness.check(f"the words under it are marked, {frame_name}", found["caption"] == [["centre", "centre.caption"]], str(found["caption"]))
        # the words' box was wider than the hole, so a tap on a slice's inner edge picked them
        harness.check(f"each is as wide as its words, {frame_name}", all(room <= 2 for room in found["beside"]), str(found["beside"]))


def test_a_dot_and_a_legend_entry_belong_to_their_group_defect():
    # Defect: no dot could be picked, and a click on a name of the legend picked the caption above it. Fix: a dot and an entry carry their group,
    # a dot of no group the number in all.
    event_list = SHOW + [(2, {"action": "caption"}), (2, {"action": "fill", "targets": ["cycle"]}), (3, {"action": "fill", "targets": ["train"]})]
    case_list = [(f"{name}{', counts' if counts else ''}", make_case("unit_chart", _dots(show_counts=counts), event_list, DOTS_SCRIPT, resolution=frame))
                 for name, frame in FRAMES for counts in (False, True)]
    expected_marks = [["groups.0", "groups.0.label"]] * 6 + [["groups.1", "groups.1.label"]] * 3 + [["total", "total"]]
    for (name, _), found in zip(case_list, probe([case for _, case in case_list])):
        if not found:
            continue
        harness.check(f"each dot carries its group or the total, {name}", found["marks"] == expected_marks, str(found["marks"]))
        harness.check(f"a click in a dot reaches it, {name}", found["hits"] == [mark[0] for mark in expected_marks], str(found["hits"]))
        harness.check(f"each legend entry carries its group, {name}", found["entries"] == expected_marks[5:7], str(found["entries"]))
        harness.check(f"a click on a name reaches its group, {name}", found["entryHits"] == ["groups.0", "groups.1"], str(found["entryHits"]))
        has_counts = "counts" in name
        harness.check(f"a count of the legend carries its own box, {name}",
                      found["counts"] == ([["groups.0", "groups.0.count"], ["groups.1", "groups.1.count"]] if has_counts else []), str(found["counts"]))
        harness.check(f"the legend reads as before, {name}", found["words"] == (["Cycle (6)", "Train (3)"] if has_counts else ["Cycle", "Train"]), str(found["words"]))


def test_a_group_without_a_name_is_picked_by_its_number():
    found = probe([make_case("unit_chart", _dots(groups=[{"id": "cycle", "count": 6}]), SHOW, DOTS_SCRIPT)])[0]
    if not found:
        return
    harness.check("its dots open the number of dots", found["marks"][0] == ["groups.0", "groups.0.count"], str(found["marks"][0]))


COIN_SCRIPT = """
  const sideOf = (coin) => (Number(getComputedStyle(coin.querySelector(".unit-coin-heads")).opacity) > 0.5 ? "heads" : "tails");
  const coins = [...document.querySelectorAll("#stage .unit-coin")];
  const boxes = coins.map((coin) => coin.querySelector(".unit-coin-heads").getBoundingClientRect());
  return {sides: coins.map(sideOf), width: Math.round(Math.min(...boxes.map((box) => box.width))), height: Math.round(Math.min(...boxes.map((box) => box.height))),
          left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right)),
          caption: Number(getComputedStyle(document.querySelector(".unit-caption")).opacity)};
"""


def test_every_tossed_coin_lands_on_heads():
    data = {"total": 20, "icon": "coin", "caption": "**1 in a million**", "groups": [{"id": "heads", "count": 18}]}
    event_list = SHOW + [(2, {"action": "fill", "targets": ["heads"]}), (3, {"action": "caption"})]
    moment_list = [("before the toss", 2.9, ["tails"] * 20), ("once the animation is over", 6.0, ["heads"] * 18 + ["tails"] * 2), ("at the end", 8.7, ["heads"] * 18 + ["tails"] * 2)]
    for frame_name, frame in FRAMES:
        found_list = probe([make_case("unit_chart", data, event_list, COIN_SCRIPT, time=moment, resolution=frame) for _, moment, _ in moment_list])
        for (name, moment, expected), found in zip(moment_list, found_list):
            if not found:
                continue
            harness.check(f"the coins show the right side {name}, {frame_name}", found["sides"] == expected, str(found["sides"]))
            harness.check(f"no coin stands on its edge {name}, {frame_name}", abs(found["width"] - found["height"]) <= 1, str(found))
            side = 90 if frame == TALL else 60                # a phone cuts a tall frame's sides, never a wide one's
            harness.check(f"the coins stay in the safe part {name}, {frame_name}", found["left"] >= side and found["right"] <= frame[0] - side, str(found))
            harness.check(f"the caption waits for its words {name}, {frame_name}", found["caption"] == (1 if moment > 8 else 0), str(found["caption"]))


CAPTION_SCRIPT = """
  const caption = document.querySelector(".unit-caption"), words = [...caption.childNodes].flatMap((span) => [...span.childNodes]).find((node) => node.length);
  const boxOf = (from, to) => { const range = document.createRange(); range.setStart(words, from); range.setEnd(words, to); return range.getBoundingClientRect(); };
  return {first: boxOf(0, 1).left, last: boxOf(words.length - 1, words.length).left};
"""


def test_an_arabic_caption_starts_with_its_number_at_the_right_defect():
    # Defect: the caption "1 في المليون" of an Arabic video was laid out left to right, so its number stood at the left, after the words.
    # Fix: the caption takes its direction from its first letter; an English one still starts at the left.
    def make_coins(caption: str) -> dict:
        return {"total": 20, "icon": "coin", "caption": caption, "groups": [{"id": "heads", "count": 20}]}

    event_list = SHOW + [(2, {"action": "caption"})]
    case_list = [make_case("unit_chart", make_coins(caption), event_list, CAPTION_SCRIPT, time=5.5, resolution=TALL)
                 for caption in ("**1 في المليون**", "**1 in a million**")]
    arabic, english = probe(case_list)
    harness.check("the Arabic caption starts at the right", bool(arabic) and arabic["first"] > arabic["last"], str(arabic))
    harness.check("the English caption starts at the left", bool(english) and english["first"] < english["last"], str(english))


SIZE_SCRIPT = """
  const boxes = [...document.querySelectorAll("#stage svg circle")].map((one) => one.getBoundingClientRect());
  const rows = new Map();
  boxes.forEach((box) => rows.set(Math.round(box.top), (rows.get(Math.round(box.top)) ?? 0) + 1));
  const words = [...document.querySelectorAll(".unit-caption, .unit-legend")].map((one) => one.getBoundingClientRect());
  return {height: Math.max(...boxes.map((box) => box.bottom)) - Math.min(...boxes.map((box) => box.top)), rows: [...rows.values()],
          left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right)),
          bottom: Math.max(...words.map((box) => box.bottom)), gap: Math.min(...words.map((box) => box.top)) - Math.max(...boxes.map((box) => box.bottom))};
"""


def test_few_dots_fill_a_tall_frame_defect():
    # Defect: the caption, as wide as the frame, made the kit shrink a tall chart to three quarters, and four dots stood as three and one. Fix: the
    # words keep to the safe width, and few dots stand in the full rows that make them largest.
    event_list = SHOW + [(2, {"action": "caption"}), (2, {"action": "fill", "targets": ["cycle"]})]
    count_list = [2, 3, 4, 5, 6, 7, 9, 10, 12]
    case_list = [make_case("unit_chart", _dots(total=count, groups=[{"id": "cycle", "count": 1, "label": "Cycle"}]), event_list, SIZE_SCRIPT, resolution=TALL)
                 for count in count_list]
    for count, found in zip(count_list, probe(case_list)):
        if not found:
            continue
        harness.check(f"{count} dots take the whole safe width or 600 px of the height", found["right"] - found["left"] >= 835 or found["height"] >= 600, str(found))
        if count not in (5, 7):                      # in full rows these two would be a column of small dots
            harness.check(f"{count} dots stand in full rows", len(set(found["rows"])) == 1, str(found["rows"]))
        harness.check(f"{count} dots and their words stay in the safe part", found["left"] >= 90 and found["right"] <= 990 and found["bottom"] <= 1520 and found["gap"] > 0, str(found))


def test_each_group_has_a_colour_of_its_own_defect():
    # Defect: every group with no chosen colour was drawn in the first one's blue. Fix: the colour goes by the group's place.
    data = _dots(groups=[{"id": "cycle", "count": 3, "label": "Cycle"}, {"id": "train", "count": 3, "label": "Train"}, {"id": "walk", "count": 2, "label": "Walk"}])
    event_list = SHOW + [(2, {"action": "fill", "targets": [name]}) for name in ("cycle", "train", "walk")]
    found = probe([make_case("unit_chart", data, event_list, DOTS_SCRIPT)])[0]
    if not found:
        return
    seen = [found["fills"][0], found["fills"][3], found["fills"][6]]
    harness.check("the three groups take the look's first three colours", seen == [rgb(STROKES[name]) for name in ("primary", "warning", "success")], str(seen))
