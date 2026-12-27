"""Fetch the free (CC0) Poly Haven models and surfaces of the lamp room, which `room.py` draws.

    .venv/bin/python scripts/lamp-room/fetch_assets.py <models folder>
"""

import json
import sys
import urllib.request
from pathlib import Path

MODEL_LIST = ["old_bed_frame", "painted_wooden_chair_01", "round_wooden_table_01", "painted_wooden_cabinet", "mantel_clock_01"]
TEXTURE_LIST = ["painted_plaster_wall", "rough_linen", "gingham_check", "wood_floor_worn"]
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


def fetch_all(assets: Path) -> None:
    for name in MODEL_LIST:
        gltf = json.loads(read_url(f"https://api.polyhaven.com/files/{name}"))["gltf"]["2k"]["gltf"]
        save_file(url=gltf["url"], path=assets / name / f"{name}.gltf")
        for relative_path, entry in gltf["include"].items():
            save_file(url=entry["url"], path=assets / name / relative_path)
        print(name)
    for name in TEXTURE_LIST:
        file_dict = json.loads(read_url(f"https://api.polyhaven.com/files/{name}"))
        for kind in ("Diffuse", "nor_gl", "Rough"):
            save_file(url=file_dict[kind]["2k"]["jpg"]["url"], path=assets / name / f"{kind}.jpg")
        print(name)


fetch_all(assets=Path(sys.argv[1]))
