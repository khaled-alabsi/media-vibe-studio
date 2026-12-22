"""The face-off reads right at any score: a tie crowns nobody, the words are readable on every colour, and a tall video keeps large scores inside
the part of the screen no player covers."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

SIDES = [{"id": "ana", "name": "Ana", "note": "Chess club", "score": 7, "score_of": 10, "result": "games won"},
         {"id": "ben", "name": "Ben", "note": "Chess club", "score": 7, "score_of": 10, "result": "games won"}]
LIT = [(1, {"action": "show"}), (2, {"action": "result"}), (3, {"action": "highlight", "targets": ["ana"]})]
READ_SCRIPT = """
  const all = (selector) => [...document.querySelectorAll(selector)];
  const box = (element) => { const {left, right, top, bottom} = element.getBoundingClientRect(); return {left, right, top, bottom}; };
  const isSeen = (element) => Number(getComputedStyle(element).opacity) > 0.5;
  const wordList = [...all(".fo-name, .fo-note, .fo-score, .fo-result, .fo-banner, .fo-vs, .fo-stake"), ...all(".fo-ribbon").filter(isSeen)];
  const lies = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  const boxList = wordList.map((element) => ({name: `${element.className} ${element.textContent}`, ...box(element)}));
  return {ribbons: all(".fo-ribbon").filter(isSeen).map((ribbon) => ribbon.textContent),
          faded: all(".fo-side").map((side) => Number(getComputedStyle(side).opacity)),
          ink: all(".fo-name").map((name) => getComputedStyle(name).color),
          numberSize: Math.round(parseFloat(getComputedStyle(all(".fo-score")[0]).fontSize)),
          covered: boxList.flatMap((a, at) => boxList.slice(at + 1).filter((b) => lies(a, b)).map((b) => `${a.name} / ${b.name}`)),
          outside: boxList.filter((one) => one.left < 119 || one.right > 961 || one.top < 239 || one.bottom > 1501).map((one) => JSON.stringify(one))};
"""


def test_a_tie_crowns_nobody_defect():
    # Defect: with both scores equal the left side wore the WINNER ribbon and the other one faded.
    # Fix: both ribbons say TIE and both sides stay whole; once the scores differ, the lit side is the winner again.
    apart = [SIDES[0], {**SIDES[1], "score": 4}]
    tie, won = probe([make_case("face_off", {"sides": sides}, LIT, READ_SCRIPT, resolution=WIDE) for sides in (SIDES, apart)])
    harness.check("equal scores: both ribbons say TIE", tie["ribbons"] == ["TIE", "TIE"], str(tie))
    harness.check("equal scores: nobody fades", tie["faded"] == [1, 1], str(tie))
    harness.check("one score higher: one WINNER, the other fades", won["ribbons"] == ["WINNER"] and won["faded"][1] < 1, str(won))


def test_the_words_are_readable_on_a_light_colour_defect():
    # Defect: white words on a light green half could not be read. Fix: the words are dark where white does not stand out.
    light = [{**SIDES[0], "colour": "#86efac"}, SIDES[1]]
    found = probe([make_case("face_off", {"sides": light}, LIT, READ_SCRIPT, resolution=WIDE)])[0]
    harness.check("dark words on light green, white ones on the orange half", found["ink"] == ["rgb(15, 23, 42)", "rgb(255, 255, 255)"], str(found))


def test_a_tall_face_off_has_large_scores_inside_the_safe_frame_defect():
    # Defect: in a tall video the scores were 130 px small, and the winner's ribbon left the part of the screen no player covers.
    # Fix: the scores take the height the words above them leave, and the ribbon stands beside the score.
    example = {"banner": "After the second half", "stake": "Ten games of chess in one evening at the club"}
    apart = [SIDES[0], {**SIDES[1], "score": 10}]
    lit_second = [*LIT[:2], (3, {"action": "highlight", "targets": ["ben"]})]
    case_list = [make_case("face_off", {"sides": sides, **more}, event_list, READ_SCRIPT, resolution=TALL)
                 for sides, more, event_list in ((SIDES, {}, LIT), (apart, example, LIT), (apart, example, lit_second))]
    for name, found, least in zip(("a tie, no banner", "the upper side lit", "the lower side lit"), probe(case_list), (170, 130, 130)):
        harness.check(f"{name}: the scores are large", found["numberSize"] >= least, str(found["numberSize"]))
        harness.check(f"{name}: no words lie on others", found["covered"] == [], str(found["covered"]))
        harness.check(f"{name}: every word is inside the safe frame", found["outside"] == [], str(found["outside"]))
