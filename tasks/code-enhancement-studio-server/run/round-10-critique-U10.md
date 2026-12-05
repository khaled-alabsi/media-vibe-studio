Read: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py, run_resume_service.py, run_store_service.py, record_file_service.py, phase_file_service.py, run_reset_service.py, sound_effect_service.py, scene_render_service.py, screen_clip_service.py (all in src/services/), src/utils/json_store_utils.py, src/agent_client/path_sandbox.py, critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, C:/Users/Khale/.agents/skills/_usecases/programming/python.md

## U10-F1 — A live run started through Windows paths is not recognised, so a reset can delete files under it
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_reset_service.py:120-152
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `is_run = any((field.endswith("main.py") or Path(field).name == "mvs") and following == "run"`
- Cause: `list_run_processes` joins the psutil command words with single spaces and then splits on whitespace. On Windows the installed command is `mvs.exe` (`Path(field).name == "mvs"` is false for it). An interpreter under `C:\Program Files\...` splits into `C:\Program`, so `fields[1]` is `C:\Program` and `is_python` is false. In both cases `list_live_runs` returns nothing and `reset_to_phase` removes files a running run is writing. The Windows branch exists, so Windows is a supported platform.
- Fix: On Windows, build the lines from the word list instead of a joined string, or compare `Path(field).stem.casefold() == "mvs"` and test `is_python` on the joined command text up to the first `.exe` (`Path(command_words[0]).name`). Keep the line text as it is. Tests that feed `_list_process_lines` should get a `mvs.exe run --output "C:\a b\run"` case and a `C:\Program Files\Python\python.exe` case.

## U10-F2 — A render that times out writes the byte-string form of its output into render.log and reports the wrong limit for a failed screen-clip cut
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/scene_render_service.py:69-73
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `output = f"{expired.stdout or ''}\n{expired.stderr or ''}"`
- Cause: In `subprocess.run(..., text=True)` the `stdout` and `stderr` of `TimeoutExpired` are `bytes` (or None). The f-string then writes `b'...'` with escaped newlines into `render.log`, which is the one place a person looks for why a render hung. The same `except` also catches the `TimeoutExpired` raised by `screen_clip_service.cut_clip_frames` (its own 300 s limit, inside the `try`) and reports it as "the render ran past its {timeout_s} s limit" with the render's limit, which is wrong.
- Fix: Decode: `text = value.decode("utf-8", errors="replace") if isinstance(value, bytes) else (value or "")` for each stream. Move `screen_clip_service.cut_timeline_clips` out of the render's `try` into its own `try` that returns an error naming the recording cut and its own 300 s limit. Callers need no change.

## U10-F3 — A timed-out render on Windows can hang past its limit and leave the browser it started running
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/scene_render_service.py:62-68
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Resource not released on failure
- Evidence: `completed = subprocess.run(command,` with `timeout=timeout_s`
- Cause: `subprocess.run` on timeout kills only the direct child. The renderer starts a browser and other grandchildren that keep the stdout and stderr pipes open. The call then waits for the pipes to close, so the timeout does not end the call, and the orphan processes stay alive and hold memory for the next scene. The file already handles Windows (`PYTHONUTF8`), so this path runs there.
- Fix: Start the renderer in its own process group (`creationflags=subprocess.CREATE_NEW_PROCESS_GROUP` on Windows, `start_new_session=True` elsewhere) with `Popen`, and on `TimeoutExpired` kill the whole tree (`psutil.Process(pid).children(recursive=True)`, as `run_reset_service` already imports psutil) before collecting the output. The return shape stays the same.

## U10-F4 — The live-layout plan ignores the avatar position an owner set, which the normal path honours
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py:181-200 against 393-400
- Chain or concern: None.
- Severity: high
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Logic duplicated in places that must change together
- Evidence: `place = presenter_place_service.find_presenter_place(video=video, is_tall=True,` (in `_find_scene_avatars`, which never reads `settings.avatar_looks`); the other path has `look = settings.avatar_looks.get(scene["slug"])`
- Cause: Two copies decide where the presenter and each character stand. The inline copy in `assemble_video` uses `avatar_looks` ("a studio scene's avatar stands where its owner put it"). The copy in `_find_scene_avatars` does not, so the same scene is drawn in a different place when the director asks for a live layout. Any later change to placement needs edits in both.
- Fix: Add one helper, `_find_presenter_place(settings, video, slug, is_tall)`, that applies `avatar_looks` and then `find_presenter_place`, and call it from both places. If dropping `avatar_looks` in the live path was intended, say why in a comment. Behaviour of the non-live path is unchanged.

## U10-F5 — A failed ffmpeg run leaves a half-written output video and the 240 MB caption overlay behind
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py:413-415
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Resource not released on failure
- Evidence: `_run_ffmpeg([*input_options, *picture_options, *audio_options, *subtitle_options, str(output_file)])` followed by `overlay.unlink(missing_ok=True)`
- Cause: ffmpeg writes straight to `output_file`. On a non-zero exit or a `TimeoutExpired` (not handled in `_run_ffmpeg`), the partial MP4 stays at the final path and looks like a finished video to anything that checks the file exists. The `unlink` after the call is skipped by the exception, so the uncompressed overlay (the comment says 240 MB per 3 minutes) is left on disk on every failed attempt.
- Fix: Write to `output_file.with_name(output_file.stem + ".part" + output_file.suffix)` and `os.replace` it on success, and put the overlay `unlink` and the part-file `unlink` in a `try/finally`. Callers see the same final file name.

## U10-F6 — A run.json that cannot be read is treated as "no run", so a resume silently picks an older run
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_store_service.py:78-87 and 96-101
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Swallowed error
- Evidence: `except (OSError, json.JSONDecodeError):` then `return None`
- Cause: `load_latest` loops over run folders newest first and skips every folder whose `load` returned None. A newest run whose `run.json` is damaged or locked is passed over without a word, and `--resume` continues the previous run, redoing or overwriting work, with nothing in the output to say why. The message names no file.
- Fix: In `load`, return None only for a missing file; for an unreadable or invalid file raise an error naming the path and the reason (`RuntimeError(f"{path} cannot be read as a run record: {error}")`). In `load_latest`, let it rise for the newest folder, or at least log the skipped folder. Callers of `load` need to be checked for the new exception.

## U10-F7 — assert is used to validate an item status at runtime
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_store_service.py:131
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / assert used for runtime validation
- Evidence: `assert status in output_contract.ITEM_STATUSES, f"{status!r} is not an item status"`
- Cause: Under `python -O` the check disappears and a mistyped status is written to `run.json`, where `count_by_status` adds it as a new key and `list_pending_queue` treats it as not terminal, so the item is dispatched again.
- Fix: `if status not in output_contract.ITEM_STATUSES: raise ValueError(...)` with the same message. Tests that expect `AssertionError` need to expect `ValueError`.

## U10-F8 — Item slugs read from run files are used to build paths that get deleted
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_reset_service.py:70-90 and 204-206
- Chain or concern: None.
- Severity: medium
- Category: security
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Untrusted input reaching a command, query or path
- Evidence: `return sorted(calls / f"{name}.json" for name in names if (calls / f"{name}.json").is_file())`
- Cause: `record_file_service.build_record_path` takes care to jail a slug, but here a slug from the enumeration file or `run.json` (model-written, hand-editable) is joined unjailed and then `log.unlink()` runs. A slug such as `../../x` unlinks a file outside `calls/`.
- Fix: Build each path with `path_sandbox.resolve_within(calls, f"{name}.json")` and skip a name it refuses, as the record service does. Keep the sorted list.

## U10-F9 — Every effect and recording is decoded by ffmpeg with no time limit and no stderr in the error
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/sound_effect_service.py:84-87
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md / Configuration mixed into logic (timeouts) and critic-rubric.md / Error without the context to act on it
- Evidence: `str(rate), "-f", "f32le", "-"], capture_output=True, check=True)`
- Cause: `video_assembly_service` and `screen_clip_service` set a timeout on their ffmpeg calls; this one can hang the whole assembly on a damaged file. A failure raises `CalledProcessError` whose message holds only the exit status, although `capture_output=True` already holds the reason in `stderr`. `_find_effect_file` also raises a bare `StopIteration` for an unknown effect id and re-reads the index file on every call.
- Fix: Pass `timeout=` (a named constant) and catch `CalledProcessError` to raise `RuntimeError(f"decoding effect {effect_id} failed: {error.stderr.decode(errors='replace')[-400:]}")`. Give `next(...)` a default of None and raise `ValueError(f"no sound effect with id {effect_id!r}")`.

## U10-F10 — Screen-clip frames: stale pictures survive a failed clean-up and the clip dict is assumed to exist
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/screen_clip_service.py:25-26, 39 and 68-76
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / Bare or broad except that continues (the `ignore_errors=True` form of the same problem)
- Evidence: `shutil.rmtree(frames_dir, ignore_errors=True)`
- Cause: If a file in the folder is held open (common on Windows, for example by the browser from the last render), `rmtree` silently leaves it. The next cut writes over only the names it produces, and `len(frames_dir.glob("*.jpg"))` then counts old pictures, so the timeline records a frame count larger than the new cut and the page shows frames from the previous recording. `_is_clip` also checks `"clip" in item` but the code then indexes `item["clip"]["seconds"]`, which raises a `KeyError`/`TypeError` with no recording named when `clip` is not a dict.
- Fix: Remove the folder without `ignore_errors` (let a failure raise with the folder named), or count only the pictures numbered `1..N` that this call wrote. Make `_is_clip` check `isinstance(item.get("clip"), dict) and "seconds" in item["clip"]`.

## U10-F11 — Frame folder name comes from a timeline object id without any check
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/screen_clip_service.py:71
- Chain or concern: None.
- Severity: medium
- Category: security
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Untrusted input reaching a command, query or path
- Evidence: `frames_dir = scene_dir / CLIP_FRAMES_DIR / str(item["id"])`
- Cause: The timeline is compiled from model output. An id containing `..` or a separator makes `cut_clip_frames` run `shutil.rmtree` on a folder outside the scene folder.
- Fix: Reject an id that is not a plain name (`Path(str(item["id"])).name != str(item["id"])`) with an error naming the id, or use `path_sandbox.resolve_within(scene_dir, ...)` as the record service does.

## U10-F12 — The concat list breaks on a clip path that contains an apostrophe
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py:294
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `list_file.write_text("".join(f"file '{Path(clip['path']).resolve()}'\n" for clip in scene_clips), encoding="utf-8")`
- Cause: The path is put between single quotes with no escaping. A run folder or scene slug with `'` (a title such as `Don't ...` that becomes a folder name) ends the quote early and ffmpeg fails on the list with a parse error that does not name the cause.
- Fix: Escape each path for the concat demuxer: replace `'` with `'\''` before the f-string, in a small `_quote_concat_path` helper.

## U10-F13 — assemble_video is one 170-line function with three steps and nested sound work
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py:254-422
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Long function
- Evidence: `# STEP 3: put the picture, the narration when there is one, and the subtitle track in one MP4; each input's`
- Cause: Placing the clips, building the sound track (effects, pen sounds, music, voice effect, loudness) and building the picture filter are three jobs at different levels in one body, sharing a dozen locals (`input_files`, `audio_options`, `loudness_report`, `offset`). A change to the sound chain means reading the picture code to find which locals it touches.
- Fix: Extract `_place_clips(...)` returning `(narration, cues, placed, offset)`, `_build_sound_track(...)` returning `(narration_file, loudness_report)` (the block from line 308 to 358), and `_build_picture_options(...)` for lines 365-411. The report dict keys stay the same.

## U10-F14 — The pen-sound step decodes a recording nothing uses
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/sound_effect_service.py:43 and 274
- Chain or concern: None.
- Severity: low
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Unused function, parameter, variable or import (and Repeated work in a loop)
- Evidence: `recordings = {recording_id: _read_recording(recording_id=recording_id, rate=rate) for recording_id in PEN_RECORDINGS}`
- Cause: `PEN_RECORDINGS` lists two recordings but both entries of `PEN_STICKS` use `"chalkboard-writing"`. `chalk-on-chalkboard` is decoded with its own ffmpeg process and analysis on every render with pen strokes and never played.
- Fix: Build `recordings` from `{stick["recording"] for stick in PEN_STICKS}` and drop the unused tuple, or keep `PEN_RECORDINGS` derived from `PEN_STICKS`. Output is identical.

## U10-F15 — Item record for an accepted item that has no file raises a bare FileNotFoundError
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/record_file_service.py:43-57, and phase_file_service.py:53
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Error without the context to act on it
- Evidence: `return {slug: read_record(paths, slug) for slug in sorted(items)`
- Cause: When `run.json` says `written` but the record was deleted or is a corrupt JSON, the merge fails with the raw exception: the file path is there but not the slug, the phase or what to do. `read_phase_file` has the same gap for a non-empty file that is invalid JSON (it explains only the missing or empty case).
- Fix: Wrap the read in both modules and raise an error naming the slug or phase number, the path, and "re-run that item/phase" (for the record: `reset --slug`). Reuse `MissingPhaseInput` for the phase case.

## U10-F16 — The two phase-file checks repeat each other and one scans differently
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_resume_service.py:50-52 against phase_file_service.py:36-42
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Logic duplicated in places that must change together
- Evidence: `return path.is_file() and bool(path.stat().st_size)`
- Cause: `has_phase_file` already means "a file with something in it" and its docstring explains why. `_is_phase_finished` rebuilds the path by hand and repeats the test, so a change to what counts as present (for example also checking the `.refused` name) must be made twice. `_read_records` and `_is_phase_finished` also read the item-phase file more than once per call of `list_finished_phase_numbers`.
- Fix: Replace lines 50-52 with `return phase_file_service.has_phase_file(paths, number)`. Read the enumerate and record files once in `_is_phase_finished`.

## U10-F17 — Getters on RunStore write into the data they return from
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_store_service.py:120-121 and 177-180
- Chain or concern: None.
- Severity: low
- Category: coupling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Side effect hidden in a query
- Evidence: `return self.data.setdefault("items", {})`
- Cause: `list_items`, `count_attempts` and `count_by_status` add empty `items` and `attempts` keys to `self.data` as a side effect of a read, so the next `save` writes a key no one asked for, and a plain read changes what `status` would see.
- Fix: Read with `self.data.get("items", {})` in the read-only getters and create the key only in the writers (`seed_items`, `set_item_status`, `record_attempt`). Behaviour of saved files stays the same except for fewer empty keys.

## U10-F18 — Speculative and stale items: an always-empty deferred-kinds tuple and a doubled comment
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_store_service.py:38-41 and 163; sound_effect_service.py:52
- Chain or concern: None.
- Severity: low
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Speculative generality, and / Comment that is now wrong
- Evidence: `DEFERRED_ITEM_KINDS: tuple[str, ...] = ()`; `PEN_TAP_PEAK = 0.02    # the touch: the owner asked only the drag to be quieter     ... # the tap's peak: no louder than the scratch after it`
- Cause: `DEFERRED_ITEM_KINDS` is empty, so the sort key's first part is always False and the queue is plain slug order; the comment even says it stays empty until needed. The `PEN_TAP_PEAK` line carries two comments pasted together, the second of which no longer describes the value.
- Fix: Delete the empty tuple and sort by `slug` (the `get_item(...).get("kind")` lookup goes too) unless a test imports it; delete the second comment on the `PEN_TAP_PEAK` line.

## U10-F19 — Names and layout that do not follow the owner's python rules
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/video_assembly_service.py:224-231 and 248-249; scene_render_service.py:74
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / Format long signatures one parameter per line
- Evidence: `def _draw_live_picture(joined: Path,` followed by parameters indented two columns too far; `except RuntimeError as missing:` also catches the failed screen-clip cut and the missing-sandbox error
- Cause: The continuation lines in `_draw_live_picture` and the `draw_live_moves` call are not aligned under the first argument, `video` has no type in a dozen signatures, and the `except` name `missing` describes only one of the two errors it receives. `_build_route` reads the outline with `json.loads(...read_text())` while the rest of the file uses `json_store_utils.read_json`.
- Fix: Re-align the two blocks, type `video` as the settings class, rename `missing` to `failure`, and use `json_store_utils.read_json` in `_build_route`.

## U10-F20 — A reset matches a live run by folder name only, so another run folder with the same name blocks it
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_reset_service.py:166
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `return any(Path(" ".join(words[:count])).name == output_root.name for count in range(1, len(words) + 1))`
- Cause: Only the last path part is compared. A run in `D:/other/video-1` makes a reset of `E:/runs/video-1` refuse as "a live run", and a relative `--output video-1` cannot be told from an absolute one. The check also runs with `subprocess.run(["ps", ...])` without a timeout on non-Windows.
- Fix: Compare the full resolved path when the command's path is absolute and fall back to the name only for a relative one; add `timeout=` to the `ps` call.
