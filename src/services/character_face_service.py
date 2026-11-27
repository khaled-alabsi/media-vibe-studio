"""The script characters a face shows on screen: which of them speak in a scene, and the sound each one's talking clip is
made from (the scene's own audio with only that character's animations audible, so the face's lips move only on its words)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile

__all__ = ["list_scene_characters", "build_character_audio"]


def list_scene_characters(character_list: list[dict],
                          scene_timing: dict) -> list[dict]:
    """Give me the characters with a face who say at least one animation of this scene, in the script's order, each as
    {id, name, face}."""

    speaker_set = {animation.get("speaker") for animation in scene_timing["animations"]}

    return [{"id": character["id"], "name": character.get("name") or character["id"], "face": character["face"]}
            for character in character_list if character.get("face") and character["id"] in speaker_set]


def build_character_audio(scene_timing: dict,
                          character_id: str,
                          output_root: Path,
                          target: Path) -> Path:
    """Write into `target` a WAV as long as the scene's audio that is silent except where the character `character_id`
    speaks (`narrator` for the animations with no character), and give me `target`."""

    scene_samples, rate = soundfile.read(output_root / scene_timing["audio"], dtype="float32")
    character_samples = np.zeros(len(scene_samples), dtype=np.float32)
    for animation in scene_timing["animations"]:
        if (animation.get("speaker") or "narrator") != character_id:
            continue
        animation_samples, animation_rate = soundfile.read(output_root / animation["audio"], dtype="float32")
        if animation_rate != rate:
            raise ValueError(f"the animation {animation['audio']} is recorded at {animation_rate} Hz and its scene at {rate} Hz")
        first = int(round(animation["start"] * rate))
        last = min(len(character_samples), first + len(animation_samples))
        character_samples[first:last] = animation_samples[:last - first]
    target.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(target, character_samples, rate, subtype="PCM_16")

    return target
