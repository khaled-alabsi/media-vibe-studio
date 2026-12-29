"""Fetch the free (CC0) Poly Haven models and surfaces of a scene: the recording room, which `studio.py` draws, or the pub counter, which
`scripts/last-orders/pub.py` draws.

    .venv/bin/python scripts/last-take/fetch_assets.py <models folder> [recording-room | pub]
"""

import json
import sys
import urllib.request
from pathlib import Path

SCENE_DICT = {"recording-room": {"models": ["wooden_stool_01"], "textures": ["wood_floor_worn", "oak_veneer_01", "rough_linen"]},
              "pub": {"models": ["wine_bottles_01"], "textures": ["dark_wood", "rosewood_veneer1", "fabric_leather_02"]}}
AGENT = {"User-Agent": "media-research/1.0 (personal video project)"}


def read_url(url: str) -> bytes:
    request = urllib.request.Request(url=url, headers=AGENT)
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def save_file(url: str, path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(read_url(url))


def fetch_all(assets: Path, scene: str) -> None:
    for name in SCENE_DICT[scene]["models"]:
        gltf = json.loads(read_url(f"https://api.polyhaven.com/files/{name}"))["gltf"]["2k"]["gltf"]
        save_file(url=gltf["url"], path=assets / name / f"{name}.gltf")
        for relative_path, entry in gltf["include"].items():
            save_file(url=entry["url"], path=assets / name / relative_path)
        print(name)
    for name in SCENE_DICT[scene]["textures"]:
        file_dict = json.loads(read_url(f"https://api.polyhaven.com/files/{name}"))
        for kind in ("Diffuse", "nor_gl", "Rough"):
            save_file(url=file_dict[kind]["2k"]["jpg"]["url"], path=assets / name / f"{kind}.jpg")
        print(name)


fetch_all(assets=Path(sys.argv[1]), scene=sys.argv[2] if len(sys.argv) > 2 else "recording-room")
