"""Fetch the free (CC0) Poly Haven surfaces of the globe's stand, table and closet, which `scene.py` draws.

    .venv/bin/python scripts/hidden-globe/fetch_assets.py <models folder>
"""

import json
import sys
import urllib.request
from pathlib import Path

TEXTURE_LIST = ["oak_veneer_01", "american_walnut_veneer"]     # the table and the closet, the stand
SURFACE_KIND_LIST = ["Diffuse", "nor_gl", "Rough"]
AGENT = {"User-Agent": "media-research/1.0 (personal video project)"}


def read_url(url: str) -> bytes:
    request = urllib.request.Request(url=url, headers=AGENT)
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def fetch_all(assets: Path) -> None:
    for name in TEXTURE_LIST:
        file_dict = json.loads(read_url(url=f"https://api.polyhaven.com/files/{name}"))
        for kind in SURFACE_KIND_LIST:
            path = assets / name / f"{kind}.jpg"
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(read_url(url=file_dict[kind]["2k"]["jpg"]["url"]))
        print(name)


if __name__ == "__main__":
    fetch_all(assets=Path(sys.argv[1]))
