Read: C:/Users/Khale/projects/media-vibe-studio/model_server/__init__.py, device_service.py, endpoint_replies.py, host_device.py, host_handles.py, http_server.py, multipart_form.py, nano_voice_server.py, route_reply.py, route_request.py, video_job_registry.py, scripts/audit_feedback.py, scripts/youtube_description.py, scripts/youtube_upload.py (all under C:/Users/Khale/projects/media-vibe-studio/); critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, owner files programming.md and programming/python.md

## U8-F1 — A clip is deleted before the reply that carries it is sent, and two fetches can race
- Where: model_server/video_job_registry.py:87-96; model_server/endpoint_replies.py:209-214
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug" and "Resource not released on failure"
- Evidence: `content = job.clip_path.read_bytes()` then `job.work_dir.cleanup()` in `take_clip`
- Cause: `take_clip` reads the clip, deletes the folder and drops the job at once, and only afterwards does `http_server._answer` write the body. When the client drops mid-download, the clip is gone for good and a retry gets 404. Two requests for `/content` that both pass the `COMPLETED` check in `build_video_reply` race: the second `read_bytes()` raises FileNotFoundError and the caller gets a 500. When `read_bytes()` itself raises, the folder is never cleaned.
- Fix: in `take_clip` read the bytes inside a `try`/`finally` so the folder is always released, and take the job out of `_job_dict` under `_dict_lock` first (`pop` returns None for the loser, which then answers 404). To keep a clip across a dropped download, free it only after the write succeeds (a `release_clip` call from `http_server` after `wfile.write`), or free it on a later sweep. Other place to change: model_server/http_server.py `_answer`.

## U8-F2 — `GET /v1/videos/{id}?wait=1` waits for ever
- Where: model_server/endpoint_replies.py:217-218
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; C:/Users/Khale/.claude/CLAUDE.md / "Nothing a person waits for sleeps" (a wait has a hard failure limit)
- Evidence: `job.is_over.wait()`
- Cause: `Event.wait()` has no timeout. When `make_clip` hangs, or the job is queued behind a long speech request holding `model_lock`, every `wait=1` request keeps its server thread and its socket until the client gives up, and a client that never gives up keeps it for ever.
- Fix: `job.is_over.wait(timeout=WAIT_LIMIT_SECONDS)` with one named constant in `endpoint_replies.py`, then answer the job as it stands (`in_progress`) so the caller asks again. Name the constant beside `VIDEOS_PREFIX`.

## U8-F3 — A bad `Content-Length` crashes or hangs the request thread, and a cut-off body is passed on as whole
- Where: model_server/http_server.py:55-57; model_server/nano_voice_server.py:105
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Reject legal values that make loops stop advancing"
- Evidence: `length = int(self.headers.get("Content-Length") or 0)`
- Cause: `Content-Length: abc` raises ValueError outside the `try`, so the handler dies with a trace and no reply. `Content-Length: -1` makes `rfile.read(-1)` read until the client closes, which holds the thread. A huge value allocates that much memory. A client that sends fewer bytes than it announced gets a short body handed to the route as if complete. No socket timeout is set on the handler, so a silent client holds its thread for ever. `nano_voice_server.py` has the same `int(...)` line.
- Fix: in `_answer` parse the header in a small `_read_body_length` helper that answers 400 for a non-number or a negative value and 413 above a named limit; set `timeout = 60` on `ModelRequestHandler`; refuse (400) when `len(body) != length`. Do the same in `nano_voice_server.py` `do_POST`.

## U8-F4 — `read_description` takes a mistyped `.txt` path as the description text itself
- Where: scripts/youtube_upload.py:54-57
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse guesses"
- Evidence: `return path.read_text(encoding="utf-8") if path.suffix == ".txt" and path.exists() else text`
- Cause: `upload ... "temp/youtube/descripton.txt"` (a typo, or a file not made yet) finds no file and sends the string `temp/youtube/descripton.txt` as the video's description to the owner's public channel. The program guesses what the argument meant from its spelling.
- Fix: when `path.suffix == ".txt"` and the file does not exist, raise `FileNotFoundError(f"description file {path} does not exist")`; read the file otherwise. Keep a literal text for every argument that does not end in `.txt`.

## U8-F5 — Any unknown command in `youtube_upload.py` starts an upload; no command gives an IndexError
- Where: scripts/youtube_upload.py:89-97
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse guesses"
- Evidence: `upload(Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "private")`
- Cause: the `else` branch ignores `sys.argv[1]`, so `youtube_upload.py uplaod video.mp4 "title" text` (a typo) or `login2 ...` uploads a video. `privacy` is not checked either: `pubic` reaches the API as a late 400 after the file is chosen, and `public` is reachable by a slip. `youtube_upload.py` with no argument raises IndexError.
- Fix: `elif sys.argv[1] == "upload"` for the upload and a final `else` that prints the usage and exits 2 (or move the dispatch to `argparse` with sub-commands); check `privacy in ("public", "unlisted", "private")` and that the video file exists before building the service.

## U8-F6 — The tag set falls back silently to the first video's tags
- Where: scripts/youtube_upload.py:27-30
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse a guess dressed as a default"; rubric / "Hidden module or global state"
- Evidence: `TAGS = {"two": TWO_TAGS, "speed": SPEED_TAGS}.get(os.environ.get("YT_TAGS", ""), OLD_TAGS)`
- Cause: an unset or mistyped `YT_TAGS` (`speeed`, `Two`) gives `OLD_TAGS`, the tags of the benchmarking video, with no message, so another video goes up with the wrong search words. The result is fixed at import time from an environment variable, and `OLD_TAGS` names a set by its age while `TAGS` in `youtube_description.py` names it nothing.
- Fix: choose the tags in a function `find_tags(tag_set_name)` that raises for a name not in the table (an empty name keeps the default), call it from `main`, and name the default after its video (`BENCHMARK_TAGS`). Better, make the tag set an argument of `upload` and `update`. Other place: `youtube_description.py` `TAGS`.

## U8-F7 — YouTube calls have no timeout and the upload has no retry
- Where: scripts/youtube_upload.py:61, 71, 78, 83
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/CLAUDE.md / "Nothing a person waits for sleeps" (hard failure limit); rubric / "Error without the context to act on it"
- Evidence: `status, response = request.next_chunk()`
- Cause: `build(..., credentials=...)` makes an http client without a timeout, so a stalled connection waits for ever, and `next_chunk()` without `num_retries` ends a multi-gigabyte resumable upload on the first 5xx or reset, losing the progress. `update` also does `["items"][0]` on the list reply: a wrong video id gives a bare IndexError with no id in it. `flow.run_local_server(port=0, ...)` in `login` waits for the browser with no limit.
- Fix: `request.next_chunk(num_retries=5)`; build the service with an `AuthorizedHttp` over `httplib2.Http(timeout=...)`; in `update` raise `ValueError(f"no video {video_id!r} on this channel")` for an empty `items`; pass `timeout_seconds` to `run_local_server`.

## U8-F8 — Speech 400 and a model's own errors are mixed up, and the 500 leaves no trace, in the Nano server
- Where: model_server/nano_voice_server.py:104-119
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Catch only the error you expect, and let every other error rise"; rubric / "Catching too broadly"
- Evidence: `except ValueError as refused:`
- Cause: the `try` covers the request checks and `voice.speak(...)`, so a ValueError raised inside the model is sent as 400 "your request is wrong" (the caller does not retry, the server's fault is hidden). A JSON body that is a list or a number makes `body.get(...)` raise AttributeError, which the second handler sends as 500 where 400 is right. The `except Exception` branch answers 500 but prints no trace, unlike `http_server.py`, which logs `traceback.format_exc()`, so the failure cannot be found afterwards.
- Fix: split the `try`: parse and check the body (reject a non-dict with a ValueError) in one block that answers 400, call `voice.speak` in another where only the unexpected case answers 500; print `traceback.format_exc()` in the 500 branch.

## U8-F9 — `zip` cuts the chapter list silently when the timing is shorter than the scenes
- Where: scripts/youtube_description.py:79, 149, 208, 244, 255
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse guesses"
- Evidence: `for scene, item in zip(project["scenes"], timing):`
- Cause: a project with 20 scenes and a `03_timing.json` of 18 (a render stopped early, or a project edited after the render) gives 18 chapters and a description that looks complete; the chapters of the missing scenes never reach the video page.
- Fix: `zip(..., strict=True)` in all five places (or one shared loop, see U8-F11), so a mismatch raises ValueError naming both counts.

## U8-F10 — Some output folders are never made, so two of the five description commands fail on a fresh checkout
- Where: scripts/youtube_description.py:267-269, 274-275
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `out.write_text(build_speed(project, durations), encoding="utf-8")`
- Cause: the `speed` and `two-short` branches write to `temp/youtube/...` without `out.parent.mkdir(parents=True, exist_ok=True)`, which the `two`, `short` and default branches do. On a machine where `temp/youtube/` does not exist yet they stop with FileNotFoundError. In the `speed` branch a custom `<out.txt>` in another folder fails the same way.
- Fix: one `write_description(out, text)` helper that makes the parent folder, writes and prints; call it from every branch (see U8-F11).

## U8-F11 — Five near copies of one chapter builder, and a module-level `if` ladder with a copied body
- Where: scripts/youtube_description.py:75-91, 144-155, 204-219, 241-249, 252-260, 263-303
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together" and "Type switch repeated in several places"
- Evidence: `return TWO_HEAD.format(optional=optional) + "\n".join(lines) + "\n\n" + FIXED_FILE.read_text(encoding="utf-8")`
- Cause: `build` and `build_two` differ only in the name table, the head text and a `.replace` of model names; `build_short` and `build_two_short` differ only in the head and the link text. The clock and `stamp` loop is copied five times, the `FIXED_FILE.read_text` three, the project and timing loading five times in the `__main__` ladder, with two names of the same job in the shapes `timing` (list of dicts) and `durations` (list of floats). A fix to chapter timing (U8-F9, hour stamps in U8-F13) has to be made five times. The `__main__` block is code at module level with no `main()`, and `sys.argv[1] == "speed"` is also how a project path named `short` would be misread.
- Fix: one `build_chapter_lines(scene_list, duration_list, name_of_scene)` that returns the lines and the `optional` stamp; each video gets a small `VideoDescription` record (title, head, names table, tags) in a dict keyed by the command name; one `main()` that reads the command, loads the project and timing once, and writes through one helper. Other places: `youtube_upload.py` imports `TAGS`, `TWO_TAGS`, `SPEED_TAGS` from here and would read the record instead.

## U8-F12 — The facts of each video are written inside the script
- Where: scripts/youtube_description.py:14-66, 99-141, 161-238
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md / "Configuration mixed into logic"
- Evidence: `- Working time: Claude Haiku 5.5 19 minutes, Qwen 3.8 Flash Next 4 hours 21 minutes`
- Cause: results, hardware numbers, scene titles, channel URLs (`watch?v=mCeX2qStwI8`, `watch?v=NmYadnx7xqo`) and credits are code constants of about 200 of the 303 lines. A number is repeated in several heads (`16 of its 17`, `4 hours 21 minutes` appear in `HEAD`, `SHORT_HEAD`, `TWO_HEAD`, `TWO_SHORT_HEAD`) and a result that changes has to be edited by hand in each. `SPEED_CREDITS` repeats the credits of `fixed-description.txt`, which `FIXED_FILE` already holds, so two credit texts can drift.
- Fix: move each video's text into files beside `agent-context/youtube/fixed-description.txt` (one head file per video) and read them; use `fixed-description.txt` for the speed video's credits too. Behaviour stays the same while the generated text is unchanged.

## U8-F13 — Chapter stamps above one hour are written as `75:03`
- Where: scripts/youtube_description.py:71-72
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `return f"{int(seconds // 60)}:{int(seconds % 60):02d}"`
- Cause: a video that runs past 60 minutes (the long benchmark videos may) gets minutes above 59, a form YouTube does not read as a chapter; the whole chapter list is then dropped by YouTube without a message. Also `build`'s unknown title without `": "` gives `Walkthrough, Title: ` with an empty part.
- Fix: write `h:mm:ss` when `seconds >= 3600`; keep `m:ss` below. In the walkthrough fallback, use the title alone when `part` is empty.

## U8-F14 — The audit stops with a traceback on the first missing key and the rest of its PASS/FAIL lines are lost
- Where: scripts/audit_feedback.py:360-373, 383-409
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Error without the context to act on it"
- Evidence: `record = json.loads(runs[-1].read_text(encoding="utf-8"))`
- Cause: a check reads `scene["title"]`, `scene["template"]`, `scene["data"]`, `record["items"]` and `timing["scenes"]` by key. One scene without `data`, a run folder with no `03_timing.json` (`check_f80` then raises FileNotFoundError, though its own branch above returns a FAIL-like text for a missing folder) or an old `run.json` aborts `main`, so the owner sees a trace and none of the remaining items, and the exit code 1 reads the same as "an item failed". `main` also does `sys.argv[1]` with no usage line.
- Fix: in `main` run each check in `try`/`except (KeyError, FileNotFoundError, json.JSONDecodeError) as broken` and print `FAIL  <id>  could not check: <broken!r>` so the loop goes on; print a usage line when there is no argument. In `check_f80`, return `False, "no 03_timing.json in the run folder"` when the file is missing.

## U8-F15 — Printing a scene text can crash the audit on a Windows console
- Where: scripts/audit_feedback.py:402, 292-295
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `print(f"{'PASS' if ok else 'FAIL'}  {item_id}  {reason}")`
- Cause: reasons quote scene titles, sentences and icons (`check_f115` compares emoji and lists the titles of blocks). With a redirected stdout on Windows Python writes in cp1252 unless UTF-8 mode is on, and a title with a character cp1252 lacks raises UnicodeEncodeError in the middle of the report.
- Fix: at the top of `main`, `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`.

## U8-F16 — Presenter model name has two sources and the model list can show an empty id
- Where: model_server/endpoint_replies.py:94, 179; model_server/host_handles.py:25-26
- Chain or concern: None.
- Severity: medium
- Category: consistency
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "One concept, several names" and "Data clump"
- Evidence: `body = {"id": job.job_id, "object": "video", "model": presenter_wire_service.PRESENTER_MODEL, "status": job.status}`
- Cause: `build_models_reply` lists the presenter as `handles.presenter_model_name`, a job reply names it `presenter_wire_service.PRESENTER_MODEL`. A host that sets another name lists one name and answers with another. In the same way `make_clip` set with `presenter_model_name=""`, `transcribe` with `transcription_model_name=""`, or `speak` with an empty `speech_engine_name_list` give a route that exists with an empty model id or one that always answers 404; the pairs are four parallel fields with no check that they go together.
- Fix: have `_build_job_reply` take the model name from the handles (pass `presenter_model_name` through `build_video_reply`) or drop the field; in `HostHandles.__post_init__` raise ValueError when a function is set and its name is empty. Other place: model_server/http_server.py `_build_route_dict` (the callers).

## U8-F17 — Video jobs that fail or are never fetched keep their files for the life of the server
- Where: model_server/video_job_registry.py:56-63, 70-80
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `job = VideoJobState(job_id=f"video_{uuid.uuid4().hex[:16]}", work_dir=TemporaryDirectory(prefix="mvs-clip-"))`
- Cause: only `take_clip` frees a job. A FAILED job, a COMPLETED job whose client never came back, and a job whose `write_bytes` raised in `start_job` (the folder exists, the job is not in the dict) leave the face, the narration and the clip on disk, and `_job_dict` grows with every one. A server that runs for days with failed requests fills the disk.
- Fix: in `start_job` wrap the writes in `try`/`except` that calls `job.work_dir.cleanup()` and re-raises; in `_run`'s `except` branch delete the face and narration, which are of no use after a failure; add a `forget_ended_jobs(older_than_seconds)` that the registry calls from `start_job`, keyed by an `ended_at` field on `VideoJobState`.

## U8-F18 — The Nano server copies the model server's reply and WAV code, with a different error shape
- Where: model_server/nano_voice_server.py:80-125; model_server/endpoint_replies.py:43-50, 101-121
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "One concern carried in two places"; C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Avoid nested functions"
- Evidence: `self._send_json(404, {"error": {"message": f"no route {self.path}"}})`
- Cause: the file builds its own `/v1/models`, `/v1/audio/speech`, 404 and 500 replies, a PCM_16 WAV writer and an HTTP handler, while `model_server` already has all of them. Its errors lack the `"type"` field `build_error_reply` always writes, so a client that reads `error.type` gets a missing key from this server only. The handler is a class nested inside `build_handler` and `do_GET` matches `/health` exactly but `/v1/models` with `rstrip("/")`, and neither ignores a query string.
- Fix: keep the Nano script standalone for its own Python (it cannot import torch-free `model_server` today only if `models.*` is missing there, so check that first) but at least write the error body as `{"error": {"message": ..., "type": ...}}` and move `Handler` to module level taking `voice` as a class attribute set by `build_handler`.

## U8-F19 — Machine paths and a user name are written into the Nano server
- Where: model_server/nano_voice_server.py:5, 28-30
- Chain or concern: None.
- Severity: low
- Category: security
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md / "Configuration mixed into logic"
- Evidence: `NANO_CODE_DIR = Path("C:/Users/Khale/tp/tts-dl/nano/MOSS-TTS-Nano-main")   # the archive that holds `infer.py``
- Cause: the default paths name one user and one machine; on another account the server stops at the import with a message about `infer`, not about the missing folder. `sys.path.insert(0, ...)` is done in `NanoVoice.__init__` and `import infer` / `import numpy` / `import soundfile` sit inside functions (the docstring explains the first, not the other two); `NanoVoice.__init__` never checks that `code_dir` and `VOICE_SAMPLES` files exist, so a missing sample is found at the first request as a 500.
- Fix: read the three defaults from environment variables or the project's settings with the current values as fallback; in `main` check `code_dir / "infer.py"` and every `VOICE_SAMPLES` file before loading the model and exit with a message naming the missing path. The `--code-dir`, `--model-dir` help texts then name the variable.

## U8-F20 — `torch` that is installed but cannot load stops the server at startup
- Where: model_server/device_service.py:15-19
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Catch only the error you expect, and let every other error rise"
- Evidence: `except ImportError:`
- Cause: on Windows a torch whose DLLs fail to load raises `OSError` (WinError 126/127), not ImportError, so `detect_device` ends the host with that trace instead of choosing the CPU; also `torch.cuda.is_available()` can raise on a broken driver. The comment says torch is absent, but the code answers "no card" only for that case.
- Fix: `except (ImportError, OSError) as torch_missing:` with a one-line stderr message saying torch could not be loaded and the CPU is used, so the cause is not hidden.
