"""Download, once, the files the program itself needs offline, the base kit: the fonts, the icon library, the rivers the map
draws, the small model that cuts out a photo and the surfaces of the highway, poker table and lit windows looks. The voices and the picture models are on the model server, mvs-sp."""

from __future__ import annotations

import hashlib
import io
import ssl
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import certifi

import config
from services import icon_library_service
from services.highway_asset_files import HIGHWAY_FILES
from services.poker_asset_files import POKER_FILES
from services.window_asset_files import WINDOW_FILES

ASSET_ROOT = config.PLAYBOOK_ROOT / "assets" / "downloaded"  # gitignored; `fetch-assets` fills it
DOWNLOAD_TIMEOUT_S = 600                                      # the biggest file is 44 MB
INTER_ZIP = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"                 # OFL-1.1
NATURAL_EARTH = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson"  # public domain


@dataclass(frozen=True)
class AssetFileSpec:
    """One file to have on disk: where it goes, where it comes from, and the SHA-256 it must have."""

    target: str
    url: str
    sha256: str
    zip_member: str = ""                                       # set when the file is extracted from a zip at `url`
    is_icon_pack: bool = False                                 # the download is the icon package: installed, not written


ICON_PACK = AssetFileSpec("icons/index.json", "https://registry.npmjs.org/@tabler/icons/-/icons-3.50.0.tgz",  # MIT
                          "4c2eb678ed71cdcbf57a3e899c4e91f3445d680fbc1d57d27c7083a321c47303", is_icon_pack=True)


ASSET_FILES = (
    AssetFileSpec("fonts/Inter-Regular.ttf", INTER_ZIP, "40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82",
              "extras/ttf/Inter-Regular.ttf"),
    AssetFileSpec("fonts/Inter-SemiBold.ttf", INTER_ZIP, "78a843fade9d4612a5567302fb595b56976eb5fcebf4fea5a5912d638bafcde3",
              "extras/ttf/Inter-SemiBold.ttf"),
    AssetFileSpec("fonts/Inter-Bold.ttf", INTER_ZIP, "288316099b1e0a47a4716d159098005eef7c0066921f34e3200393dbdb01947f",
              "extras/ttf/Inter-Bold.ttf"),
    # the arcade look's pixel letters: Press Start 2P (OFL-1.1), used by the versus tool's arcade look
    AssetFileSpec("fonts/PressStart2P-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/pressstart2p/PressStart2P-Regular.ttf",
                  "034c77f1f05ec89421e4a63f0e3a4ca1ecf852cc6d2bf611f126f275728e017d"),
    # the brush's hand-written words (`brush_photo`): Caveat Brush (OFL-1.1)
    AssetFileSpec("fonts/CaveatBrush-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/caveatbrush/CaveatBrush-Regular.ttf",
                  "e565bd7bffd895ca64f8d1cb77c816b9b38d9c010246386a07c9648592f6f282"),
    # a singer video's words, one font for each kind of music (`renderer_web/kit/music_looks.css`), all OFL-1.1:
    # rock, metal, pop, soul and jazz, country, hip-hop
    AssetFileSpec("fonts/BebasNeue-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf",
                  "08e4623805102d819f58601e46e345648846075e363b2ceb23313c2d1c83ec73"),
    AssetFileSpec("fonts/MetalMania-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/metalmania/MetalMania-Regular.ttf",
                  "4b95f0e55b291990c26a7b68818b20c1b728a8be05a34982b7bb4736c46c19ea"),
    AssetFileSpec("fonts/Pacifico-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/pacifico/Pacifico-Regular.ttf",
                  "5b6c0d5334a7bf77dea52b975c5a0c408878c0f7115ed5b6fb151f634b7bf701"),
    AssetFileSpec("fonts/Limelight-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/limelight/Limelight-Regular.ttf",
                  "f5bf8a9159adfc5b9c756c85d812a4fd1299b8916fefdf39ad4b24ade6d8d0cf"),
    AssetFileSpec("fonts/Rye-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/rye/Rye-Regular.ttf",
                  "b7edee5e615ae1b6b07e9d030c1309152bf3672a0e8a2a46293e273730f5adba"),
    AssetFileSpec("fonts/Bungee-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/bungee/Bungee-Regular.ttf",
                  "c4f5361ce120af3e6b9156d0bf379fa19cda2ea0cd18ac01fd99596c6bf66e3f"),
    # the letters of the comic look's boxes and balloons (`renderer_web/kit/comic_kit.css`), OFL-1.1
    AssetFileSpec("fonts/Bangers-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/bangers/Bangers-Regular.ttf",
                  "4160a7311de9342674cce9160cde9fcbb30f48190397d86ff1b70b455af65824"),
    # the letters of the jewel case look (`renderer_web/kit/jewel_kit.css`): Cinzel for names and years, Playfair Display for a quote, OFL-1.1
    AssetFileSpec("fonts/Cinzel-Variable.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf",
                  "f4d83d34d1f6c741193e4acf4b3dff9531e5a67b6aa65228d00a7db72a4e0f34"),
    AssetFileSpec("fonts/PlayfairDisplay-Variable.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf",
                  "c40f2293766a503bc70cce9e512ef844a4ccb7cbcde792fe2ea31d191917d8d6"),
    # the letters of the pop-up book look (`renderer_web/kit/popup_kit.css`), OFL-1.1
    AssetFileSpec("fonts/LilitaOne-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/lilitaone/LilitaOne-Regular.ttf",
                  "f5b641c45c69d772ee4eda687bc9fda411d5cad6b0b45371491da4580cbc8d59"),
    # the block letters on the signs of the march look (`renderer_web/kit/march_kit.css`), OFL-1.1
    AssetFileSpec("fonts/Anton-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
                  "a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"),
    # the letters of an Arabic video's subtitles and on-screen words (Inter has none): Amiri (OFL-1.1, The Amiri Project
    # Authors), which holds every joined letter form the subtitle pictures are drawn with
    AssetFileSpec("fonts/Amiri-Regular.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf",
                  "ab391c4147d054c48976e98322ad0eefe1427aa0e0502a12a4c75d80a70cfcd7"),
    AssetFileSpec("fonts/Amiri-Bold.ttf",
                  "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Bold.ttf",
                  "cfccb794268e7d573d857e6d6a67f89cf8a053e8ffd85dfa0c8ec1bb36fc4827"),
    # the map's rivers: Natural Earth 1:10m (public domain), the world's large rivers and Europe's smaller ones, 10 MB
    AssetFileSpec("geo/ne_10m_rivers_lake_centerlines.geojson",
                  f"{NATURAL_EARTH}/ne_10m_rivers_lake_centerlines.geojson",
                  "bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a"),
    AssetFileSpec("geo/ne_10m_rivers_europe.geojson", f"{NATURAL_EARTH}/ne_10m_rivers_europe.geojson",
                  "90712202ac46985812e90840df9acd5101599a9c649868d5bc55ee96c2fedd4c"),
    # the picture scene's background remover: U^2-Net compressed (Apache-2.0), as rembg publishes it, 44 MB
    AssetFileSpec("cutout/silueta.onnx", "https://github.com/danielgatis/rembg/releases/download/v0.0.0/silueta.onnx",
              "75da6c8d2f8096ec743d071951be73b4a8bc7b3e51d9a6625d63644f90ffeedb"),
    # the highway look's surfaces, skies, rocks and things
    *(AssetFileSpec(*one) for one in HIGHWAY_FILES),
    # the poker table look's cloths, leather and wood, and its saloon
    *(AssetFileSpec(*one) for one in POKER_FILES),
    # the lit windows look's brick, stone and wood, its sky, suitcase and street lamp
    *(AssetFileSpec(*one) for one in WINDOW_FILES),
)


def _compute_file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)

    return digest.hexdigest()


def _fetch_bytes(url: str) -> bytes:
    # certifi's bundle, not the system's: a python.org Python on macOS ships with no certificates until a script is
    # run, and then refuses every HTTPS download as "unable to get local issuer certificate"
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_S, context=context) as response:
        return response.read()


def list_missing_assets() -> list[AssetFileSpec]:
    """Give me every asset that is absent or does not match its SHA-256."""

    missing = []
    for asset in ASSET_FILES:
        path = ASSET_ROOT / asset.target
        if not path.is_file() or _compute_file_hash(path) != asset.sha256:
            missing.append(asset)
    if not icon_library_service.is_installed():
        missing.append(ICON_PACK)

    return missing


def is_base_kit_on_disk() -> bool:
    """Is every file of the base kit on disk with its SHA-256?"""

    return not list_missing_assets()


def fetch_assets(report) -> int:
    """Download every missing file of the base kit, check its SHA-256, and give me how many were fetched; `report` takes one
    line."""

    fetched, zips = 0, {}
    for asset in list_missing_assets():
        if asset.zip_member:
            if asset.url not in zips:
                zips[asset.url] = zipfile.ZipFile(io.BytesIO(_fetch_bytes(asset.url)))
            payload = zips[asset.url].read(asset.zip_member)
        else:
            payload = _fetch_bytes(asset.url)
        if hashlib.sha256(payload).hexdigest() != asset.sha256:
            raise RuntimeError(f"{asset.target} from {asset.url} does not match its SHA-256; nothing was written")
        if asset.is_icon_pack:
            report(f"  installed {icon_library_service.install_pack(payload)} icons ({len(payload) / 1e6:.1f} MB)")
            fetched += 1
            continue
        target = ASSET_ROOT / asset.target
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + ".partial")
        partial.write_bytes(payload)
        partial.replace(target)
        report(f"  fetched {asset.target} ({len(payload) / 1e6:.1f} MB)")
        fetched += 1

    return fetched
