Read: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, C:/Users/Khale/.claude/CLAUDE.md, C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md, src/config.py, src/prompts/visual_messages.py, src/services/content_writer_service.py, src/services/image_search_service.py, src/services/music_bed_service.py, src/services/presenter_service.py (callers checked by search: video_assembly_service, picture_source_service, narrate_node, direction_validator, tests/cases)

## U4-F1 — A decompression-bomb or truncated download escapes the picture search and crashes the scene instead of trying the next result
- Where: src/services/image_search_service.py:270-284 (`_keep_image`), 319-324 (`_keep_first_picture`), 102-107 (`_fetch_bytes`)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Catch only the error you expect, and let every other error rise" (the expected errors are not all named)
- Evidence: `    except OSError:` (after `image = Image.open(io.BytesIO(image_bytes)).convert("RGB")`) and `        except OSError:` (around `_fetch_bytes(result["url"])`)
- Cause: The loop in `_keep_first_picture` is meant to skip a bad result and try the next, but only `OSError` is caught. Pillow raises `Image.DecompressionBombError` (an `Exception`, not an `OSError`) for a huge-pixel file, and `SyntaxError` for some corrupt PNGs. `http.client.IncompleteRead` and `InvalidURL` (`HTTPException`, not `OSError`) come out of `response.read()` or `urlopen` on a cut-off body or odd URL from Openverse or Commons. Any of these aborts `find_picture`, so one bad third-party photo fails the whole scene attempt, and `PictureSearchError` is never raised so the caller's fall-through does not run. `_fetch_bytes` also reads the body with no size limit.
- Fix: In `_keep_image` catch `(OSError, SyntaxError, Image.DecompressionBombError)` and return False. In `_keep_first_picture` catch `(OSError, http.client.HTTPException, ValueError)` around the fetch. Read at most a fixed number of bytes in `_fetch_bytes` (`response.read(MAX_DOWNLOAD_BYTES + 1)` and refuse a longer body).

## U4-F2 — A cached picture is returned with an absolute path that is never checked, so a moved repository or another machine serves a path that does not exist
- Where: src/services/image_search_service.py:287-292 (`_load_cached_picture`), 325-330 (`_keep_first_picture`)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Resume from records written by the path that ran"
- Evidence: `return PictureResult(**json.loads(record_path.read_text(encoding="utf-8")))` after checking only `CACHE_DIR / f"{key}.jpg"`
- Cause: The record stores `path=str(CACHE_DIR / f"{key}.jpg")` as an absolute string. The cache check tests the jpg under today's `CACHE_DIR` but returns the old string from the JSON. After the repository is moved or the cache folder is copied to another PC (a Windows drive letter versus a Mac path), the call is a cache hit and returns a path that is gone; the scene then fails far from here. A corrupt record also raises an uncaught `JSONDecodeError` or `TypeError` (a field added to `PictureResult` later) on every call for that query.
- Fix: In `_load_cached_picture` build the result with `path=str(CACHE_DIR / f"{key}.jpg")` instead of the stored value (or drop `path` from the stored record), and treat an unreadable record as a miss: catch `(OSError, ValueError, TypeError)` and return None so the picture is fetched again. Bumping `RANKING_VERSION` is not needed.

## U4-F3 — FlashHead's output file may be left half-written under its final cache name, and the next run takes it as the finished clip
- Where: src/services/presenter_service.py:195-203 (`_run_flashhead`), 335-356 (`build_scene_clip`), against 322-330 (`build_still_clip`, which writes a `.part` file)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write a record that must survive a kill as it changes" and "Resume from records written by the path that ran"; C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `    if clip_path.is_file():` / `        return clip_path` in `build_scene_clip`, while `_run_flashhead` raises on `finished.returncode != 0` and leaves `output_path` where it is
- Cause: The talking clip takes minutes to hours (`CLIP_TIMEOUT_S = 3600`). If the process is killed, times out or exits non-zero after it has created the output file, the partial mp4 stays at the cache name, and every later `build_scene_clip` returns it as a finished clip. The still clip in the same file already avoids this with a `.part` name and `unlink` on failure; the talking clip does not.
- Fix: In `_run_flashhead` (and the server route, via the `clip_path` passed to `make_clip_through_server`) write to `clip_path.with_name(f"{clip_path.stem}.part.mp4")`, `replace` it onto the final name on success, and `unlink(missing_ok=True)` it on any failure. `make_clip_here` keeps its signature. The server route in `presenter_wire_service` needs the same check (outside this file).

## U4-F4 — An unset `presenter.flashheadDir` is read as the current folder, and the error then names "."
- Where: src/services/presenter_service.py:177-189 (`build_flashhead_command`); default at src/config.py:219 (`flashhead_dir: str = ""`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse guesses" and "Refuse a guess dressed as a default"
- Evidence: `    flashhead_dir = Path(presenter.flashhead_dir).expanduser()`
- Cause: `Path("")` is `Path(".")`, so the two `is_dir()` checks look for `./models/avatar` and `./models/SoulX-FlashHead-1_3B` in whatever folder the server was started from. A machine with no setting can pick up an unrelated folder, and when nothing is found the message says "FlashHead-Lite is not at ." rather than naming the missing setting.
- Fix: At the top of the function, `if not presenter.flashhead_dir: raise PresenterNotMade("presenter.flashheadDir is not set: ...")`, then build the path.

## U4-F5 — The FlashHead and FFmpeg subprocesses are read with the Windows default code page, and FlashHead's timeout and missing-program errors leave as raw exceptions
- Where: src/services/presenter_service.py:201 (`_run_flashhead`), 273-278 (`_run_ffmpeg`)
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Error without the context to act on it"; C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md / "Consistency with neighbours" (music_bed_service.py:228-229 passes `encoding="utf-8", errors="replace"`)
- Evidence: `    finished = subprocess.run(command, capture_output=True, text=True, timeout=CLIP_TIMEOUT_S)`
- Cause: `text=True` with no `encoding` decodes with the locale code page on Windows (cp1252), so a FlashHead traceback or an FFmpeg message with a non-cp1252 byte (a file name, a progress line) raises `UnicodeDecodeError` out of `subprocess.run` instead of the intended `PresenterNotMade`. The docstring says `PresenterNotMade` is the failure type, but `subprocess.TimeoutExpired` and `OSError` (the interpreter named in `presenter.flashheadPython` does not exist) escape `_run_flashhead`, while `_run_ffmpeg` converts them.
- Fix: Pass `encoding="utf-8", errors="replace"` in both calls, and wrap `_run_flashhead`'s `subprocess.run` in the same `except (OSError, subprocess.TimeoutExpired)` that `_run_ffmpeg` has, raising `PresenterNotMade` with the command's program name and the timeout. Better, have `_run_flashhead` call one shared runner with `_run_ffmpeg`.

## U4-F6 — The Commons fallback and `_drop_wrong_places` treat the first capitalised word as a name, although `_has_name` explicitly skips it
- Where: src/services/image_search_service.py:181-184 (`_find_name_words`) against 336-340 (`_has_name`); used at 209-217 and 239-245
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; "Two ways to do one thing"
- Evidence: `return {word for token in re.findall(r"\w+", query) if token[:1].isupper() for word in _split_words(token)}`
- Cause: `_has_name` says a capital counts as a name only "after the first" word, because a sentence-initial capital is not a name. `_find_name_words` has no such skip. For a place query "Sunny lake shore" it makes `sunny` a required name: on Commons (`is_naming_required=True`) every photo whose title and tags lack a word starting `sunny` is dropped, so a good lake photo is lost and the scene gets no background or a wrong source; in the ranking it is the first sort key. The two functions answer the same question and disagree.
- Fix: Make `_find_name_words` skip the query's first word, as `_has_name` does (one shared helper that returns the name tokens, used by both), and raise `RANKING_VERSION` so cached picks made on the old rule are not served.

## U4-F7 — Five music-library lookups each re-read and re-parse `index.json` and repeat the same lookup
- Where: src/services/music_bed_service.py:109-158 (`find_music_track`, `find_music_level`, `find_music_settle`, `find_music_settle_seconds`, `find_music_bar_loop`)
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"; "Repeated work in a loop"
- Evidence: `    entry = next((sound for sound in sound_list if sound["id"] == track_id), {})` (lines 126, 135, 144, 154)
- Cause: `video_assembly_service` calls four of them back to back for one track, so the same JSON file is read and parsed four times, and the lookup rule (by id, with or without `kind == "music"`) is written four times and differs: `find_music_track` filters on kind, the others do not. A change to the index shape touches five places.
- Fix: Add one private `_read_music_entry(track_id)` that reads the index once and returns the entry (with the same `kind` rule for all, or none for all); the four `find_music_*` functions read their field from it. Their names and results stay as they are.

## U4-F8 — Exceptions are defined in the services that raise them, with no `models/` error module
- Where: src/services/music_bed_service.py:28-29, 76-77 (`MusicTrackUnknown`, `VoiceEffectUnknown`); src/services/presenter_service.py:49-50 (`PresenterNotMade`); src/services/image_search_service.py:88-89 (`PictureSearchError`)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Put exceptions in one error vocabulary per layer"; C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Keep errors in a domain vocabulary module"
- Evidence: `class PresenterNotMade(RuntimeError):`
- Cause: `direction_validator` imports `music_bed_service` only to catch `MusicTrackUnknown`, so a validator depends on an FFmpeg service for an error class. The repository already keeps `models/run_errors.py` and `models/model_endpoint_errors.py` for this. The rule is the owner's.
- Fix: Move the four classes to `models/music_errors.py`, `models/presenter_errors.py` and `models/picture_errors.py`, and keep the old names importable from the services (re-export, or an alias) so `direction_validator`, `picture_source_service`, `template_data_service` and `narrate_node` keep working. The other files named in Where need changing.

## U4-F9 — `_read_face_credit` re-reads and re-parses `credits.json` for every face, and one caller does it twice per face; a missing file raises although the docstring promises an empty result
- Where: src/services/presenter_service.py:59-65 (`_read_face_credit`), 68-85 (`list_face_menu`), 107-113 (`find_face_looks`), 116-121 (`list_character_face_menu`)
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"; "Comment that is now wrong"
- Evidence: `    credits_dict = json.loads((FACES_DIR / "credits.json").read_text(encoding="utf-8"))`
- Cause: `list_face_menu` parses the file once per face; `list_character_face_menu` then calls `find_face_sex` (one more parse) for each face on top of that, so a menu of N faces parses the file about 2N times, and `find_face_sex` plus `find_face_voice_id` in `find_face_looks` do it again per face. The docstring says "empty for a face without one", but a missing or malformed `credits.json` raises `FileNotFoundError` or `JSONDecodeError`, not an empty result. `Path(file_name).stem == name` is also a linear scan per call.
- Fix: Read the file once per call into a `{stem: entry}` dict (a private `_read_credits()` called once at the top of each public function and passed down, or cached by the file's modification time), and decide in the docstring what a missing file means (raise a named `PresenterNotMade`, or `{}`).

## U4-F10 — `_render_tall_frame` is an 80-line function whose prompt text hard-codes coordinates that already exist as constants and settings
- Where: src/prompts/visual_messages.py:270-349 (numbers at 329-330, 345-349); constants at 44 (`TALL_TITLE_CLEAR_Y = 300`), config.py:189-206
- Chain or concern: None.
- Severity: medium
- Category: complexity
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Long function"; "Magic value repeated"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions"
- Evidence: `f"y {bottom + 40} down, so the title stands under the strip, from y 220 to y 280, and every picture and "` and `f"350 px apart (centres at y 500, 850, 1200 and 1550), at most five things in all, one or two to a row "`
- Cause: The title band "220 to 280", the row spacing and the row centres are typed into the prompt, while `bottom` comes from `shorts_caption_top_px`. If the owner changes the caption row or the safe margins in `playbook.default.json`, the prompt tells the designer a safe space (`clear_y`..`bottom`) and, in the next sentence, rows at y 1550 that no longer fit it. `TALL_TITLE_CLEAR_Y` (300) and the text "to y 280" are two copies of one idea. The function has four outputs (diagram, custom, animation, motion), each a separate job.
- Fix: Split into `_render_tall_diagram_note`, `_render_tall_custom_frame`, `_render_tall_animation_frame`, `_render_tall_motion_frame`, with `_render_tall_frame` only choosing. Name the title band and the row spacing as constants, and derive the row centres from `clear_y`, `bottom` and the spacing instead of writing 500/850/1200/1550.

## U4-F11 — The presenter's and characters' face places are looked up twice with the same arguments in two renderers
- Where: src/prompts/visual_messages.py:283-290 (`_render_tall_frame`) and 374-399 (`_render_presenter_box`)
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"; "Data clump"
- Evidence: `    face = presenter_place_service.find_scene_presenter_face(presenter=request.inputs.get("presenter") or "",` (line 283) and the identical call at 380
- Cause: Both functions rebuild `presenter`, `format_name`, `kind_name`, `template` and `character_list` from `request.inputs` and make the same two `presenter_place_service` calls; `render_scene_brief` runs both for every tall `motion`/`custom` scene. A change to how a face is found must be made in both, and the two descriptions of her place (`contentTop` in one, `top`/`bottom` in the other) can drift.
- Fix: Add one private function that returns the scene's face and character faces from `request` (a small named result), called once from `render_scene_brief` and passed to both renderers, or called by each through that one helper.

## U4-F12 — A malformed `playbook.local.json` or `playbook.default.json` is printed to stderr and the run goes on with the code's bare defaults
- Where: src/config.py:513-531 (`read_settings_file`), 575-584
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Swallowed error"; C:/Users/Khale/.claude/CLAUDE.md / "Enhance by giving more possibilities..." is not triggered, and the module's own comment on `extra="forbid"` says "A silently-ignored override is worse than a crash"
- Evidence: `        print(f"warning: ignoring {path.name}: {exc}", file=sys.stderr)`
- Cause: The module refuses an unknown key because a silently ignored override is worse than a crash, and then ignores a whole file (a trailing comma in the local file drops every model server, voice and path on that machine) with one stderr line. A server or a queued job started by a service has no one reading stderr. `isinstance(data, dict)` false also returns `{}` with no message at all.
- Fix: Raise a named error (`ValueError(f"{path.name} is not valid JSON: ...")`) from `read_settings_file` for a file that exists but cannot be parsed or is not an object; keep returning `{}` only for a missing file. `load_profile` already raises for an empty profile, so its message stays the same. A test in tests/cases/test_settings_files.py that expects the warning would need changing.

## U4-F13 — `load_profile` rebinds the global state before the new settings are validated
- Where: src/config.py:600-603
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Hidden module or global state"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Give every outcome its own state"
- Evidence: `    LOCAL_OVERRIDES = merge_settings(...)` / `    PROFILE_NAME = name` / `    settings = Settings(**LOCAL_OVERRIDES)`
- Cause: If `Settings(**...)` raises `ValidationError` (a misspelled key in the profile, which `extra="forbid"` is there to catch), `LOCAL_OVERRIDES` and `PROFILE_NAME` already hold the new profile while `settings` still holds the old one. A caller that catches the error and goes on (the CLI prints a refusal and may continue, the tests restore these three by hand) runs with a profile name that no setting belongs to, and a child process started from `LOCAL_OVERRIDES` gets different settings from the parent.
- Fix: Build `new_overrides` and `new_settings = Settings(**new_overrides)` into locals first, then assign all three globals in one place after validation succeeds.

## U4-F14 — The two ffmpeg runners in `music_bed_service` repeat each other, differ in flags, and leave timeout and missing-program errors raw
- Where: src/services/music_bed_service.py:95-106 (`apply_voice_effect`), 220-233 (`build_music_bed`), 215-217 (command without `-nostdin`)
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Two ways to do one thing"; "Error without the context to act on it"
- Evidence: `    completed = subprocess.run(build_music_mix_command(request=request), capture_output=True, text=True,`
- Cause: Both run FFmpeg with the same options, the same timeout and the same `returncode` check, written twice. `apply_voice_effect` passes `-nostdin`, the mix command does not, so under a console that has a stdin the mix run can wait on it. A timeout (`TimeoutExpired`, with no file name) or a missing `ffmpeg` (`FileNotFoundError`) is not turned into a message that says which step failed; `presenter_service._run_ffmpeg` does handle both, a third way.
- Fix: One private `_run_ffmpeg(command, step)` in this file that adds `-nostdin`, passes `encoding="utf-8", errors="replace"`, converts `OSError` and `TimeoutExpired` to `RuntimeError` naming the step, and is called by both functions. The other callers of FFmpeg (presenter_service) would need the same helper to remove the third copy.

## U4-F15 — Stored `content.md` and `context.md` are read as plain UTF-8, though the owner edits them by hand
- Where: src/services/content_writer_service.py:46-49
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Read a text file people edit by hand with a byte-order mark allowed"
- Evidence: `    current = content_file.read_text(encoding="utf-8") if content_file.is_file() else ""`
- Cause: The docstring says the owner may edit `content.md`; on Windows a file saved by Notepad or PowerShell can start with a byte-order mark, which then goes into the author's prompt as an invisible character before "# Title", and `context.md` has the same problem. `write_text` also truncates the owner's edited `content.md` in place, so a kill during the write leaves it empty.
- Fix: Read both files with `encoding="utf-8-sig"`. Write `content.md` to a `.part` file and `replace` it onto the real name.

## U4-F16 — `build_scene_clip` fingerprints (reads and hashes both files) twice for a draft, and `find_scene_clip_path` is called before the draft check
- Where: src/services/presenter_service.py:219-224, 260-266, 294-299, 335-348
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `    digest = hashlib.sha256(face_path.read_bytes())` and `    digest.update(audio_path.read_bytes())`
- Cause: In a draft, `build_scene_clip` computes the fingerprint for the talking clip's name and `build_still_clip` computes the same fingerprint again for the still's name; each reads the whole portrait and the whole narration into memory. This repeats for every scene. `_build_fingerprint` also has a mis-indented second parameter line and no docstring.
- Fix: Compute the fingerprint once in `build_scene_clip` and pass it (or a `clip_stem`) down; stream the files into the digest in blocks. Fix the signature's alignment.

## U4-F17 — `list_face_menu` indexes `voice_id[1]`, where `find_face_sex` uses a safe slice
- Where: src/services/presenter_service.py:81-82 against 104
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"; "Logic duplicated in places that must change together"
- Evidence: `            fits += f" (own voice: {'a man' if voice_id[1] == 'm' else 'a woman'})"`
- Cause: A one-character `voice_id` in `credits.json` raises `IndexError` for the whole menu, while `find_face_sex` treats the same value as "". The rule "the second letter says the sex" is also written twice, and the menu says "a woman" for any voice that is not `m` (including an unknown one).
- Fix: Use `find_face_sex(name)` in `list_face_menu` and print "a man", "a woman" or nothing from its result.

## U4-F18 — Docstrings tell project history ("Round 9's designer...", "round 17's Turkish video...") against the owner's docstring rule
- Where: src/prompts/visual_messages.py:117-120 (`_render_library_objects`), 222-224 (`_render_previous`), 423-425 (`_render_language`); src/config.py:31, 36, 367-376 comments
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write every docstring in the owner's plain words" ("No history and no defence")
- Evidence: `Round 9's designer was sent only the template and the header, and could reuse no id."""`
- Cause: The reader has to learn which run "round 12" was to find what the function does; the history belongs in the task folder. Several functions in these files have no docstring at all (`_render_animations`, `_build_fingerprint`).
- Fix: Keep one line saying what each function gives its caller; move the "why" to a one-line comment on the code that needs it, without the round number. `_render_animations` gets a docstring and a blank line after its multi-line signature.

## U4-F19 — Calls to local functions pass arguments by position, against the owner's call style
- Where: src/prompts/visual_messages.py:447-449 (`_render_cast(plan, request.inputs["timing"])`, `_render_animations(request.inputs["timing"], plan)`, `_render_library_objects(item, request.inputs["timing"], plan)`); src/services/image_search_service.py:315-316 (`_search_with_tries`' `search_function(query)`), 270-284 (`image.save(target, "JPEG", ...)` is a library call, exempt); src/services/presenter_service.py:233, 266, 299 (`_clip_maker(face_path, audio_path, clip_path)`, `_build_fingerprint(face_path, audio_path)`)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Pass every argument by name, one per line when the call wraps"
- Evidence: `cast=_render_cast(plan, request.inputs["timing"]) + _render_agenda(plan),`
- Cause: `_render_cast(plan, timing)` and `_render_animations(timing, plan)` take the same two values in opposite order, which the positional calls hide; a swap would not be caught until a KeyError.
- Fix: Name every argument of these calls. Keep the order of the two `_render_*` signatures the same.

## U4-F20 — Smaller items in `config.py` and `music_bed_service.py`
- Where: src/config.py:314-316 (garbled comment "which the\n # was chosen over Chatterbox"), 417 (one 170-character list line), 21 (`import json` split from the stdlib block by a blank line), 355 (comment column off); src/services/music_bed_service.py:127, 136 (no blank line before `return`), 234-235 (two empty lines at the end of the file), 95-106/80-83 (`VOICE_EFFECTS` as an untyped dict of dicts); src/services/image_search_service.py:85 (`USER_AGENT = "d2v-video-generator/1.0"`, another project's name), 398 (`print` to stderr in library code), 220-222 (continuation lines one space short)
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Comment that is now wrong"; C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Put one blank line before return", "Format long signatures one parameter per line"; C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / "print used for diagnostics in library code"
- Evidence: `# Kokoro has no German and no Turkish. Turkish: Pocket TTS's bright female voice with an emotion per animation, which the`
- Cause: Each is local polish; the first reads as a broken sentence about which voice was chosen, and the user agent still names the old project.
- Fix: Rewrite the comment as one sentence, wrap the `tall_templates` list one name group per line, move `import json` into the stdlib block, add the blank lines, drop the trailing empty lines, send the "did not answer" note through `logging`, and change `USER_AGENT` to this program's name.
