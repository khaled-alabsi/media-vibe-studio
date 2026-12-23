"""The models skill mode needs (a voice, a picture model, a presenter model), the setups that combine them, and what each
setup takes to download: read from `skill-mode-setups.json`, which holds every size measured from Hugging Face's file
listings. The models are installed on the model server, mvs-sp, by the command `render_install_command` writes."""

from __future__ import annotations

import json
from pathlib import Path

import config
from models.skill_mode_setup_spec import DownloadSpec
from models.skill_mode_setup_spec import SetupPartSpec
from models.skill_mode_setup_spec import SetupSpec
from models.skill_mode_setup_spec import SkillModeCatalogueSpec
from services import image_model_catalogue_service

__all__ = ["CATALOGUE_FILE", "load_catalogue", "find_setup", "list_setup_parts", "calculate_download_size_bytes",
           "calculate_needed_gpu_memory_gb", "format_size", "render_install_command", "render_narration_settings"]

CATALOGUE_FILE = config.SETTINGS_DIR / "skill-mode-setups.json"
BYTES_PER_GB = 1_000_000_000                                  # the sizes are written in decimal gigabytes everywhere


def _build_download_list(part_name: str,
                         entry: dict) -> tuple[DownloadSpec, ...]:
    """Give me the downloads of one part: those it lists, or for a picture part the repository its image model has in
    `image-models.json`."""

    if "imageModel" not in entry:
        download_list = [DownloadSpec(repository=download["repository"], size_bytes=download["sizeBytes"])
                         for download in entry["downloads"]]

        return tuple(download_list)
    image_spec_list = [spec for spec in image_model_catalogue_service.load_catalogue()
                       if spec.name == entry["imageModel"]]
    if not image_spec_list or len(entry.get("downloads", [])) != 1:
        raise ValueError(f"part `{part_name}` in {CATALOGUE_FILE.name} names the image model `{entry['imageModel']}`, "
                         f"which image-models.json does not list, or gives its size more than once")

    return (DownloadSpec(repository=image_spec_list[0].repository, size_bytes=entry["downloads"][0]["sizeBytes"]),)


def _build_part(name: str,
                entry: dict) -> SetupPartSpec:
    return SetupPartSpec(name=name,
                         title=entry["title"],
                         does=entry["does"],
                         server_model=entry["serverModel"],
                         download_list=_build_download_list(part_name=name, entry=entry),
                         gpu_memory_gb=entry["gpuMemoryGb"],
                         gpu_memory_source=entry["gpuMemorySource"],
                         limit_note=entry["limitNote"],
                         speed_note=entry["speedNote"])


def _build_setup(entry: dict,
                 part_dict: dict[str, SetupPartSpec],
                 narration_dict: dict) -> SetupSpec:
    """Give me one setup; ValueError naming the setup and what it refers to that the file does not hold."""

    unknown_part_list = [name for name in entry["parts"] if name not in part_dict]
    narration_name = entry["narrationSettings"]
    if unknown_part_list or (narration_name is not None and narration_name not in narration_dict):
        raise ValueError(f"setup `{entry['name']}` in {CATALOGUE_FILE.name} names a part or narration settings the "
                         f"file does not hold: {', '.join(unknown_part_list) or narration_name}")

    narration_settings = None if narration_name is None else narration_dict[narration_name]

    return SetupSpec(name=entry["name"],
                     title=entry["title"],
                     description=entry["description"],
                     has_base_kit=entry["hasBaseKit"],
                     part_name_list=tuple(entry["parts"]),
                     narration_settings=narration_settings,
                     notes=entry["notes"])


def load_catalogue(path: Path = CATALOGUE_FILE) -> SkillModeCatalogueSpec:
    """Give me the base kit, every part and every setup the file lists, in the order the wizard shows them."""

    content = json.loads(path.read_text(encoding="utf-8"))
    part_dict = {name: _build_part(name=name, entry=entry) for name, entry in content["parts"].items()}
    setup_list = [_build_setup(entry=entry, part_dict=part_dict, narration_dict=content["narrationSettingsByName"])
                  for entry in content["setups"]]
    name_list = [setup.name for setup in setup_list]
    repeated_list = sorted({name for name in name_list if name_list.count(name) > 1})
    if repeated_list:
        raise ValueError(f"{path.name} lists these setups twice: {', '.join(repeated_list)}")

    return SkillModeCatalogueSpec(base_kit_size_bytes=content["baseKit"]["sizeBytes"],
                                  base_kit_does=content["baseKit"]["does"],
                                  part_dict=part_dict,
                                  setup_list=tuple(setup_list))


def find_setup(catalogue: SkillModeCatalogueSpec,
               name: str) -> SetupSpec:
    """Give me the setup called `name`; ValueError naming the setups there are."""

    for setup in catalogue.setup_list:
        if setup.name == name:
            return setup
    known_names = ", ".join(setup.name for setup in catalogue.setup_list)
    raise ValueError(f"no setup called `{name}`; the setups are {known_names}")


def list_setup_parts(catalogue: SkillModeCatalogueSpec,
                     setup: SetupSpec) -> list[SetupPartSpec]:
    """Give me the models a setup downloads, in the order it lists them."""

    return [catalogue.part_dict[name] for name in setup.part_name_list]


def calculate_download_size_bytes(catalogue: SkillModeCatalogueSpec,
                                  setup: SetupSpec) -> int:
    """Give me the whole download of a setup in bytes: its base kit, when it has one, and each model."""

    base_kit_bytes = catalogue.base_kit_size_bytes if setup.has_base_kit else 0

    return base_kit_bytes + sum(part.size_bytes for part in list_setup_parts(catalogue=catalogue, setup=setup))


def calculate_needed_gpu_memory_gb(catalogue: SkillModeCatalogueSpec,
                                   setup: SetupSpec) -> float:
    """Give me the graphics memory a setup needs: the largest of its models, since they run one after another; 0 when
    it has none."""

    gpu_memory_list = [part.gpu_memory_gb for part in list_setup_parts(catalogue=catalogue, setup=setup)]

    return max(gpu_memory_list, default=0.0)


def render_install_command(catalogue: SkillModeCatalogueSpec,
                           setup: SetupSpec) -> str:
    """Give me the mvs-sp command that installs a setup's models; an empty text when mvs-sp offers none of them."""

    server_model_list = [part.server_model for part in list_setup_parts(catalogue=catalogue, setup=setup) if part.server_model]
    if not server_model_list:
        return ""

    return f"mvs-sp setup-model-server --models {','.join(server_model_list)}"


def format_size(size_bytes: int) -> str:
    """Give me a size in gigabytes with two decimals, as the documentation writes it: `33.56 GB`."""

    return f"{size_bytes / BYTES_PER_GB:.2f} GB"


def render_narration_settings(setup: SetupSpec) -> str:
    """Give me the lines a setup asks to add to `playbook.local.json`, as JSON text; an empty text when it asks for
    none."""

    if setup.narration_settings is None:
        return ""

    return json.dumps(setup.narration_settings, indent=2)
