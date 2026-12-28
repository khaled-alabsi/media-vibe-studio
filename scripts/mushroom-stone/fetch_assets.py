"""Fetch the free (CC0) Poly Haven models and surfaces of the mushroom under the paving stone, which `scene.py` draws.

    .venv/bin/python scripts/mushroom-stone/fetch_assets.py <models folder>
"""

import json
import sys
import urllib.request
from pathlib import Path

MODEL_LIST = ["moss_01", "grass_medium_01", "celandine_01"]
TEXTURE_LIST = ["rock_pitted_mossy", "brown_mud_leaves_01", "leafy_grass"]
SKY_LIST = ["cambridge", "autumn_hilly_field"]
SURFACE_KIND_LIST = ["Diffuse", "nor_gl", "Rough", "Displacement"]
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
        for kind in SURFACE_KIND_LIST:
            save_file(url=file_dict[kind]["2k"]["jpg"]["url"], path=assets / name / f"{kind}.jpg")
        print(name)
    for name in SKY_LIST:
        file_dict = json.loads(read_url(f"https://api.polyhaven.com/files/{name}"))
        save_file(url=file_dict["hdri"]["2k"]["hdr"]["url"], path=assets / "skies" / f"{name}.hdr")
        print(name)


fetch_all(assets=Path(sys.argv[1]))
