"""One picture of a video's list of drawings (`mvs draw`): the words it is drawn from, the look they end with, the real
photo of the person it keeps, and the seed."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DrawingJobSpec:
    job_id: str                                               # the picture's name; its file is `<job_id><suffix>.png`
    prompt: str                                               # the third pass of its words (the picture protocol's part 3)
    look_sentence: str                                        # the video's look, said at the end of every prompt (part 2)
    reference_path: Path                                      # the free photo of the person the drawing keeps (part 4)
    seed: int                                                 # the same seed and words draw the same picture

    def build_full_prompt(self) -> str:
        """Give me the words the picture model reads: the prompt, then the look sentence."""

        return f"{self.prompt} {self.look_sentence}"
