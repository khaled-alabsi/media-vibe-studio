"""Song Studio's server as the page meets it, over HTTP, with a stand-in for the service provider: no model runs and no video is drawn."""

from __future__ import annotations

import contextlib
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import job_service
import library_import_service
import song_studio_server
import studio_store
from song_studio_errors import ProviderAwayError
from song_studio_errors import ProviderRefusedError

EFFECT_DETAILS = {"effects": {"ferroskin": "black liquid", "geodes": "split rock", "city": "a neon city"},
                  "effect_facts": {"ferroskin": {"fits_any_song": True, "why_not": "", "seed_changes_it": True},
                                   "geodes": {"fits_any_song": True, "why_not": "", "seed_changes_it": True}}}
SONG_SOUND = bytes(range(256)) * 40


class _StandInProvider:
    """Answers as the provider does; `state_dict` holds what each job's next answer is."""

    def __init__(self) -> None:
        self.is_away = False
        self.song_list: list[dict] = []
        self.video_list: list[dict] = []
        self.deleted_list: list[str] = []
        self.state_dict: dict[str, dict] = {}

    def _check_awake(self) -> None:
        if self.is_away:
            raise ProviderAwayError("away")

    def read_model(self, model: str) -> dict:
        self._check_awake()

        return {"details": EFFECT_DETAILS}

    def _start(self, job_id: str) -> dict:
        self.state_dict[job_id] = {"id": job_id, "status": "queued", "waiting_for": "the graphics card is in use"}

        return self.state_dict[job_id]

    def start_song(self, **wish_dict) -> dict:
        self._check_awake()
        self.song_list.append(wish_dict)

        return self._start(f"music_{len(self.song_list)}")

    def start_video(self, song_path: Path, field_dict: dict) -> dict:
        self._check_awake()
        self.video_list.append({"song": song_path.read_bytes(), **field_dict})

        return self._start(f"video_{len(self.video_list)}")

    def read_job(self, path: str, job_id: str) -> dict:
        self._check_awake()
        if job_id not in self.state_dict:
            raise ProviderRefusedError(message="no such job", status=404)

        return self.state_dict[job_id]

    def fetch_file(self, path: str, job_id: str, part: str, file_path: Path) -> None:
        file_path.write_bytes(SONG_SOUND if part == "content" else b"X:1")

    def delete_job(self, path: str, job_id: str) -> None:
        self.deleted_list.append(job_id)


class _Page:
    """Asks the server as the page does."""

    def __init__(self, url: str, studio: song_studio_server.SongStudio, provider: _StandInProvider) -> None:
        self.url, self.studio, self.provider = url, studio, provider

    def ask(self, method: str, path: str, body: dict | None = None, header_dict: dict | None = None) -> tuple[int, bytes, dict]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url=self.url + path, data=data, method=method,
                                         headers={**({"Content-Type": "application/json"} if data else {}), **(header_dict or {})})
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:
                return answer.status, answer.read(), dict(answer.headers)
        except urllib.error.HTTPError as refused:
            return refused.code, refused.read(), dict(refused.headers)

    def get(self, path: str) -> dict:
        return json.loads(self.ask(method="GET", path=path)[1])

    def send(self, method: str, path: str, body: dict) -> tuple[int, dict]:
        status, answer, _ = self.ask(method=method, path=path, body=body)

        return status, json.loads(answer)

    def make_finished_song(self, **change_dict) -> dict:
        wish = {**self.get("/api/library")["styles"][0], **change_dict}
        _, song = self.send("POST", "/api/songs", {name: value for name, value in wish.items() if name != "id"})
        self.studio.jobs.run_round()
        job_id = self.studio.store.read_item(kind="songs", item_id=song["id"])["providerJobId"]
        self.provider.state_dict[job_id] = {"id": job_id, "status": "completed", "has_score": True}
        self.studio.jobs.run_round()

        return self.studio.store.read_item(kind="songs", item_id=song["id"])


@pytest.fixture
def page(tmp_path: Path):
    with _open_page(data_dir=tmp_path / "data") as opened:
        yield opened


@contextlib.contextmanager
def _open_page(data_dir: Path):
    studio = song_studio_server.build_studio(data_dir=data_dir, provider_url="http://nobody.invalid")
    provider = _StandInProvider()
    studio.provider = studio.jobs.provider = studio.effects.provider = provider
    studio.effects.refresh()
    server = song_studio_server.build_server(studio=studio, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    try:
        yield _Page(url=f"http://127.0.0.1:{server.server_address[1]}", studio=studio, provider=provider)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_a_new_studio_has_ready_styles_and_a_template_for_each_effect_that_fits_any_song(page: _Page):
    library = page.get("/api/library")
    assert [style["name"] for style in library["styles"]] == ["Guitar rock", "Deep techno", "Bright pop"]
    assert [template["effects"] for template in library["videoTemplates"]] == [["ferroskin"], ["geodes"]]
    assert library["videoTemplates"][0]["name"] == "Black liquid spikes"
    assert all(layer["text"] and layer["isOn"] for style in library["styles"] for layer in style["layers"])


def test_a_style_generates_a_song_at_once_with_its_prompt_words_and_speed(page: _Page):
    song = page.make_finished_song(title="Long way")
    sent = page.provider.song_list[0]
    assert sent["prompt"].startswith("guitar rock, 128 bpm, very short intro of one muted guitar string, tight live drums")
    assert sent["prompt"].endswith("short melodic guitar solo")
    assert sent["lyrics"].startswith("[Short Intro - one muted guitar string]\n\n[Verse 1]\nThe last bus left an hour ago\n")
    assert (sent["seconds"], sent["seed"]) == (150, song["seed"])
    assert (song["title"], song["status"], song["speed"], song["hasScore"]) == ("Long way", "done", 128, True)
    assert page.provider.deleted_list == ["music_1"]


def test_a_song_without_words_sends_only_its_section_tags(page: _Page):
    page.make_finished_song(isInstrumental=True)
    lyrics = page.provider.song_list[0]["lyrics"]
    assert lyrics.startswith("[Instrumental]\n\n[Short Intro - one muted guitar string]")
    assert "last bus" not in lyrics


def test_a_song_with_only_music_asks_for_no_voice_defect(page: _Page):
    # Defect: with "only music" on, the prompt still asked for the singer of the box "Voice", and the section tags for a verse, a chorus and
    # a "voice alone with echo". Fix: what speaks of a voice is left out, and a sung section becomes an instrumental one.
    layer_list = [{"id": "genre", "text": "slow techno"}, {"id": "voice", "text": "one airy woman, few words"},
                  {"id": "build", "text": "the voice goes from a whisper to a scream", "pattern": "{} until one big climax"},
                  {"id": "solo", "text": "screaming psychedelic", "pattern": "long {} guitar solo"}]
    section_list = [{"tag": "Verse 1 - she sings", "words": "Hello"}, {"tag": "Breakdown - voice alone with echo"}, {"tag": "Final Chorus - growls, heavy hard rock"},
                    {"tag": "Drop - stomping kick, distorted bass"}, {"tag": "Vocalise"}]
    _, described = page.send("POST", "/api/describe", {"layers": layer_list, "sections": section_list, "isInstrumental": True})
    assert described["prompt"] == "slow techno, long screaming psychedelic guitar solo"
    assert described["lyrics"].split("\n\n") == ["[Instrumental]", "[Instrumental]", "[Breakdown]", "[Instrumental - heavy hard rock]",
                                                 "[Drop - stomping kick, distorted bass]", "[Instrumental]"]
    whole_prompt = [{"id": "prompt", "text": "dub techno, no vocals, deep sub bass"}]                 # a song of the library stands in one box
    assert page.send("POST", "/api/describe", {"layers": whole_prompt, "isInstrumental": True})[1]["prompt"] == "dub techno, deep sub bass"
    _, sung = page.send("POST", "/api/describe", {"layers": layer_list, "sections": section_list})
    assert "one airy woman, few words" in sung["prompt"] and "[Verse 1 - she sings]\nHello" in sung["lyrics"]


def test_a_box_that_is_switched_off_is_left_out_and_its_first_sound_too(page: _Page):
    style = page.get("/api/library")["styles"][0]
    style["layers"][2]["isOn"] = False
    _, described = page.send("POST", "/api/describe", style)
    assert "muted guitar string" not in described["prompt"]
    assert described["lyrics"].startswith("[Short Intro]\n")


def test_a_song_plays_in_parts_and_downloads_under_its_name(page: _Page):
    song = page.make_finished_song(title="Long way")
    path = f"/api/songs/{song['id']}"
    status, body, header_dict = page.ask("GET", f"{path}/file", header_dict={"Range": "bytes=100-199"})
    assert (status, body, header_dict["Content-Range"]) == (206, SONG_SOUND[100:200], f"bytes 100-199/{len(SONG_SOUND)}")
    assert page.ask("GET", f"{path}/file", header_dict={"Range": "bytes=-10"})[1] == SONG_SOUND[-10:]
    assert page.ask("GET", f"{path}/file", header_dict={"Range": f"bytes={len(SONG_SOUND)}-"})[0] == 416
    assert page.ask("GET", f"{path}/download")[2]["Content-Disposition"] == 'attachment; filename="Long-way.wav"'


def test_a_style_is_saved_as_a_new_one_changed_and_deleted(page: _Page):
    style = page.get("/api/library")["styles"][0]
    style["layers"][0]["text"] = "surf rock"
    status, mine = page.send("POST", "/api/styles", {**style, "name": "My surf"})
    assert (status, mine["name"], mine["id"] != style["id"]) == (201, "My surf", True)
    page.send("PUT", f"/api/styles/{mine['id']}", {**mine, "name": "My surf two"})
    style_dict = {entry["name"]: entry for entry in page.get("/api/library")["styles"]}
    assert set(style_dict) == {"My surf two", "Guitar rock", "Deep techno", "Bright pop"}
    assert style_dict["Guitar rock"]["layers"][0]["text"] == "guitar rock"
    assert page.ask("DELETE", f"/api/styles/{mine['id']}")[0] == 200
    assert len(page.get("/api/library")["styles"]) == 3


def test_a_deleted_style_leaves_its_songs_whole(page: _Page):
    song = page.make_finished_song()
    page.ask("DELETE", "/api/styles/guitar-rock")
    assert page.get(f"/api/songs/{song['id']}")["layers"][0]["text"] == "guitar rock"


def test_a_ready_video_template_is_only_saved_as_a_new_one(page: _Page):
    template = page.get("/api/library")["videoTemplates"][0]
    assert page.send("PUT", f"/api/video-templates/{template['id']}", template)[0] == 400
    status, mine = page.send("POST", "/api/video-templates", {**template, "name": "Green spikes", "look": {"hue": 90}, "seed": 12})
    assert (status, mine["look"]["hue"], mine["look"]["saturation"], mine["seed"]) == (201, 90, 1, 12)
    assert page.get("/api/library")["videoTemplates"][0]["name"] == "Green spikes"


def test_both_shapes_of_a_video_are_drawn_from_the_song_and_the_template(page: _Page):
    song = page.make_finished_song()
    template = {"effects": ["ferroskin", "geodes"], "smear": 2, "seed": 7, "look": {"hue": -30, "grain": 5}, "name": "Mix"}
    status, answer = page.send("POST", "/api/videos", {"songId": song["id"], "template": template, "shapes": ["tall", "wide"]})
    page.studio.jobs.run_round()
    assert (status, [video["shape"] for video in answer["videos"]]) == (201, ["wide", "tall"])
    sent_dict = {sent["size"]: sent for sent in page.provider.video_list}
    assert set(sent_dict) == {"1920x1080", "1080x1920"}
    wide = sent_dict["1920x1080"]
    assert (wide["song"], wide["effect"], wide["seed"], wide["smear"], wide["tempo"], wide["hue"], wide["grain"]) == (SONG_SOUND, "ferroskin,geodes", "7", "2", "128", "-30", "5")
    assert "seconds" not in wide


def test_a_ten_second_try_is_small_and_quick(page: _Page):
    song = page.make_finished_song()
    template = {**page.get("/api/library")["videoTemplates"][0], "smear": 4}
    page.send("POST", "/api/videos", {"songId": song["id"], "template": template, "shapes": ["tall"], "isPart": True})
    page.studio.jobs.run_round()
    sent = page.provider.video_list[0]
    assert (sent["size"], sent["seconds"], sent["smear"]) == ("540x960", "10", "1")


def test_a_video_waits_for_its_song(page: _Page):
    style = page.get("/api/library")["styles"][0]
    _, song = page.send("POST", "/api/songs", style)
    template = page.get("/api/library")["videoTemplates"][0]
    page.send("POST", "/api/videos", {"songId": song["id"], "template": template, "shapes": ["wide"]})
    page.studio.jobs.run_round()
    video = page.get("/api/work")["videos"][0]
    assert (video["status"], video["reason"], page.provider.video_list) == ("waiting", "It waits for its song.", [])


def test_a_sleeping_computer_is_woken_and_the_song_is_made_when_it_answers(page: _Page):
    wake_list = []
    page.studio.jobs.wake = lambda: wake_list.append("packet")
    page.provider.is_away = True
    page.send("POST", "/api/songs", page.get("/api/library")["styles"][0])
    page.studio.jobs.run_round()
    page.studio.jobs.run_round()
    song = page.get("/api/work")["songs"][0]
    assert (song["status"], song["reason"], wake_list) == ("waiting", job_service.STARTING_WORDS, ["packet"])
    page.provider.is_away = False
    page.studio.jobs.run_round()
    song = page.get("/api/work")["songs"][0]
    assert (song["status"], song["reason"]) == ("working", "It waits: the graphics card is in use.")


def test_a_job_the_provider_forgot_fails_with_a_reason_and_runs_again(page: _Page):
    page.send("POST", "/api/songs", page.get("/api/library")["styles"][0])
    page.studio.jobs.run_round()
    page.provider.state_dict.clear()
    page.studio.jobs.run_round()
    song = page.get("/api/work")["songs"][0]
    assert (song["status"], song["reason"]) == ("failed", job_service.FORGOTTEN_WORDS)
    page.send("POST", f"/api/songs/{song['id']}/again", {})
    page.studio.jobs.run_round()
    assert page.get("/api/work")["songs"][0]["status"] == "working"
    assert page.provider.song_list[0] == page.provider.song_list[1]


def test_a_restart_goes_on_with_the_song_the_provider_is_making(tmp_path: Path):
    with _open_page(data_dir=tmp_path / "data") as first:
        first.send("POST", "/api/songs", first.get("/api/library")["styles"][0])
        first.studio.jobs.run_round()
        state_dict = first.provider.state_dict
    with _open_page(data_dir=tmp_path / "data") as second:
        second.provider.state_dict = {job_id: {"id": job_id, "status": "completed"} for job_id in state_dict}
        second.studio.jobs.run_round()
        assert second.provider.song_list == []
        assert second.get("/api/work")["songs"][0]["status"] == "done"


def test_a_song_deleted_while_it_is_made_stays_deleted(page: _Page):
    page.send("POST", "/api/songs", page.get("/api/library")["styles"][0])
    page.studio.jobs.run_round()
    song = page.get("/api/work")["songs"][0]
    read_job = page.provider.read_job

    def delete_in_between(path: str, job_id: str) -> dict:
        page.ask("DELETE", f"/api/songs/{song['id']}")

        return read_job(path=path, job_id=job_id)

    page.provider.read_job = delete_in_between
    page.provider.state_dict["music_1"] = {"id": "music_1", "status": "in_progress", "started_at": 5}
    page.studio.jobs.run_round()
    assert page.get("/api/work")["songs"] == []


def test_a_wish_that_cannot_be_made_is_refused_in_a_sentence(page: _Page):
    style = page.get("/api/library")["styles"][0]
    empty_layer_list = [{**layer, "text": ""} for layer in style["layers"]]
    case_list = [("/api/songs", {**style, "seconds": 5}, "The length must be from 30 to 600 seconds."),
                 ("/api/songs", {**style, "layers": empty_layer_list}, "Every box is empty"),
                 ("/api/songs", {**style, "seed": -1}, "The start number"),
                 ("/api/styles", {**style, "name": " "}, "Give it a name first."),
                 ("/api/videos", {"songId": "gone"}, "This item does not exist any more."),
                 ("/api/video-templates", {"name": "x", "effects": ["city"]}, "“city” is not known")]
    for path, body, words in case_list:
        status, answer = page.send("POST", path, body)
        assert status in (400, 404), path
        assert words in answer["error"]
    assert page.get("/api/work")["songs"] == []


def test_a_form_of_another_site_and_a_path_out_of_the_folder_are_refused(page: _Page):
    assert page.ask("POST", "/api/songs", body={}, header_dict={"Content-Type": "text/plain"})[0] == 400
    assert page.ask("GET", "/api/songs/..%2f..%2fetc%2fpasswd")[0] == 404
    assert page.ask("GET", "/../server/song_studio_server.py")[0] == 404


def _write_library(library_dir: Path) -> None:
    song_dir = library_dir / "night-bus"
    song_dir.mkdir(parents=True)
    (library_dir / "song-types.json").write_text('{"Night Bus": "Rock"}', encoding="utf-8")
    (song_dir / "prompt.txt").write_text("Song: Night Bus\nLength asked for: 200 s\nSeed: 4\n\nPrompt:\nrock, 130 bpm, very short intro of a closing bus door, loud guitars\n",
                                         encoding="utf-8")
    (song_dir / "lyrics.txt").write_text("[Short Intro - a closing bus door]\n\n[Verse 1]\nI sleep on the last seat\nNobody wakes me up\n", encoding="utf-8")


def test_a_library_song_comes_in_as_a_template_and_warns_of_what_a_new_song_repeats(page: _Page, tmp_path: Path):
    _write_library(tmp_path / "library")
    assert library_import_service.import_library(store=page.studio.store, library_dir=tmp_path / "library") == 1
    template = page.get("/api/library")["songTemplates"][0]
    assert (template["name"], template["styleName"], template["seconds"]) == ("Night Bus", "Rock", 200)
    assert template["sections"][1] == {"id": "s2", "tag": "Verse 1", "words": "I sleep on the last seat\nNobody wakes me up"}

    style = page.get("/api/library")["styles"][0]
    style["layers"][2]["text"] = "a closing bus door"
    style["sections"][1]["words"] = "Nobody wakes me up"
    style["leaveOut"] = ["guitar solo", "piano"]
    _, described = page.send("POST", "/api/describe", style)
    assert described["warnings"] == ["“Night Bus” begins with the same first sound: a closing bus door.",
                                     "“Night Bus” sings this line too: nobody wakes me up.",
                                     "This style leaves out “guitar solo”, and it stands in the song."]
    # the song's own words are no repeat of themselves
    assert page.send("POST", "/api/describe", {**template, "fromName": "Night Bus"})[1]["warnings"] == []


def test_a_library_song_is_generated_with_its_own_prompt_and_words(page: _Page, tmp_path: Path):
    _write_library(tmp_path / "library")
    library_import_service.import_library(store=page.studio.store, library_dir=tmp_path / "library")
    page.make_finished_song(**page.get("/api/library")["songTemplates"][0])
    sent = page.provider.song_list[0]
    assert sent["prompt"] == "rock, 130 bpm, very short intro of a closing bus door, loud guitars"
    assert sent["lyrics"] == "[Short Intro - a closing bus door]\n\n[Verse 1]\nI sleep on the last seat\nNobody wakes me up"


def test_the_loops_of_the_effects_are_drawn_once_and_shown_with_them(page: _Page, tmp_path: Path):
    song_path = tmp_path / "song.flac"
    song_path.write_bytes(b"SOUND")
    data_dir = page.studio.store.data_dir
    assert song_studio_server.make_loops(data_dir=data_dir, song_path=song_path) == 2
    for number in (1, 2):
        page.studio.jobs.run_round()
        page.provider.state_dict[f"video_{number}"] = {"id": f"video_{number}", "status": "completed"}
        page.studio.jobs.run_round()
    assert {effect["id"]: effect["loopId"] for effect in page.get("/api/library")["effects"]} == {"ferroskin": "loop-ferroskin", "geodes": "loop-geodes"}
    assert page.ask("GET", "/api/videos/loop-geodes/file")[1] == SONG_SOUND
    assert page.get("/api/work") | {"now": 0} == {"songs": [], "videos": [], "now": 0}
    assert song_studio_server.make_loops(data_dir=data_dir, song_path=song_path) == 0


def test_the_loops_never_stand_before_a_persons_own_video_defect(page: _Page, tmp_path: Path):
    # Defect: the loops of all 44 effects were handed to the provider at once, so a video built meanwhile waited behind every one of them.
    # Fix: one loop is handed over at a time, and none while something of the person's own is open.
    song = page.make_finished_song()
    song_path = tmp_path / "song.flac"
    song_path.write_bytes(b"SOUND")
    song_studio_server.make_loops(data_dir=page.studio.store.data_dir, song_path=song_path)
    page.studio.jobs.run_round()
    page.studio.jobs.run_round()
    assert len(page.provider.video_list) == 1
    template = page.get("/api/library")["videoTemplates"][0]
    page.send("POST", "/api/videos", {"songId": song["id"], "template": template, "shapes": ["wide"]})
    page.provider.state_dict["video_1"] = {"id": "video_1", "status": "completed"}
    page.studio.jobs.run_round()
    page.studio.jobs.run_round()
    assert [sent["size"] for sent in page.provider.video_list] == ["540x960", "1920x1080"]
    page.provider.state_dict["video_2"] = {"id": "video_2", "status": "completed"}
    page.studio.jobs.run_round()
    page.studio.jobs.run_round()
    assert len(page.provider.video_list) == 3


def test_a_draft_comes_back(page: _Page):
    page.send("PUT", "/api/drafts/guitar-rock", {"seconds": 90})
    assert page.get("/api/drafts") == {"guitar-rock": {"seconds": 90}}
    assert page.ask("DELETE", "/api/drafts/guitar-rock")[0] == 200
    assert page.get("/api/drafts") == {}


def test_a_draft_the_server_never_got_can_be_deleted_defect(page: _Page):
    # Defect: "Undo all my changes" within a moment of the change was answered with 404, since the draft had not been written yet.
    # Fix: deleting a draft that is not there leaves what the person wanted, no draft; another missing item is still a 404.
    assert page.ask("DELETE", "/api/drafts/song-guitar-rock")[0] == 200
    assert page.ask("DELETE", "/api/styles/no-such-style")[0] == 404


def test_every_effect_name_is_a_plain_one_of_its_own():
    name_dict = json.loads((Path(song_studio_server.APP_DIR) / "seed" / "effect_names.json").read_text(encoding="utf-8"))
    assert len(set(name_dict.values())) == len(name_dict)
    assert studio_store.ID_PATTERN.fullmatch("loop-" + max(name_dict, key=len))
