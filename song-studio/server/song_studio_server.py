"""Song Studio's server: it serves the page, keeps what a person makes, and has the service provider make the songs and draw the videos.

Usage:
  python song-studio/server/song_studio_server.py serve --data <folder> --provider http://<computer>:8792 [--port 8841] [--host 0.0.0.0]
      [--wake-card 00:11:22:33:44:55]      the network card of the provider's computer: a packet to it starts the computer
  python song-studio/server/song_studio_server.py import --data <folder> [--styles styles.json] [--library <folder of songs>]
      reads styles and songs you already have into the data folder
  python song-studio/server/song_studio_server.py make-loops --data <folder> --song song.flac
      has the running server draw the short loop of every effect that has none yet

It uses Python's own library alone. It has no password: run it inside the home network only."""

from __future__ import annotations

import argparse
import functools
import json
import mimetypes
import random
import re
import shutil
import socket
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
from urllib.parse import urlsplit

import effect_service
import job_service
import library_import_service
import prompt_service
import provider_client
import song_warning_service
import studio_store
from song_studio_errors import ItemMissingError
from song_studio_errors import SongStudioError
from song_studio_errors import WrongRequestError

APP_DIR = Path(__file__).resolve().parents[1]
WEB_DIR = APP_DIR / "web" / "dist"
SEED_STYLES_PATH = APP_DIR / "seed" / "styles.json"
LOOP_SONG_ID = "loop-song"                                    # the song every effect's short loop is drawn to
LOOP_SECONDS = 8
PART_SECONDS = 10                                             # what "Try 10 seconds" draws
HIGHEST_SEED = 999_999
MAX_BODY_BYTES = 2_000_000                                    # every request is a small JSON text
COPY_BYTES = 256 * 1024
TITLE_FIELDS = ("title", "mark", "isHidden")                  # what a finished song can still change
MARK_LIST = ("", "love", "yes", "no")
EDITABLE_KIND_LIST = (studio_store.STYLES, studio_store.SONG_TEMPLATES, studio_store.VIDEO_TEMPLATES)


def send_wake_packet(card: str) -> None:
    """Start the computer with this network card: six bytes `ff`, then the card's address sixteen times."""

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as packet_socket:
        packet_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        packet_socket.sendto(b"\xff" * 6 + bytes.fromhex(re.sub(r"[:-]", "", card)) * 16, ("255.255.255.255", 9))


class SongStudio:
    """What the page can ask for, without any HTTP."""

    def __init__(self,
                 store: studio_store.StudioStore,
                 provider: provider_client.ProviderClient,
                 jobs: job_service.JobService,
                 effects: effect_service.EffectService) -> None:
        self.store = store
        self.provider = provider
        self.jobs = jobs
        self.effects = effects

    def read_library(self) -> dict:
        """Give me everything one can start from."""

        return {"styles": self.store.list_items(kind=studio_store.STYLES),
                "songTemplates": sorted(self.store.list_items(kind=studio_store.SONG_TEMPLATES), key=lambda template: template["name"].lower()),
                "videoTemplates": self.effects.list_templates(),
                "effects": self.effects.list_effects()}

    def read_work(self) -> dict:
        """Give me the songs and the videos, finished and in work. The songs' boxes and words are asked for one by one."""

        song_list = [{name: value for name, value in song.items() if name not in ("layers", "sections", "lyrics")}
                     for song in self.store.list_items(kind=studio_store.SONGS) if song["id"] != LOOP_SONG_ID]
        video_list = [video for video in self.store.list_items(kind=studio_store.VIDEOS) if not video.get("previewOf")]

        return {"songs": song_list, "videos": video_list, "now": time.time()}

    def save_item(self,
                  kind: str,
                  item: dict) -> dict:
        """Write a style or a template: a new one without an `id`, or over the person's own with one."""

        name = studio_store.check_name(item=item)
        if str(item.get("id") or "").startswith(effect_service.BUILT_IN_PREFIX):
            raise WrongRequestError("A ready template stays as it is: save yours as a new one.")
        if kind == studio_store.VIDEO_TEMPLATES:
            whole_item = self._check_template(template=item)
        else:
            whole_item = {**prompt_service.check_song_wish(wish=item), "styleName": str(item.get("styleName") or "")}
        if item.get("id"):
            self.store.read_item(kind=kind, item_id=item["id"])                         # saving over needs one that is there
            whole_item["id"] = item["id"]

        return self.store.write_item(kind=kind, item={**whole_item, "name": name})

    def _check_template(self,
                        template: dict) -> dict:
        """Give me a video template in the shape the store keeps; an effect nobody knows is refused."""

        known_set = {effect["id"] for effect in self.effects.list_effects()}
        effect_list = [str(effect) for effect in template.get("effects") or []]
        if not effect_list:
            raise WrongRequestError("Pick a video template first.")
        for effect in effect_list:
            if effect not in known_set:
                raise WrongRequestError(f"The effect “{effect}” is not known here.")
        seed = template.get("seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= HIGHEST_SEED):
            raise WrongRequestError(f"The start number must be a whole number from 0 to {HIGHEST_SEED}.")

        return {"effects": effect_list, "smear": int(template.get("smear") or 1), "seed": seed,
                "look": {**effect_service.PLAIN_LOOK, **(template.get("look") or {})}, "name": str(template.get("name") or "")}

    def describe_wish(self,
                      wish: dict) -> dict:
        """Give me the prompt and the words as the model would get them, and what is worth a second look."""

        layer_list, section_list = wish.get("layers") or [], wish.get("sections") or []
        older_list = [song for song in self.store.list_items(kind=studio_store.SONGS) if song["id"] != LOOP_SONG_ID]
        older_list.extend(self.store.list_items(kind=studio_store.SONG_TEMPLATES))
        own_name_set = {wish.get("fromName"), wish.get("title")}
        other_list = [song for song in older_list if (song.get("title") or song.get("name")) not in own_name_set]

        is_instrumental = bool(wish.get("isInstrumental"))

        return {"prompt": prompt_service.build_prompt(layer_list=layer_list, is_instrumental=is_instrumental),
                "lyrics": prompt_service.build_lyrics(section_list=section_list, layer_list=layer_list, is_instrumental=is_instrumental),
                "warnings": song_warning_service.list_warnings(wish=wish, older_song_list=other_list)}

    def make_song(self,
                  wish: dict) -> dict:
        """Begin a song with the boxes and the words of the wish."""

        whole_wish = prompt_service.check_song_wish(wish=wish)
        text_dict = self.describe_wish(wish=wish)
        seed = wish.get("seed")
        if seed is None:
            seed = random.randint(1, HIGHEST_SEED)
        elif isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= HIGHEST_SEED:
            raise WrongRequestError(f"The start number must be a whole number from 0 to {HIGHEST_SEED}.")
        title = str(wish.get("title") or "").strip()[:120] or prompt_service.find_title(section_list=whole_wish["sections"])
        song = self.store.write_item(kind=studio_store.SONGS,
                                     item={**whole_wish, "title": title, "styleName": str(wish.get("styleName") or ""), "prompt": text_dict["prompt"],
                                           "lyrics": text_dict["lyrics"], "speed": prompt_service.find_speed(layer_list=whole_wish["layers"]),
                                           "seed": seed, "mark": "", "status": job_service.WAITING, "reason": ""})
        self.jobs.news.set()

        return song

    def make_videos(self,
                    wish: dict) -> list[dict]:
        """Begin the video of a song in each shape the wish names."""

        song = self.store.read_item(kind=studio_store.SONGS, item_id=str(wish.get("songId") or ""))
        template = self._check_template(template=wish.get("template") or {})
        shape_list = [shape for shape in job_service.SIZE_DICT if shape in (wish.get("shapes") or [])]
        if not shape_list:
            raise WrongRequestError("Pick wide, tall or both.")
        seed = template["seed"] if template["seed"] is not None else random.randint(1, HIGHEST_SEED)
        is_part = bool(wish.get("isPart"))
        video_list = [self.store.write_item(kind=studio_store.VIDEOS,
                                            item={"songId": song["id"], "title": song["title"], "template": template, "seed": seed, "shape": shape,
                                                  "partSeconds": PART_SECONDS if is_part else None, "status": job_service.WAITING, "reason": ""})
                      for shape in shape_list]
        self.jobs.news.set()

        return video_list

    def run_again(self,
                  kind: str,
                  item_id: str) -> dict:
        """Begin a failed song or video once more, with everything as it was."""

        item = self.store.read_item(kind=kind, item_id=item_id)
        if item["status"] != job_service.FAILED:
            raise WrongRequestError("Only one that failed can be run again.")
        change_dict = {"status": job_service.WAITING, "reason": "", "providerJobId": None, "workStartedAt": None, "endedAt": None}
        changed = self.store.change_item(kind=kind, item_id=item_id, change_dict=change_dict)
        self.jobs.news.set()

        return changed

    def change_song(self,
                    song_id: str,
                    change: dict) -> dict:
        """Give a song another name or mark."""

        change_dict = {name: change[name] for name in TITLE_FIELDS if name in change}
        if "title" in change_dict:
            change_dict["title"] = studio_store.check_name(item=change_dict, field="title")
        if change_dict.get("mark", "") not in MARK_LIST:
            raise WrongRequestError("This mark is not known.")

        return self.store.change_item(kind=studio_store.SONGS, item_id=song_id, change_dict=change_dict)

    def delete_item(self,
                    kind: str,
                    item_id: str) -> dict:
        """Delete an item with its files. A song's videos stay: each holds everything it was made from."""

        # the page writes a draft a moment after the last keystroke, so one can be thrown away before it ever came
        if kind == studio_store.DRAFTS and not self.store.find_file_path(kind=kind, item_id=item_id, suffix=".json").is_file():
            return {"id": item_id, "deleted": False}
        item = self.store.read_item(kind=kind, item_id=item_id)
        if kind in (studio_store.SONGS, studio_store.VIDEOS):
            self.jobs.forget_job(kind=kind, item=item)
        self.store.delete_item(kind=kind, item_id=item_id)

        return {"id": item_id, "deleted": True}

    def save_draft(self,
                   draft_id: str,
                   draft: dict) -> dict:
        return self.store.write_item(kind=studio_store.DRAFTS, item={"content": draft, "id": draft_id, "madeAt": time.time()})

    def read_drafts(self) -> dict:
        return {draft["id"]: draft["content"] for draft in self.store.list_items(kind=studio_store.DRAFTS)}


class SongStudioHandler(BaseHTTPRequestHandler):
    """One request: it finds what is asked for, and answers with JSON, a file, or a part of a file."""

    protocol_version = "HTTP/1.1"
    studio: SongStudio                                        # set by `build_server`

    def log_message(self, *_: object) -> None:                # a page that asks every few seconds would fill the log
        pass

    def _send(self,
              status: int,
              body: bytes,
              content_type: str,
              header_dict: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in (header_dict or {"Cache-Control": "no-store"}).items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self,
                   content: object,
                   status: int = 200) -> None:
        self._send(status=status, body=json.dumps(content, ensure_ascii=False).encode(), content_type="application/json; charset=utf-8")

    def _send_file(self,
                   path: Path,
                   download_name: str = "") -> None:
        """Send a file, or the part of it the `Range` header asks for: an iPhone plays no sound and no video without parts."""

        if not path.is_file():
            raise ItemMissingError("This file does not exist.")
        size = path.stat().st_size
        found = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        start, end = 0, size - 1
        is_part = found is not None and bool(found.group(1) or found.group(2))
        if is_part:
            if found.group(1):
                start = int(found.group(1))
                end = min(int(found.group(2) or end), end)
            else:
                start = max(0, size - int(found.group(2)))    # `bytes=-500`: the last 500
            if start > end:
                self._send(status=416, body=b"", content_type="text/plain", header_dict={"Content-Range": f"bytes */{size}"})
                return
        self.send_response(206 if is_part else 200)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if is_part:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        if self.command == "HEAD":
            return
        with path.open("rb") as file:
            file.seek(start)
            left = end - start + 1
            while left > 0 and (piece := file.read(min(COPY_BYTES, left))):
                self.wfile.write(piece)
                left -= len(piece)

    def _send_item_file(self,
                        kind: str,
                        item_id: str,
                        wish: str) -> None:
        """Send a song's sound or score, or a video or its picture; `download` gives the file a readable name."""

        item = self.studio.store.read_item(kind=kind, item_id=item_id)
        suffix = {"poster": ".jpg", "score": ".abc"}.get(wish, item.get("fileSuffix") or ".none")
        plain_title = re.sub(r"[^A-Za-z0-9]+", "-", str(item.get("title") or "")).strip("-") or "song"
        shape = f"-{item['shape']}" if item.get("shape") else ""
        download_name = f"{plain_title}{shape}{suffix}" if wish == "download" else ""
        self._send_file(path=self.studio.store.find_file_path(kind=kind, item_id=item_id, suffix=suffix), download_name=download_name)

    def _send_page(self,
                   path: str) -> None:
        """Send a file of the built page."""

        file_path = (WEB_DIR / (path.lstrip("/") or "index.html")).resolve()
        if not file_path.is_relative_to(WEB_DIR.resolve()):
            raise ItemMissingError("This file does not exist.")
        if not WEB_DIR.is_dir():
            raise ItemMissingError("The page is not built yet: run `npm run build:song-studio`.")
        self._send_file(path=file_path)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        is_json = self.headers.get_content_type() == "application/json"                  # a form of another site cannot send this type unasked
        if not is_json or length > MAX_BODY_BYTES:
            self.close_connection = True                      # the body stays unread, so nothing after it can be read either
            raise WrongRequestError("The request is too large." if is_json else "The request must be JSON.")
        try:
            body = json.loads(self.rfile.read(length))
        except ValueError as broken:
            raise WrongRequestError("The request is not whole.") from broken
        if not isinstance(body, dict):
            raise WrongRequestError("The request must be a JSON object.")

        return body

    def _answer_get(self,
                    part_list: list[str]) -> None:
        studio = self.studio
        match part_list:
            case ["library"]:
                self._send_json(studio.read_library())
            case ["work"]:
                self._send_json(studio.read_work())
            case ["drafts"]:
                self._send_json(studio.read_drafts())
            case ["songs", song_id]:
                self._send_json(studio.store.read_item(kind=studio_store.SONGS, item_id=song_id))
            case [("songs" | "videos") as kind, item_id, ("file" | "download" | "poster" | "score") as wish]:
                self._send_item_file(kind=kind, item_id=item_id, wish=wish)
            case _:
                raise ItemMissingError("This address does not exist.")

    def _answer_change(self,
                       part_list: list[str]) -> None:
        studio = self.studio
        body = self._read_body()
        match [self.command, *part_list]:
            case ["POST", "describe"]:
                self._send_json(studio.describe_wish(wish=body))
            case ["POST", "songs"]:
                self._send_json(studio.make_song(wish=body), status=201)
            case ["POST", "videos"]:
                self._send_json({"videos": studio.make_videos(wish=body)}, status=201)
            case ["POST", ("songs" | "videos") as kind, item_id, "again"]:
                self._send_json(studio.run_again(kind=kind, item_id=item_id))
            case ["POST", kind] if kind in EDITABLE_KIND_LIST:
                self._send_json(studio.save_item(kind=kind, item={**body, "id": None}), status=201)
            case ["PUT", "drafts", draft_id]:
                self._send_json(studio.save_draft(draft_id=draft_id, draft=body))
            case ["PUT", kind, item_id] if kind in EDITABLE_KIND_LIST:
                self._send_json(studio.save_item(kind=kind, item={**body, "id": item_id}))
            case ["PATCH", "songs", song_id]:
                self._send_json(studio.change_song(song_id=song_id, change=body))
            case _:
                raise ItemMissingError("This address does not exist.")

    def _answer_delete(self,
                       part_list: list[str]) -> None:
        match part_list:
            case [kind, item_id] if kind in studio_store.KIND_LIST:
                self._send_json(self.studio.delete_item(kind=kind, item_id=item_id))
            case _:
                raise ItemMissingError("This address does not exist.")

    def _answer(self) -> None:
        path = unquote(urlsplit(self.path).path)
        part_list = path.strip("/").split("/")
        try:
            if part_list[0] != "api":
                self._send_page(path=path)
            elif self.command in ("GET", "HEAD"):
                self._answer_get(part_list=part_list[1:])
            elif self.command == "DELETE":
                self._answer_delete(part_list=part_list[1:])
            else:
                self._answer_change(part_list=part_list[1:])
        except ItemMissingError as missing:
            self._send_json({"error": str(missing)}, status=404)
        except SongStudioError as refused:
            self._send_json({"error": str(refused)}, status=400)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True                      # the phone stopped listening, as every player does when one skips
        except Exception:  # noqa: BLE001
            # the one place a request's failure ends: the page gets a sentence, the server's log the trace
            print(traceback.format_exc(), file=sys.stderr, flush=True)
            self._send_json({"error": "The server made a mistake. Its log says which."}, status=500)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = _answer


def build_studio(data_dir: Path,
                 provider_url: str,
                 wake_card: str = "") -> SongStudio:
    """Give me the studio on a data folder; a new folder gets the ready styles."""

    store = studio_store.StudioStore(data_dir=data_dir)
    if not store.list_items(kind=studio_store.STYLES):
        library_import_service.import_styles(store=store, styles_path=SEED_STYLES_PATH)
    provider = provider_client.ProviderClient(url=provider_url)
    wake = functools.partial(send_wake_packet, card=wake_card) if wake_card else None

    return SongStudio(store=store, provider=provider, jobs=job_service.JobService(store=store, provider=provider, wake=wake),
                      effects=effect_service.EffectService(store=store, provider=provider))


def build_server(studio: SongStudio,
                 host: str,
                 port: int) -> ThreadingHTTPServer:
    handler = type("BoundSongStudioHandler", (SongStudioHandler,), {"studio": studio})

    return ThreadingHTTPServer((host, port), handler)


def make_loops(data_dir: Path,
               song_path: Path) -> int:
    """Put a short loop of every effect without one into the work of the running server and give me how many those are."""

    store = studio_store.StudioStore(data_dir=data_dir)
    effects = effect_service.EffectService(store=store, provider=provider_client.ProviderClient(url=""))
    song_file_path = store.find_file_path(kind=studio_store.SONGS, item_id=LOOP_SONG_ID, suffix=song_path.suffix)
    shutil.copyfile(song_path, song_file_path)
    store.write_item(kind=studio_store.SONGS, item={"id": LOOP_SONG_ID, "title": "Loops", "status": job_service.DONE, "fileSuffix": song_path.suffix, "layers": []})
    asked_set = {video["previewOf"] for video in store.list_items(kind=studio_store.VIDEOS) if video.get("previewOf") and video["status"] != job_service.FAILED}
    new_list = [effect for effect in effects.list_effects() if effect["id"] not in asked_set]
    for effect in new_list:
        template = {"effects": [effect["id"]], "smear": 1, "look": effect_service.PLAIN_LOOK, "name": effect["name"]}
        store.write_item(kind=studio_store.VIDEOS,
                         item={"id": f"loop-{effect['id']}", "songId": LOOP_SONG_ID, "title": effect["name"], "template": template, "seed": 1, "shape": "tall",
                               "partSeconds": LOOP_SECONDS, "previewOf": effect["id"], "status": job_service.WAITING, "reason": ""})

    return len(new_list)


def main(argument_list: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command = parser.add_subparsers(dest="command", required=True)
    serve_parser = command.add_parser("serve")
    serve_parser.add_argument("--host", default="0.0.0.0")
    serve_parser.add_argument("--port", type=int, default=8841)
    serve_parser.add_argument("--provider", required=True)
    serve_parser.add_argument("--wake-card", default="")
    import_parser = command.add_parser("import")
    import_parser.add_argument("--styles", type=Path)
    import_parser.add_argument("--library", type=Path)
    loop_parser = command.add_parser("make-loops")
    loop_parser.add_argument("--song", type=Path, required=True)
    for each_parser in (serve_parser, import_parser, loop_parser):
        each_parser.add_argument("--data", type=Path, required=True)
    arguments = parser.parse_args(argument_list)

    if arguments.command == "import":
        store = studio_store.StudioStore(data_dir=arguments.data)
        if arguments.styles:
            print(f"{library_import_service.import_styles(store=store, styles_path=arguments.styles)} new styles")
        if arguments.library:
            print(f"{library_import_service.import_library(store=store, library_dir=arguments.library)} songs of the library")
        return 0
    if arguments.command == "make-loops":
        print(f"{make_loops(data_dir=arguments.data, song_path=arguments.song)} loops wait to be drawn")
        return 0

    studio = build_studio(data_dir=arguments.data, provider_url=arguments.provider, wake_card=arguments.wake_card)
    threading.Thread(target=studio.effects.refresh_forever, daemon=True).start()
    threading.Thread(target=studio.jobs.run_forever, daemon=True).start()
    server = build_server(studio=studio, host=arguments.host, port=arguments.port)
    print(f"Song Studio: http://127.0.0.1:{arguments.port}/", flush=True)
    server.serve_forever()

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
