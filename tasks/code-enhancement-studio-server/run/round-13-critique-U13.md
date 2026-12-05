Read: C:/Users/Khale/projects/media-vibe-studio/src/services/presenter_place_service.py, picture_prompt_service.py, pronunciation_service.py, route_map_service.py, run_input_service.py, run_paths_service.py, single_scene_export_service.py, subtitle_image_service.py (all in src/services/); src/utils/json_store_utils.py (header, to confirm write_json is atomic); callers of pronunciation_service, route_map_service, subtitle_image_service found by search. Rules read: critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, C:/Users/Khale/.claude/CLAUDE.md, ~/.agents/skills/_usecases/programming.md and programming/python.md.

## U13-F1 — Two different pictures can share one description file, so the second is drawn from the first one's description
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_prompt_service.py:55-62 (read at 102-107)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `name = "-".join(re.findall(r"[a-z0-9]+", words.lower()))[:80] or "picture"`
- Cause: the file name keeps only ASCII letters and digits, cut at 80 characters. The program supports German and Turkish (`SUPPORTED_LANGUAGES = ("en", "de", "tr")`), so "köpek" and "kopek" give the same name. Words with no ASCII letters at all (Turkish "ışık", for example) all become `picture`, and two words that differ only after character 80 collide too. `_describe` then finds the record, never compares its stored `words`, and returns the other picture's description, or raises its refusal. Nothing reports it.
- Fix: add a short hash of `draws` plus the exact `words` to the file name (`f"{draws}-{name}-{digest}.json"`), or on reading compare `record["words"] == words` and `record["draws"] == draws` and treat a mismatch as no record. Keeping the readable prefix keeps old record names recognisable. Other places that need changing: none, since only this module builds the path.

## U13-F2 — A critic that gave no answer is stored as "accept" and every later scene reads it as accepted
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_prompt_service.py:131-135, read at 104-107
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Record a failure under its own word; and "Give every outcome its own state"
- Evidence: `decision = critique["decision"] if critique is not None else "accept"`
- Cause: when the critic call returns None the record is written as `decision: accept` with the reason "the critic gave no answer". The record is permanent and read first by every later scene (`record_path.is_file()`), so one critic failure turns an unjudged description into an accepted one for the whole run and any resume. The record is also written when the last round was still "revise", under that word, which is the honest form.
- Fix: write `decision` as "unjudged" (or do not write a record when the critic gave no answer, so the next scene asks again). Readers only compare against "refuse", so the new word needs no other change in this file. If another module reads these records, it needs checking. The `PICTURES_DIR_NAME` folder is the only place they live.

## U13-F3 — A cue that ends before the previous one ends gives the overlay a negative duration and moves the clock backwards
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/subtitle_image_service.py:79-87
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug
- Evidence: `entries.append((picture, cue["end"] - max(cue["start"], cursor)))` then `cursor = cue["end"]`
- Cause: if a cue lies inside the previous one (`end < cursor`), the duration is negative and `cursor` jumps back, so all later gaps and durations are wrong; ffconcat with a negative `duration` is read oddly or refused. A cue with `end == cursor` gives duration 0. The input is a list of cues from SRT building, so overlapping or zero-length cues come from real subtitles.
- Fix: skip a cue whose `end <= cursor`, and set `cursor = max(cursor, cue["end"])`. Other places that need changing: none; the cue source (`srt_utils`) may deserve a check that cues never overlap.

## U13-F4 — A cue with empty text crashes the overlay build with a bare ValueError
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/subtitle_image_service.py:42-47
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug; Error without the context to act on it
- Evidence: `line_height = max(box[3] - box[1] for box in boxes) * 1.25`
- Cause: `textwrap.wrap("")` (or a text of only spaces) returns `[]`, `boxes` is empty, and `max()` raises "max() arg is an empty sequence" with no cue number or text. The whole video build stops for one blank cue.
- Fix: in `build_subtitle_overlay`, skip a cue whose `text.strip()` is empty (still advancing the gap logic as in F3), or raise an error naming the cue number. Together with F3, the loop at lines 80-86 needs one guard block.

## U13-F5 — Paths holding an apostrophe break the concat listing, and a failed ffmpeg run leaves its half-written overlay behind
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/subtitle_image_service.py:88-102
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Suspected bug; Resource not released on failure
- Evidence: `lines += [f"file '{picture.resolve()}'", f"duration {seconds:.3f}"]`
- Cause: ffconcat reads `'` as the end of the quoted name. A run folder named after a user topic (for example `owner's-video`) makes every `file` line invalid. The error then reads "Unsafe file name" or a parse error and does not name the cause. Separately, ffmpeg writes `subtitles-overlay.mov` directly with `-y`; a timeout (`subprocess.TimeoutExpired`, not caught) or a nonzero exit leaves a partial `.mov` at the final path, and a resume sees the file.
- Fix: escape with `str(path).replace("'", "'\\''")`, or write paths relative to `work_dir` and run with `-safe 0`. Write to `subtitles-overlay.tmp.mov` and `Path.replace` it after returncode 0; catch `TimeoutExpired` and raise the same `RuntimeError` with the limit. The same pattern (no catch of `TimeoutExpired`, output written in place) exists in `single_scene_export_service._run_ffmpeg` (F8).

## U13-F6 — The pronunciation list is read, parsed and validated again for every sentence a voice speaks
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/pronunciation_service.py:35-49 (called from tts_service.py:593 and :661, voice_line_check_service.py:32)
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Repeated work in a loop
- Evidence: `return pronunciation_utils.build_respelled_text(text=text, respelling_dict=find_respellings(language))`
- Cause: `build_voice_text` is called once per spoken text, and each call opens the JSON file and checks every word. A long run does it hundreds of times with the same result. Note the cost is repeated work, not a defect.
- Fix: cache the validated dict per language (`functools.lru_cache(maxsize=None)` on a private loader, returning a copy or a read-only mapping). A test that rewrites the file between calls would need to clear the cache; look at tests under tests/cases that write a list file.

## U13-F7 — A damaged pronunciation file fails with a bare JSON error, a list that is not an object fails with AttributeError, and a byte-order mark is refused
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/pronunciation_service.py:22-23
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Read a text file people edit by hand with a byte-order mark allowed; rubric / Error without the context to act on it
- Evidence: `file_content = json.loads(path.read_text(encoding="utf-8"))`
- Cause: the module already has `PronunciationListError` to name a bad file, but a typo in the hand-edited list raises `JSONDecodeError` without the file name, a top-level JSON list raises `AttributeError` on `.get`, and a file saved by a Windows editor with a byte-order mark fails with `JSONDecodeError` at column 1.
- Fix: read with `encoding="utf-8-sig"`; catch `json.JSONDecodeError` and raise `PronunciationListError(f"{path.name} is not valid JSON: {error}")`; check `isinstance(file_content, dict)` before `.get`. All inside `_read_respelling_dict`.

## U13-F8 — The scene exports write straight to the final file, so a failed or timed-out ffmpeg leaves a broken file at the output path
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/single_scene_export_service.py:26-30, 95, 115-130
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Resource not released on failure; C:/Users/Khale/.agents/skills/_usecases/programming.md / Persist resumable records as they change
- Evidence: `completed = subprocess.run(["ffmpeg", "-v", "error", "-y", *arguments], ... timeout=FFMPEG_TIMEOUT_S)`
- Cause: `-y` overwrites `output_png` / `output_file` while ffmpeg runs. When ffmpeg fails, or `FFMPEG_TIMEOUT_S` is hit (the `TimeoutExpired` is not caught, so the error is also not named), the half-written PNG, MP4 or GIF stays where the user will look for the result. The GIF palette step is the same: a failed second step leaves `output_file` partial. Recent commits fixed the same problem in the video build and recordings.
- Fix: in `_run_ffmpeg`, catch `subprocess.TimeoutExpired` and raise `RuntimeError` naming the limit; in `export_still` / `export_animation` write to a sibling `.part` path with the real suffix (ffmpeg picks the format from the extension, so name it `name.part.mp4`) and `replace` it after success, deleting it on failure.

## U13-F9 — `scene_top` is a parameter nobody reads
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/route_map_service.py:119-125 (caller: video_assembly_service.py:107)
- Chain or concern: None.
- Severity: medium
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Unused function, parameter, variable or import
- Evidence: `scene_top: int,`
- Cause: the body never uses `scene_top` (the band stays at `BAND_TOP`, "over the scene, which fills the screen"), yet every caller must work it out and pass it, and a reader assumes the strip follows the scene.
- Fix: remove the parameter and its docstring-less mention; the caller in `video_assembly_service.py` (already reviewed, not in this group) must stop passing it.

## U13-F10 — `build_route_overlay` is one 75-line function doing validation, drawing, label pictures and marker file writing
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/route_map_service.py:119-194
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Mark meaningful steps inside long functions; rubric / Function doing several jobs at different levels
- Evidence: `def build_route_overlay(stops: list[dict],`
- Cause: the function checks the stops, draws the strip, decides whether every name fits, writes per-stop label pictures, writes the marker and builds the ffmpeg expression. It has no numbered step comments, and the "fits beside the others" decision is only visible in a 5-line `all(...)`. Its two big branches (lines 162-167 and 168-181) differ only in width and where the picture goes.
- Fix: extract `_draw_strip(...)` (lines 141-148), `_write_marker(...)` (184-189) and `_write_label_pictures(...)` (169-181), and add numbered step comments; behaviour unchanged. Same file only.

## U13-F11 — The `FONT_FILE` path and the font-loading call are copied in two services, and a missing font gives a bare OSError
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/route_map_service.py:14 and :92, :156; C:/Users/Khale/projects/media-vibe-studio/src/services/subtitle_image_service.py:20 and :41
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Logic duplicated in places that must change together; stacks/generic-project.md / Configuration mixed into logic
- Evidence: `FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Inter-SemiBold.ttf"`
- Cause: the same constant sits in both modules, and `asset_fetch_service.py:68` names the same file a third time. Changing the video's font means editing three places. When the download was never made, `ImageFont.truetype` raises `OSError: cannot open resource` without saying the asset fetch is the fix. `_fit_label` also reloads the font file each shrink step.
- Fix: keep the constant in one module that owns video fonts (for example `config`, or `asset_fetch_service`), import it in both; check `FONT_FILE.is_file()` once and raise an error naming the file and the fetch step. Both files here and `asset_fetch_service.py` are involved.

## U13-F12 — `run_input_service` copies "read, change one key, write" six times and the record is an untyped dict with string keys spelled out in many places
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_input_service.py:108-210
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Logic duplicated in places that must change together; stacks/python.md / dict used as an untyped record
- Evidence: `json_store_utils.write_json(output_root / output_contract.INPUT_FILE, run_input)`
- Cause: `write_presenter_stage`, `write_profile`, `write_video_format`, `write_presenter`, `write_owner_request`, `write_studio_build` and `write_studio_follow` each repeat read, set, write, return. The record has about 20 keys (`isWorkerFree`, `isPresenterRequired`, `studioAvatars`...) in camelCase strings that callers read as `run_input["durationSeconds"]` across `narrate_node`, validators and prompts, so a typo gives KeyError far from the cause. Defaults for old folders are in `read_run_input`, but `write_run_input` writes a smaller key set, and the two lists must stay in step (for example `profile`, `isWorkerFree` appear only in the read defaults).
- Fix: add one private `_update_run_input(output_root, changes: dict) -> dict` that reads, applies `changes`, writes and returns, and use it in the six writers. Moving the key names to constants or a `TypedDict` is wider (callers in other modules), so name it as a later step. Other files would change then.

## U13-F13 — A document the user writes is read without allowing a byte-order mark, so a file saved by a Windows editor starts with a stray character in the first paragraph
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_input_service.py:54
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Read a text file people edit by hand with a byte-order mark allowed
- Evidence: `paragraphs = _split_paragraphs(document.read_text(encoding="utf-8"))`
- Cause: with a BOM the first paragraph begins with `\ufeff`. A first line `# Title` then fails `text.startswith("#")` in `_shorten_document`, so a heading is cut to its first sentence, and the character reaches the planner and the narration text.
- Fix: `encoding="utf-8-sig"`. The same read exists wherever other services read the same document; check the request-folder readers.

## U13-F14 — Presenter-place functions put their history and the owner's quotes in docstrings
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/presenter_place_service.py:29-33 (also route_map_service.py:15-17, 23-25, 88-89, 128-129)
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Write every docstring in the owner's plain words ("No history and no defence", "One line")
- Evidence: `"split the start screen between the presenter and the title", demo 7 "Ok, accepted"; then "option 1: a small round face at the top right")."""`
- Cause: the docstring of `find_presenter_place` is five lines with quotes from past conversations; a reader needs one sentence on what the function gives. The route-map comments carry history too ("the owner found a 200 px strip ... in the way", "A name wrapped at a fixed 11 characters ... lost its last word"). Several docstrings in this file run to 4 to 6 lines (`find_scene_presenter_box`, `find_scene_character_faces`).
- Fix: cut the docstrings to the first sentence of what the caller gets, keep a one-line "why" comment only where the code cannot say it, and drop the quotes and demo numbers.

## U13-F15 — Many calls pass their arguments by position, against the owner's rule
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/single_scene_export_service.py:87 (`_find_web_keyframe(scene_dir, last_animation["index"])`); subtitle_image_service.py:84 (`_draw_cue(cue["text"], width, height, picture, **layout)`); presenter_place_service.py:77, 104, 106, 162 (`find_presenter_place(video, is_tall)`); route_map_service.py:193 (`_build_marker_x_expression(stop_x_list, start_list, marker_size)`); run_input_service.py:79 and others
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / Pass every argument by name, one per line when the call wraps
- Evidence: `_draw_cue(cue["text"], width, height, picture, **layout)`
- Cause: a positional `width, height` pair (two ints in a row) can be swapped without notice, and the call site does not say which value is which. The same files elsewhere do use names, so the style is mixed.
- Fix: name each argument at these calls (`text=`, `width=`, `height=`, `target=`). Third-party calls (`ImageFont.truetype(str(FONT_FILE), size=...)`, `Image.new`) stay as they are.

## U13-F16 — Long lines and misaligned inline comments in the constants block and the keyframe code
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/single_scene_export_service.py:23, 42, 45, 107-110; route_map_service.py:158-160, 209; presenter_place_service.py:46-47
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / Align related inline comments
- Evidence: `SEAM_COLOUR_STEP = 24                                       # a pixel changed when a colour channel moved this far of 255: a GIF's dither stays below it`
- Cause: the comment column of the three constants no longer lines up (lines 21-23 use different columns), and the line passes 150 characters, as do lines 42 and 209. The rest of the codebase keeps about 120.
- Fix: align the three `#` markers in one column and wrap the long lines; wrapping line 209 (the ffmpeg expression) is a formatting change only.

## U13-F17 — `_describe` fills the context dict it was given, and a nested `describe` carries the shared state
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_prompt_service.py:111-112, 150-157
- Chain or concern: None.
- Severity: low
- Category: coupling
- Rule: C:/Users/Khale/projects/media-vibe-studio rubric / Argument mutated unexpectedly; C:/Users/Khale/.agents/skills/_usecases/programming/python.md / Avoid nested functions
- Evidence: `video_context.update(_read_video_context(ctx))`
- Cause: `_describe` changes the dict the caller owns, and its name and docstring do not say so; the "empty means not read yet" test (`if not video_context`) fails to tell "not read" from "read but empty". The video context is also kept for the whole life of the describer, so a script edited later in the same process is not seen. A nested `describe` with a fixed two-argument signature is the callback form, which the rule allows, so the nesting itself is not a defect.
- Fix: a small holder (a one-item list or a tiny class with `read_once(ctx)`) instead of the shared dict, or name the argument `video_context_cache` and say in the docstring that it is filled on first use.

## U13-F18 — `_raise_refusal` always raises but is typed `-> None`, so its callers look as if they continue
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_prompt_service.py:85-89, used at 106 and 138
- Chain or concern: None.
- Severity: low
- Category: naming
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Name that says the opposite of what the code does (return type)
- Evidence: `reason: str) -> None:`
- Cause: a checker and a reader both assume the line after `_raise_refusal(...)` can run, which is why line 107 needs its own `return`. The call at 138 is followed by code that is dead if the function returns.
- Fix: annotate `-> NoReturn` (from `typing`), or make it `_build_refusal_error` returning the exception and write `raise ...` at the two call sites.

## U13-F19 — `find_character_face_places` gives a negative side when many faces are asked for on a tall canvas
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/presenter_place_service.py:70-76
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / Reject legal values that make loops stop advancing
- Evidence: `side = min(settings.shorts_character_side_px, room // face_count) // 2 * 2`
- Cause: with enough faces that `gap * (face_count - 1)` exceeds the room, `room` is negative and so is `side`; the boxes then have negative size and `find_scene_character_faces` returns faces with `right < left`, which the renderers draw wrongly or refuse with no hint. A `side` of 0 or 1 also becomes 0. It cannot happen with the usual two or three characters, so this is an edge case.
- Fix: refuse a `side` below 2 with an error naming the face count and the width, or keep only as many faces as fit; the owner of the cast limit (the script checker) may be the better place to stop it.

## U13-F20 — `run_paths_service` keeps a module docstring about worker instructions that the function no longer relates to
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_paths_service.py:1-7
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / Comment that is now wrong
- Evidence: `The instructions a worker is given are part of the program, read from its own `agent-context/` each`
- Cause: the module only creates two directories; the docstring describes prompts and `agent-context/`, which nothing in the file touches, so a reader looks for code that is not there. The `# <!-- sync: seed/services.run_paths_service v3 -->` line above it marks the file as synced to a seed copy, so edits here must be carried there.
- Fix: replace the docstring with one line ("Create the directories a run owns."). Carry the same edit to the seed copy named in the sync line.
