"""Finds the awards a video's words say somebody won, and says which of them no picture of the scene shows.

A picture shows an award when its credit in the project's `pictures` names it ("An Oscar statuette, 1929 (cut), ...")."""

import json
import re

# Each award with the words that name it, spoken or in a credit. A name such as "Oscar Peterson" is a person, not the award.
AWARD_PATTERN_DICT = {
    "the Academy Award": r"(?:\bAcademy Awards?\b|\bOscars?\b(?! [A-ZÀ-ÖØ-Þ]))",
    "the Emmy": r"\bEmmys?\b",
    "the Grammy": r"\bGrammys?\b",
}
# The win stands before the award in one sentence. A nomination, an evening at the ceremony and a hall of fame are no win.
WIN_PATTERN = r"\b(?:won|wins?|winning|awarded|received)\b(?:(?!\bnominat)[^.!?])*?"
NO_AWARD_AFTER_PATTERN = r"(?!\s+(?:nominat|Hall of Fame))"


def _list_shown_credits(project: dict,
                        scene: dict) -> list[str]:
    """Give me the credit of every picture and film the scene shows."""

    scene_text = json.dumps(obj=scene.get("data") or {}, ensure_ascii=False)

    return [str(picture.get("credit") or "") for picture in project.get("pictures") or []
            if picture.get("file") and f"resource:{picture['file']}" in scene_text]


def list_refusals(project: dict) -> list[str]:
    """Give me one line for each sentence that says somebody won an award while no picture of its scene shows that award."""

    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        credit_text = "\n".join(_list_shown_credits(project=project, scene=scene))
        for animation in scene.get("animations") or []:
            words = str(animation.get("words") or "")
            for award_name, award_pattern in AWARD_PATTERN_DICT.items():
                is_won = re.search(pattern=WIN_PATTERN + award_pattern + NO_AWARD_AFTER_PATTERN, string=words)
                if is_won and not re.search(pattern=award_pattern, string=credit_text):
                    refusal_list.append(f"scene {position} ({scene.get('title') or scene.get('id')}): the voice says that somebody won {award_name} "
                                        f"in {words!r}, and no picture of the scene shows it: show the statuette at that word (a free photo of "
                                        f"the same kind of award, cut so that no stranger's face shows), and name the award in its credit")

    return refusal_list
