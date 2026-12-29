"""Brings every waiting song, video and preview to its end: it hands each one to the service provider, asks how far it is, and saves the
finished file. Everything it knows stands in the items, so a restart of this server loses nothing.

An item's `status` is `waiting` (the provider has not got it yet), `working` (it has), `done` or `failed`; `reason` says in one sentence what it
waits for or what went wrong."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
import traceback
from pathlib import Path
from typing import Callable

import prompt_service
import provider_client
import studio_store
from song_studio_errors import ProviderAwayError
from song_studio_errors import ProviderRefusedError
from song_studio_errors import SongStudioError

WAITING = "waiting"
WORKING = "working"
DONE = "done"
FAILED = "failed"
LOOK_EVERY_S = 3                                              # how often the provider is asked while something is being made
IDLE_LOOK_EVERY_S = 30                                        # `make-loops` writes its items from another process, which nobody announces
WAKE_EVERY_S = 60                                           # a computer needs some seconds to start: one packet a minute is enough
STARTING_WORDS = "The computer that makes the songs is off or asleep. It is being started."
AWAY_WORDS = "The computer that makes the songs does not answer now."
FORGOTTEN_WORDS = "The computer that makes the songs was restarted and lost this one. Run it again."
SIZE_DICT = {"wide": "1920x1080", "tall": "1080x1920"}
SMALL_SIZE_DICT = {"wide": "960x540", "tall": "540x960"}      # for a quick look at a part
LOOK_NAME_LIST = ("hue", "saturation", "contrast", "brightness", "grain")
POSTER_AT_S = 4                                               # a video's first seconds are often dark


def build_video_fields(video: dict,
                       speed: int | None) -> dict[str, str]:
    """Give me the fields of a video as the provider's form takes them."""

    template = video["template"]
    is_part = bool(video.get("partSeconds"))
    field_dict = {"effect": ",".join(template["effects"]),
                  "size": (SMALL_SIZE_DICT if is_part else SIZE_DICT)[video["shape"]],
                  "seed": str(video["seed"]),
                  "smear": "1" if is_part else str(template.get("smear") or 1)}
    if is_part:
        field_dict["seconds"] = str(video["partSeconds"])
    if speed:
        field_dict["tempo"] = str(speed)
    look = template.get("look") or {}
    field_dict.update({name: str(look[name]) for name in LOOK_NAME_LIST if look.get(name) is not None})

    return field_dict


def make_poster(video_path: Path,
                poster_path: Path) -> None:
    """Save one picture of a video, to show before it plays. Without FFmpeg there is none, and the page shows the video's first picture."""

    program = shutil.which("ffmpeg")
    if program is None:
        return
    subprocess.run([program, "-y", "-loglevel", "error", "-ss", str(POSTER_AT_S), "-i", str(video_path), "-frames:v", "1", "-vf", "scale=-2:640",
                    str(poster_path)], capture_output=True, timeout=60, check=False)


class JobService:
    """Works through the items that are not finished, one round after the other."""

    def __init__(self,
                 store: studio_store.StudioStore,
                 provider: provider_client.ProviderClient,
                 wake: Callable[[], None] | None = None) -> None:
        self.store = store
        self.provider = provider
        self.wake = wake                                      # starts the provider's computer; None: nobody can
        self.last_wake_at = 0.0
        self.news = threading.Event()                         # set when an item begins to wait, so nobody waits for the next round
        self.log: Callable[[str], None] = print

    def _send_wake(self) -> None:
        if self.wake is not None and time.time() - self.last_wake_at > WAKE_EVERY_S:
            self.last_wake_at = time.time()
            self.wake()

    def _change(self,
                kind: str,
                item: dict,
                **change_dict) -> None:
        """Write what changed; an item deleted meanwhile stays deleted."""

        if all(item.get(name) == value for name, value in change_dict.items()):
            return
        with self.store.lock:
            if self.store.find_file_path(kind=kind, item_id=item["id"], suffix=".json").is_file():
                self.store.change_item(kind=kind, item_id=item["id"], change_dict=change_dict)

    def _start(self,
               kind: str,
               item: dict) -> None:
        """Hand a waiting item to the provider."""

        if kind == studio_store.SONGS:
            job = self.provider.start_song(prompt=item["prompt"], lyrics=item["lyrics"], seconds=item["seconds"], seed=item["seed"])
        else:
            song = self.store.read_item(kind=studio_store.SONGS, item_id=item["songId"])
            if song["status"] == FAILED:
                self._change(kind, item, status=FAILED, reason="Its song could not be made.", endedAt=time.time())
                return
            if song["status"] != DONE:
                self._change(kind, item, reason="It waits for its song.")
                return
            song_path = self.store.find_file_path(kind=studio_store.SONGS, item_id=song["id"], suffix=song["fileSuffix"])
            speed = prompt_service.find_speed(layer_list=song.get("layers") or [])
            job = self.provider.start_video(song_path=song_path, field_dict=build_video_fields(video=item, speed=speed))
        self._change(kind, item, status=WORKING, providerJobId=job["id"], reason=_describe_wait(job), sentAt=time.time())

    def _save_result(self,
                     kind: str,
                     item: dict,
                     job: dict) -> None:
        """Fetch what a finished job made, then let the provider forget it."""

        path = provider_client.MUSIC_PATH if kind == studio_store.SONGS else provider_client.VIDEOS_PATH
        suffix = ".wav" if kind == studio_store.SONGS else ".mp4"
        file_path = self.store.find_file_path(kind=kind, item_id=item["id"], suffix=suffix)
        self.provider.fetch_file(path=path, job_id=job["id"], part="content", file_path=file_path)
        if job.get("has_score"):
            score_path = self.store.find_file_path(kind=kind, item_id=item["id"], suffix=".abc")
            self.provider.fetch_file(path=path, job_id=job["id"], part="score", file_path=score_path)
        if kind != studio_store.SONGS:
            make_poster(video_path=file_path, poster_path=file_path.with_suffix(".jpg"))
        self._change(kind, item, status=DONE, reason="", fileSuffix=suffix, hasScore=bool(job.get("has_score")), endedAt=time.time())
        try:
            self.provider.delete_job(path=path, job_id=job["id"])
        except SongStudioError:
            pass                                              # the file is here; the provider throws its own copy away after a day

    def _follow(self,
                kind: str,
                item: dict) -> None:
        """Ask how far an item is and save it when it is finished."""

        path = provider_client.MUSIC_PATH if kind == studio_store.SONGS else provider_client.VIDEOS_PATH
        try:
            job = self.provider.read_job(path=path, job_id=item["providerJobId"])
        except ProviderRefusedError as refused:
            if refused.status != 404:
                raise
            self._change(kind, item, status=FAILED, reason=FORGOTTEN_WORDS, endedAt=time.time())
            return
        if job["status"] == "completed":
            self._save_result(kind=kind, item=item, job=job)
        elif job["status"] == "failed":
            self._change(kind, item, status=FAILED, reason=job.get("error", {}).get("message") or "It failed without a reason.", endedAt=time.time())
        else:
            self._change(kind, item, reason=_describe_wait(job), workStartedAt=job.get("started_at"))

    def run_round(self) -> int:
        """Bring every open item one step on and give me how many are still open."""

        open_list = [(kind, item) for kind in (studio_store.SONGS, studio_store.VIDEOS) for item in reversed(self.store.list_items(kind=kind))
                     if item.get("status") in (WAITING, WORKING)]                       # the oldest first
        # an effect's loop is handed over alone, and only while nothing of the person's own is open
        is_loop_held = any(not item.get("previewOf") or item["status"] == WORKING for _, item in open_list)
        for kind, item in open_list:
            is_loop_start = bool(item.get("previewOf")) and item["status"] == WAITING
            if is_loop_start and is_loop_held:
                continue
            is_loop_held = is_loop_held or is_loop_start
            try:
                (self._start if item["status"] == WAITING else self._follow)(kind=kind, item=item)
            except ProviderAwayError:
                self._send_wake()
                words = STARTING_WORDS if self.wake is not None and item["status"] == WAITING else AWAY_WORDS
                self._change(kind, item, reason=words)
            except SongStudioError as refused:
                self._change(kind, item, status=FAILED, reason=str(refused), endedAt=time.time())

        return len(open_list)

    def run_forever(self) -> None:
        while True:
            try:
                open_count = self.run_round()
            except Exception:  # noqa: BLE001
                # the one place a round's failure ends: the next round tries again, and the trace goes to the server's own log
                self.log(traceback.format_exc())
                open_count = 1
            self.news.wait(timeout=LOOK_EVERY_S if open_count else IDLE_LOOK_EVERY_S)
            self.news.clear()

    def forget_job(self,
                   kind: str,
                   item: dict) -> None:
        """Tell the provider to drop the job of an item that is deleted here; one it is making now runs to its end there."""

        if item.get("status") != WORKING:
            return
        path = provider_client.MUSIC_PATH if kind == studio_store.SONGS else provider_client.VIDEOS_PATH
        try:
            self.provider.delete_job(path=path, job_id=item["providerJobId"])
        except SongStudioError:
            pass                                              # it is away or in the middle of the work: it throws the result away after a day


def _describe_wait(job: dict) -> str:
    """Give me why a job has not begun, as a sentence, or an empty text once it is being made."""

    words = str(job.get("waiting_for") or "").strip()

    return f"It waits: {words}." if words else ""
