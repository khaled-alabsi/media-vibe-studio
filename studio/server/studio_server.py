"""Media Vibe Studio's server: it serves the editor page, d2v's template pages for the live view, and the owner's
projects, and asks d2v for each scene's timeline.

    .venv/bin/python studio/server/studio_server.py [--host 0.0.0.0] [--port 8790] [--projects-dir <folder>]
        [--samples-dir <folder>] [--base-path /mac/vibe-studio] [--users-file <json>]

Each flag can be set by an environment variable instead: MVS_HOST, MVS_PORT, MVS_PROJECTS_DIR, MVS_SAMPLES_DIR,
MVS_USERS_FILE, MVS_BASE_PATH; the flag wins.

The page is built first: `npm run build:studio` writes `studio/web/dist/`, which this server serves at `/`.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import signal
import sys
import traceback
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

import credits_service
import export_service
import fact_check_service
import full_video_service
import known_names_service
import maker_service
import music_video_job_service
import music_video_models_service
import music_video_spec_service
import music_video_workspace_service
import photo_search_service
import picture_tools_service
import plain_findings
import pre_video_service
import project_picture_check_service
import preview_video_service
import project_store
import project_story_check_service
import recording_import_job_service
import repo_paths
import sample_store
import scene_check_service
import scene_preview_service
import scene_template_service
import template_catalogue_service
import thumbnail_service
import youtube_upload_job_service
import user_store
import video_style_service
import video_template_store
import voice_library_service
import voice_server_service
from studio_errors import StudioAccessError, StudioHostError, StudioLoginError, StudioRequestError
from models.transcription_errors import TranscriptionHostError, TranscriptionRefusedError  # noqa: E402
from services import avatar_look_service  # noqa: E402  where the finished video lays a face
from services import music_bed_service  # noqa: E402  the voice treatments the Voice tab offers
from services import sound_effect_service  # noqa: E402  the sets of sound effects the Voice tab offers
from services import transcription_service  # noqa: E402  push to talk: the words of a recording the page made
from services import model_endpoint_client  # noqa: E402  the voice server the settings name, if any
import atexit  # noqa: E402
import config  # noqa: E402  d2v's settings: the studio points its voices at the server it starts
from services import studio_project_service  # noqa: E402  d2v's service for a studio project; the path to d2v's services is set by scene_preview_service above
from services import voice_personality_service  # noqa: E402  the voice personalities the Voice tab's Personality menu offers
from services import announcer_style_service  # noqa: E402  the announcer styles a scene's Announcer style menu offers
from utils import ffmpeg_path_utils  # noqa: E402  puts the folder that holds ffmpeg on the search path at the start

DEFAULT_HOST = "0.0.0.0"                                  # every machine on the home network, the owner's phone too
DEFAULT_PORT = 8790                                       # a port no other program on this Mac listens on (8765 is taken)
PLAYBOOK_FILE = repo_paths.D2V_DIR / "settings" / "playbook.default.json"   # d2v's settings: the voice's moods
STATIC_ROOT_DICT = {                                      # a page path's first part -> the folder it is read from
    "node_modules": repo_paths.NODE_MODULES_DIR,
    "media-vibe-studio/renderer_web": repo_paths.D2V_DIR / "renderer_web",
    # a scene page under media-vibe-studio/renderer_web/templates/ loads its libraries from ../../node_modules/
    "media-vibe-studio/node_modules": repo_paths.NODE_MODULES_DIR,
    "media-vibe-studio/assets": repo_paths.D2V_DIR / "assets",
    "media-vibe-studio/.cache": repo_paths.REPO_ROOT / ".cache",  # the pictures the program found or made, which a scene names
}
JSON_TYPE = "application/json; charset=utf-8"             # every API answer
LIBRARY_CACHE_SECONDS = 3600                              # an editing session's length: a pulled change shows by the next hour
OPEN_API_PATHS = (["login"], ["logout"], ["me"])          # the only calls answered before a login
mimetypes.add_type("text/javascript", ".mjs")             # an ES module must come with a script type
mimetypes.add_type("text/javascript", ".js")


def load_mood_names() -> list[str]:
    """Give me the moods the voice can speak an animation in, from d2v's settings."""

    playbook = json.loads(PLAYBOOK_FILE.read_text(encoding="utf-8"))

    return list(playbook["narration"]["chatterboxMoods"])


def list_personalities() -> list[dict]:
    """Give me the voice personalities the page's Personality menu offers, in the menu's order, each as {id, title, summary,
    who}: its name, one sentence about it and who the speaker is."""

    return [{"id": personality.id, "title": personality.title, "summary": personality.summary, "who": personality.who}
            for personality in voice_personality_service.list_personalities()]


def list_face_names() -> list[str]:
    """Give me the avatar faces d2v has, by name."""

    return sorted(path.stem for path in repo_paths.PRESENTERS_DIR.glob("*.png"))


def load_face_titles() -> dict[str, str]:
    """Give me what each avatar face looks like in a few words ("Young woman, long dark hair"), by the face's name, as the page shows
    it in a face choice; a face with no words here is shown by its file name."""

    titles_file = repo_paths.PRESENTERS_DIR / "face-titles.json"
    if not titles_file.is_file():
        return {}

    return json.loads(titles_file.read_text(encoding="utf-8"))


def normalize_base_path(base_path: str) -> str:
    """Give me the base path as "" for the root, or "/mac/vibe-studio": a slash first, none at the end."""

    trimmed = base_path.strip().strip("/")

    return f"/{trimmed}" if trimmed else ""


def find_static_file(url_path: str) -> Path | None:
    """Give me the file a page path names, only inside the folders the studio serves (the built page at the root,
    the libraries, d2v's template pages and pictures); None for anything else."""

    relative_path = unquote(url_path).lstrip("/") or "index.html"
    for prefix, root in STATIC_ROOT_DICT.items():
        if relative_path.startswith(f"{prefix}/"):
            candidate = _file_inside(root=root, relative_path=relative_path[len(prefix) + 1:])
            if candidate:
                return candidate

    return _file_inside(root=repo_paths.PAGE_DIR, relative_path=relative_path)


def _file_inside(root: Path,
                 relative_path: str) -> Path | None:
    """Give me the file `relative_path` names below `root`, or None when it is no file or its path climbs out of `root`
    with `..`. A folder inside `root` that is a link to a folder elsewhere (the downloaded assets shared between two
    checkouts) is followed: its owner put the link there."""

    parts = PurePosixPath(relative_path).parts
    if any(part == ".." or ":" in part or "\\" in part for part in parts):   # a drive or a backslash would leave `root` on Windows
        return None
    candidate = root.joinpath(*parts)

    return candidate if candidate.is_file() else None


class StudioRequestHandler(BaseHTTPRequestHandler):
    projects_dir: Path = repo_paths.DEFAULT_PROJECTS_DIR   # set by `main` from `--projects-dir`
    samples_dir: Path = repo_paths.DEFAULT_SAMPLES_DIR      # set by `main` from `--samples-dir`
    catalogue: dict = {}                                    # the tools, styles, moods and faces, read once at start
    user_password_dict: dict = {}                           # who may log in, read once at start
    base_path: str = ""                                     # "" serves at the root; "/mac/vibe-studio" serves only under it
    maker_settings: maker_service.MakerSettings = maker_service.read_maker_settings(environment={})   # the model hosts, set at start

    def log_message(self, format: str, *args) -> None:      # one line per request is noise in the console
        return

    def _send_json(self,
                   status: HTTPStatus,
                   body: object,
                   cookie: str = "") -> None:

        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", JSON_TYPE)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(payload)

    def _find_cookie_path(self) -> str:
        """The address the login cookie is kept for: the studio's base path; behind a proxy that strips the prefix
        before this server sees it, the prefix the proxy names in X-Forwarded-Prefix; else the whole site."""

        prefix = self.base_path or normalize_base_path(base_path=self.headers.get("X-Forwarded-Prefix") or "")

        return f"{prefix}/"

    def _read_user_name(self) -> str:
        """The logged-in user, from the session cookie the browser sends; refused when there is none."""

        morsel = SimpleCookie(self.headers.get("Cookie") or "").get(user_store.SESSION_COOKIE)
        if morsel is None:
            raise StudioLoginError("You are not logged in. Log in again.")

        return user_store.read_session_user(projects_dir=self.projects_dir,
                                            user_password_dict=self.user_password_dict,
                                            session_token=morsel.value)

    def _route_login(self,
                     part_list: list[str]) -> None:
        """Log in, log out, or say who is logged in."""

        if part_list == ["login"]:
            request = self._read_json()
            user_name = str(request.get("user", ""))
            user_store.check_login(user_password_dict=self.user_password_dict,
                                   user_name=user_name,
                                   password=str(request.get("password", "")))
            session_token = user_store.make_session_token(projects_dir=self.projects_dir, user_name=user_name)
            cookie = (f"{user_store.SESSION_COOKIE}={session_token}; Path={self._find_cookie_path()}; HttpOnly; "
                      f"SameSite=Lax; Max-Age={user_store.SESSION_SECONDS}")
            self._send_json(status=HTTPStatus.OK, body={"user": user_name}, cookie=cookie)
            return
        if part_list == ["logout"]:
            cookie = f"{user_store.SESSION_COOKIE}=; Path={self._find_cookie_path()}; HttpOnly; SameSite=Lax; Max-Age=0"
            self._send_json(status=HTTPStatus.OK, body={"user": ""}, cookie=cookie)
            return
        user_name = self._read_user_name()
        other_user_list = sorted(name for name in self.user_password_dict if name != user_name)
        self._send_json(status=HTTPStatus.OK, body={"user": user_name, "otherUsers": other_user_list})

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError as error:       # the page sent something that is not JSON: say where
            raise StudioRequestError("The studio could not read what the page sent. Reload the page and try again.") from error

    @staticmethod
    def _read_whole_number(request: dict,
                           key: str) -> int:
        """Give me the whole number the page sent under `key`, 0 when it sent none."""

        try:
            return int(request.get(key) or 0)
        except (TypeError, ValueError) as error:
            raise StudioRequestError(f"The studio could not read the number the page sent for {key}. Reload the page and try again.") from error

    def _send_bytes(self,
                    payload: bytes,
                    content_type: str,
                    cache_control: str = "private, max-age=3600") -> None:
        """The default keeps a file an hour: a made file's name holds its content's hash."""

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(payload)

    def _route_make(self,
                    user_name: str,
                    what: str) -> None:
        """Make the words, the plan of scenes, the voice, a picture or a face the details panel asked for, in the project named by the
        request; the user must be allowed to open that project."""

        request = self._read_json()
        folder_name = str(request.get("folder", ""))
        project = project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
        project_dir = self.projects_dir / folder_name
        language = str(request.get("language") or project.get("language") or "en")
        if what == "words":
            scene = request["scene"]
            entry = next((tool for tool in self.catalogue["templates"] if tool["name"] == scene.get("template")), {})
            body = {"sentences": maker_service.write_words(settings=self.maker_settings, scene=scene,
                                                           tool_use=entry.get("useFor", ""), language=language)}
        elif what == "plan":
            kind = str(project.get("kind") or "long")
            kind_tool_list = studio_project_service.list_tools_for_kind(kind=kind)
            tool_list = [tool for tool in self.catalogue["templates"] if tool["name"] in kind_tool_list]
            try:
                style_guidance = video_style_service.read_plan_guidance(name=str(request.get("style") or ""),
                                                                        video_type=str(request.get("videoType") or ""))
            except ValueError as error:
                raise StudioRequestError(f"{error} Reload the page and choose another.") from error
            body = {"scenes": maker_service.plan_scenes(
                settings=self.maker_settings, topic=str(request.get("topic", "")), language=language, kind=kind,
                tool_list=tool_list, context=str(request.get("context") or ""),
                scene_count=self._read_whole_number(request=request, key="sceneCount"),
                scene_title_list=[str(title) for title in request.get("sceneTitles") or []],
                after_index=self._read_whole_number(request=request, key="afterIndex"), style_guidance=style_guidance)}
        elif what == "voice":
            body = maker_service.make_voice(project_dir=project_dir, text=str(request.get("text", "")),
                                            face=str(request.get("face") or project.get("face") or ""),
                                            voice=str(project.get("voice") or ""), language=language)
        elif what == "picture":
            body = maker_service.make_picture(settings=self.maker_settings, project_dir=project_dir,
                                              prompt=str(request.get("prompt", "")),
                                              resolution=project.get("resolution") or [])
        elif what == "face":
            body = maker_service.make_face(settings=self.maker_settings, project_dir=project_dir,
                                           description=str(request.get("prompt", "")))
        elif what == "own-picture":
            body = maker_service.keep_own_picture(project_dir=project_dir, name=str(request.get("name", "")),
                                                  data_base64=str(request.get("data", "")))
        elif what == "fact-check":
            body = fact_check_service.check_facts(settings=self.maker_settings, project=project,
                                                  sources=str(request.get("sources") or project.get("sources") or ""))
        elif what == "story-check":
            body = project_story_check_service.check_story(settings=self.maker_settings, project=project, project_dir=project_dir)
        elif what == "picture-check":
            body = project_picture_check_service.check_pictures(settings=self.maker_settings, project_dir=project_dir,
                                                                scene_number=self._read_whole_number(request=request, key="scene"))
        elif what == "photo-search":
            body = {"photos": photo_search_service.find_photos(query=str(request.get("query", "")))}
        elif what == "photo":
            body = photo_search_service.keep_photo(project_dir=project_dir, photo=dict(request.get("photo") or {}))
        elif what == "cut-out":
            body = picture_tools_service.cut_out_picture(project_dir=project_dir, file_name=str(request.get("file", "")),
                                                         title=str(request.get("title", "")))
        elif what == "faces":
            body = picture_tools_service.find_faces(project_dir=project_dir, file_name=str(request.get("file", "")))
        elif what == "points":
            body = picture_tools_service.find_points(project_dir=project_dir, file_name=str(request.get("file", "")),
                                                     words=str(request.get("words", "")))
        elif what == "own-recording":
            body = maker_service.keep_own_recording(project_dir=project_dir, name=str(request.get("name", "")),
                                                    data_base64=str(request.get("data", "")))
        else:
            raise StudioRequestError("The studio makes words, a plan, a voice, a picture or a face, and nothing else. Pick one of those.")
        self._send_json(status=HTTPStatus.OK, body=body)

    def _route_transcribe(self,
                          language: str) -> None:
        """Write down the words of a recording the page made while the person held the microphone button: the request's body is
        the sound itself (webm, mp4, ogg or wav), `language` is the project's, and the answer is {"text": "..."}."""

        length = int(self.headers.get("Content-Length") or 0)
        if length > transcription_service.MAX_AUDIO_BYTES:
            raise StudioRequestError("The recording is too long to write down. Speak for a minute or two at a time.")
        text = transcription_service.transcribe_audio(audio_bytes=self.rfile.read(length), language=language)
        self._send_json(status=HTTPStatus.OK, body={"text": text})

    def _route_api(self,
                   method: str,
                   part_list: list[str]) -> None:

        # 0. Logging in and out; every other call needs a logged-in user.
        if part_list in OPEN_API_PATHS:
            self._route_login(part_list=part_list)
            return
        user_name = self._read_user_name()

        # 1. The tools, styles, moods and faces the page offers.
        if method == "GET" and part_list == ["templates"]:
            self._send_json(status=HTTPStatus.OK, body=self.catalogue)
            return

        # 1a. The places of the earth a globe or a map finds by name.
        if method == "GET" and part_list == ["place-names"]:
            self._send_json(status=HTTPStatus.OK, body=known_names_service.read_place_rows())
            return

        # 1b. The ready-made scenes (hottest first), and one put into a project: its files are copied into the project's media.
        if method == "GET" and part_list == ["scene-templates"]:
            self._send_json(status=HTTPStatus.OK, body=scene_template_service.list_scene_templates())
            return
        if method == "POST" and part_list == ["scene-templates", "use"]:
            request = self._read_json()
            folder_name = str(request.get("folder") or "")
            project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=scene_template_service.use_scene_template(
                projects_dir=self.projects_dir, project_folder=folder_name, template_folder=str(request.get("template") or ""),
                scene_id=str(request.get("sceneId") or "")))
            return

        # 1c. The sounds saved to copy a voice from (kept by the voice server, never in git), and one more saved.
        if method == "GET" and part_list == ["voices"]:
            self._send_json(status=HTTPStatus.OK, body={"saved": voice_library_service.list_saved_voices()})
            return
        if method == "POST" and part_list == ["voices"]:
            request = self._read_json()
            self._send_json(status=HTTPStatus.OK, body=voice_library_service.save_sound(
                name=str(request.get("name") or ""), file_name=str(request.get("fileName") or ""),
                data_base64=str(request.get("data") or "")))
            return
        # a voice made from a sentence describing it, with a sample of it spoken into the project's media; the user must be allowed
        # to open that project
        if method == "POST" and part_list == ["voices", "describe"]:
            request = self._read_json()
            folder_name = str(request.get("folder") or "")
            project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=voice_library_service.describe_voice_with_sample(
                project_dir=self.projects_dir / folder_name, name=str(request.get("name") or ""),
                description=str(request.get("description") or "")))
            return
        # a voice copied from a long recording of one voice: the file at `path` on this computer, or the upload `fileName` and `data`;
        # its cleanest seconds (`seconds`, about 10 when left out) are saved on the voice server as `clone:<name>`
        if method == "POST" and part_list == ["voices", "from-recording"]:
            request = self._read_json()
            try:
                target_seconds = float(request.get("seconds") or 0) or None
            except (TypeError, ValueError) as error:
                raise StudioRequestError("The length of the sample must be a number of seconds.") from error
            self._send_json(status=HTTPStatus.OK, body=voice_library_service.save_voice_from_recording(
                name=str(request.get("name") or ""), recording_path=str(request.get("path") or ""),
                file_name=str(request.get("fileName") or ""), data_base64=str(request.get("data") or ""),
                target_seconds=target_seconds))
            return

        if method == "POST" and part_list == ["scene-templates", "save"]:
            request = self._read_json()
            folder_name = str(request.get("folder") or "")
            project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=scene_template_service.save_scene_as_template(
                projects_dir=self.projects_dir, project_folder=folder_name, scene=dict(request.get("scene") or {}),
                name=str(request.get("name") or ""), hint=str(request.get("hint") or ""), style=str(request.get("style") or ""),
                accent=str(request.get("accent") or ""), picture_list=list(request.get("pictures") or []),
                music=str(request.get("music") or "")))
            return

        # 2. The projects: the user's list, a new one, one project read or saved whole, who it is shared with.
        if part_list == ["projects"] and method == "GET":
            summary_list = project_store.list_projects(projects_dir=self.projects_dir, user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=summary_list)
            return
        if part_list == ["projects"] and method == "POST":
            request = self._read_json()
            project = project_store.create_project(projects_dir=self.projects_dir,
                                                   project_name=str(request.get("name", "")),
                                                   kind=str(request.get("kind", "")),
                                                   owner=user_name)
            self._send_json(status=HTTPStatus.CREATED, body=project)
            return
        if len(part_list) == 2 and part_list[0] == "projects" and method == "GET":
            project = project_store.load_project(projects_dir=self.projects_dir,
                                                 folder_name=part_list[1],
                                                 user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=project)
            return
        if len(part_list) == 2 and part_list[0] == "projects" and method == "PUT":
            project = project_store.save_project(projects_dir=self.projects_dir,
                                                 folder_name=part_list[1],
                                                 project=self._read_json(),
                                                 user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=project)
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "short" and method == "POST":
            request = self._read_json()
            scene_numbers = request.get("scenes")
            if not isinstance(scene_numbers, list):
                raise StudioRequestError("The request has no list of scene numbers to keep. Send {\"scenes\": [1, 2]}, and a \"name\" if you want one.")
            short = project_store.make_short_from_project(projects_dir=self.projects_dir,
                                                          folder_name=part_list[1],
                                                          scene_number_list=scene_numbers,
                                                          user_name=user_name,
                                                          short_name=str(request.get("name") or ""))
            self._send_json(status=HTTPStatus.CREATED, body=short)
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "sample" and method == "POST":
            entry = sample_store.save_as_sample(projects_dir=self.projects_dir,
                                                samples_dir=self.samples_dir,
                                                folder_name=part_list[1],
                                                user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=entry)
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "youtube" and method == "POST":
            request = self._read_json()
            project_store.load_project(projects_dir=self.projects_dir, folder_name=part_list[1], user_name=user_name)
            video = full_video_service.find_video(project_folder=part_list[1], projects_dir=self.projects_dir)
            if video is None:
                raise StudioRequestError("This project has no finished full video yet. Make the full video first, then upload it.")
            self._send_json(status=HTTPStatus.OK, body=youtube_upload_job_service.upload_video(
                project_dir=self.projects_dir / part_list[1], video=video, title=str(request.get("title") or ""),
                description=str(request.get("description") or ""), tags=str(request.get("tags") or ""),
                publish_at=str(request.get("publishAt") or ""), is_checked=request.get("checked") is True))
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "youtube" and method == "GET":
            project_store.load_project(projects_dir=self.projects_dir, folder_name=part_list[1], user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=youtube_upload_job_service.read_upload(folder_name=part_list[1]))
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "credits" and method == "GET":
            project = project_store.load_project(projects_dir=self.projects_dir, folder_name=part_list[1], user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body=credits_service.build_credits(project=project))
            return
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "sharing" and method == "PUT":
            shared_with = [str(name) for name in self._read_json().get("sharedWith", [])]
            project = project_store.share_project(projects_dir=self.projects_dir,
                                                  folder_name=part_list[1],
                                                  user_name=user_name,
                                                  shared_with=shared_with,
                                                  known_user_names=list(self.user_password_dict))
            self._send_json(status=HTTPStatus.OK, body=project)
            return

        # 2a. The samples (finished videos kept in the repository): the list, a sample's still, and a new project of the user's own made from one.
        if part_list == ["samples"] and method == "GET":
            self._send_json(status=HTTPStatus.OK, body=sample_store.list_samples(samples_dir=self.samples_dir))
            return
        if len(part_list) == 3 and part_list[0] == "samples" and part_list[2] == "thumbnail.jpg" and method == "GET":
            payload = sample_store.read_thumbnail(samples_dir=self.samples_dir, folder_name=part_list[1])
            self._send_bytes(payload=payload, content_type="image/jpeg", cache_control="no-cache")   # keeping a video again replaces its still under the same address
            return
        if len(part_list) == 3 and part_list[0] == "samples" and part_list[2] == "start" and method == "POST":
            project = sample_store.start_from_sample(projects_dir=self.projects_dir,
                                                     samples_dir=self.samples_dir,
                                                     folder_name=part_list[1],
                                                     user_name=user_name)
            self._send_json(status=HTTPStatus.CREATED, body=project)
            return

        # 2a-2. The video styles' templates: the list, and a new project of the user's own made from one.
        if part_list == ["video-templates"] and method == "GET":
            self._send_json(status=HTTPStatus.OK, body=video_template_store.list_templates())
            return
        if len(part_list) == 3 and part_list[0] == "video-templates" and part_list[2] == "start" and method == "POST":
            request = self._read_json()                   # {videoType}: "" or none for the style's own template
            project = video_template_store.start_from_template(projects_dir=self.projects_dir,
                                                               style_name=part_list[1],
                                                               type_name=str(request.get("videoType") or ""),
                                                               user_name=user_name)
            self._send_json(status=HTTPStatus.CREATED, body=project)
            return

        # 2b. What the details panel makes (the words, the voice, a picture, a face), and the files it made.
        if method == "POST" and len(part_list) == 2 and part_list[0] == "make":
            self._route_make(user_name=user_name, what=part_list[1])
            return
        if method == "POST" and len(part_list) == 2 and part_list[0] == "transcribe":
            self._route_transcribe(language=part_list[1])
            return
        if method == "GET" and len(part_list) == 4 and part_list[0] == "projects" and part_list[2] == "media":
            project_store.load_project(projects_dir=self.projects_dir, folder_name=part_list[1], user_name=user_name)
            media_file = maker_service.find_media_file(project_dir=self.projects_dir / part_list[1], file_name=part_list[3])
            if media_file.suffix == ".mp4":                # a recording: the live view moves inside it by ranges
                self._send_video(video=media_file)
            else:
                self._send_bytes(payload=media_file.read_bytes(), content_type=maker_service.MEDIA_TYPES[media_file.suffix])
            return

        # 2b2. The owner's own game recording taken into a project: `POST` starts it, `GET` says how far it is and what was kept.
        if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "recording-import" and method in ("GET", "POST"):
            project = project_store.load_project(projects_dir=self.projects_dir, folder_name=part_list[1], user_name=user_name)
            if method == "POST":
                request = self._read_json()
                body = recording_import_job_service.start_import(project=project, projects_dir=self.projects_dir,
                                                                 source=str(request.get("source") or ""),
                                                                 language=str(request.get("language") or ""))
            else:
                body = recording_import_job_service.read_job(project_folder=part_list[1], projects_dir=self.projects_dir)
            self._send_json(status=HTTPStatus.OK, body=body)
            return

        # 2b3. The music videos: a user's workspaces, the song, the singer, the shots, the scenes and the clip, each tool a job in the background.
        if part_list and part_list[0] == "music-videos":
            self._route_music_videos(user_name=user_name, method=method, part_list=part_list[1:])
            return

        # 2c. The ways to make the video: the export for the agent (A), the fast preview (B), the full video (C), and the
        # pre-video, every line spoken over its pictures before anything is drawn.
        if len(part_list) >= 3 and part_list[0] == "projects" \
                and part_list[2] in ("export", "preview-video", "full-video", "pre-video"):
            self._route_ways(user_name=user_name, method=method, part_list=part_list)
            return

        # 2d. The small pictures of scenes (scene list, tool picker, look cards, start screen): the page sends the scenes it
        # wants drawn and gets each picture's name; `GET thumbnails/<name>.jpg` is the picture.
        if method == "POST" and part_list == ["thumbnails"]:
            item_list = self._read_json()["items"]
            self._send_json(status=HTTPStatus.OK, body={"pictures": thumbnail_service.make_thumbnails(
                item_list=item_list, projects_dir=self.projects_dir)})
            return
        if method == "GET" and len(part_list) == 2 and part_list[0] == "thumbnails" and part_list[1].endswith(".jpg"):
            payload = thumbnail_service.read_thumbnail(key=part_list[1].removesuffix(".jpg"), projects_dir=self.projects_dir)
            self._send_bytes(payload=payload, content_type="image/jpeg")
            return

        # 3. One scene's live view: d2v's timeline, colours and findings.
        if method == "POST" and part_list == ["preview"]:
            request = self._read_json()
            resolution = tuple(request.get("resolution") or project_store.KIND_SETTINGS["short"]["resolution"])
            # the scene's project, so a picture it keeps (made or uploaded) is drawn; the user must be allowed to open it
            folder_name = str(request.get("folder") or "")
            project_dir = None
            if folder_name:
                project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
                project_dir = self.projects_dir / folder_name
            preview = scene_preview_service.build_scene_preview(scene=request["scene"],
                                                                resolution=resolution,
                                                                style_name=str(request.get("style") or "dark"),
                                                                colours=request.get("colours") or {},
                                                                project_dir=project_dir)
            self._send_json(status=HTTPStatus.OK, body=preview)
            return

        # 4. What d2v's renderer refuses once it draws the scene (the template page's own checks, the layout check).
        if method == "POST" and part_list == ["check"]:
            request = self._read_json()
            resolution = tuple(request.get("resolution") or project_store.KIND_SETTINGS["short"]["resolution"])
            # the scene's project, as for the live view: its kept pictures are drawn; the user must be allowed to open it
            folder_name = str(request.get("folder") or "")
            project_dir = None
            if folder_name:
                project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
                project_dir = self.projects_dir / folder_name
            finding_list = scene_check_service.check_scene(scene=request["scene"], resolution=resolution,
                                                           style_name=str(request.get("style") or "dark"),
                                                           project_dir=project_dir)
            self._send_json(status=HTTPStatus.OK, body={"findings": finding_list})
            return
        self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "The studio does not know this request. Reload the page; if it comes back, the page and the studio are of different versions."})

    def _send_music_video_file(self,
                               path: Path) -> None:
        """Send a file of a music video: a sound or a clip by byte ranges (a player seeks by them), a picture or a spec whole."""

        content_type = music_video_workspace_service.MEDIA_TYPE_DICT[path.suffix.lower()]
        if path.suffix.lower() in music_video_workspace_service.RANGE_ENDINGS:
            self._send_video(video=path, content_type=content_type)
        else:
            self._send_bytes(payload=path.read_bytes(), content_type=content_type, cache_control="no-cache")

    def _route_music_video_files(self,
                                 workspace_dir: Path,
                                 method: str,
                                 part_list: list[str]) -> bool:
        """Take in a file the user brings (`POST upload/<kind>/<file name>`, the file as the body) or send one back
        (`GET files/<name>`); give me whether the request was one of these."""

        if method == "POST" and len(part_list) == 3 and part_list[0] == "upload":
            length = int(self.headers.get("Content-Length") or 0)
            if length > music_video_workspace_service.MAX_UPLOAD_BYTES:
                raise StudioRequestError("The file is larger than the studio takes. Pick a smaller one.")
            entry = music_video_workspace_service.save_upload(workspace_dir=workspace_dir, kind=part_list[1],
                                                              file_name=unquote(part_list[2]), content=self.rfile.read(length))
            self._send_json(status=HTTPStatus.CREATED, body=entry)
            return True
        if method == "GET" and len(part_list) >= 2 and part_list[0] == "files":
            self._send_music_video_file(path=music_video_workspace_service.find_file_path(
                workspace_dir=workspace_dir, name="/".join(unquote(part) for part in part_list[1:])))
            return True

        return False

    def _route_music_video_work(self,
                                workspace_dir: Path,
                                method: str,
                                part_list: list[str]) -> bool:
        """The jobs and the scenes' spec of one music video; give me whether the request was one of these."""

        if method == "POST" and part_list == ["jobs"]:
            self._send_json(status=HTTPStatus.OK, body=music_video_job_service.start_job(workspace_dir=workspace_dir, request=self._read_json()))
            return True
        if method == "POST" and len(part_list) == 3 and part_list[0] == "jobs" and part_list[2] == "stop":
            self._send_json(status=HTTPStatus.OK, body=music_video_job_service.stop_job(workspace_dir=workspace_dir, job_id=part_list[1]))
            return True
        if method == "POST" and part_list == ["spec-check"]:
            self._send_json(status=HTTPStatus.OK, body=music_video_spec_service.check_spec(spec=self._read_json().get("spec")))
            return True
        if method in ("GET", "PUT") and len(part_list) >= 2 and part_list[0] == "spec":
            spec_name = "/".join(unquote(part) for part in part_list[1:])
            if method == "GET":
                body = music_video_spec_service.read_spec(workspace_dir=workspace_dir, name=spec_name)
            else:
                body = music_video_spec_service.save_spec(workspace_dir=workspace_dir, name=spec_name, spec=self._read_json().get("spec"))
            self._send_json(status=HTTPStatus.OK, body=body)
            return True

        return False

    def _route_music_videos(self,
                            user_name: str,
                            method: str,
                            part_list: list[str]) -> None:
        """The music videos. `GET music-videos` lists the user's, `POST music-videos` with `{name}` makes one, `GET .../contract` and
        `GET .../models` say what the page may offer and what each model's licence asks, `GET .../<folder>` gives one with its files and jobs,
        and the rest of its addresses take a file in, send one out, start or stop a job, and read or save the scenes' spec."""

        if method == "GET" and part_list == []:
            self._send_json(status=HTTPStatus.OK, body=music_video_workspace_service.list_workspaces(projects_dir=self.projects_dir,
                                                                                                     user_name=user_name))
            return
        if method == "POST" and part_list == []:
            made = music_video_workspace_service.create_workspace(projects_dir=self.projects_dir, name=str(self._read_json().get("name", "")),
                                                                  user_name=user_name)
            self._send_json(status=HTTPStatus.CREATED, body=made)
            return
        if method == "GET" and part_list == ["contract"]:
            self._send_json(status=HTTPStatus.OK, body=music_video_spec_service.read_contract())
            return
        if method == "GET" and part_list == ["models"]:
            self._send_json(status=HTTPStatus.OK, body=music_video_models_service.list_model_cards())
            return
        if not part_list:
            self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "The studio does not know this request. Reload the page."})
            return
        workspace_dir = music_video_workspace_service.find_workspace_dir(projects_dir=self.projects_dir, folder=part_list[0], user_name=user_name)
        rest = part_list[1:]
        if method == "GET" and not rest:
            workspace = music_video_workspace_service.read_workspace(projects_dir=self.projects_dir, folder=part_list[0], user_name=user_name)
            self._send_json(status=HTTPStatus.OK, body={**workspace, "jobList": music_video_job_service.list_jobs(workspace_dir=workspace_dir)})
            return
        if self._route_music_video_files(workspace_dir=workspace_dir, method=method, part_list=rest):
            return
        if self._route_music_video_work(workspace_dir=workspace_dir, method=method, part_list=rest):
            return
        self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "The studio does not know this request. Reload the page; if it comes back, the page and the studio are of different versions."})

    def _route_ways(self,
                    user_name: str,
                    method: str,
                    part_list: list[str]) -> None:
        """Way A: `POST /api/projects/<folder>/export` writes the request folder, `GET .../export/download` is its zip.
        Way B: `POST .../preview-video` starts the fast preview, `GET .../preview-video` says how far it is, and
        `GET .../preview-video/file` is the MP4 (ranges answered, which a phone's player asks for).
        Way C: `POST .../full-video` starts the full video with the talking face, `GET .../full-video` says how far it is,
        `POST .../full-video/stop` ends a running one, and `GET .../full-video/file` is the MP4.
        The pre-video: `POST .../pre-video` speaks every line over its pictures, `GET .../pre-video` says how far it is,
        and `GET .../pre-video/file` is its MP4."""

        folder_name, way, rest = part_list[1], part_list[2], part_list[3:]
        project = project_store.load_project(projects_dir=self.projects_dir, folder_name=folder_name, user_name=user_name)
        if way == "export" and method == "POST" and not rest:
            self._send_json(status=HTTPStatus.OK, body=export_service.export_project(projects_dir=self.projects_dir,
                                                                                    project=project))
            return
        if way == "export" and method == "GET" and rest == ["download"]:
            payload = export_service.build_export_zip(projects_dir=self.projects_dir, project=project)
            self._send_download(payload=payload, content_type="application/zip", file_name=f"{folder_name}-request.zip")
            return
        if way == "preview-video" and method == "POST" and not rest:
            request = self._read_json()
            job = preview_video_service.start_preview(project=project, projects_dir=self.projects_dir,
                                                      scene_id=str(request.get("sceneId") or ""),
                                                      draft_engine=str(request.get("draftVoice") or ""))
            self._send_json(status=HTTPStatus.OK, body=job)
            return
        if way == "preview-video" and method == "GET" and not rest:
            self._send_json(status=HTTPStatus.OK, body=preview_video_service.read_job(project_folder=folder_name,
                                                                                     projects_dir=self.projects_dir))
            return
        if way == "preview-video" and method == "GET" and rest == ["file"]:
            video = preview_video_service.find_video(project_folder=folder_name, projects_dir=self.projects_dir)
            if video is None:
                raise StudioRequestError("No preview video was made for this project yet. Make the preview first.")
            self._send_video(video=video)
            return
        if way == "full-video" and method == "POST" and not rest:
            job = full_video_service.start_full_video(project=project, projects_dir=self.projects_dir)
            self._send_json(status=HTTPStatus.OK, body=job)
            return
        if way == "full-video" and method == "POST" and rest == ["stop"]:
            job = full_video_service.stop_full_video(project_folder=folder_name, projects_dir=self.projects_dir)
            self._send_json(status=HTTPStatus.OK, body=job)
            return
        if way == "full-video" and method == "GET" and not rest:
            self._send_json(status=HTTPStatus.OK, body=full_video_service.read_job(project_folder=folder_name,
                                                                                  projects_dir=self.projects_dir))
            return
        if way == "full-video" and method == "GET" and rest == ["file"]:
            video = full_video_service.find_video(project_folder=folder_name, projects_dir=self.projects_dir)
            if video is None:
                raise StudioRequestError("No full video was made for this project yet. Make the full video first.")
            self._send_video(video=video)
            return
        if way == "pre-video" and method == "POST" and not rest:
            limit_seconds = studio_project_service.find_longest_seconds(project)
            job = pre_video_service.start_pre_video(project=project,
                                                    projects_dir=self.projects_dir,
                                                    limit_seconds=limit_seconds)
            self._send_json(status=HTTPStatus.OK, body=job)
            return
        if way == "pre-video" and method == "GET" and not rest:
            self._send_json(status=HTTPStatus.OK, body=pre_video_service.read_job(project_folder=folder_name,
                                                                                 projects_dir=self.projects_dir))
            return
        if way == "pre-video" and method == "GET" and rest == ["file"]:
            video = pre_video_service.find_video(project_folder=folder_name, projects_dir=self.projects_dir)
            if video is None:
                raise StudioRequestError("No pre-video was made for this project yet. Make the pre-video first.")
            self._send_video(video=video)
            return
        self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "The studio does not know this request. Reload the page; if it comes back, the page and the studio are of different versions."})

    def _send_download(self,
                       payload: bytes,
                       content_type: str,
                       file_name: str) -> None:

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Disposition", f'attachment; filename="{file_name}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _send_video(self,
                    video: Path,
                    content_type: str = "video/mp4") -> None:
        """Send an MP4 (or another sound or clip of `content_type`), or the part of it a `Range` header asks for: Safari plays a video only
        through range answers."""

        size = video.stat().st_size
        start, end, status = 0, size - 1, HTTPStatus.OK
        range_match = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if range_match and (range_match.group(1) or range_match.group(2)):
            if range_match.group(1):
                start = int(range_match.group(1))
                end = min(int(range_match.group(2)), size - 1) if range_match.group(2) else size - 1
            else:                                              # "bytes=-500": the last 500 bytes
                start = max(0, size - int(range_match.group(2)))
            if start >= size or start > end:
                self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            status = HTTPStatus.PARTIAL_CONTENT
        with video.open("rb") as handle:
            handle.seek(start)
            payload = handle.read(end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(payload)))
        if status == HTTPStatus.PARTIAL_CONTENT:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _handle(self,
                method: str) -> None:

        parsed_url = urlparse(self.path)
        url_path = parsed_url.path

        # 0. Under a base path only addresses below it are served; the bare prefix goes to its slash form, so the
        # page's relative addresses resolve below the prefix.
        if self.base_path:
            if url_path == self.base_path:
                self.send_response(HTTPStatus.MOVED_PERMANENTLY)
                self.send_header("Location", f"{self.base_path}/" + (f"?{parsed_url.query}" if parsed_url.query else ""))
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if not url_path.startswith(f"{self.base_path}/"):
                self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "There is nothing at this address. Open the studio from its own address."})
                return
            url_path = url_path[len(self.base_path):]
        if url_path.startswith("/api/"):
            part_list = [part for part in url_path[len("/api/"):].split("/") if part]
            try:
                self._route_api(method=method, part_list=part_list)
            except (StudioRequestError, TranscriptionRefusedError) as error:   # a request the studio cannot carry out: the page says why
                self._send_json(status=HTTPStatus.BAD_REQUEST, body={"error": str(error)})
            except KeyError:                                  # the page left a part out of its request
                self._send_json(status=HTTPStatus.BAD_REQUEST,
                                body={"error": "The page left something out of its request. Reload the page and try again."})
            except StudioLoginError as error:                 # nobody logged in: the page shows its login screen
                self._send_json(status=HTTPStatus.UNAUTHORIZED, body={"error": str(error)})
            except (StudioHostError, TranscriptionHostError) as error:   # a model host does not answer: the page says so in plain words
                self._send_json(status=HTTPStatus.SERVICE_UNAVAILABLE, body={"error": str(error)})
            except StudioAccessError as error:                # someone else's project
                self._send_json(status=HTTPStatus.FORBIDDEN, body={"error": str(error)})
            except Exception:                                 # a fault of the studio itself: print where, and tell the page
                traceback.print_exc()
                self._send_json(status=HTTPStatus.INTERNAL_SERVER_ERROR,
                                body={"error": "The studio hit a fault it did not expect. Its window shows where."})
            return
        static_file = find_static_file(url_path=url_path) if method == "GET" else None
        if static_file is None:
            self._send_json(status=HTTPStatus.NOT_FOUND, body={"error": "There is nothing at this address. Open the studio from its own address."})
            return
        if static_file.suffix == ".mp4":                  # a sample recording: the live view moves inside it by ranges
            self._send_video(video=static_file)
            return
        payload = static_file.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mimetypes.guess_type(static_file.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(payload)))
        # the libraries, fonts and pictures a tool page loads again for every rebuilt view change only with a pull; the tool pages'
        # own code (their kit beside the templates) changes with every update, so a new page never meets an old kit
        is_own_code = static_file.is_relative_to(repo_paths.WEB_DIR) or static_file.is_relative_to(repo_paths.TEMPLATES_DIR.parent)
        is_library = not is_own_code and static_file.suffix != ".html"
        self.send_header("Cache-Control", f"max-age={LIBRARY_CACHE_SECONDS}" if is_library else "no-cache")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        self._handle(method="GET")

    def do_POST(self) -> None:
        self._handle(method="POST")

    def do_PUT(self) -> None:
        self._handle(method="PUT")


class StudioServer(ThreadingHTTPServer):
    # a page and a tool page ask for dozens of files at the same moment; the standard 5 reset the rest on a phone
    request_queue_size = 128
    daemon_threads = True                                   # a stuck request never keeps the server from stopping


def list_music_tracks() -> list[dict]:
    """Give me the sound library's music tracks as {id, title, mood}, for the page's music choice."""

    sound_list = json.loads((repo_paths.D2V_DIR / "assets" / "sound" / "index.json").read_text(encoding="utf-8"))["sounds"]
    return [{"id": sound["id"], "title": sound["title"], "mood": sound["mood"]} for sound in sound_list if sound["kind"] == "music"]


def list_video_kinds() -> dict:
    """Give me the kinds of video a project can be, each with its frame, the face a new one starts with and where the
    finished video lays a face of each size in each corner."""

    kind_dict = {}
    for kind, settings in project_store.KIND_SETTINGS.items():
        width, height = settings["resolution"]
        kind_dict[kind] = {**settings, "avatarPlaces": avatar_look_service.list_avatar_places(is_tall=height > width)}

    return kind_dict


def build_catalogue() -> dict:
    """Give me what the page offers: the tools, the looks, the voice's moods, the avatar faces and the names a map's boxes know."""

    return {"templates": plain_findings.add_server_notices(template_catalogue_service.load_template_catalogue()),
            "styles": scene_preview_service.list_style_names(),
            "styleColours": scene_preview_service.list_style_colours(),
            "videoStyles": video_style_service.list_video_styles(),   # the kinds of video "Draft for me" plans in
            "thumbnails": True,                             # this server draws the small pictures of scenes: the page asks for them only when it says so
            "moods": load_mood_names(),
            "faces": list_face_names(),
            "faceTitles": load_face_titles(),
            "music": list_music_tracks(),
            "voiceEffects": music_bed_service.list_voice_effects(),
            "speechModels": voice_library_service.SPEECH_MODELS,       # the models the voice menu offers beside Kokoro
            "stockVoices": voice_library_service.list_stock_voices(),  # their voices, by model
            "personalities": list_personalities(),         # the voice personalities, for the Personality menu
            "announcerStyles": announcer_style_service.build_menu_entries(),   # the announcer styles, for a scene's Announcer style menu
            "soundSets": sound_effect_service.list_sound_sets(),
            "kinds": list_video_kinds(),
            "knownNames": known_names_service.load_known_names()}


def start_server(host: str,
                 port: int,
                 projects_dir: Path,
                 users_file: Path | None = None,
                 base_path: str = "",
                 maker_settings: maker_service.MakerSettings | None = None,
                 samples_dir: Path = repo_paths.DEFAULT_SAMPLES_DIR) -> StudioServer:
    """Give me the studio's server, bound and ready to serve; the caller runs `serve_forever`."""

    StudioRequestHandler.base_path = normalize_base_path(base_path=base_path)
    StudioRequestHandler.projects_dir = projects_dir
    StudioRequestHandler.samples_dir = samples_dir
    StudioRequestHandler.maker_settings = maker_settings or maker_service.read_maker_settings(environment=dict(os.environ))
    StudioRequestHandler.catalogue = build_catalogue()
    StudioRequestHandler.user_password_dict = user_store.load_users(users_file=users_file)

    return StudioServer((host, port), StudioRequestHandler)


def read_settings(argument_list: list[str],
                  environment: dict[str, str]) -> argparse.Namespace:
    """Give me the server's settings: each from its flag, else from its MVS_ environment variable, else its default,
    so a container needs only the environment and two mounted folders (the projects and the users file)."""

    def from_environment(name: str, default: str) -> str:
        return environment.get(name) or default

    parser = argparse.ArgumentParser(description="Media Vibe Studio: the scene editor for d2v. Every flag can also be "
                                                 "set by the environment variable named in its help; the flag wins.")
    parser.add_argument("--host", default=from_environment("MVS_HOST", DEFAULT_HOST), help="env MVS_HOST")
    parser.add_argument("--port", type=int, default=int(from_environment("MVS_PORT", str(DEFAULT_PORT))),
                        help="env MVS_PORT")
    parser.add_argument("--projects-dir", type=Path,
                        default=Path(from_environment("MVS_PROJECTS_DIR", str(repo_paths.DEFAULT_PROJECTS_DIR))),
                        help="env MVS_PROJECTS_DIR")
    parser.add_argument("--samples-dir", type=Path,
                        default=Path(from_environment("MVS_SAMPLES_DIR", str(repo_paths.DEFAULT_SAMPLES_DIR))),
                        help="env MVS_SAMPLES_DIR: the folder of finished videos kept as samples")
    parser.add_argument("--users-file", type=Path,
                        default=Path(environment["MVS_USERS_FILE"]) if environment.get("MVS_USERS_FILE") else None,
                        help='env MVS_USERS_FILE: a JSON file {"name": "password"} of who may log in; without it only '
                             'admin / admin')
    parser.add_argument("--base-path", default=from_environment("MVS_BASE_PATH", "/"),
                        help="env MVS_BASE_PATH: the address the studio is served under, e.g. /mac/vibe-studio, for a "
                             "reverse proxy that keeps the prefix; leave it at / when the proxy strips the prefix "
                             "before it reaches here")

    settings = parser.parse_args(argument_list)
    # a folder given as a relative path ("temp/projects") is made whole here: the pictures a person uploads are named to the
    # scene pages by their path, and a relative one is read from the page's own folder
    settings.projects_dir = settings.projects_dir.resolve()
    settings.samples_dir = settings.samples_dir.resolve()
    return settings


def main() -> None:
    # a Studio started from a shell without Homebrew's folder on its search path failed every build at its first ffmpeg call
    ffmpeg_path_utils.add_ffmpeg_folder_to_search_path()
    args = read_settings(argument_list=sys.argv[1:], environment=dict(os.environ))
    if not (repo_paths.PAGE_DIR / "index.html").is_file():
        raise SystemExit(f"the page is not built: {repo_paths.PAGE_DIR / 'index.html'} is missing; run `npm run build:studio`")
    args.projects_dir.mkdir(parents=True, exist_ok=True)
    voice_process, voice_line = voice_server_service.start_voice_server(
        config_module=config, endpoints=model_endpoint_client.find_endpoints(kind="speech"),
        log_file=args.projects_dir / "voice-server.log")
    if voice_process is not None:
        atexit.register(voice_process.terminate)
        # a stop by `kill` skips the exit handlers unless it ends the program the normal way; the voice server goes with it
        signal.signal(signal.SIGTERM, lambda number, frame: sys.exit(0))
    print(voice_line, flush=True)
    server = start_server(host=args.host,
                          port=args.port,
                          projects_dir=args.projects_dir,
                          users_file=args.users_file,
                          base_path=args.base_path,
                          samples_dir=args.samples_dir)
    print(f"Media Vibe Studio on http://{args.host}:{server.server_address[1]}{StudioRequestHandler.base_path}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
