"""Download, once, the files a run needs offline: the Kokoro model and voices, the German Piper voice, the font, the
icon library."""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import io
import ssl
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import certifi

import config  # first: it points the Hugging Face cache at the repository's models folder
from services import icon_library_service
from services import image_generation_service
from services import models_folder_service

ASSET_ROOT = config.PLAYBOOK_ROOT / "assets" / "downloaded"  # gitignored; `fetch-assets` fills it
DOWNLOAD_TIMEOUT_S = 600                                      # the biggest file is ~92 MB
KOKORO_RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"  # MIT code, Apache-2.0 weights
PIPER_VOICES = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"                     # voice data CC0 (thorsten)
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
    AssetFileSpec("kokoro/kokoro-v1.0.int8.onnx", f"{KOKORO_RELEASE}/kokoro-v1.0.int8.onnx",
              "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"),
    AssetFileSpec("kokoro/voices-v1.0.bin", f"{KOKORO_RELEASE}/voices-v1.0.bin",
              "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
    AssetFileSpec("piper/de_DE-thorsten-medium.onnx", f"{PIPER_VOICES}/de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx",
              "7e64762d8e5118bb578f2eea6207e1a35a8e0c30595010b666f983fc87bb7819"),
    AssetFileSpec("piper/de_DE-thorsten-medium.onnx.json",
              f"{PIPER_VOICES}/de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx.json",
              "974adee790533adb273a1ac88f49027d2a1b8f0f2cf4905954a4791e79264e85"),
    AssetFileSpec("piper/de_DE-kerstin-low.onnx", f"{PIPER_VOICES}/de/de_DE/kerstin/low/de_DE-kerstin-low.onnx",
              "d352a7641892cebf2903859af94e9ba81a141110215fe3943bcda7f7da401b7a"),     # voice data CC0 (kerstin)
    AssetFileSpec("piper/de_DE-kerstin-low.onnx.json", f"{PIPER_VOICES}/de/de_DE/kerstin/low/de_DE-kerstin-low.onnx.json",
              "56e708556b7b9b7a53c4f8957e021421e69f11a600962bba554cffbe72cf2d47"),
    AssetFileSpec("piper/tr_TR-fahrettin-medium.onnx",
              f"{PIPER_VOICES}/tr/tr_TR/fahrettin/medium/tr_TR-fahrettin-medium.onnx",
              "39081c47270180e8a0dfac69b07bf329fb6d039fcc1279dbe26c2daf2848b190"),     # voice data CC0 (fahrettin)
    AssetFileSpec("piper/tr_TR-fahrettin-medium.onnx.json",
              f"{PIPER_VOICES}/tr/tr_TR/fahrettin/medium/tr_TR-fahrettin-medium.onnx.json",
              "93741b234acc5f123430a0e343f619e01cfda6b1dc0970ee80bce7da22b1a09b"),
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


# Models the program loads through Hugging Face, kept in `config.MODELS_DIR` (the repository's own folder) and fetched
# here so a new machine needs no first-use download: (repository, the files the model loads). Chatterbox is not here:
# no language speaks with it by default, and it downloads into the same folder the first time one does. The image
# models of `image-models.json` load only from this folder (7.5 GB for Iris-3B, 5.5 GB for klein, 2.1 GB for SDXS),
# never download in a run.
SPEECH_MODELS = (("wite-tech/pocket-tts-turkish", ("config.yaml", "model.safetensors", "tokenizer.model",
                                                   "voices/*.wav")),)


def _list_models_to_fetch(image_model_names: list[str] | None,
                          platform_name: str = sys.platform) -> list[tuple[str, tuple[str, ...]]]:
    """Give me the speech models and the image models to fetch: those named, or every one this machine may use;
    ValueError naming an image model that is not listed or not allowed. An mflux model draws on Apple's MLX only, so
    off macOS it is not one this machine may use, and only a name given for it fetches it there. A gated model
    (Ideogram: 14 to 21 GB, weights under a licence with conditions) is fetched only when its name is given."""

    image_spec_list = [spec for spec in image_generation_service.MODEL_LIST
                       if (spec.runner != "mflux" or platform_name == "darwin") and not spec.is_gated]
    if image_model_names is not None:
        image_spec_list = [image_generation_service.find_model(name=name) for name in image_model_names]

    return [*SPEECH_MODELS, *((image_generation_service.find_build_repository(spec=spec, platform_name=platform_name),
                               spec.file_patterns) for spec in image_spec_list)]


def is_model_on_disk(repository: str,
                     file_patterns: tuple[str, ...]) -> bool:
    """Is every file of `repository` that `file_patterns` name already in a models folder (`modelsDir` or one of
    `extraModelsDirs`)? Nothing is downloaded."""

    return models_folder_service.is_snapshot_on_disk(repository=repository, file_patterns=file_patterns)


def fetch_model(repository: str,
                file_patterns: tuple[str, ...]) -> str:
    """Download the files of `repository` that `file_patterns` name into the models folder, and give me the folder
    they are in."""

    huggingface_hub = importlib.import_module("huggingface_hub")      # a model package: only the model server's computer has it

    return huggingface_hub.snapshot_download(repository, allow_patterns=list(file_patterns))


def fetch_file(address: str,
               path: Path) -> None:
    """Download the file at `address` to `path`, through a `.part` file, so a stopped download never looks finished."""

    context = ssl.create_default_context(cafile=certifi.where())     # see _fetch_bytes: certifi's certificates
    part_path = path.with_name(path.name + ".part")
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(address, timeout=DOWNLOAD_TIMEOUT_S, context=context) as response, \
            part_path.open("wb") as part_file:
        while chunk := response.read(1024 * 1024):
            part_file.write(chunk)
    part_path.replace(path)


def find_file_size_bytes(address: str) -> int | None:
    """Give me how many bytes the file at `address` holds, or None when the server cannot be reached or does not say."""

    context = ssl.create_default_context(cafile=certifi.where())
    request = urllib.request.Request(address, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_S, context=context) as response:
            length_text = response.headers.get("Content-Length")
    except OSError:                                                   # urllib's URLError is an OSError: offline
        return None

    return int(length_text) if length_text else None


def _fetch_models(report,
                  image_model_names: list[str] | None) -> int:
    """Download every Hugging Face model the program needs that the models folder lacks; give me how many."""

    if importlib.util.find_spec("huggingface_hub") is None:     # the container image and any computer that serves no model
        report("  the models are not fetched here: huggingface_hub is not installed, and this computer serves no model "
               "(requirements-host.txt, the `host` extra, installs it)")

        return 0

    fetched = 0
    for repository, patterns in _list_models_to_fetch(image_model_names=image_model_names):
        if is_model_on_disk(repository=repository, file_patterns=patterns):
            continue
        report(f"  fetching model {repository} ...")
        fetch_model(repository=repository, file_patterns=patterns)
        report(f"  fetched model {repository} into {config.MODELS_DIR}")
        fetched += 1

    return fetched


BASE_KIT_TARGET_PREFIXES = ("kokoro/", "fonts/", "geo/", "cutout/")  # with the icon library: what every setup needs


def _list_missing_base_kit() -> list[AssetFileSpec]:
    """Give me the files of the base kit (Kokoro, the fonts, the rivers, the cut-out model, the icon library) that
    are absent or do not match their SHA-256."""

    return [asset for asset in list_missing_assets()
            if asset.is_icon_pack or asset.target.startswith(BASE_KIT_TARGET_PREFIXES)]


def is_base_kit_on_disk() -> bool:
    """Is every file of the base kit on disk with its SHA-256?"""

    return not _list_missing_base_kit()


def _write_missing_assets(report,
                          missing_list: list[AssetFileSpec]) -> int:
    """Download each file of `missing_list`, check its SHA-256, write it, and give me how many were written."""

    fetched, zips = 0, {}
    for asset in missing_list:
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


def fetch_base_kit(report) -> int:
    """Download the files of the base kit that are missing (Kokoro, the fonts, the rivers, the cut-out model, the icon
    library) and none of the speech or image models, and give me how many were fetched; `report` takes one line."""

    return _write_missing_assets(report=report, missing_list=_list_missing_base_kit())


def fetch_assets(report,
                 image_model_names: list[str] | None = None) -> int:
    """Download every missing asset, check its SHA-256, and give me how many were fetched; `report` takes one line.
    `image_model_names` names the image models to fetch; None fetches every one this machine may use."""

    fetched = _fetch_models(report=report, image_model_names=image_model_names)
    fetched += _write_missing_assets(report=report, missing_list=list_missing_assets())

    return fetched
