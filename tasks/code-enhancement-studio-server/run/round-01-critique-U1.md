Read: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, C:/Users/Khale/.claude/CLAUDE.md, C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md, and every .py file in C:/Users/Khale/projects/media-vibe-studio/studio/server/ (studio_server.py, maker_service.py, preview_video_service.py, full_video_service.py, project_store.py, export_service.py, scene_preview_service.py, thumbnail_service.py, sample_store.py, scene_template_service.py, scene_check_service.py, transcription_service.py, user_store.py, voice_server_service.py, video_style_service.py, known_names_service.py, animation_timing_service.py, repo_paths.py, studio_errors.py, template_catalogue_service.py); for context only: studio/web/src/api_client.js, studio/web/src/LiveView.jsx, studio/tests/test_maker.py, studio/tests/test_draft_for_me.py (grep hits)

## U1-F1 — The check cache is keyed by `scene["tool"]`, a key scenes do not have, so a fix to a tool's page never refreshes cached findings
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/scene_check_service.py:56-58
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `page_print = preview_video_service.find_template_fingerprint(template=str(scene.get("tool", "")))`
- Cause: every other place reads the scene's tool as `scene["template"]` (preview_video_service.py:438, scene_preview_service.py:44, LiveView.jsx sends `scene.template`). With `"tool"` always missing the fingerprint covers only the shared kit, never the tool's own `.html` page, although the comment on line 56 says the page is in the key. A scene checked once keeps its old findings after the page is fixed (up to 64 cached scenes, until restart).
- Fix: use `scene["template"]` (the same key `scene_preview_service._build_visual_spec` already requires), so the page file is in the fingerprint.

## U1-F2 — The API handler turns every `KeyError` into "the page left something out", and any other error is neither answered nor logged
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:586-598 (with 140-141, `log_message`)
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Catch only the error you expect, and let every other error rise"; rubric / "Catching too broadly"
- Evidence: `except KeyError:                                  # the page left a part out of its request`
- Cause: a `KeyError` raised deep in a service (a project file without `"kind"` at project_store.py:250, a template contract without a key, a bug) is reported to the owner as their page's fault (400) and no trace exists anywhere, because `log_message` is a no-op. Errors outside the five listed types (`AttributeError` when the body is a JSON list or `scene` is not a dict, `json.JSONDecodeError` from a damaged `project.json`, `FileExistsError`, `ValueError` from `int(Content-Length)` at lines 201 and 286) match no `except`: the connection is closed with no answer and the page sees a network error.
- Fix: catch the missing request key where the request is read (a small `_read_required(request, key)` that raises `StudioRequestError` naming the key) and delete the `KeyError` arm; add one last `except Exception` arm that prints the traceback with `traceback.print_exc()` and answers 500 with a plain message. Parse `Content-Length` once in `_read_json`/`_route_transcribe` (a shared `_read_body_length`) so a bad header is a `StudioRequestError`.

## U1-F3 — `POST /api/thumbnails` skips the project access check, and a `..` folder name passes its guard
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:426-430; C:/Users/Khale/projects/media-vibe-studio/studio/server/thumbnail_service.py:40-52
- Chain or concern: None.
- Severity: high
- Category: security
- Rule: rubric / "Untrusted input reaching a command, query or path"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "A fix of a behaviour every phase has is checked in every phase and workflow before it is reported" (every route that reads a project calls `load_project` first)
- Evidence: `if not folder_name or Path(folder_name).name != folder_name:`
- Cause: every other route that touches a project calls `project_store.load_project(..., user_name=user_name)` so `StudioAccessError` can refuse someone else's project; this route passes the page's `folder` straight to `_find_picture_dir`, so any logged-in user can draw a scene with another user's made pictures and read the result at `GET thumbnails/<key>.jpg`. The guard `Path(x).name != x` also accepts `".."` (its `.name` is `".."`), so `folder: ".."` and `sceneTemplate: ".."` point the picture folder at the parent of `projects_dir` / of `TEMPLATES_FOLDER`. The project routes use `project_store.FOLDER_NAME_PATTERN` for exactly this.
- Fix: in the route, call `project_store.load_project` for each item with a `folder` (or a per-request set of folders) before `make_thumbnails`; in `_find_picture_dir` check both names with `project_store.FOLDER_NAME_PATTERN.match` instead of `Path(...).name`. Keep `StudioAccessError` mapping unchanged.

## U1-F4 — Two saves of one project at the same time can lose the revision count or fail on the shared side file
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/project_store.py:104-111 and 281-297
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: rubric / "Suspected bug"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Persist resumable records as they change"
- Evidence: `side_file = project_file.with_suffix(".json.writing")`
- Cause: the server is a `ThreadingHTTPServer` and the revision feature exists because two windows save the same project. `save_project` reads `saved["revision"]`, then writes `revision + 1` with no lock: two requests that both read N both write N+1, so the second window is never told `changedElsewhere`. Both also write the same `project.json.writing`; the second `os.replace` finds the file gone and raises `FileNotFoundError`, which `_handle` does not catch (see U1-F2). `sample_store.save_as_sample` (`<folder>.writing`) and `scene_template_service.save_scene_as_template` (`target.mkdir(parents=True)` after an exists loop) have the same check-then-write shape.
- Fix: add one `threading.Lock` in project_store around the read-compare-write of `save_project`, `share_project` and `create_project`; give the side file a unique name (`tempfile.NamedTemporaryFile(dir=..., delete=False)` or a `secrets.token_hex(4)` suffix) before `os.replace`.

## U1-F5 — The background-job machinery is written twice, in preview_video_service and full_video_service
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/preview_video_service.py:56-59, 489-571; C:/Users/Khale/projects/media-vibe-studio/studio/server/full_video_service.py:48-51, 364-459
- Chain or concern: None.
- Severity: high
- Category: duplication
- Rule: rubric / "Logic duplicated in places that must change together"
- Evidence: `JOB_DICT: dict[str, dict] = {}                            # project folder -> its newest preview job's state` (preview) and `JOB_DICT: dict[str, dict] = {}                            # project folder -> its newest full-video job's state` (full)
- Cause: `JOB_LOCK`, `JOB_DICT`, `THREAD_DICT`, `RUN_LOCK`, `start_*` ("a running job is handed back, never started twice"), `wait_for_job`, `read_job` (idle / last video from disk / running copy) and the `_run_job` `except Exception` that writes `status: failed` exist as two copies with small drift (only the full one adds `elapsedSeconds`; only the preview copies the dict while locked through a different path). A change to the job shape (a new status, a cancel) must be made in both and in the page's reading of both.
- Fix: one module (for example `job_registry_service.py`) holding `start_job(kind, folder, runner)`, `read_job`, `wait_for_job` with the dict, lock and thread map; both services keep only their own runner and `find_video`. Do this before touching U1-F21.

## U1-F6 — `_route_api` is a 170-line `if` ladder, and the handler does service work
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:292-462 (also `_route_make` 230-279)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: rubric / "Long function", "A layer doing another layer's job", "Type switch repeated in several places"
- Evidence: `if len(part_list) == 3 and part_list[0] == "projects" and part_list[2] == "short" and method == "POST":`
- Cause: roughly 28 `if` blocks each re-test `method`, `len(part_list)` and `part_list[0]`; a new route means reading all of them to find where it must go and what it shadows. Inside, the handler decides policy that belongs to services: it filters tools for a kind (lines 247-249), maps a service `ValueError` to a request error (252), and builds the default resolution twice (439 and 457: `tuple(request.get("resolution") or project_store.KIND_SETTINGS["short"]["resolution"])`). `_route_make` repeats the same `elif what ==` ladder with `str(request.get(...))` conversions.
- Fix: a route table, a list of `(method, pattern, handler)` entries matched once, with one small method per route (`_route_projects_get`, ...); move the tool filtering into `maker_service.plan_scenes` (it already gets `tool_list`) and the default resolution into one `_read_resolution(request)` helper.

## U1-F7 — `build_export_zip` (a GET) deletes and rewrites the project's request folder
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/export_service.py:190-202 (called from studio_server.py:480-483)
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: rubric / "Side effect hidden in a query"
- Evidence: `export_project(projects_dir=projects_dir, project=project)`
- Cause: `GET .../export/download` is named and routed as a read, yet `export_project` runs `shutil.rmtree(folder)` and rebuilds `request/`. Two downloads at the same time race: one `rmtree` removes files the other is zipping, which raises `FileNotFoundError` (uncaught, U1-F2). The return value of `export_project` is discarded here.
- Fix: split `export_project` into `_write_request_folder` (writes) and the dict builder; `build_export_zip` builds the zip from `build_request_markdown` and the project copy in memory (`zipfile.writestr`), copying only the resource files, with no `rmtree`.

## U1-F8 — `_read_session_key` is named a read but creates and writes the key file
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/user_store.py:23-30
- Chain or concern: None.
- Severity: medium
- Category: naming
- Rule: rubric / "Name that says the opposite of what the code does"; "Side effect hidden in a query"
- Evidence: `key_file.write_text(secrets.token_hex(32), encoding="utf-8")`
- Cause: every API request calls it (via `read_session_user`) and it reads the file again each time. When two first requests arrive together on a fresh `projects_dir`, both write a different key, and the browser holding the first key is logged out. A user name containing `:` also breaks `read_session_user`'s `partition(":")`, so such a user can log in and never pass a request.
- Fix: rename to `_load_or_create_session_key`; create the key once at `start_server` (or behind a lock) and keep it in the handler, not on disk per request; split the token as `rpartition(":")` (the signature is hex, so the last colon is the separator).

## U1-F9 — Modules do real work and read files when imported
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:138; C:/Users/Khale/projects/media-vibe-studio/studio/server/full_video_service.py:33, 206; C:/Users/Khale/projects/media-vibe-studio/studio/server/sample_store.py:14
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: rubric / "Hidden module or global state"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Read settings in a check the same way the run reads them"
- Evidence: `MACHINE_NAME_DICT = load_machine_name_dict(profile_name=BUILD_PROFILE)   # SSH destination -> the name the user gave the machine`
- Cause: importing `full_video_service` reads the profile files through d2v's `config`, and importing `studio_server` runs `maker_service.read_maker_settings(environment={})` (reads `playbook.default.json` and `playbook.local.json`) while the class body is built. `BUILD_PROFILE` is read from `os.environ` at import, so a test that sets the variable afterwards changes nothing. `sample_store` imports all of `full_video_service` only to call `find_video`, so the sample list pulls in the profile loading. A missing or damaged settings file fails at `import`, before any `main` message.
- Fix: in `StudioRequestHandler` set `maker_settings` to `None` and let `start_server` fill it (it already does); make `MACHINE_NAME_DICT` a function read on first use (`functools.cache` on `load_machine_name_dict`) and read `BUILD_PROFILE` inside `build_command`; move `find_video` (and `VIDEO_PATTERN`, `FULL_DIR_NAME`) to a small module `full_video_files_service` that `sample_store` imports.

## U1-F10 — d2v's `src/` is put on `sys.path` in nine places, one of them on every call, and import order is the only thing that makes it work
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/preview_video_service.py:85 and 387; maker_service.py:444; project_store.py:17; scene_preview_service.py:17-18; scene_check_service.py:22; full_video_service.py:26; transcription_service.py:23 (all under C:/Users/Khale/projects/media-vibe-studio/studio/server/); the dependent imports at studio_server.py:46-51 and preview_video_service.py:30
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: rubric / "Shotgun surgery"; "Hidden module or global state"; programming.md / "Import modules and call qualified names"
- Evidence: `sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))` inside `Speaker.__init__`, `add_sound_effects` and `_speak_with_kokoro`
- Cause: the three in-function copies add the same entry to `sys.path` again on every preview, every sound-effect pass and every voice (the list grows without bound, and every later import scans it). studio_server.py:51 carries the comment "the path to d2v's services is set by scene_preview_service above", and preview_video_service.py:30 (`from services import screen_filter_service`) works only because line 29 imported `scene_preview_service` first. Reordering imports (an isort run) breaks the server at start.
- Fix: put one `D2V_SRC_DIR` insertion (guarded by `if str(path) not in sys.path`) in `repo_paths.py`, and have each module `import repo_paths` before its d2v imports (they all already do); delete the other eight inserts and the in-function ones.

## U1-F11 — Imports inside functions, and a class that stores seven modules as attributes to support them
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/preview_video_service.py:83-111, 356-357, 367, 388; C:/Users/Khale/projects/media-vibe-studio/studio/server/maker_service.py:444-445
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Keep imports at module level"
- Evidence: `self.voice_line_check_service = voice_line_check_service`
- Cause: the comments justify lazy import with "not at server start", but the server already imports d2v's `config`, `music_bed_service`, `sound_effect_service` and `model_endpoint_client` at start (studio_server.py:46-51) and `full_video_service` imports `config` at module level, so only part of the stated reason holds. The price is that `Speaker.speak` calls `self.tts_service.speak_with_engine`, `self.narration_service.RESPEAK_SPEED_FACTOR_LIST` through an attribute bag, and two functions import `music_bed_service` separately in one `_join`.
- Fix: import `tts_service`, `narration_service`, `voice_line_check_service`, `voice_line_check_result`, `music_bed_service`, `sound_effect_service` and `MusicMixRequest` at module level in the places that use them (after U1-F10) and call them as module names; drop the `self.config`, `self.tts_service`, ... attributes. If a heavy import is measured as the reason, state the measured cost in one comment and keep only that import lazy.

## U1-F12 — The default look name `"dark"` is written in seven places although `project_store.DEFAULT_STYLE` exists
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:447 and 459; preview_video_service.py:423; scene_preview_service.py:72; export_service.py:113; thumbnail_service.py:62; project_store.py:31
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: rubric / "Magic value repeated"
- Evidence: `style_name=str(request.get("style") or "dark"),`
- Cause: the same literal means "the studio's default look" in each place; changing the default (or adding a fallback rule) needs all seven edits, and `scene_preview_service._build_style` also falls back to `"dark"` for an unknown name, a second meaning of the same word. The same holds for `"narrator"` (constant `NARRATOR` at preview_video_service.py:49, literals at 115 and 240) and `"en"` (`DEFAULT_LANGUAGE`, literals in studio_server.py:240, preview_video_service.py:410).
- Fix: use `project_store.DEFAULT_STYLE` (or move the three defaults to `repo_paths`-level constants in a small `studio_defaults` module) at the six other places; use `NARRATOR` and `project_store.DEFAULT_LANGUAGE` for the other two.

## U1-F13 — The project media folder name `"media"` is defined three times and reached through unrelated modules
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/maker_service.py:45; scene_preview_service.py:35; scene_template_service.py:17; users of it: project_store.py:162-167, thumbnail_service.py:52
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: rubric / "Magic value repeated"; programming.md / "Put carriers in the carrier layer"
- Evidence: `MEDIA_DIR_NAME = "media"                                # a project's made and kept files, as in maker_service`
- Cause: the comment on the third copy admits it duplicates the first. `project_store` imports the whole of `maker_service` (jsonschema, prompts, host calls) to read two constants, and `thumbnail_service` reads the same constant from `scene_preview_service`, so "where is a project's media" has four routes. Renaming the folder needs four edits and an import graph walk.
- Fix: define `MEDIA_DIR_NAME`, `MEDIA_FILE_PATTERN` and `MEDIA_TYPES` once in `repo_paths.py` (or a `project_media_names.py` carrier), import them from there in the six modules, and delete the other definitions; keep the old names importable from `maker_service` for the tests (`maker_service.MEDIA_TYPES` is used by studio_server.py:415 and tests).

## U1-F14 — `write_words` and `plan_scenes` repeat the same language-model call and answer reading
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/maker_service.py:233-256 and 380-408
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: rubric / "Logic duplicated in places that must change together"
- Evidence: `body = {"model": settings.language_model, "temperature": 0.6, "max_tokens": 1200, "reasoning_effort": "none",` (and `"max_tokens": 6000` in `plan_scenes`)
- Cause: both functions check `settings.language_url` (two different messages for one fault), build the same chat body with the constitution in front, call `_post_json`, and read `answer["choices"][0]["message"]["content"]` under the same `except (KeyError, IndexError, TypeError)` with different message text. A change of model parameters or of the reply shape must be made twice.
- Fix: one `_ask_language_model(settings, system_prompt, user_prompt, max_tokens) -> str` that holds the url check, the body, the post and the reading; both callers pass their prompts and token limit.

## U1-F15 — Three places turn a scene into animation timing by the same three lines, and one imports the function by name
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/scene_preview_service.py:101-106; scene_check_service.py:20 and 62-63; export_service.py:72-76
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: rubric / "One concern carried in two places"; programming.md / "Import modules and call qualified names"
- Evidence: `animation_text_list = [animation.get("words", "") for animation in scene["animations"]]`
- Cause: `scene_preview_service.estimate_timing(scene)` already does this; `scene_check_service` rebuilds it with a directly imported `estimate_scene_timing`, and `export_service._build_scene_seconds` rebuilds it again and then reads only `["duration"]`. If the timing rule gains an input (a hold, a speaker), the three drift, and the check would then judge a different timing than the live view.
- Fix: `scene_check_service` calls `scene_preview_service.estimate_timing(scene=scene)`; `export_service._build_scene_seconds` does the same (export already depends on project_store, so the extra import is no new layer) and delete the direct `from animation_timing_service import estimate_scene_timing`.

## U1-F16 — maker_service holds six unrelated jobs in 612 lines
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/maker_service.py:1-612
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: rubric / "Module with several reasons to change"; programming.md / "Make every module name state its role"
- Evidence: `"""What the details panel makes for a scene: the words, written by a language model; the voice, spoken by Kokoro, ...`
- Cause: the file changes for host settings (`read_maker_settings`), prompt wording and plan parsing (`parse_plan`, 200+ lines of constants and parsers), the voice (`make_voice`, `_speak_with_kokoro`), the picture host, uploads (`keep_own_picture`, `keep_own_recording`) and serving files (`find_media_file`). A prompt-wording edit and an upload-limit edit land in one file with 40 module constants, and `project_store` and `studio_server` import it for unrelated parts.
- Fix: split along the existing sections: `scene_words_service.py` (words and plan prompts, `parse_*`, `find_fillable_tools`), `project_media_service.py` (`_write_media`, `find_media_file`, uploads, media constants from U1-F13), keep `maker_service` for host settings, voice and picture. Keep `maker_service` re-exporting the moved public names so studio/tests still import (`parse_plan`, `parse_sentences`, `MEDIA_TYPES`).

## U1-F17 — `find_face_place` calls d2v's private `_build_avatar_look`
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/scene_preview_service.py:116
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: rubric / "Reaching through objects"; programming.md / "Name from usage facts"
- Evidence: `look = studio_project_service._build_avatar_look(project={"kind": "short" if is_tall else "long"}, scene=scene)`
- Cause: a leading underscore says "private to that module"; d2v can rename or change its parameters without grepping the studio, and the studio's preview then breaks at the first request, not at import. The call also builds a fake project dict (`{"kind": ...}`) to satisfy the private signature.
- Fix: inside studio/server keep the call in this one function (it is) and add a comment naming the dependency; the real fix is a public `find_avatar_look` in src/services/studio_project_service.py (callers there: lines 249, 269, 289), which is outside this scope, so record it for the round that covers src/.

## U1-F18 — `read_progress` is re-run over the whole log after every printed line
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/full_video_service.py:316-323
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: rubric / "Quadratic scan over a growing collection"
- Evidence: `progress = read_progress(line_list=line_list, face_total=face_total, scene_total=scene_total)`
- Cause: `read_progress` walks every line printed so far and runs five regex matches per line; calling it for each new line makes a build of N lines cost N squared matches, with `JOB_LOCK` taken each time. A multi-hour build that prints per-frame or per-sentence lines makes the reader thread the slowest part of the job.
- Fix: make the progress state a small object (`phase, done, total, message, face_done, face_machine, is_assembling`) updated by `read_progress(state, line)` for one line; keep `line_list` only for `find_failure_reason` (or keep the last 200 lines).

## U1-F19 — `_send_video` reads the whole requested range into memory
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:552-563
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: rubric / "Resource not released on failure"; generic-project.md / "Consistency with neighbours" (it is the only video path)
- Evidence: `payload = handle.read(end - start + 1)`
- Cause: a request without `Range` (a download, a curl, `GET .../file` before the browser seeks) reads the entire MP4 into the handler thread's memory; full videos are hundreds of MB, and several viewers on a phone multiply it. A viewer that closes the connection mid-send raises `BrokenPipeError` at `self.wfile.write`, which is uncaught (U1-F2).
- Fix: after sending headers, stream with `shutil.copyfileobj` in 1 MB chunks from `handle` limited to `end - start + 1` bytes, and catch `(BrokenPipeError, ConnectionResetError)` around that loop.

## U1-F20 — The check cache is read and changed by several request threads with no lock
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/scene_check_service.py:59-61 and 79-82
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: rubric / "Suspected bug"
- Evidence: `CACHE.move_to_end(key)`
- Cause: `RENDER_LOCK` covers only the render. Thread A tests `key in CACHE`, thread B (a different scene) finishes and runs `popitem(last=False)` on that same key, and A's `move_to_end` raises `KeyError`, which `_handle` answers as "the page left something out" (U1-F2). Two threads can also compute the same scene at once and render twice.
- Fix: one `CACHE_LOCK` around the lookup and the store, and `CACHE.get(key)` instead of `in` then index; keep the render outside the cache lock but inside `RENDER_LOCK`.

## U1-F21 — Job state is an untyped dict with bare status and key strings repeated across both video services
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/preview_video_service.py:508-511, 527-530, 558-560; C:/Users/Khale/projects/media-vibe-studio/studio/server/full_video_service.py:311, 333, 341, 347, 395, 415, 419
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / "dict used as an untyped record"; rubric / "Magic value repeated"
- Evidence: `if running and running["status"] == "running":`
- Cause: `"running"`, `"done"`, `"failed"`, `"stopped"`, `"idle"` and the keys `"isStopRequested"`, `"startedAt"`, `"phase"`, `"done"`, `"total"`, `"message"` are spelled out about 20 times; a typo (`"stoped"`) silently makes a job that never ends from the page's view, and `PHASE_*` constants exist only for phases. The key `"done"` also names two things (a count, and a status value).
- Fix: constants `STATUS_RUNNING`, `STATUS_DONE`, `STATUS_FAILED`, `STATUS_STOPPED`, `STATUS_IDLE` in the shared job module from U1-F5, and one `JobState` dataclass (or `TypedDict`) with `to_dict()` for the page; keep the page's JSON keys unchanged.

## U1-F22 — Module-level containers and a handler attribute are named for what they hold, not their type
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/studio_server.py:135 (`catalogue: dict`); project_store.py:23 (`KIND_SETTINGS`); maker_service.py:42 and 47 (`LANGUAGE_NAMES`, `MEDIA_TYPES`); export_service.py:29 (`AVATAR_WORDS`); preview_video_service.py:76 (`SPEAKER_KINDS`); scene_check_service.py:34 (`CACHE`); transcription_service.py:34 (`_model_cache`); scene_template_service.py (`_read_all` returns `template_list`, fine) (all under C:/Users/Khale/projects/media-vibe-studio/studio/server/)
- Chain or concern: None.
- Severity: low
- Category: naming
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Name data for what it holds" ("A container ends with its type")
- Evidence: `LANGUAGE_NAMES = {"en": "English", "de": "German", "tr": "Turkish"}   # the languages d2v has voices for`
- Cause: the same file has `STATIC_ROOT_DICT`, `JOB_DICT`, `MACHINE_NAME_DICT`, so a reader meets both styles and cannot tell from a name whether `KIND_SETTINGS["short"]` is a mapping or a record.
- Fix: rename to `catalogue_dict`, `KIND_SETTINGS_DICT`, `LANGUAGE_NAME_DICT`, `MEDIA_TYPE_DICT`, `AVATAR_WORD_DICT`, `SPEAKER_KIND_DICT`, `CHECK_CACHE_DICT`, `_model_dict`. `KIND_SETTINGS` is used in studio_server.py:439, 457, 656, project_store.py and `tests`; `MEDIA_TYPES` in studio_server.py:415 and tests; `LANGUAGE_NAMES` only in maker_service. Do the renames with replace-all and search the old spelling in strings and tests (programming.md "Complete global renames").

## U1-F23 — The banned word `answer` names a model's reply
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/maker_service.py:178 (`answer_text`), 246-252, 308-315 (`parse_plan(answer_text=...)`), 397-403
- Chain or concern: None.
- Severity: low
- Category: naming
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Banned words" (row: `answer` ... for a model's input or output)
- Evidence: `answer = _post_json(url=f"{settings.language_url}/chat/completions", body=body, api_key=settings.language_key,`
- Cause: the table bans the word for a model's output; the file uses it for the host's JSON reply and for the parameter that carries the model's text.
- Fix: rename `answer` to `reply` (host reply) and the parameter `answer_text` to `reply_text` in `parse_sentences` (line 178), `parse_plan` (308) and `_find_json_object` (259). Other places to change: studio/tests/test_draft_for_me.py:52 calls `maker_service.parse_plan(answer_text=answer, ...)`; studio/tests/test_maker.py calls `parse_sentences` positionally (no change). Search `answer_text=` once more after the edit.

## U1-F24 — Call-site style: callbacks are called positionally, and loops or choices sit inside argument lists
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/preview_video_service.py:240, 414, 439, 451, 460, 476 (`speak(...)`, `report(...)`); studio_server.py:258 (comprehension in a call), 576 (conditional in a call); maker_service.py:240-243 (`plural="" if ... else "s"`, `tool_use=f"..." if tool_use else ""` inside `.format(...)`)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Pass every argument by name, one per line when the call wraps" and "Build a loop or a choice on the line above the call"
- Evidence: `report("draw", done_count, total, f"Drew scene {done_count} of {total}")`
- Cause: `report(phase, done, total, message)` has four values of two types in a row; at the call a reader cannot see which number is `done` and which `total`; and `scene_title_list=[str(title) for title in request.get("sceneTitles") or []]` makes the reader parse a comprehension inside a ten-argument call.
- Fix: call `report(phase="draw", done=done_count, total=total, message=...)`, and the same for `speak` (type it as `Callable[[str, str, str], tuple[np.ndarray, int]]` and name its arguments `text`, `mood`, `speaker`); build `scene_title_list`, the `Location` header and the two `.format` values on the line above.

## U1-F25 — Two different ffprobe duration readers, one of them with no timeout and a silent 0.0
- Where: C:/Users/Khale/projects/media-vibe-studio/studio/server/full_video_service.py:353-361; C:/Users/Khale/projects/media-vibe-studio/studio/server/sample_store.py:53-57
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: rubric / "Two ways to do one thing"; programming.md / "Catch only the error you expect, and let every other error rise" ("never continue with a fallback value without a message")
- Evidence: `shown = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],`
- Cause: `measure_seconds` has no `stdin=DEVNULL` and no timeout (the neighbouring code in sample_store documents why FFmpeg needs `-nostdin`), and returns `0.0` on any parse failure, so an unreadable video shows "0 seconds" and `workPerVideoSecond` falls to 0.0 with no message. `sample_store` has its own stricter probe.
- Fix: one `measure_seconds(video)` in a shared media module taking the sample_store form (`stdin=subprocess.DEVNULL`, `timeout=...`) and raising `StudioRequestError` naming the video when the output is empty; both callers use it.
