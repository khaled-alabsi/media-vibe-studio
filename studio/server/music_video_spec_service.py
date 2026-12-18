"""The scenes' spec of a music video, which the user edits on the page and the program renders: what the spec may hold (its contract),
a saved spec with the song's beats it is laid on, a check of an edit, and the saving of it. The contract and the check are the
program's own (`renderer_web/music_clip/music_clip.contract.json`, `music_clip_spec_service`), so the page offers exactly the scene kinds
and drop effects the renderer draws and refuses what it would refuse."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import music_video_job_service
import music_video_workspace_service as workspace_service
import repo_paths
from studio_errors import StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

from services import music_clip_spec_service  # noqa: E402  the contract's path, its defaults and the check of a spec
from services import singer_mask_service  # noqa: E402  the mask's default sizes
from services import video_generation_service  # noqa: E402  the video models' defaults and limits

SHOT_SIZE_LIST = [{"size": "480x832", "words": "Tall, 480 by 832 (the size the shots were measured at)"},
                  {"size": "832x480", "words": "Wide, 832 by 480"},
                  {"size": "640x640", "words": "Square, 640 by 640"}]   # each a size the video models take: sides in steps of 16, 256 to 848


def read_contract() -> dict:
    """Give me what the page offers for a music video: every scene kind and drop effect with its words, the glass shapes, the first colours
    and the defaults and limits of the tools."""

    contract = json.loads(music_clip_spec_service.CONTRACT_PATH.read_text(encoding="utf-8"))
    bottle_list = contract["data_schema"]["properties"]["faces"]["items"]["properties"]["bottle"]["enum"]

    return {"sceneKindDict": contract["scene_kinds"], "dropEffectDict": contract["drop_effects"], "bottleList": bottle_list,
            "defaultTintList": music_clip_spec_service.DEFAULT_TINT_LIST, "mostDrops": music_clip_spec_service.MAX_DROP_COUNT,
            "sceneTargetSeconds": music_clip_spec_service.SCENE_TARGET_SECONDS,
            "maskGrow": singer_mask_service.GROW_PIXELS, "maskSoften": singer_mask_service.SOFTEN_PIXELS,
            "shotMostSeconds": video_generation_service.MAX_SECONDS, "shotSeed": video_generation_service.DEFAULT_SEED,
            "shotSize": video_generation_service.DEFAULT_SIZE, "shotSizeList": SHOT_SIZE_LIST,
            "shotNegativePrompt": video_generation_service.DEFAULT_NEGATIVE_PROMPT,
            "shotModelWithPictureList": video_generation_service.REFERENCE_MODEL_NAME_LIST,
            "stillsMost": music_video_job_service.STILLS_MOST}


def check_spec(spec: dict) -> dict:
    """Give me what is wrong with the spec in plain words, as `{problemList, repeatedKindList}`: the renderer's own check, and the scene ideas
    the style never uses twice in a clip."""

    if not isinstance(spec, dict) or not isinstance(spec.get("scenes"), list):
        return {"problemList": ["the spec has no list of scenes"], "repeatedKindList": []}

    return {"problemList": music_clip_spec_service.list_spec_problems(spec=spec),
            "repeatedKindList": music_clip_spec_service.list_repeated_scene_kinds(spec=spec)}


def _read_beats(spec: dict,
                spec_path: Path) -> dict | None:
    """Give me the beats the spec is laid on: the ones it holds, or the file it names beside it; None when it has neither."""

    if "beats" in spec:
        return spec["beats"]
    beats_path = spec_path.parent / spec["beats_file"] if "beats_file" in spec else None
    if beats_path is not None and beats_path.is_file():
        return music_clip_spec_service.read_beats_file(path=beats_path)

    return None


def read_spec(workspace_dir: Path,
              name: str) -> dict:
    """Give me the spec named `name` (a spec of the workspace's list) as `{spec, beats, problemList, repeatedKindList}`, where `beats` is
    what the spec is laid on (the beats, the strong beats and the loudness), or None."""

    entry = workspace_service.find_entry(workspace_dir=workspace_dir, name=name)
    if entry is None or entry["kind"] != workspace_service.SPEC:
        raise StudioRequestError(f"\"{name}\" is not a scenes' spec of this music video. Pick one from the list.")
    spec_path = workspace_service.find_file_path(workspace_dir=workspace_dir, name=name)
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))

    return {"spec": spec, "beats": _read_beats(spec=spec, spec_path=spec_path), **check_spec(spec=spec)}


def save_spec(workspace_dir: Path,
              name: str,
              spec: dict) -> dict:
    """Write the user's edit of the spec `name` and give me it as `read_spec` does; StudioRequestError listing everything wrong when the
    renderer would refuse it, and then nothing is written."""

    current = read_spec(workspace_dir=workspace_dir, name=name)
    checked = check_spec(spec=spec)
    if checked["problemList"]:
        raise StudioRequestError("The scenes cannot be saved as they are: " + "; ".join(checked["problemList"]) + ".")
    spec_path = workspace_service.find_file_path(workspace_dir=workspace_dir, name=name)
    side_path = spec_path.with_name(f"{spec_path.name}.part")
    side_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    side_path.replace(spec_path)

    return {**current, "spec": spec, **checked}
