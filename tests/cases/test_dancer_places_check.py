"""The check that no dancer is pushed over the ground (`scripts/song-videos/dancer_places.mjs`), run on small rows of pictures written here."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "dancer_places.mjs"
BUILD_ROW = """
const {findPushedParts} = await import(FILE);
const stand = (x, more = {}) => ({clip: "spin", x, z: 0, tall: 7, whole: 1, feet: [0, -0.6, 0.9], size: 0.5, ...more});
const buildRow = (show, seconds = 4) => Array.from({length: seconds * 10 + 1}, (_, number) => ({t: number / 10, dancers: show(number / 10)}));
"""


def _find_pushed_parts(show: str) -> list[dict]:
    """Give me the parts the check names in four seconds of pictures, where `show` gives the dancers of a second `t`."""

    node = shutil.which("node") or str(max(Path.home().glob(".nvm/versions/node/*/bin/node")))
    script = BUILD_ROW.replace("FILE", json.dumps(SCRIPT.as_uri())) + f"console.log(JSON.stringify(findPushedParts(buildRow({show}))));"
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


def test_dancers_who_change_their_numbers_while_a_ring_turns_slowly_are_still_named_defect() -> None:
    # Defect: six dancers pushed slowly round a pool were called right, since the scene numbers them anew as the camera turns and a slow push did not count.
    # Fix: a dancer is the nearest one of her clip in the picture before, whatever her number is, and a push of 2 % of her height in a second counts.
    show = """(t) => { const ring = [0, 1, 2].map((number) => stand(number * 9 + t * 0.29));
      return Math.round(t * 10) % 2 ? ring : ring.reverse(); }"""
    part_list = _find_pushed_parts(show=show)
    value_list = [(part["dancers"], part["from"], part["to"]) for part in part_list]
    harness.check("all three are named over the whole time", value_list == [(3, 0, 4)], str(part_list))
