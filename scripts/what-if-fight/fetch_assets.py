"""Fetch what the 3D fight is drawn from into `.cache/what-if-fight/`: the MakeHuman add-on (GPL, a tool only), the few used
files of MakeHuman's CC0 asset pack and three CC0 surfaces of Poly Haven. A file that is there is not fetched again.

    .venv/bin/python scripts/what-if-fight/fetch_assets.py [--blender <path of the Blender program>]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import ssl
import subprocess
import urllib.request
import zipfile
from pathlib import Path

import certifi

USER_AGENT = "mvs-research/1.0"
HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / ".cache" / "what-if-fight"
BLENDER = Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"
ADDON_URL = ("https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/"
             "add-on-mpfb-v2.0.18.zip")                                                     # 46 MB, GPL-3.0-or-later
ADDON_SHA256 = "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad"              # the add-on list's own hash
PACK_URL = "https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip"
# the parts of the 280 MB CC0 pack the two fighters wear, about 19 MB of it
PACK_FOLDERS = ("skins/young_caucasian_male/", "skins/middleage_african_male/", "eyes/low-poly/", "eyes/materials/",
                "eyebrows/eyebrow001/", "hair/afro01/", "hair/short02/", "clothes/shoes01/")
SURFACE_URL = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{stem}/{stem}_{kind}_1k.jpg"   # CC0
SURFACES = ("cobblestone_floor_08", "brick_wall_006", "weathered_planks")
SURFACE_KINDS = ("diff", "nor_gl", "rough")
BLOCK_BYTES = 1 << 20                                      # one request for this much, so a zip's small reads cost few requests
CC0 = "CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/"
PACK_CREDIT = f"MakeHuman system assets by the MakeHuman Community, https://static.makehumancommunity.org, {CC0}"
SURFACE_CREDIT = f"Poly Haven, https://polyhaven.com/a/{{stem}}, {CC0}"
ADDON_CREDIT = ("MPFB add-on by the MakeHuman Community, https://extensions.blender.org/add-ons/mpfb/, GPL-3.0-or-later, "
                "https://www.gnu.org/licenses/gpl-3.0.html (a tool only: no video holds any of it)")


class RangeFile(io.RawIOBase):
    """A file on a web server read piece by piece, so that a few members of a large zip are all that is downloaded."""

    def __init__(self, url: str):
        self.url = url
        self.place = 0
        with _open_url(url=url, method="HEAD") as answer:
            self.size = int(answer.headers["Content-Length"])
        self.block_start = 0
        self.block = b""

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.place

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self.place, io.SEEK_END: self.size}[whence]
        self.place = base + offset

        return self.place

    def read(self, count: int = -1) -> bytes:
        end = self.size if count < 0 else min(self.size, self.place + count)
        if end <= self.place:
            return b""
        if not (self.block_start <= self.place and end <= self.block_start + len(self.block)):
            last = min(self.size, max(end, self.place + BLOCK_BYTES)) - 1
            with _open_url(url=self.url, headers={"Range": f"bytes={self.place}-{last}"}) as answer:
                self.block_start, self.block = self.place, answer.read()
        piece = self.block[self.place - self.block_start:end - self.block_start]
        self.place += len(piece)

        return piece


def _open_url(url: str,
              method: str = "GET",
              headers: dict | None = None):
    request = urllib.request.Request(url=url, method=method, headers={"User-Agent": USER_AGENT, **(headers or {})})

    # certifi's bundle: a python.org Python on macOS refuses every HTTPS download without it
    context = ssl.create_default_context(cafile=certifi.where())

    return urllib.request.urlopen(url=request, timeout=120, context=context)


def _save(path: Path,
          content: bytes) -> None:
    # a file is there whole or not at all: it gets its name once every byte is written
    path.parent.mkdir(parents=True, exist_ok=True)
    part_path = path.with_name(path.name + ".part")
    part_path.write_bytes(content)
    part_path.replace(path)


def fetch_pack_files(assets_dir: Path) -> None:
    """Take the fighters' files out of MakeHuman's asset pack into `assets_dir`."""

    done_path = assets_dir / "fetched.txt"
    if done_path.exists():
        return
    with zipfile.ZipFile(RangeFile(PACK_URL)) as pack:
        member_list = [name for name in pack.namelist() if name.startswith(PACK_FOLDERS) and not name.endswith("/")]
        missing_list = [folder for folder in PACK_FOLDERS if not any(name.startswith(folder) for name in member_list)]
        if missing_list:
            raise SystemExit(f"the asset pack holds nothing under {', '.join(missing_list)}")
        for name in member_list:
            _save(path=assets_dir / name, content=pack.read(name))
            print(f"fetched {name} ({PACK_CREDIT})")
    _save(path=done_path, content="\n".join(member_list).encode())


def fetch_surfaces(textures_dir: Path) -> None:
    """Fetch the photographed paving, brick and planks into `textures_dir`."""

    for stem in SURFACES:
        for kind in SURFACE_KINDS:
            path = textures_dir / f"{stem}_{kind}.jpg"
            if path.exists():
                continue
            with _open_url(url=SURFACE_URL.format(stem=stem, kind=kind)) as answer:
                _save(path=path, content=answer.read())
            print(f"fetched {path.name} ({SURFACE_CREDIT.format(stem=stem)})")


def fetch_addon(blender: Path,
                cache_dir: Path) -> None:
    """Install the MakeHuman add-on into a Blender profile of the fight's own, so the user's Blender stays as it is."""

    user_dir = cache_dir / "blender-user"
    if (user_dir / "extensions" / "user_default" / "mpfb").is_dir():
        return
    zip_path = cache_dir / "mpfb.zip"
    with _open_url(url=ADDON_URL) as answer:
        content = answer.read()
    if hashlib.sha256(content).hexdigest() != ADDON_SHA256:
        raise SystemExit("the add-on's download does not match its hash")
    _save(path=zip_path, content=content)
    subprocess.run([str(blender), "--command", "extension", "install-file", "--repo", "user_default", "--enable", str(zip_path)],
                   env={**os.environ, "BLENDER_USER_RESOURCES": str(user_dir)}, check=True)
    zip_path.unlink()
    print(f"installed {ADDON_CREDIT}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, default=BLENDER)
    args = parser.parse_args()
    fetch_pack_files(assets_dir=CACHE / "assets")
    fetch_surfaces(textures_dir=CACHE / "textures")
    fetch_addon(blender=args.blender, cache_dir=CACHE)
    print("the fight's assets are in", CACHE)


if __name__ == "__main__":
    main()
