"""Features: the server's API (the catalogue, the projects, the live view) and the files it serves to the page."""

import json
import threading
from pathlib import Path
import urllib.error
import urllib.request

import pytest

import studio_server


USERS = {"admin": "admin", "sara": "sara-password"}   # the studio's own admin, and a second user to share with


BASE_PATH = "/mac/vibe-studio"                       # a reverse proxy's prefix, as the owner's home server uses


def _serve(tmp_path, base_path: str):
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(USERS), encoding="utf-8")
    server = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=projects_dir, users_file=users_file,
                                        base_path=base_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    return server


@pytest.fixture
def server_url(tmp_path, built_page):
    server = _serve(tmp_path=tmp_path, base_path="")
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def prefixed_server_url(tmp_path, built_page):
    server = _serve(tmp_path=tmp_path, base_path=BASE_PATH)
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def _call(url: str,
          method: str = "GET",
          body: object = None,
          cookie: str = "") -> tuple[int, object]:

    data = None if body is None else json.dumps(body).encode("utf-8")
    header_dict = {"Content-Type": "application/json", **({"Cookie": cookie} if cookie else {})}
    request = urllib.request.Request(url=url, data=data, method=method, headers=header_dict)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:       # an error answer is part of what is tested
        return error.code, json.loads(error.read())


def _log_in(server_url: str,
            user_name: str) -> str:
    """Log in as one of USERS and give me the cookie the browser would send back."""

    body = json.dumps({"user": user_name, "password": USERS[user_name]}).encode("utf-8")
    request = urllib.request.Request(url=f"{server_url}/api/login", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as response:
        return response.headers["Set-Cookie"].split(";")[0]


@pytest.fixture
def admin_cookie(server_url):
    return _log_in(server_url=server_url, user_name="admin")


def test_the_catalogue_offers_the_tools_looks_moods_faces_and_kinds(server_url, admin_cookie):
    status, catalogue = _call(url=f"{server_url}/api/templates", cookie=admin_cookie)

    assert status == 200
    assert len(catalogue["templates"]) == len(list(studio_server.repo_paths.TEMPLATES_DIR.glob("*.contract.json")))
    assert set(catalogue["styles"]) == {"dark", "whiteboard", "chalkboard", "blueprint", "neon", "arcade"}
    assert "calm" in catalogue["moods"] and "excited" in catalogue["moods"]
    assert {sound_set["id"] for sound_set in catalogue["soundSets"]} == {"standard", "none", "arcade", "game", "fight"}
    assert "young-woman" in catalogue["faces"]
    assert {face: bool(catalogue["faceTitles"].get(face)) for face in catalogue["faces"]} == {face: True for face in catalogue["faces"]}, "every face has words that say who it is"
    assert catalogue["faceTitles"]["young-woman"] == "Young woman, long dark hair"
    assert all(entry["hint"] for entry in catalogue["templates"]), "every tool has a sentence in everyday words for the page"
    assert set(catalogue["kinds"]) == {"short", "long"}
    assert {"countries", "rivers", "objects"} <= set(catalogue["knownNames"]), "the names the map's boxes know (the form suggests and checks them)"


def test_a_project_is_made_read_saved_and_listed_through_the_api(server_url, admin_cookie):
    status, project = _call(url=f"{server_url}/api/projects", method="POST", body={"name": "Black holes", "kind": "long"},
                            cookie=admin_cookie)
    assert status == 201
    project["scenes"][0]["title"] = "Black holes, simply"

    status, saved = _call(url=f"{server_url}/api/projects/black-holes", method="PUT", body=project, cookie=admin_cookie)
    assert status == 200
    status, reopened = _call(url=f"{server_url}/api/projects/black-holes", cookie=admin_cookie)
    assert reopened["scenes"][0]["title"] == "Black holes, simply"
    status, summary_list = _call(url=f"{server_url}/api/projects", cookie=admin_cookie)
    assert [summary["folder"] for summary in summary_list] == ["black-holes"]


def test_nothing_is_answered_before_a_login_and_a_wrong_password_logs_nobody_in(server_url):
    status, answer = _call(url=f"{server_url}/api/projects")
    assert status == 401
    status, answer = _call(url=f"{server_url}/api/login", method="POST", body={"user": "admin", "password": "wrong"})
    assert status == 401
    status, answer = _call(url=f"{server_url}/api/projects", cookie="mvs_session=admin:forged")
    assert status == 401


def test_a_login_names_the_user_and_the_other_users_to_share_with(server_url, admin_cookie):
    status, me = _call(url=f"{server_url}/api/me", cookie=admin_cookie)

    assert status == 200
    assert me == {"user": "admin", "otherUsers": ["sara"]}


def test_a_login_outlives_a_server_restart(tmp_path, server_url, admin_cookie):
    # the session is signed with a key kept beside the projects, so a second server on that folder accepts it
    restarted = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=tmp_path / "projects",
                                           users_file=tmp_path / "users.json")
    thread = threading.Thread(target=restarted.serve_forever, daemon=True)
    thread.start()
    try:
        status, me = _call(url=f"http://127.0.0.1:{restarted.server_address[1]}/api/me", cookie=admin_cookie)
    finally:
        restarted.shutdown()
        restarted.server_close()

    assert status == 200 and me["user"] == "admin"


def test_a_project_shared_by_its_owner_is_listed_and_edited_by_the_other_user_only_then(server_url, admin_cookie):
    sara_cookie = _log_in(server_url=server_url, user_name="sara")
    _call(url=f"{server_url}/api/projects", method="POST", body={"name": "Team video", "kind": "short"},
          cookie=admin_cookie)
    status, _ = _call(url=f"{server_url}/api/projects/team-video", cookie=sara_cookie)
    assert status == 403
    assert _call(url=f"{server_url}/api/projects", cookie=sara_cookie)[1] == []

    status, shared = _call(url=f"{server_url}/api/projects/team-video/sharing", method="PUT",
                           body={"sharedWith": ["sara"]}, cookie=admin_cookie)
    assert status == 200 and shared["sharedWith"] == ["sara"]
    status, opened = _call(url=f"{server_url}/api/projects/team-video", cookie=sara_cookie)
    opened["name"] = "Team video, by Sara"
    status, _ = _call(url=f"{server_url}/api/projects/team-video", method="PUT", body=opened, cookie=sara_cookie)
    assert status == 200
    status, summary_list = _call(url=f"{server_url}/api/projects", cookie=admin_cookie)
    assert summary_list[0]["name"] == "Team video, by Sara"


def test_a_request_the_server_cannot_carry_out_answers_with_its_reason(server_url, admin_cookie):
    status, answer = _call(url=f"{server_url}/api/projects", method="POST", body={"name": "x", "kind": "standard"},
                           cookie=admin_cookie)

    assert status == 400
    assert "standard" in answer["error"]


def test_the_live_view_route_gives_the_timeline_of_a_scene(server_url, admin_cookie):
    scene = {"id": "scene-1", "title": "Part one", "template": "chapter", "data": {"label": "Part 1", "title": "Start"},
             "animations": [{"words": "Here we start.", "mood": "calm", "events": [{"action": "show", "targets": []}]}]}

    status, preview = _call(url=f"{server_url}/api/preview", method="POST",
                            body={"scene": scene, "resolution": [1920, 1080], "style": "dark"}, cookie=admin_cookie)

    assert status == 200
    assert preview["findings"] == []
    assert preview["timeline"]["resolution"] == [1920, 1080]


def test_many_files_asked_for_at_once_are_all_served_defect(server_url):
    # Defect: the page and a tool page ask for many files at the same moment; the server's waiting line held 5, so on
    # the phone the browser saw "connection reset" and the page stayed blank. Fix: the waiting line holds 128.
    asset_path_list = [f"/assets/{path.name}" for path in sorted((studio_server.repo_paths.PAGE_DIR / "assets").iterdir())]
    path_list = (["/", "/index.html"] + asset_path_list) * 12
    status_list = [None] * len(path_list)
    start_gate = threading.Barrier(len(path_list))

    def fetch(index: int) -> None:
        start_gate.wait()
        try:
            with urllib.request.urlopen(f"{server_url}{path_list[index]}", timeout=30) as response:
                status_list[index] = response.status
        except OSError as error:                   # a reset connection is the failure this test looks for
            status_list[index] = repr(error)

    thread_list = [threading.Thread(target=fetch, args=(index,)) for index in range(len(path_list))]
    for thread in thread_list:
        thread.start()
    for thread in thread_list:
        thread.join()

    assert status_list == [200] * len(path_list)


def test_the_page_its_libraries_and_the_tool_pages_are_served_and_nothing_outside_them(server_url):
    script_path = next(path for path in _list_page_asset_paths() if path.endswith(".js"))
    for path, expected_type in (("/", "text/html"), (script_path, "text/javascript"),
                                ("/node_modules/preact/dist/preact.module.js", "text/javascript"),
                                ("/media-vibe-studio/renderer_web/templates/pie.html", "text/html"),
                                ("/media-vibe-studio/assets/presenters/young-woman.png", "image/png")):
        with urllib.request.urlopen(f"{server_url}{path}") as response:
            assert response.headers["Content-Type"].startswith(expected_type), path
    for path in ("/../../AGENTS.md", "/media-vibe-studio/settings/playbook.default.json", "/settings/playbook.default.json", "/assets/%2e%2e/%2e%2e/%2e%2e/AGENTS.md",
                 "/web/js/app.js", "/studio/web/vite.config.mjs"):
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(f"{server_url}{path}")
        assert error.value.code == 404, path


def test_the_tool_pages_own_scripts_are_asked_for_again_after_an_update_defect(server_url):
    # Defect: the tool pages' own kit (`page_kit.js`) was kept by the browser for an hour like a library, so after an update a new
    # tool page met the old kit and drew nothing ("kit.markField is not a function").
    # Fix: the studio's own page code is checked with the server each time; only libraries and pictures are kept for the hour.
    caching = {}
    for path in ("/media-vibe-studio/renderer_web/kit/page_kit.js", "/node_modules/preact/dist/preact.module.js",
                 "/media-vibe-studio/assets/presenters/young-woman.png"):
        with urllib.request.urlopen(f"{server_url}{path}") as response:
            caching[path] = response.headers["Cache-Control"]
    assert caching["/media-vibe-studio/renderer_web/kit/page_kit.js"] == "no-cache"
    assert caching["/node_modules/preact/dist/preact.module.js"].startswith("max-age=")
    assert caching["/media-vibe-studio/assets/presenters/young-woman.png"].startswith("max-age=")


def test_every_error_the_server_sends_the_page_is_a_plain_sentence_defect(server_url, admin_cookie):
    # Defect: the page was shown the server's own words for a failure ("no GET /api/..", a missing key's name, a raw exception text).
    # Fix: each failure says what went wrong and what to do, in a sentence with no path, no code name and no exception.
    answer_list = [_call(url=f"{server_url}/api/nothing-here", cookie=admin_cookie),
                   _call(url=f"{server_url}/api/projects/no-such-project", cookie=admin_cookie),
                   _call(url=f"{server_url}/api/projects", method="POST", body={}, cookie=admin_cookie),
                   _call(url=f"{server_url}/api/projects")]
    assert [status for status, _ in answer_list] == [404, 400, 400, 401]
    for status, body in answer_list:
        text = body["error"]
        assert text[0].isupper() and text.rstrip().endswith((".", "?")) and len(text) >= 20, (status, text)
        assert not any(word in text for word in ("Traceback", "KeyError", "/api", "Exception", "None", "{", "'")), (status, text)


def test_a_picture_d2v_found_for_a_scene_is_served_to_the_live_view_defect(server_url):
    # Defect: in the live view a scene's found or made pictures (a photo of a place, a cut-out person) did not show,
    # because the browser asked for them under the repository's `.cache/` and the server answered 404.
    # Fix: the server serves what lies under `.cache/`, and nothing above it.
    picture_dir = studio_server.repo_paths.REPO_ROOT / ".cache" / "pictures"
    picture_dir.mkdir(parents=True, exist_ok=True)
    probe = picture_dir / "live-view-probe.png"
    probe.write_bytes(b"\x89PNG probe")
    try:
        with urllib.request.urlopen(f"{server_url}/media-vibe-studio/.cache/pictures/live-view-probe.png") as response:
            assert response.headers["Content-Type"].startswith("image/png")
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(f"{server_url}/media-vibe-studio/.cache/%2e%2e/%2e%2e/AGENTS.md")
        assert error.value.code == 404
    finally:
        probe.unlink()


def _list_page_asset_paths() -> list[str]:
    return [f"/assets/{path.name}" for path in sorted((studio_server.repo_paths.PAGE_DIR / "assets").iterdir())]


def _fetch_status(url: str) -> int:
    try:
        with urllib.request.urlopen(url) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def test_under_a_base_path_the_page_the_login_and_the_api_are_served_below_it_only(prefixed_server_url):
    page_url = f"{prefixed_server_url}{BASE_PATH}/"
    with urllib.request.urlopen(page_url) as response:
        page = response.read().decode("utf-8")
    assert 'src="./assets/' in page, "the built page names its files relative to itself"

    # the page, its files and the libraries a tool page loads answer below the prefix; the bare root answers nothing
    for path in _list_page_asset_paths() + ["/node_modules/preact/dist/preact.module.js",
                                            "/media-vibe-studio/renderer_web/templates/pie.html",
                                            "/media-vibe-studio/assets/presenters/young-woman.png"]:
        assert _fetch_status(f"{prefixed_server_url}{BASE_PATH}{path}") == 200, path
        assert _fetch_status(f"{prefixed_server_url}{path}") == 404, path
    assert _fetch_status(f"{prefixed_server_url}/") == 404
    assert _fetch_status(f"{prefixed_server_url}/api/me") == 404

    # the login cookie is kept for the prefix, and the API answers below it
    body = json.dumps({"user": "admin", "password": "admin"}).encode("utf-8")
    request = urllib.request.Request(url=f"{page_url}api/login", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request) as response:
        set_cookie = response.headers["Set-Cookie"]
    assert f"Path={BASE_PATH}/;" in set_cookie
    status, me = _call(url=f"{page_url}api/me", cookie=set_cookie.split(";")[0])
    assert status == 200 and me["user"] == "admin"

    # logging out clears the cookie on the same path
    logout = urllib.request.Request(url=f"{page_url}api/logout", data=b"{}", method="POST",
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(logout) as response:
        cleared_cookie = response.headers["Set-Cookie"]
    assert f"Path={BASE_PATH}/;" in cleared_cookie and "Max-Age=0" in cleared_cookie


def test_with_no_base_path_the_cookie_is_kept_for_the_whole_site_and_logout_clears_it_there(server_url):
    body = json.dumps({"user": "admin", "password": "admin"}).encode("utf-8")
    login = urllib.request.Request(url=f"{server_url}/api/login", data=body, method="POST",
                                   headers={"Content-Type": "application/json"})
    logout = urllib.request.Request(url=f"{server_url}/api/logout", data=b"{}", method="POST",
                                    headers={"Content-Type": "application/json"})
    for request in (login, logout):
        with urllib.request.urlopen(request) as response:
            assert "Path=/;" in response.headers["Set-Cookie"]


def test_the_bare_base_path_goes_to_its_slash_form_so_the_pages_relative_addresses_work(prefixed_server_url):
    class KeepRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(KeepRedirect)
    with pytest.raises(urllib.error.HTTPError) as error:
        opener.open(f"{prefixed_server_url}{BASE_PATH}")

    assert error.value.code == 301
    assert error.value.headers["Location"] == f"{BASE_PATH}/"


def test_behind_a_proxy_that_strips_the_prefix_the_cookie_is_kept_for_the_prefix_the_proxy_names(server_url):
    body = json.dumps({"user": "admin", "password": "admin"}).encode("utf-8")
    request = urllib.request.Request(url=f"{server_url}/api/login", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "X-Forwarded-Prefix": BASE_PATH})
    with urllib.request.urlopen(request) as response:
        assert f"Path={BASE_PATH}/" in response.headers["Set-Cookie"]


def test_every_setting_is_read_from_the_environment_and_a_flag_wins():
    environment = {"MVS_HOST": "10.0.0.5", "MVS_PORT": "9001", "MVS_BASE_PATH": "/mac/vibe-studio",
                   "MVS_PROJECTS_DIR": "/data/projects", "MVS_USERS_FILE": "/data/users.json"}

    from_environment = studio_server.read_settings(argument_list=[], environment=environment)
    with_flag = studio_server.read_settings(argument_list=["--port", "9002", "--base-path", "/other"],
                                            environment=environment)
    with_nothing = studio_server.read_settings(argument_list=[], environment={})

    assert (from_environment.host, from_environment.port, from_environment.base_path) == ("10.0.0.5", 9001, "/mac/vibe-studio")
    assert (from_environment.projects_dir, from_environment.users_file) == (Path("/data/projects").resolve(), Path("/data/users.json"))
    assert (with_flag.port, with_flag.base_path, with_flag.host) == (9002, "/other", "10.0.0.5")
    assert (with_nothing.host, with_nothing.port, with_nothing.base_path) == (studio_server.DEFAULT_HOST,
                                                                           studio_server.DEFAULT_PORT, "/")
    assert with_nothing.users_file is None


def test_a_projects_folder_given_as_a_relative_path_is_made_whole_defect():
    # Defect: with --projects-dir temp/projects a picture a person uploaded was named to the scene page by that relative
    # path, so the page asked for it inside its own templates folder and drew "The source image cannot be decoded".
    settings = studio_server.read_settings(argument_list=["--projects-dir", "temp/projects"], environment={})
    assert settings.projects_dir.is_absolute()
    assert settings.projects_dir == Path("temp/projects").resolve()


def test_a_linked_assets_folder_is_served_and_a_climbing_path_is_not_defect(tmp_path, monkeypatch):
    # Defect: the live view's Inter font answered 404 when `assets/downloaded` is a link to a folder outside `assets/` (one set of
    # downloaded assets shared by two checkouts), so the page fell back to another font. The fix follows a link inside a served
    # folder and still refuses a `..` path, an encoded one included.
    assets_root = tmp_path / "assets"
    shared = tmp_path / "shared-downloads" / "fonts"
    shared.mkdir(parents=True)
    (shared / "Inter-Bold.ttf").write_bytes(b"font")
    assets_root.mkdir()
    (assets_root / "downloaded").symlink_to(tmp_path / "shared-downloads", target_is_directory=True)
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    monkeypatch.setattr(studio_server, "STATIC_ROOT_DICT", {"media-vibe-studio/assets": assets_root})

    assert studio_server.find_static_file("/media-vibe-studio/assets/downloaded/fonts/Inter-Bold.ttf") == assets_root / "downloaded/fonts/Inter-Bold.ttf"
    assert studio_server.find_static_file("/media-vibe-studio/assets/../secret.txt") is None
    assert studio_server.find_static_file("/media-vibe-studio/assets/%2e%2e/secret.txt") is None
