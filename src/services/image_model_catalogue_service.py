"""Read the image models listed in `image-models.json` into specs, best first, and keep the ones this machine's
settings allow (`image.models` in playbook.local.json; empty: all)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

from pydantic.alias_generators import to_camel

import config
from models.image_model_spec import DRAWS_LIST
from models.image_model_spec import ImageModelSpec
from models.image_model_spec import RUNNER_LIST

__all__ = ["CATALOGUE_FILE", "load_catalogue", "select_allowed_models"]

CATALOGUE_FILE = config.PLAYBOOK_ROOT / "image-models.json"
# a field one runner needs and the other does not: left out of an entry, it is empty
OPTIONAL_FIELD_DEFAULTS = {"pipeline_class": "", "extra_module": "", "gpu_dtype": "", "mflux_command": "",
                           "mflux_base_model": "", "cuda_repository": "", "conditions": "", "is_gated": False,
                           "follows_reference_size": False}
RUNNER_FIELDS = {"diffusers": ("pipeline_class", "gpu_dtype"), "mflux": ("mflux_command", "mflux_base_model"),
                 "ideogram": ()}


def _build_spec(entry: dict) -> ImageModelSpec:
    """Give me the spec of one listed model; ValueError naming the model and the key when the entry is wrong."""

    name = entry.get("name", "<no name>")
    field_by_key = {to_camel(field.name): field.name for field in dataclasses.fields(ImageModelSpec)}
    kept = {key: value for key, value in entry.items() if not key.startswith("_")}   # `_note`: a note, no setting
    unknown_list = sorted(set(kept) - set(field_by_key))
    if unknown_list:
        raise ValueError(f"image model `{name}` in {CATALOGUE_FILE.name} has unknown keys: {', '.join(unknown_list)}")

    # 1. every field from the entry, an optional one empty when left out
    value_dict = dict(OPTIONAL_FIELD_DEFAULTS)
    value_dict.update({field_by_key[key]: value for key, value in kept.items()})
    missing_list = sorted(to_camel(field) for field in field_by_key.values() if field not in value_dict)
    if missing_list:
        raise ValueError(f"image model `{name}` in {CATALOGUE_FILE.name} lacks: {', '.join(missing_list)}")
    value_dict["file_patterns"] = tuple(value_dict["file_patterns"])
    value_dict["draws"] = tuple(value_dict["draws"])

    # 2. the runner, what it draws, and the fields its runner needs
    if value_dict["runner"] not in RUNNER_LIST:
        raise ValueError(f"image model `{name}`: runner `{value_dict['runner']}` is none of {', '.join(RUNNER_LIST)}")
    unknown_draws = sorted(set(value_dict["draws"]) - set(DRAWS_LIST))
    if not value_dict["draws"] or unknown_draws:
        raise ValueError(f"image model `{name}`: draws must be one or more of {', '.join(DRAWS_LIST)}")
    empty_list = [to_camel(field) for field in RUNNER_FIELDS[value_dict["runner"]] if not value_dict[field]]
    if empty_list:
        raise ValueError(f"image model `{name}` runs with {value_dict['runner']} and lacks: {', '.join(empty_list)}")

    return ImageModelSpec(**value_dict)


def load_catalogue(path: Path = CATALOGUE_FILE) -> tuple[ImageModelSpec, ...]:
    """Give me every model the file lists, the best quality first."""

    entry_list = json.loads(path.read_text(encoding="utf-8"))["models"]
    spec_list = [_build_spec(entry=entry) for entry in entry_list]
    name_list = [spec.name for spec in spec_list]
    repeated_list = sorted({name for name in name_list if name_list.count(name) > 1})
    if repeated_list:
        raise ValueError(f"{path.name} lists these image models twice: {', '.join(repeated_list)}")

    return tuple(sorted(spec_list, key=lambda spec: -spec.quality))


def select_allowed_models(catalogue: tuple[ImageModelSpec, ...],
                          allowed_names: list[str]) -> tuple[ImageModelSpec, ...]:
    """Give me the listed models this machine may use: those `allowed_names` names, or all when it is empty;
    ValueError naming a name the list does not hold."""

    if not allowed_names:
        return catalogue
    listed_names = {spec.name for spec in catalogue}
    unknown_list = sorted(set(allowed_names) - listed_names)
    if unknown_list:
        raise ValueError(f"image.models names {', '.join(unknown_list)}, which {CATALOGUE_FILE.name} does not list "
                         f"(it lists {', '.join(sorted(listed_names))})")

    return tuple(spec for spec in catalogue if spec.name in allowed_names)
