"""Keeps everything a person makes in Song Studio in one data folder: each style, template, song, video and draft is one JSON file, and a
finished song or video lies beside its own. Nothing here is ever written into the program's own folder."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

from song_studio_errors import ItemMissingError
from song_studio_errors import WrongRequestError

STYLES = "styles"
SONG_TEMPLATES = "song-templates"
VIDEO_TEMPLATES = "video-templates"
SONGS = "songs"
VIDEOS = "videos"
DRAFTS = "drafts"
KIND_LIST = (STYLES, SONG_TEMPLATES, VIDEO_TEMPLATES, SONGS, VIDEOS, DRAFTS)
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")           # safe as a file name on every system


class StudioStore:
    """Reads and writes the items; one item is changed by one request at a time."""

    def __init__(self,
                 data_dir: Path) -> None:
        self.data_dir = data_dir
        self.lock = threading.RLock()
        for kind in KIND_LIST:
            (data_dir / kind).mkdir(parents=True, exist_ok=True)

    def _find_path(self,
                   kind: str,
                   item_id: str) -> Path:
        if kind not in KIND_LIST or not ID_PATTERN.fullmatch(item_id):
            raise ItemMissingError("This item does not exist.")

        return self.data_dir / kind / f"{item_id}.json"

    def find_file_path(self,
                       kind: str,
                       item_id: str,
                       suffix: str) -> Path:
        """Give me where the file of an item lies, such as a song's sound: beside its JSON file, with its own ending."""

        return self._find_path(kind=kind, item_id=item_id).with_suffix(suffix)

    def list_items(self,
                   kind: str) -> list[dict]:
        """Give me every item of a kind, the newest first."""

        with self.lock:
            item_list = [json.loads(path.read_text(encoding="utf-8")) for path in (self.data_dir / kind).glob("*.json")]

        return sorted(item_list, key=lambda item: item.get("madeAt", 0), reverse=True)

    def read_item(self,
                  kind: str,
                  item_id: str) -> dict:
        path = self._find_path(kind=kind, item_id=item_id)
        with self.lock:
            if not path.is_file():
                raise ItemMissingError("This item does not exist any more.")

            return json.loads(path.read_text(encoding="utf-8"))

    def write_item(self,
                   kind: str,
                   item: dict) -> dict:
        """Write the item under its `id`; an item with no id is a new one and gets one."""

        whole_item = {"madeAt": time.time(), **item}
        whole_item["id"] = item.get("id") or build_id(name=str(item.get("name") or item.get("title") or kind))
        path = self._find_path(kind=kind, item_id=whole_item["id"])
        unfinished_path = path.with_suffix(".json.tmp")       # a crash while writing leaves the old item whole
        with self.lock:
            unfinished_path.write_text(json.dumps(whole_item, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(unfinished_path, path)

        return whole_item

    def change_item(self,
                    kind: str,
                    item_id: str,
                    change_dict: dict) -> dict:
        """Change some fields of an item and give me the whole item."""

        with self.lock:
            return self.write_item(kind=kind, item={**self.read_item(kind=kind, item_id=item_id), **change_dict, "id": item_id})

    def delete_item(self,
                    kind: str,
                    item_id: str) -> None:
        """Delete an item with its files."""

        path = self._find_path(kind=kind, item_id=item_id)
        with self.lock:
            if not path.is_file():
                raise ItemMissingError("This item does not exist any more.")
            for file_path in path.parent.glob(f"{item_id}.*"):
                file_path.unlink()


def build_id(name: str) -> str:
    """Give me a new id a person can still read in the data folder."""

    plain_name = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-") or "item"

    return f"{plain_name}-{uuid.uuid4().hex[:8]}"


def check_name(item: dict,
               field: str = "name") -> str:
    """Give me the item's name without spaces round it; an item with no name is refused."""

    name = str(item.get(field) or "").strip()
    if not name:
        raise WrongRequestError("Give it a name first.")

    return name[:120]
