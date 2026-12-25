"""The sound of the gramophone look (`gramophone_quote`, `gramophone_table`): the singer's own record is the video's music, a viewer hears it as the
record they see turning, and it stops when the needle is lifted and goes on when the needle goes down, across the scenes between."""

from __future__ import annotations

GRAMOPHONE_TABLE = "gramophone_table"                          # the tool whose events lift the needle and put it down
GRAMOPHONE_TOOLS = ("gramophone_quote", GRAMOPHONE_TABLE)
# the music's level where the picture shows the record that plays. Measured in the first video with it: a loud old record then lies about 6 dB under
# the voice between the sentences and 16 dB under it while a word is spoken (the bed is pushed down there), near the draft the owner accepted (6 and
# 14). At the library's level (-22) nobody would hear it stop.
RECORD_LEVEL_DB = -8.0
NEEDLE_UP_S = 0.2                                              # the music is off this long after the `stop`, and fades out before it while the needle rises
NEEDLE_DOWN_S = 0.2                                            # the music fades in from this long after the `play`, when the needle lies on the record


def is_gramophone_video(scene_list: list[dict]) -> bool:
    """Tell me whether a scene shows the gramophone. `scene_list` holds each scene's `timeline`."""

    return any(scene["timeline"].get("template") in GRAMOPHONE_TOOLS for scene in scene_list)


def find_quiet_window_list(scene_list: list[dict],
                           total_seconds: float) -> tuple[tuple[float, float], ...]:
    """Give me the (start, end) seconds of the video in which the needle is off the record: from each `stop` to the next `play`, and from the start
    of a scene that opens on a still record. A scene with no gramophone changes nothing; a gramophone scene that opens on a turning record ends the
    silence. `scene_list` holds each scene's `start` in the video and its `timeline` with every event's start placed."""

    window_list: list[tuple[float, float]] = []
    silent_from: float | None = None
    for scene in scene_list:
        timeline = scene["timeline"]
        if timeline.get("template") not in GRAMOPHONE_TOOLS:
            continue
        opens_silent = timeline["data"].get("starts_silent") is True
        change_list = [(scene["start"], not opens_silent)]
        if timeline["template"] == GRAMOPHONE_TABLE:
            change_list += sorted((scene["start"] + event["start"] + (NEEDLE_DOWN_S if event["action"] == "play" else NEEDLE_UP_S), event["action"] == "play")
                                  for event in timeline["events"] if event["action"] in ("play", "stop"))
        for second, is_playing in change_list:
            if is_playing and silent_from is not None:
                window_list.append((silent_from, second))
                silent_from = None
            elif not is_playing and silent_from is None:
                silent_from = second
    if silent_from is not None:
        window_list.append((silent_from, total_seconds))

    return tuple(window_list)


def list_refusals(project: dict) -> list[str]:
    """Give me what is wrong when a project shows a gramophone and does not play the singer's record: the picture would turn a record nobody hears."""

    is_shown = any(scene.get("template") in GRAMOPHONE_TOOLS for scene in project["scenes"])
    if not is_shown or project.get("musicRecordings"):
        return []

    return ["a scene shows a gramophone, and the video plays no record of the singer: name their own recordings in `musicRecordings` "
            "(`resource:<file>`), or tell the story with another look"]
