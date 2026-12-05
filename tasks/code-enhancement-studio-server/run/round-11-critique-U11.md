Read: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, critic-rubric.md, stacks/python.md, stacks/generic-project.md, C:/Users/Khale/.claude/CLAUDE.md, C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md, src/services/presenter_wire_service.py, speech_wire_service.py, voice_line_check_service.py, word_recording_service.py, recording_trim_service.py, transcription_wire_service.py, studio_project_service.py, stepwise_project_service.py (all under C:/Users/Khale/projects/media-vibe-studio/src/services/); for context only: src/services/model_endpoint_client.py, src/utils/json_store_utils.py, src/cli/build_command.py, src/models/voice_line_check_result.py

Note on the round 4 item: `presenter_wire_service._write_clip` already writes `<clip>.part` and then replaces, so the "clip written in place" pattern is NOT present here (see U11-F9 for the smaller leftover). The in-place pattern is present in `recording_trim_service.py` (U11-F1).

## U11-F1 — A failed or killed trim leaves a broken video that every later build keeps using
- Where: src/services/recording_trim_service.py:38 and :40-43; caller src/services/studio_project_service.py:318-320
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write a record that must survive a kill as it changes" and rubric error-handling / "Resource not released on failure"
- Evidence: `completed = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{lead:.3f}", "-i", str(source), "-an",` ... `str(target)],`
- Cause: ffmpeg writes straight into `target`, and `target.write_bytes(source.read_bytes())` also writes in place. When ffmpeg fails (non-zero exit, `TimeoutExpired` after 600 s, process killed) or the copy is interrupted, a half-written `.mp4` stays in the run's resources folder. `copy_project_media` then skips it forever because of `not (target_dir / source.name).exists()`, so the next build plays a truncated clip with no error.
- Fix: write to `target.with_name(target.name + ".part")`, and on success `replace` it onto `target`; on any exception (including `TimeoutExpired`) unlink the `.part` and re-raise. Use `shutil.copyfile` through the same `.part` route for the plain copy. No change to the signature or return value. `studio_project_service.copy_project_media` stays as is.

## U11-F2 — The "fetch a word recording or fall back to the voice" path only survives one kind of network error
- Where: src/services/word_recording_service.py:152-162, :112, :86
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: rubric error-handling / "Catching too broadly" (here the opposite: too narrow for the contract the docstring gives) and C:/Users/Khale/.agents/skills/_usecases/programming.md / "Catch only the error you expect, and let every other error rise"
- Evidence: `except urllib.error.URLError as error:`
- Cause: the docstring promises None when "Commons cannot be reached now". A timeout while `response.read()` runs (a `TimeoutError`, not wrapped in `URLError`), a `ConnectionResetError`, a non-JSON answer (`json.JSONDecodeError`), a `ValueError` from `_build_transcoded_url`, and a `CalledProcessError` / `FileNotFoundError` from ffmpeg in `_write_recording` all escape and stop the whole video for a one-word line that could have used the voice. Only a refused or unreachable connection takes the fallback.
- Fix: in `_read_url` (or in the try at line 152) also catch `TimeoutError`, `ConnectionError`, `json.JSONDecodeError` and `ValueError` (each with a one-line "why carrying on is right"); wrap `_write_recording` so a `CalledProcessError` or `OSError` falls back the same way and removes the `.partial.wav` it leaves (see U11-F8). Keep real programming errors rising.

## U11-F3 — The fal key is sent to any address the server's answer names
- Where: src/services/presenter_wire_service.py:95-98 and :104, :107; src/services/model_endpoint_client.py:26-28 (_build_url passes absolute URLs through and _send adds the key)
- Chain or concern: None.
- Severity: medium
- Category: security
- Rule: rubric security / "Untrusted input reaching a command, query or path"
- Evidence: `if not isinstance(address, str) or not address.startswith(("http://", "https://")):`
- Cause: the docstring says "The key is sent to the queue only", but `status_url` and `response_url` come from the server's reply and are fetched with `endpoint`, which carries the key (`Authorization: Key ...`). A reply naming any other host (or `http://`) receives the key. Only the final video URL is fetched without the key.
- Fix: in `_read_fal_address` require the address to start with the endpoint's own scheme and host (compare with `urllib.parse.urlsplit(endpoint.base_url)`), and refuse otherwise with the same `ModelEndpointError`. Keep the video download keyless. No other file changes.

## U11-F4 — Checking one spoken line rebuilds the language's whole pronunciation word list every time
- Where: src/services/voice_line_check_service.py:28-35 (called from :90 in `find_tolerated_words`, called at :135 per line); also :114 `find_endpoints` per line
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: rubric performance / "Repeated work in a loop"
- Evidence: `listed_word_set = _find_listed_word_set(language=language)`
- Cause: `check_voice_line` runs once per spoken line of a video, and each run calls `pronunciation_service.find_respellings(language)` and tokenises every listed word again, though the result depends on `language` only. The same holds for `model_endpoint_client.find_endpoints(kind=...)`, re-read from settings on every line, even though `run_state` already carries a per-pass memory.
- Fix: cache the listed word set per language (a module-level dict keyed by language is hidden state; better, put `listed_word_set` and the endpoint on `VoiceCheckRunState` or build them once in the caller and pass them in). Keep the public `find_tolerated_words` signature working, since tests use it (tests/cases/test_voice_line_check.py).

## U11-F5 — A recording that is not valid JSON, has no `title`, or has a non-object scene fails with a raw KeyError or AttributeError, not a named refusal
- Where: src/services/studio_project_service.py:49-54 (`read_project`), :66-78 (`_check_scenes`), :57-63 and :268 (`scene["title"]`), :131 (`project["name"]`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Validate files separately from consuming them"
- Evidence: `label = f"scene {position} ({scene.get('title') or scene.get('id')})"`
- Cause: `_check_scenes` is tolerant (`.get`) and names the scene, so it looks like a validator, but it does not check `title`, `template` presence beyond the name list, or that `scene`/`animation` are dicts. A project whose scene lacks `title` passes `check_project` and `read_project` and then dies in `_build_slug(position, scene["title"])` or `_build_outline` with `KeyError: 'title'`; a project without `name` dies at `project["name"]` in `write_run_folder`; `scene` being a string raises `AttributeError` at `.get`. `cmd_build` and `cmd_run` catch only `BadTarget`, so the user sees a traceback.
- Fix: in `read_project`/`_check_scenes` check that every scene and animation is a dict, that `project["name"]` and every `scene["title"]` are non-empty strings, and raise `BadTarget` naming the scene. Callers stay as they are.

## U11-F6 — A failed black-start trim crashes the build with an unhandled RuntimeError or TimeoutExpired
- Where: src/services/recording_trim_service.py:22-26, :40-45; caller src/services/studio_project_service.py:320; src/cli/build_command.py:166-171 (only `BadTarget` is caught)
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: rubric along-a-chain / "An error handled at the wrong hop"
- Evidence: `raise RuntimeError(f"cutting the black start off {source.name} failed: {completed.stderr.strip()[-400:]}")`
- Cause: the detection run also ignores its own failure: `find_black_lead_seconds` never reads `completed.returncode`, so an ffmpeg that cannot open the file prints no `black_start` and the answer is 0.0, "lit first frame", and the file is copied untrimmed. The trim step then raises `RuntimeError`, and `subprocess.run(timeout=...)` can raise `TimeoutExpired`; `FileNotFoundError` when ffmpeg is missing. `cmd_build` handles only `BadTarget`, so the owner gets a traceback in the middle of a build and a half-copied resources folder (see U11-F1).
- Fix: in this file, raise the program's own refusal type (`BadTarget` from `models/run_errors`) naming the recording, for a non-zero detect exit, for a failed or timed-out trim and for a missing ffmpeg, instead of `RuntimeError`. No change needed in the caller.

## U11-F7 — A recording that gets trimmed loses its audio, and an untrimmed copy keeps it
- Where: src/services/recording_trim_service.py:38 and :40-41
- Chain or concern: None.
- Severity: medium
- Category: consistency
- Rule: rubric consistency / "Two ways to do one thing"
- Evidence: `"-i", str(source), "-an",`
- Cause: the same input returns a silent clip when it has a black start of 0.2 s or more and a clip with sound when it does not. The module docstring says only that "the black seconds" are cut. A scene that plays the recording's own sound changes behaviour with how long the browser took to draw its first frame.
- Fix: decide once. If recordings never carry sound that a scene uses, add `-an` to nothing and strip audio in the plain-copy branch too (or document it in the docstring and the function's one-line contract); if they may, drop `-an` and add `-c:a aac`. State the choice in the docstring.

## U11-F8 — Windows device names make the word cache impossible, and the credit file can be lost
- Where: src/services/word_recording_service.py:144-147 (file names), :104-113 (`.partial.wav` left behind), :116-122 (`_record_credit`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md (project runs on Windows per the environment) and rubric error-handling / "Resource not released on failure"
- Evidence: `target = folder / f"{word.lower()}.wav"`
- Cause: three problems in one write path. (1) A line that is one word "con", "aux", "prn" or "nul" (all real words in French and Spanish, which the language table includes) is stored as `con.wav`; Windows treats these names as devices, so `write_bytes`/`replace` fails or writes nowhere, and the error is not one of those caught. (2) `_record_credit` reads `credits.json`, changes it and writes it in place: a corrupt or half-written file raises `JSONDecodeError` after the `.wav` is already in place, so the next call sees `target.is_file()` and returns the recording with no credit recorded, which the free licence requires. (3) When ffmpeg fails, `check=True` raises and leaves `<word>.partial.wav`.
- Fix: build the file name with a prefix that is never a device name (for example `w-<word>.wav`, or `<word>_.wav`) and the same for `.missing`; write `credits.json` through `json_store_utils.write_json` (atomic) and treat a corrupt file as an error naming it; write the credit before the final `replace`, or unlink the `.partial.wav` in a `finally`. Existing cached files need a one-off rename or a read of both names.

## U11-F9 — The presenter clip's `.part` file stays behind after a failed write, and the whole clip is held in memory
- Where: src/services/presenter_wire_service.py:42-46, :36-39
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: rubric error-handling / "Resource not released on failure"
- Evidence: `part_path.write_bytes(content)`
- Cause: this file already avoids the in-place write that round 4 found in `presenter_service.py`, but if `write_bytes` or `replace` raises (disk full, antivirus lock on Windows), `<clip>.mp4.part` is left in the folder. Face and audio files are read whole into memory and then base64-encoded again for the fal style.
- Fix: wrap the write and replace in `try/except OSError:` that unlinks `part_path` (ignoring a missing file) and re-raises. Leave the memory handling alone unless clips grow large.

## U11-F10 — `speed` accepts zero, negative and NaN values that the server then divides by
- Where: src/services/speech_wire_service.py:37-46 and :77
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Reject legal values that make loops stop advancing"
- Evidence: `if isinstance(value, bool) or not isinstance(value, (int, float)):`
- Cause: `json.loads` accepts `NaN` and `Infinity`, and `speed: 0` or `-1` is a number. All pass `_read_number_field` as valid, then reach the engine that computes a duration or a stretch factor from speed. The same reader serves `exaggeration` and `cfg_weight`, where NaN is also meaningless.
- Fix: in `_read_number_field` refuse a non-finite value with `math.isfinite`, and in `read_speech_request_body` refuse `speed <= 0` by name. Keep the optional fields' `None` behaviour.

## U11-F11 — Two writers repeat the same preparation block
- Where: src/services/studio_project_service.py:267-272 and :286-291
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: rubric duplication / "Logic duplicated in places that must change together"
- Evidence: `avatar_look_dict = {slug: _build_avatar_look(project, scene) for slug, scene in zip(slug_list, project["scenes"])}`
- Cause: `write_followed_files` and `write_run_folder` each build `slug_list`, `avatar_look_dict` and `face_list` with identical lines; a change to how a slug or a face is derived must be made twice, and the two already differ in which check runs first (`check_project` against `_check_scenes`, with `cmd_build` adding the tall-frame check itself).
- Fix: extract `_build_scene_plan(project) -> (slug_list, avatar_look_dict, face_list)` and call it from both. Behaviour unchanged.

## U11-F12 — A flag argument, positional calls and definitions out of order
- Where: src/services/studio_project_service.py:120-122 (`is_followed=False`), :230 (`_build_outline(project, slug_list, is_followed)`), :135 (`SPEAKER_KINDS` between functions), :154-157 (`_read_speaker` defined after `_build_script`, which uses it), :142-145 (misaligned continuation lines)
- Chain or concern: None.
- Severity: low
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Put public entry functions after private helpers" and "Pass every argument by name, one per line when the call wraps"
- Evidence: `def _build_outline(project: dict,` ... `is_followed: bool = False) -> dict:`
- Cause: `_build_outline` switches its role rule on a bare boolean (two functions in one); `_choose_followed_role` and `_choose_role` already exist, so the caller could pass the chooser. Most calls pass two or three arguments by position (`_build_avatar_look(project, scene)`, `_build_slug(position, scene["title"])`, `json_store_utils.write_json(path, ...)`), and a constant sits mid-file.
- Fix: move `SPEAKER_KINDS` next to the other constants and `_read_speaker` above `_build_script`; pass `role_for` as a named parameter or split the outline into a followed and a planned builder; name the arguments; fix the indentation at lines 142-145.

## U11-F13 — Media copy skips a file whose name exists, so a replaced picture or recording is never refreshed
- Where: src/services/studio_project_service.py:317-323
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Resume from records written by the path that ran" ("Tie reusable files to their input hash")
- Evidence: `if source.is_file() and not (target_dir / source.name).exists():`
- Cause: the run folder is reused by name (`output_file.with_suffix("")`). If the owner edits a picture in the project's `media` folder and builds again, the old copy stays and the video shows the old picture; only the first build's copy counts, and `copied` reports 0 as if nothing was to do.
- Fix: copy when the target is missing or its size or modification time differs from the source's (`stat().st_size`, `st_mtime_ns`); with the atomic trim of U11-F1 this is safe to repeat.

## U11-F14 — Progress state is changed in place and also returned
- Where: src/services/stepwise_project_service.py:81-95 (`mark_changed`), :98-105 (`set_scene_list`)
- Chain or concern: None.
- Severity: low
- Category: interface
- Rule: rubric interface / "Argument mutated unexpectedly"
- Evidence: `project["steps"][step] = DRAFT`
- Cause: both functions are described as "give me the project with ..." and return it, which reads as a new value, but they change the dict the caller passed. A caller that keeps the old dict for comparison (for example the `draftedHashes` check) sees it changed too. `STEP_ORDER.index(step)` raises a bare `ValueError` for a name not in the order, and `project["steps"][later]` a `KeyError` for a project written before a step existed.
- Fix: say "Change the project in place" in the docstrings and return `None`, or copy first (`copy.deepcopy`); then check `step in STEP_ORDER` and use `project["steps"].get(later, TODO)`. Both callers are in src/cli/step_command.py and tests/cases/test_stepwise_project.py and would need the return value change.

## U11-F15 — `read_project` hands back whatever JSON the file holds
- Where: src/services/stepwise_project_service.py:59-62
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Validate files separately from consuming them"
- Evidence: `return json_store_utils.read_json(folder / request_sections.PROJECT_FILE)`
- Cause: a `project.json` that is a list, or lacks `steps`, `scenes` or `current`, is returned as is and fails later in `find_next_step` with `KeyError: 'steps'` far from the cause; the file is the one a hand-edit can break. The module doc says a session "that has never seen the project goes on where it stopped".
- Fix: check it is a dict with `steps` (all of `STEP_ORDER`), `scenes` and `current`, and raise one error naming the file and the missing key. The caller `src/cli/step_command.py` would then need to turn that error into a message, if it does not already.

## U11-F16 — A recording of a kind the table does not list is sent with no usable name or type
- Where: src/services/transcription_wire_service.py:14-26
- Chain or concern: None.
- Severity: low
- Category: structure
- Rule: rubric structure / "Primitive obsession" and C:/Users/Khale/.agents/skills/_usecases/programming.md / "Name every part of a multi-value return"
- Evidence: `FORMAT_LIST = ((b"\x1a\x45\xdf\xa3", 0, "webm", "audio/webm"), (b"ftyp", 4, "mp4", "audio/mp4"),`
- Cause: a four-field tuple is read by position (`start, offset, extension, media_type`), and an MP3 (`ID3` or `0xFF 0xFB`) or FLAC (`fLaC`) recording falls to `recording` with `application/octet-stream`, which the docstring says "a provider may" reject. The module comment says it is "what a recording starts with" but nothing says which kinds the program can produce, so the next maintainer cannot tell if MP3 matters.
- Fix: make the entry a small frozen dataclass (`start`, `offset`, `extension`, `media_type`) and either add `ID3`/`fLaC` or write in the docstring which formats the program records (webm, mp4, ogg, wav).

## U11-F17 — A summary line, a failure note and a read all assume the record is complete
- Where: src/services/voice_line_check_service.py:122-124 (read of the audio file), :167-168, :185
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: rubric error-handling / "Error without the context to act on it"
- Evidence: `return f"voice-line check did not run ({len(not_run_list)} line(s) not checked): {not_run_list[0]['detail']}"`
- Cause: `audio_path.read_bytes()` sits inside the `try` that handles only `ModelEndpointError`, so a missing or locked WAV raises a bare `OSError` out of the check instead of the "not_run, with a reason" that the module doc promises for a check that cannot be made. `build_summary_line` takes `not_run_list[0]` when there are no passed and no failed records; a timing file holding a state other than the three (an older or hand-edited file) leaves `not_run_list` empty and raises `IndexError`. `find_failed_lines` indexes `animation['index']` and `record['attempts']` with no default.
- Fix: read the bytes before the `try`, catch `OSError` and return `_build_not_run_result(detail=f"cannot read {audio_path}: {error}")`; in `build_summary_line` guard with `not_run_list[0]['detail'] if not_run_list else "unknown state"`. Callers (narration_service, studio/server/preview_video_service.py) need no change.

## U11-F18 — Hidden module state and a `print` in a service
- Where: src/services/word_recording_service.py:50-60 (`_url_reader`, `set_url_reader`), :161 (`print`); src/services/presenter_wire_service.py:33 (`wait_seconds = time.sleep`)
- Chain or concern: None.
- Severity: low
- Category: testability
- Rule: rubric coupling / "Hidden module or global state" and stacks/python.md / "print used for diagnostics in library code"
- Evidence: `print(f"note: no recording of {speaker} saying {word!r} now ({error}); the voice says it")`
- Cause: a module-level function pointer is swapped by tests through `global`, so a test that forgets to restore it changes every later test and every download; the same pattern (`wait_seconds`) lives in `presenter_wire_service`. The `print` bypasses the logger the CLI configures (`args.logger`).
- Fix: take `url_reader` as a defaulted parameter of `find_word_recording` and `_find_commons_file` (callers `narration_service`-side code and tests/cases/test_word_recordings.py would change), or keep the setter and have tests restore it in a fixture; replace `print` with `logging.getLogger(__name__).warning(...)`.

No other findings; the files not mentioned above (speech_wire_service, transcription_wire_service apart from F16) are otherwise small and consistent.
