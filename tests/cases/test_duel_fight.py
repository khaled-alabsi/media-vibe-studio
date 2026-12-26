"""The fight tool (`duel_fight`) plays drawn clips: the two stand ready in a loop, each blow is one clip that starts at the word
naming it, the bar of who leads moves when the blow lands, and a blow that could not be seen to land is refused by name."""

from __future__ import annotations

from support import harness
from support import page_probe

STANCE_FILE = "footage-clip.mp4"              # 7.00 s: its loop is 6.75 s long
BLOW_FILE = "screen-recording.mp4"            # 6.72 s: it is played up to second 6.47
CHANGED_STANCE_FILE = "choose-recording.mp4"  # a third clip, told apart from the two above by its name
NAMES = [{"id": "quick", "text": "Sparrow"}, {"id": "high", "text": "Tower"}]
CLOCK_SLACK_S = 0.1                           # a seek lands on the nearest picture of the clip

READ_SCRIPT = """
const shown = (one) => getComputedStyle(one).visibility === "visible" && Number(getComputedStyle(one).opacity) > 0;
return {clips: [...document.querySelectorAll("video.duel-clip")].filter(shown).map((video) => {
          const box = video.getBoundingClientRect();
          return {file: video.currentSrc.split("/").pop(), second: video.currentTime, width: box.width, height: box.height, fit: getComputedStyle(video).objectFit};
        }),
        knot: parseFloat(document.getElementById("knot").style.left),
        names: [...document.querySelectorAll(".duel-end")].filter(shown).map((one) => one.textContent)};
"""


def _make_data(move_list: list[dict]) -> dict:

    return {"names": NAMES, "stance": {"src": f"sample:{STANCE_FILE}"}, "moves": move_list}


def _make_move(name: str,
               hit_at: float = 0.5,
               done_at: float = 1.0,
               lead: float = 0.0) -> dict:

    return {"id": name, "src": f"sample:{BLOW_FILE}", "hit_at": hit_at, "done_at": done_at, "lead": lead}


def _strike(animation: int,
            move: str) -> tuple[int, dict]:

    return animation, {"action": "strike", "targets": [move]}


def _make_case(data: dict,
               event_list: list,
               script: str,
               time: float = page_probe.LATE) -> dict:
    # a scene's first sentence must show something: the left fighter's name comes in with it
    opening = [(1, {"action": "name", "targets": ["quick"]})]

    return page_probe.make_case("duel_fight", data, opening + event_list, script, time=time, resolution=page_probe.TALL)


def _read_moments(data: dict,
                  event_list: list,
                  time_list: list[float]) -> list[dict]:
    case_list = [_make_case(data, event_list, READ_SCRIPT, time=time) for time in time_list]

    return page_probe.probe(case_list)


def _is_playing(found: dict,
                file_name: str,
                second: float) -> bool:
    clip_list = found["clips"]

    return len(clip_list) == 1 and clip_list[0]["file"] == file_name and abs(clip_list[0]["second"] - second) < CLOCK_SLACK_S


def test_the_two_stand_ready_until_a_blows_word_then_its_clip_plays_from_its_start() -> None:
    before, during = _read_moments(_make_data([_make_move("jab")]), [_strike(2, "jab")], [2.0, 4.0])
    harness.check("before the blow's word the ready stance plays", _is_playing(before, STANCE_FILE, 2.0), str(before))
    harness.check("from the word the blow's clip plays, counted from that word", _is_playing(during, BLOW_FILE, 1.0), str(during))
    harness.check("the clip fills the tall frame",
                  during["clips"][0]["width"] == 1080 and during["clips"][0]["height"] == 1920 and during["clips"][0]["fit"] == "cover", str(during))


def test_a_blow_that_has_played_out_gives_the_frame_back_to_the_stance() -> None:
    [after] = _read_moments(_make_data([_make_move("jab")]), [_strike(1, "jab")], [8.7])
    # the strike is the second event of the first animation (0 to 3 s), so its clip starts at 1.5 s and is played for 6.47 s
    harness.check("the stance plays again from its own start", _is_playing(after, STANCE_FILE, 8.7 - 1.5 - 6.47), str(after))


def test_from_a_blow_with_its_own_stance_on_the_two_stand_that_way() -> None:
    hurting = {**_make_move("kick"), "stance": {"src": f"sample:{CHANGED_STANCE_FILE}"}}
    data = _make_data([hurting, _make_move("jab")])
    # the second blow starts at 6 s and is played for 6.47 s: the name at the fifth sentence keeps the scene long enough
    event_list = [_strike(1, "kick"), _strike(3, "jab"), (5, {"action": "name", "targets": ["high"]})]
    [after_both] = _read_moments(data, event_list, [13.0])
    harness.check("the stance the blow brought is kept after a later blow without one",
                  _is_playing(after_both, CHANGED_STANCE_FILE, 13.0 - 6.0 - 6.47), str(after_both))


def test_the_bar_of_who_leads_moves_only_when_the_blow_lands() -> None:
    data = _make_data([_make_move("kick", hit_at=2.0, done_at=2.5, lead=0.8)])
    before, after = _read_moments(data, [_strike(2, "kick")], [4.8, 6.5])
    harness.check("the knot rests in the middle until the blow lands, then moves to the one who leads",
                  before["knot"] == 415 and after["knot"] > 600, f"{before['knot']} / {after['knot']}")


def test_a_later_part_of_the_fight_opens_with_the_lead_the_part_before_ended_on_defect() -> None:
    # Defect: after a knockdown the next part opened with the knot back in the middle, so the kick that hurt the leader moved it towards him.
    # Fix: `lead_at_start` says who is ahead as the scene opens, and the first blow moves the knot from there.
    data = {**_make_data([_make_move("kick", hit_at=2.0, done_at=2.5, lead=0.4)]), "lead_at_start": 0.75}
    before, after = _read_moments(data, [_strike(2, "kick")], [2.0, 6.5])
    harness.check("the knot opens on the side of the one who was ahead, and the kick takes it back towards the middle",
                  before["knot"] > after["knot"] > 415, f"{before['knot']} / {after['knot']}")


def test_a_name_on_the_bar_waits_for_its_word() -> None:
    data = _make_data([_make_move("jab")])
    silent, said = _read_moments(data, [_strike(1, "jab"), (2, {"action": "name", "targets": ["high"]})], [2.0, 4.0])
    harness.check("a name stays off the bar until its own event",
                  silent["names"] == ["Sparrow"] and said["names"] == ["Sparrow", "Tower"], f"{silent['names']} / {said['names']}")


def test_a_blow_that_could_not_be_seen_to_land_is_refused_by_name() -> None:
    jab, kick = _make_move("jab", hit_at=1.0, done_at=4.0), _make_move("kick")
    cut_short = (_make_data([jab, kick]), [_strike(1, "jab"), _strike(2, "kick")])
    past_the_end = (_make_data([jab]), [_strike(3, "jab")])
    longer_than_its_clip = (_make_data([_make_move("jab", hit_at=1.0, done_at=9.0)]), [_strike(1, "jab")])
    case_list = [_make_case(data, event_list, "return 1;") for data, event_list in (cut_short, past_the_end, longer_than_its_clip)]
    error_list = [result.get("error", "") for result in page_probe.probe_results(case_list)]
    harness.check("the next blow may not cut a blow before it has been taken", "“jab”" in error_list[0] and "“kick”" in error_list[0], error_list[0])
    harness.check("the scene may not end before the blow has been taken", "“jab”" in error_list[1] and "scene ends" in error_list[1], error_list[1])
    harness.check("a clip is as long as the second it is said to be done at", "“jab”" in error_list[2] and "seconds long" in error_list[2], error_list[2])
