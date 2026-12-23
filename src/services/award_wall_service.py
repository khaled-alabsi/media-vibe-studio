"""Check that no sentence naming a film, television, stage or music award is spoken over the wall of records, before the
build: the viewer hears "Oscar" and sees a record."""

from __future__ import annotations

import re

RECORD_WALL_TOOL = "gold_disc_wall"      # the tool that hangs songs as records, gold or platinum only for a certified one
# "Oscar" and "Emmy" are first names too: followed by a capitalised word ("Oscar Wilde") they name a person, unless that word is "Award"
AWARD_PATTERN = re.compile(r"\b(?:Academy Awards?|(?:Oscar|Emmy)(?! (?!Award)[A-Z])|Oscars|Emmys|Gramm(?:y|ys|ies)|Golden Globes?|"
                           r"BAFTAs?|Baftas?|Tony Awards?|Olivier Awards?)\b")


def list_refusals(scene_list: list[dict]) -> list[str]:
    """Give me every sentence of a record wall in `scene_list` that names another award than a record award, one line each."""

    refusal_list = []
    for scene in scene_list:
        if scene.get("template") != RECORD_WALL_TOOL:
            continue
        for number, animation in enumerate(scene.get("animations", []), start=1):
            match = AWARD_PATTERN.search(str(animation.get("words") or ""))
            if match is None:
                continue
            refusal_list.append(f"sentence {number} of the scene {scene.get('id')!r} says {match.group()!r} while the screen shows "
                                f"a wall of records (`{RECORD_WALL_TOOL}`): move the sentence to the scene before or after it, "
                                "and show a photo of that very award there at the word that names it")

    return refusal_list
