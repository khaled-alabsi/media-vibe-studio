"""The check that no dancer is pushed over the ground (`scripts/song-videos/dancer_places.mjs`), run on small rows of pictures written here."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "dancer_places.mjs"
BUILD_ROW = """
const {findDancesSeenTwice, findFlatParts, findPushedParts, findHiddenPlants, findRepeatedDances, findSwappedDancers} = await import(FILE);
const lamp = {clip: "lamp", x: 0, z: -11, high: 13};
const watchFrom = (findEye, more = {}) => findHiddenPlants(Array.from({length: 81}, (_, number) => {
  const t = number / 10, [x, z] = findEye(t);
  return {t, eye: {x, z}, isCovered: false, dancers: [stand(0)], plants: [lamp], ...more};
}));
const stand = (x, more = {}) => ({clip: "spin", x, z: 0, tall: 7, whole: 1, feet: [0, -0.6, 0.9], size: 0.5, ...more});
const buildRow = (show, seconds = 4) => Array.from({length: seconds * 10 + 1}, (_, number) => ({t: number / 10, dancers: show(number / 10)}));
const buildScene = (findMore) => Array.from({length: 121}, (_, number) => ({t: number / 10, eye: {x: 0, z: 20}, isCovered: false, ...findMore(number / 10)}));
const watchDance = (findSecond, findMore = () => ({})) => findRepeatedDances(buildScene((t) => ({dancers: [stand(0, {second: findSecond(t)})], ...findMore(t)})));
"""


def _find_pushed_parts(show: str) -> list[dict]:
    """Give me the parts the check names in four seconds of pictures, where `show` gives the dancers of a second `t`."""

    return _run_in_node(call=f"findPushedParts(buildRow({show}))")


def _run_in_node(call: str) -> list[dict]:
    """Give me what `call` returns, with the rows of pictures above at hand."""

    node = shutil.which("node") or str(max(Path.home().glob(".nvm/versions/node/*/bin/node")))
    script = BUILD_ROW.replace("FILE", json.dumps(SCRIPT.as_uri())) + f"console.log(JSON.stringify({call}));"
    finished = subprocess.run(args=[node, "--input-type=module", "-e", script],
                              capture_output=True,
                              text=True,
                              check=True)

    return json.loads(finished.stdout)


def test_a_dancer_moved_on_with_her_feet_in_the_picture_is_named() -> None:
    part_list = _find_pushed_parts(show="(t) => [stand(t < 1 ? 0 : Math.min(t - 1, 2) * 1.4)]")
    value_list = [[round(part[name], 1) for name in ("from", "to", "way", "pace")] for part in part_list]
    harness.check("2.8 m in two seconds are named with their seconds, way and pace", value_list == [[1.0, 3.0, 0.4, 0.2]], str(part_list))


def test_a_dancer_who_stands_or_appears_in_another_place_is_right() -> None:
    standing_list = _find_pushed_parts(show="() => [stand(2)]")
    appearing_list = _find_pushed_parts(show="(t) => [stand(t < 2 ? 0 : 6)]")
    harness.check("a dancer who stands is right", standing_list == [], str(standing_list))
    harness.check("a dancer who is in another place at once is right", appearing_list == [], str(appearing_list))


def test_a_dancer_whose_feet_the_picture_does_not_show_may_change_her_place() -> None:
    for hidden in ("{feet: [0, -1.3, 0.9]}", "{whole: 0.1}", "{size: 0.05}"):
        part_list = _find_pushed_parts(show=f"(t) => [stand(t, {hidden})]")
        harness.check(f"nothing is named with {hidden}", part_list == [], str(part_list))


def test_a_dancer_who_appears_near_her_first_place_is_right_defect() -> None:
    # Defect: a dancer who stood a third of her height further on after a cut was called pushed, since only a far jump counted as appearing.
    # Fix: a change of place within one or two pictures is no push, however short its way is.
    part_list = _find_pushed_parts(show="(t) => [stand(t < 2 ? 0 : 2.3)]")
    harness.check("2.3 m from one picture to the next are right", part_list == [], str(part_list))


def test_a_dancer_seen_steeply_from_above_is_named_defect() -> None:
    # Defect: the last chorus looked down on thirteen dancers at 70 degrees, all of them looked pressed flat, and the check said RIGHT.
    # Fix: each part in which the camera looks down on a dancer at more than 52 degrees is named.
    part_list = _run_in_node(call="findFlatParts(buildRow((t) => [stand(0, {steep: 20 + 12.5 * t}), stand(5, {steep: 10})]))")
    value_list = [[part["from"], part["to"], part["steep"]] for part in part_list]
    harness.check("the steep part is named with its largest angle", value_list == [[2.6, 4, 70]], str(part_list))
    for name, more in {"a level view": "{steep: 45}", "a dancer out of the picture": "{steep: 70, feet: [0, -1.3, 0.9]}"}.items():
        right_list = _run_in_node(call=f"findFlatParts(buildRow(() => [stand(0, {more})]))")
        harness.check(f"{name} is right", right_list == [], str(right_list))


def test_a_plant_that_stays_behind_the_dancer_is_named_defect() -> None:
    # Defect: a living plant stood right behind the dancer's head for eight seconds of the tall picture, like feelers, and no check said so.
    # Fix: the check names each part of three seconds or more in which a plant stands on one line with her.
    part_list = _run_in_node(call="watchFrom(() => [0, 20])")
    value_list = [[part["clip"], part["from"], part["to"]] for part in part_list]
    harness.check("the lamp is named with its seconds", value_list == [["lamp", 0, 8]], str(part_list))


def test_a_named_plant_comes_with_its_shot_and_a_free_place() -> None:
    show = "watchFrom((t) => t < 2 ? [14, 14] : [0, 20])"
    part_list = _run_in_node(call=show)
    shot_list = [[part["shot"]["from"], part["shot"]["to"]] for part in part_list]
    harness.check("the shot begins at the change of picture and lasts to the end", shot_list == [[2, 8]], str(part_list))
    free_x = part_list[0]["freeX"]
    moved_list = _run_in_node(call=show[:-1] + f", {{plants: [{{...lamp, x: {free_x}}}]}})")
    harness.check("the place it names is the nearest one, to the half unit", abs(free_x) == 2.5, str(free_x))
    harness.check("no plant stands behind her from there", moved_list == [], str(moved_list))


def test_a_plant_beside_her_or_passed_quickly_or_not_seen_is_right() -> None:
    for name, call in {
        "a plant beside her": "watchFrom(() => [12, 16])",
        "a plant the camera passes": "watchFrom((t) => [-16 + 4 * t, 18])",
        "a plant behind a filmed close view": "watchFrom(() => [0, 20], {isCovered: true})",
        "a dancer outside the picture": "watchFrom(() => [0, 20], {dancers: [stand(0, {feet: [1.4, 0, 0.9]})]})",
        "a plant in front of her": "watchFrom(() => [0, 20], {plants: [{...lamp, z: 6}]})",
    }.items():
        part_list = _run_in_node(call=call)
        harness.check(f"{name} is not named", part_list == [], str(part_list))


def test_a_dance_that_starts_again_in_the_same_scene_is_named_defect() -> None:
    # Defect: a dance of ten seconds ended in a scene of fourteen and began again there, and a viewer saw the repetition at once.
    # Fix: the check names the second at which a dance starts again before the picture changes, whether it jumps to its beginning or runs backwards.
    for name, second in {"jumps to its beginning": "t % 8 * 0.5", "turns round and runs backwards": "8 - Math.abs(8 - t)"}.items():
        part_list = _run_in_node(call=f"watchDance((t) => {second})")
        is_named = len(part_list) == 1 and 8.0 <= part_list[0]["at"] <= 8.3
        harness.check(f"a dance that {name} is named with its second", is_named, str(part_list))


def test_a_dance_that_plays_once_in_its_scene_is_right() -> None:
    for name, call in {
        "once to its end": "watchDance((t) => t * 0.4)",
        "a dance that holds still at its end": "watchDance((t) => Math.min(4, t * 0.4))",
        "again after a change of the camera": "watchDance((t) => t % 6.5 * 0.5, (t) => ({eye: {x: t < 6.45 ? 0 : 9, z: 20}}))",
        "again after a filmed close view": "watchDance((t) => t % 6.2 * 0.5, (t) => ({isCovered: t > 5 && t < 7}))",
        "a loop on the beat of a techno dance, which gives no second": "watchDance(() => undefined)",
    }.items():
        part_list = _run_in_node(call=call)
        harness.check(f"{name} is not named", part_list == [], str(part_list))


def test_a_dance_that_comes_again_in_a_later_scene_is_named_defect() -> None:
    # Defect: a video showed the same dance in two or three of its parts, a viewer called it stuck on one dance, and the check said RIGHT.
    # Fix: the check names each dance a later scene shows a second time, with the moment it was seen first.
    spin = "dancers: [stand(0, {clip: 'spin', second: t % 8 * 0.5})]"
    other = "dancers: [stand(0, {clip: 'bow', second: 1})]"
    for name, more in {"after another dance": f"t > 4 && t < 8 ? {{{other}}} : {{{spin}}}",
                       "right after a change of the camera": f"({{{spin}, eye: {{x: t < 7.95 ? 0 : 9, z: 20}}}})"}.items():
        part_list = _run_in_node(call=f"findDancesSeenTwice(buildScene((t) => {more}))")
        is_named = len(part_list) == 1 and part_list[0]["name"] == "spin" and part_list[0]["at"] in (8, 8.1) and part_list[0]["first"] == 0
        harness.check(f"a dance that comes again {name} is named", is_named, str(part_list))


def test_a_dance_that_goes_on_in_a_later_scene_is_right() -> None:
    for name, more in {
        "goes on after a close view": "({dancers: [stand(0, {second: t * 0.4})], isCovered: t > 5 && t < 7})",
        "shows its later part in another scene": "({dancers: t > 4 && t < 8 ? [] : [stand(0, {second: t * 0.4})]})",
        "is danced by a copy that starts later": "({dancers: [stand(0, {second: t * 0.4}), stand(5, {second: Math.max(0, t * 0.4 - 0.4)})], isCovered: t > 5 && t < 7})",
        "follows the beat of a techno song": "({dancers: t > 4 && t < 8 ? [] : [stand(0)]})",
    }.items():
        part_list = _run_in_node(call=f"findDancesSeenTwice(buildScene((t) => {more}))")
        harness.check(f"a dance that {name} is not named", part_list == [], str(part_list))


def test_two_dancers_who_change_which_one_is_in_front_are_named_defect() -> None:
    # Defect: two dancers stood equally far from the passing camera, so her arm jumped from behind him to before him, and the check said RIGHT.
    # Fix: the check lists each moment in a scene at which the one drawn in front of two dancers who can touch each other changes.
    pair = "dancers: [stand(-2, {id: 'her', drawn: DRAWN}), stand(2, {id: 'him', drawn: 1})]"
    swapped = pair.replace("DRAWN", "t > 3.05 ? 2 : 0")
    part_list = _run_in_node(call=f"findSwappedDancers(buildScene((t) => ({{{swapped}}})))")
    harness.check("the moment she comes before him is named", [part["at"] for part in part_list] == [3.1], str(part_list))

    for name, more in {
        "one stays in front": pair.replace("DRAWN", "2"),
        "they are too far apart to touch": swapped.replace("stand(2,", "stand(9,"),
        "the order changes with the picture": pair.replace("DRAWN", "t < 6 ? 2 : 0") + ", eye: {x: t < 6 ? 0 : 9, z: 20}",
        "one of them has faded out": swapped.replace("id: 'her'", "id: 'her', whole: 0.1"),
    }.items():
        part_list = _run_in_node(call=f"findSwappedDancers(buildScene((t) => ({{{more}}})))")
        harness.check(f"nothing is named when {name}", part_list == [], str(part_list))


def test_dancers_who_change_their_numbers_while_a_ring_turns_slowly_are_still_named_defect() -> None:
    # Defect: six dancers pushed slowly round a pool were called right, since the scene numbers them anew as the camera turns and a slow push did not count.
    # Fix: a dancer is the nearest one of her clip in the picture before, whatever her number is, and a push of 2 % of her height in a second counts.
    show = """(t) => { const ring = [0, 1, 2].map((number) => stand(number * 9 + t * 0.29));
      return Math.round(t * 10) % 2 ? ring : ring.reverse(); }"""
    part_list = _find_pushed_parts(show=show)
    value_list = [(part["dancers"], part["from"], part["to"]) for part in part_list]
    harness.check("all three are named over the whole time", value_list == [(3, 0, 4)], str(part_list))
