"""Record the second each event of a scene really started and ended on the scene's clock, for `animation-times.json`.

Manim 0.22.1 has no timeline record of its play calls (the experimental one is in a later version), so the scene base
notes each play itself: the clock before and after it, and the events that played together in it.
"""

from __future__ import annotations

TIME_DECIMALS = 3                                             # a millisecond: finer than one frame at any frame rate


class PlayRecorder:
    """Collects, animation by animation, the events that played and the clock at which each really started and ended."""

    def __init__(self,
                 fps: int,
                 duration_s: float) -> None:
        self.fps = fps
        self.duration_s = duration_s
        self.animation_list: list[dict] = []

    def begin_animation(self,
                        index: int,
                        narration_start_s: float,
                        narration_end_s: float) -> None:
        """Open the record of one animation with the seconds its narration runs from and to."""

        self.animation_list.append({"index": index, "narrationStart": round(narration_start_s, TIME_DECIMALS),
                                    "narrationEnd": round(narration_end_s, TIME_DECIMALS), "events": []})

    def record_play(self,
                    event_list: list[dict],
                    start_s: float,
                    end_s: float) -> None:
        """Note that these events played together in one play, from `start_s` to `end_s` on the scene's clock; the cue
        of each is the start the timeline placed it at."""

        for event in event_list:
            self.animation_list[-1]["events"].append({"action": event["action"],
                                                      "targets": list(event.get("targets") or []),
                                                      "cue": round(float(event["start"]), TIME_DECIMALS),
                                                      "start": round(start_s, TIME_DECIMALS),
                                                      "end": round(end_s, TIME_DECIMALS)})

    def build_document(self,
                       scene_end_s: float) -> dict:
        """Give me the times file: the scene's frame rate, narration length and real end, and every animation's
        events."""

        return {"fps": self.fps, "duration": round(self.duration_s, TIME_DECIMALS),
                "sceneEnd": round(scene_end_s, TIME_DECIMALS), "animations": self.animation_list}
