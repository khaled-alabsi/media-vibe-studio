"""What one scene's attempt is judged against, beside its files."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SceneCheckRequest:
    slug: str                                                 # the scene
    scene_duration: float                                     # its narration's measured length in seconds
    fps: int                                                  # the video's frame rate
    min_text_px: float                                        # a text line shorter than this is too small
    # False for a scene rendered again from its spec on disk (`render-scene`): no call wrote it, so the call log and
    # the enhancer's edit report on disk belong to an earlier call and are not judged
    has_model_call: bool = True
    # False once casting has refused this scene in this run: a vision model's word on how a picture looks gets one
    # retry, never the scene's whole budget (round 12's scene 3 spent six attempts on a bell the reviewer found "not
    # quite an alert"), so a later refusal is kept on record and the scene is rendered with its pictures
    is_cast_binding: bool = True
