"""Knows the provider's effects that fit any song, and gives each a video template to start from.

What the provider says is kept in the data folder, so the templates are there while its computer is asleep. The short loop of an effect is an
ordinary video in the store, marked with `previewOf`."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import job_service
import provider_client
import studio_store
from song_studio_errors import SongStudioError

EFFECT_NAME_PATH = Path(__file__).resolve().parents[1] / "seed" / "effect_names.json"
PLAIN_LOOK = {"hue": 0, "saturation": 1, "contrast": 1, "brightness": 0, "grain": 0}
REFRESH_EVERY_S = 1800
FIRST_REFRESH_EVERY_S = 20
BUILT_IN_PREFIX = "effect-"                                # the id of the template every effect has from the start


class EffectService:
    """Reads the effects from the provider once in a while and remembers them."""

    def __init__(self,
                 store: studio_store.StudioStore,
                 provider: provider_client.ProviderClient) -> None:
        self.store = store
        self.provider = provider
        self.catalogue_path = store.data_dir / "effects.json"
        self.name_dict = json.loads(EFFECT_NAME_PATH.read_text(encoding="utf-8"))
        self.lock = threading.Lock()

    def refresh(self) -> bool:
        """Ask the provider for its effects; say False when it does not answer, and what was known before stays."""

        try:
            details = self.provider.read_model(model=provider_client.VIDEO_MODEL)["details"]
        except SongStudioError:
            return False
        with self.lock:
            self.catalogue_path.write_text(json.dumps(details, ensure_ascii=False, indent=1), encoding="utf-8")

        return True

    def refresh_forever(self) -> None:
        """Ask again and again: soon while nothing is known yet, since the provider's computer may be asleep, else twice an hour."""

        while True:
            self.refresh()
            time.sleep(REFRESH_EVERY_S if self.catalogue_path.is_file() else FIRST_REFRESH_EVERY_S)

    def list_effects(self) -> list[dict]:
        """Give me every effect that fits any song: its name for people, what it shows, whether the start number changes it, and its loop."""

        with self.lock:
            details = json.loads(self.catalogue_path.read_text(encoding="utf-8")) if self.catalogue_path.is_file() else {}
        loop_dict = {video["previewOf"]: video["id"] for video in self.store.list_items(kind=studio_store.VIDEOS)
                     if video.get("previewOf") and video["status"] == job_service.DONE}
        fact_dict = details.get("effect_facts", {})
        effect_list = [{"id": effect_id, "name": self.name_dict.get(effect_id, effect_id), "description": description,
                        "hasSeed": fact_dict[effect_id]["seed_changes_it"], "loopId": loop_dict.get(effect_id)}
                       for effect_id, description in details.get("effects", {}).items() if fact_dict.get(effect_id, {}).get("fits_any_song")]

        return sorted(effect_list, key=lambda effect: effect["name"])

    def list_templates(self) -> list[dict]:
        """Give me the person's own video templates, then one ready template for each effect."""

        own_list = self.store.list_items(kind=studio_store.VIDEO_TEMPLATES)
        built_in_list = [{"id": f"{BUILT_IN_PREFIX}{effect['id']}", "name": effect["name"], "effects": [effect["id"]], "smear": 1, "seed": None,
                          "look": PLAIN_LOOK, "isBuiltIn": True} for effect in self.list_effects()]

        return [*own_list, *built_in_list]
