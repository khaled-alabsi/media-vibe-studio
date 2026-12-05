Read: src/cli/run_command.py, src/cli/step_command.py, src/graph/nodes/finalize_run_node.py, src/services/timeline_compile_service.py, src/services/narration_service.py, and for context src/services/stepwise_project_service.py, src/services/run_store_service.py (get_item), src/services/tts_service.py (speak_animation), src/models/output_contract.py (SUMMARY_FILE), src/schemas/visual_spec.py (animations field)

## U3-F1 — A step is marked "draft" before its work runs, so a failed remake leaves a drafted step with no result
- Where: src/cli/step_command.py:239-241 (`_make_scene`), src/cli/step_command.py:420 (`_apply_change` calls `project_service.mark_changed`, which sets the step to `draft` at stepwise_project_service.py:87), src/cli/step_command.py:285-287 (`_make_step` guards the step state with `code == 0`, these two places do not)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Record a failure under its own word" ("An outcome a resume reads names a failure as failed, never with a word the resume treats as finished.")
- Evidence: `project["steps"][project_service.SCENES] = project_service.DRAFT` and `project["scenes"][slug] = project_service.DRAFT` are written before `run_command.cmd_run(...)` is called
- Cause: when the scene's `run --item` fails (returns 1), `_make_step` and `_apply_change` still save the project with the scene and the step as `draft`. `_apply_approval` then sees a state that is neither `todo` nor `redo`, takes the scene as approved and moves on, so the owner approves a scene that has no clip. `_make_step` itself sets the step to `draft` only on success, so the same file holds two rules for one fact. A `change` of the content, plan or direction that fails has the same effect through `mark_changed`.
- Fix: in `_make_scene` set `project["scenes"][slug]` and `project["steps"][SCENES]` to `DRAFT` only after `code == 0`, and set `project["current"]`/`currentScene` before the call. In `_apply_change` set `project["steps"][step] = DRAFT` only when `code == 0` (keep `mark_changed` for the later steps but restore the step's own state on failure). Other place that would need changing: `stepwise_project_service.mark_changed` sets `DRAFT` at line 87 and would have to stop doing so (or take the result as a parameter).

## U3-F2 — The Chatterbox voice is released only when every scene succeeded
- Where: src/services/narration_service.py:309-313
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `chatterbox_speech_service.release_chatterbox()` runs after the list comprehension that speaks all scenes, with no `try`/`finally`
- Cause: the comment says the release lets go of GPU memory for the rest of the run. When one scene raises (a speech server that stops answering, a missing voice), the exception rises and the voice model stays loaded on the GPU while the run, or the next command in the same process, goes on to the picture phases. The owner's rules treat a second model on a held GPU as the cause of out-of-memory crashes.
- Fix: wrap the scene loop in `try:` and call `chatterbox_speech_service.release_chatterbox()` in `finally:`. Keep the `total` and the return after it.

## U3-F3 — A scene sent back by the final critic is not restored when the repair raises
- Where: src/graph/nodes/finalize_run_node.py:122-152
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=slug, label=slug, max_attempts=used + 1)`
- Cause: the docstring promises "the video never loses a picture it had", but the copy in `aside_dir` is put back only when the loop returns a refused outcome. An exception inside the attempt loop (a model server error, a render crash, a stop) leaves the scene folder half rewritten and the record file overwritten, while the good copy sits unused in `sent-back/`. The restore itself (`rmtree(scene_dir)` then `copytree`) also has a window with no scene folder at all.
- Fix: wrap the call in `try`/`except BaseException`, restore the copy in that handler and re-raise; move the restore into a small `_restore_scene` helper used by both the refused and the raised case. Make the restore copy back to a temporary folder first, then replace.

## U3-F4 — An error other than a stop leaves the run without a status and without its performance record
- Where: src/cli/run_command.py:542-557
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Give every outcome its own state" ("Record success, inability to run, and execution failure with different values.")
- Evidence: `except ControlStop as exc:` is the only handler around `graph.invoke(...)`
- Cause: a `ControlStop` sets `interrupted` and writes `record_run`; any other exception (a model host error, `MissingPhaseInput`, a disk error) skips both, so the store keeps whatever status it had at creation and `performance.jsonl` holds a session line with no end line. The `finally` only closes the log and sends the notice. A caller sees a traceback and a run folder that says nothing about having failed.
- Fix: add `except Exception:` after the `ControlStop` handler that calls `store.set_status("failed")` and `performance_log_service.record_run(ctx, session, "failed")`, logs the error with the run id, and re-raises. Other place that may need checking: `run_store_service.RunStore.set_status` accepts `failed` (it is used at run_command.py:433).

## U3-F5 — Clips, scene timings and the project travel as untyped dicts with keys written in several files
- Where: src/graph/nodes/finalize_run_node.py:98-104 (clip dict with `slug`, `path`, `isFallback`, optional `isRefusedDrawing`), 115, 224 (`"agendaReturn" in clip`, a key another module adds), 399-401; src/services/timeline_compile_service.py:329 (`scene["animations"]` with `index`, `start`, `end`), src/services/narration_service.py:249-253 (`timed_animation` keys); src/cli/step_command.py:92-103 (`project["runFlags"]`, `draftedHashes`, `scenes`, `currentScene`)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / "dict used as an untyped record"
- Evidence: `if clip["isFallback"] or "agendaReturn" in clip or not scene_timing or not is_shown:`
- Cause: the same clip is read with `clip["isFallback"]` (key always present), `clip.get("isRefusedDrawing")` (key sometimes present) and `"agendaReturn" in clip` (key added in `agenda_return_service`). A misspelled key is read as "absent" and nothing fails; `_find_major_issue` and `_build_presenter_clips` already use two different test styles for the same record.
- Fix: in a later round, add a `ClipRecord` dataclass in `models/` with `slug`, `path`, `is_fallback`, `is_refused_drawing`, `is_agenda_return`; inside these files at least give the three keys constants. Other places that would need changing: agenda_return_service, video_assembly_service, final_review_service (they read the same dicts).

## U3-F6 — `_resolve_run_input` does two jobs in about 100 lines and is numbered in only one of them
- Where: src/cli/run_command.py:127-223
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions"
- Evidence: `if is_new_subject and not args.is_resuming:` (the branch runs 134-196, the resume branch 197-223 has no markers)
- Cause: one function either writes a brand-new run's input (kind, format, presenter, duration, request folder, studio project) or reads and adjusts an earlier run's input (profile, kind warning, presenter, final stage, format change). A reader must hold both in mind, and a change of the new-run path sits next to the resume path with the same local names (`presenter`, `run_input`).
- Fix: extract `_write_new_run_input(paths, args, request_folder)` (lines 135-196) and `_adjust_resumed_run_input(paths, args)` (lines 197-223); keep `_resolve_run_input` as the three-line `if` that picks one. Inside the new-run function keep the 1/2/3 markers. At the same time remove the dead assignment on line 188 (`run_input = run_input_service.write_run_input(...)` is overwritten on line 189 before any read).

## U3-F7 — `_assemble_video`, `_build_character_clips` and `_narrate_checked_scene` are long and carry no step markers
- Where: src/graph/nodes/finalize_run_node.py:309-401 (`_assemble_video`) and 245-297; src/services/narration_service.py:195-269; src/services/timeline_compile_service.py:402-473 (`compile_timeline`)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions" ("Separate each meaningful step with a blank line and a numbered comment")
- Evidence: `def _assemble_video(ctx: RunContext,` runs 93 lines with ten unnumbered comments
- Cause: `_assemble_video` decides the captions, builds presenter clips, builds character clips, chooses a listening clip, collects missing parts, re-cuts the opening clips and builds the settings. A reader cannot see where one job ends. `_narrate_checked_scene` mixes speaking, resampling, gain, hold, timing and the scene join.
- Fix: add numbered markers first (`# 1. captions`, `# 2. presenter`, ...). Then extract `_build_missing_part_list(presenter_reason, character_reason)`, `_build_opening_clips(...)` (lines 374-385), and in narration `_pad_and_write_animation(...)` (lines 222-238).

## U3-F8 — `_check_event` is named a check but changes the shared id table and row counts
- Where: src/services/timeline_compile_service.py:82-91 (`ids["cell"].add(...)`, `rows[event.row] += 1`), 466-467 (`_set_log_capacity` reads the changed `rows`)
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Side effect hidden in a query"
- Evidence: `ids["cell"].add(f"{event.row}:{rows[event.row]}")`
- Cause: `_check_event` takes `scope` and `report`, but also grows `scope.ids["cell"]` and `scope.rows`. The log capacity written to the renderer (`log_data["capacity"]`) exists only because the check ran first, and `_show_planned_cast` later reads `ids` that now hold appended cells. Reordering or skipping the check changes the timeline, not only the report.
- Fix: split the `append` bookkeeping into `_count_appended_cell(event, scope)` called by `compile_timeline` before `_check_event`, and document in the name that it changes `scope`. Or rename `_check_event` to `_check_and_track_event`. Keep the order of the calls.

## U3-F9 — A web scene is checked against the unchanged data in four checks and against the changed data in one
- Where: src/services/timeline_compile_service.py:362-380
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `web_template_contract_service.check_motion_frame(scene_data=spec.web_data, report=report, frame=resolution)`
- Cause: `scene_data` is the data after `_adapt_motion_events` (extra `moves` from `hide` and `say`) and after the agenda stops are put in, and `check_scene` receives it. The next checks (`check_motion_frame`, `check_layer_stack_steps`, `check_scene_3d_steps`, `check_hosts_steps`) receive `spec.web_data`, the data before both changes. A motion scene whose `hide`/`say` events were turned into moves is therefore checked for its frame without those moves, and an agenda scene's steps are checked against the designer's stops, not the planner's. Input that breaks it: a motion scene with a `say` event whose target moves outside the frame.
- Fix: pass `scene_data` to the four later checks (the line `scene_data = {**spec.web_data, "stops": ...}` already makes it a superset). If the unchanged data is meant, write one line saying why.

## U3-F10 — Motion events the adapter cannot turn into a move are dropped with no finding
- Where: src/services/timeline_compile_service.py:206-217
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Swallowed error"
- Evidence: `elif action in ("reset_view", "hide", "say", "focus"):` followed by `continue`
- Cause: `hide` with no targets, `say` with targets and no text, and `focus` with no targets reach this branch and vanish, so the worker's event has no effect and nobody is told (the same file refuses the same shapes for diagram scenes with `SPEC_SCHEMA` and `LABEL_TOO_LONG`). The speech text is also cut to 28 characters by a bare number while the diagram's limit is `MAX_SAY_CHARS = 40`, so a text of 40 characters is accepted for one template and cut for the other.
- Fix: keep the silent drop for `reset_view` only; for the other three add a `SPEC_SCHEMA` finding (report is available in the caller, so pass it in). Name the 28 as `MAX_MOTION_SAY_CHARS` beside the other limits.

## U3-F11 — Two entries for one animation overwrite each other without a finding
- Where: src/services/timeline_compile_service.py:260
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `by_animation = {entry.animation: entry.events for entry in spec.animations}`
- Cause: `spec.animations` is a list; a worker that writes two entries for animation 2 gets only the last one's events, and the first entry's events are lost with no finding and no retry. I looked in `schemas/visual_spec.py` for a uniqueness check on `animations` and found only the field (line 241); I did not verify other validators.
- Fix: before building the dict, count the indexes and add `report.add("ANIMATION_MISSING", ...)` (or a duplicate code the project already has) naming the repeated index. Merge the event lists in order if the owner prefers.

## U3-F12 — `_compile_web_timeline` takes ten parameters, four of them unpacked from the plan by the caller
- Where: src/services/timeline_compile_service.py:333-342 and 425-432
- Chain or concern: None.
- Severity: medium
- Category: interface
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Long parameter list" and "Data clump"
- Evidence: `run_dir = plan.run_dir if plan is not None else None`
- Cause: `resource_dir`, `agenda_stop_list`, `run_dir` and `language` all come from `plan` with a `None` fallback written four times in `compile_timeline`, and the docstring of `_compile_web_timeline` must explain each. The default `"en"` repeats `run_command.DEFAULT_LANGUAGE`. `_compile_web_timeline` also returns the `report` its caller already holds.
- Fix: pass `plan: ScenePlanRequest | None` and read the four fields inside with one helper `_read_plan_fields(plan)`; take the default language from the settings module that owns it. Return only the timeline or None and let `compile_timeline` return `(timeline, report)`.

## U3-F13 — The report file and the phase statuses are read and spelled in two ways
- Where: src/cli/run_command.py:297-300 and 439-441 (`json.loads((output_root / SUMMARY_FILE).read_text(...))`), 298, 302, 440, 442, 452 (`"complete"`, `"pending"`, `"incomplete"`, `"blocked"`, `"failed"`); src/graph/nodes/finalize_run_node.py:186-194 (`phase_file_service.read_phase_file`), 60 and 500-502 (`INCOMPLETE_STATUS`, `"failed"`, `"complete"`)
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Two ways to do one thing" and "Magic value repeated"
- Evidence: `if json.loads(report_path.read_text(encoding="utf-8")).get("presenterStage") != presenter_stage.DRAFT:`
- Cause: the finalize node reads phase 6's report through `phase_file_service`, run_command reads the same file with `json.loads` twice and has no handling for a broken file; the status words are plain strings in one file and a constant (`INCOMPLETE_STATUS`) in the other. A change to the report's reader or to a status word must be made in both.
- Fix: in run_command use `phase_file_service.read_phase_file(paths, output_contract.PHASE_NUMBERS["finalize"])` for both reads (catching `MissingPhaseInput` as finalize does) and take the status words from one constants module (for example `models/phase_status.py`); other places that would need changing: run_store_service, work_one_node and the other nodes that spell the same words.

## U3-F14 — The narration speaks a line only to learn its sample rate, and a scene with no animation crashes with an index error
- Where: src/services/narration_service.py:94-96 and 212-213
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `rate = soundfile.info(tts_service.speak_animation(text=animations[0]["text"], language=language,`
- Cause: line 94 speaks the lead-in (or the rest) as a full animation, only to read its rate, and then speaks the lead-in again with `speak_lead_in`; line 212 speaks the first animation with the default mood and speed, so when its mood is not `calm` the line is spoken twice with the speech server (speak_animation caches "once per distinct input", and these inputs differ). Each one is a model call per scene. Also `animations[0]` raises a bare `IndexError` for a scene with no animation, with no slug in the message.
- Fix: ask `tts_service` for the voice's rate through one function (`find_voice_rate(language, voice)` that reads the engine's configured rate or the cached file of the first real call) instead of synthesizing. Until then, pass the animation's own `mood` in line 212 so the call is reused, and add `if not animations: raise ValueError(f"scene {slug} has no animation to speak")`. Other place that would need changing: tts_service.

## U3-F15 — The same decision about which clip to make is spread over two dispatch ladders, and `step` rebuilds `run`'s command line by hand
- Where: src/cli/step_command.py:273-284 and 420-431 (two ladders over `project_service.CONTENT/PLAN/DIRECTION`), 85-103 (`_build_run_args`)
- Chain or concern: None.
- Severity: medium
- Category: complexity
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Type switch repeated in several places" and "Shotgun surgery"
- Evidence: `if step == project_service.CONTENT: code = _make_content(folder, project, words, model, logger)` (the same ladder in `_make_step`)
- Cause: adding a step needs a change in both ladders and in `_make_step`'s sibling `STEP_LABELS`. `_build_run_args` writes a `Namespace` with 18 fields that must match what `cmd_run`, `build_phase_request` and `_resolve_run_input` read (`getattr(args, "profile_name", ...)`, `is_presenter_final`, `is_voice_check_on` are missing and rely on the `getattr` defaults), so a new attribute read directly in `run_command` breaks `step` at the next run only.
- Fix: one dict `STEP_MAKERS = {CONTENT: ..., PLAN: ..., DIRECTION: ..., FINISH: ...}` taking `(folder, project, is_change, words, model, logger)`. For the namespace, build it from `run_command`'s own parser defaults (a `run_command.build_default_args(**overrides)` helper). Other file that would need changing: src/cli/run_command.py (the helper).

## U3-F16 — Calls break the owner's argument rules in several places
- Where: src/cli/run_command.py:182-187 (several arguments per line), 474-476, 534, 554 (positional); src/cli/step_command.py:182, 188, 208-211, 218, 242-243, 276 (`_make_scene(folder, project, slug, "", model, logger)`), 114 (`reset_run_to_phase(output_root, phase, True)`, a positional flag); src/graph/nodes/finalize_run_node.py:389-390 (dict comprehension inside the `AssemblySettings(...)` call); src/services/narration_service.py:229-231 (conditional expression inside the call); src/cli/step_command.py:121-122, 132-133, 143-146, 155-159, 172-175, 225-230 and src/services/narration_service.py:71-75 (parameters not aligned under the first one)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Pass every argument by name, one per line when the call wraps" and "Build a loop or a choice on the line above the call"
- Evidence: `gain_db=narration.foreign_line_gain_db if animation_language != language`
- Cause: the call sites differ from the style of the neighbouring calls in the same files, and a positional `True` in `reset_run_to_phase(output_root, phase, True)` does not say what it switches.
- Fix: build `avatar_look_dict`, `gain_db` and the redo reason on the line above the call and pass them by name; give each wrapped call one argument per line; name the arguments of `_make_scene`, `_make_step`, `cmd_run`, `reset_run_to_phase`; align the signatures named above.

## U3-F17 — Containers are named with the plural of what they hold
- Where: src/graph/nodes/finalize_run_node.py:89 (`clips`), 216 (`presenter_clips`), 354 (`character_clips`); src/services/narration_service.py:208 (`pieces`, `timed_animations`), 304 (`characters`), 311 (`scenes`); src/services/timeline_compile_service.py:202 (`kept`, `moves`), 442 (`events`), 448 (`rows`, `members`); src/cli/run_command.py:422-424 (`written`, `blocked`, `counts`), 310 (`numbers`)
- Chain or concern: None.
- Severity: low
- Category: naming
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Name data for what it holds" ("A container ends with its type (owner's rule): `customer_list`, `fault_dict`, `score_array`, never `customers`.")
- Evidence: `clips = []`
- Cause: the rule names a type suffix for every container, and the files mix `clip_list`, `speaking_list`, `shown_first` and `clips`, so a reader cannot tell a list from a dict by its name (`rows` is a dict of counts in timeline_compile_service.py:448, a list of rows elsewhere in the same file).
- Fix: rename to `clip_list`, `presenter_clip_dict`, `character_clip_dict`, `piece_list`, `timed_animation_list`, `character_list`, `scene_list`, `move_list`, `event_list`, `row_count_dict`, `member_dict`, `written_list`, `blocked_list`, `count_dict`. Other places: `EventCheckState.rows` and any caller reading `final["written"]` keep their key names.

## U3-F18 — Docstrings and comments carry the history of the fix
- Where: src/services/timeline_compile_service.py:197-201 (`Designers wrote them in rounds 12 and 13`), 222-225 (`round 13's intro, four attempts`), 262-264, 351-353; src/graph/nodes/finalize_run_node.py:81-83 (`a round's video once showed four text cards`), 330-331; src/cli/run_command.py:229-231 (`once sent its pictures to the model host`)
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write every docstring in the owner's plain words" ("No history and no defence: never 'which this replaces', 'the old version did'.")
- Evidence: `Designers wrote them in rounds 12 and 13 (`hide`, `focus`, `say`), and whole scenes were refused, one finding at a time, for each; what they meant is plain.`
- Cause: the docstring says what happened in a past round, not what the function gives; the next reader cannot tell which part is still true.
- Fix: reduce each docstring to one line ("Give me a motion scene's data and events with the diagram's `hide`, `say` and `focus` read as moves; `reset_view` is dropped"), and keep a short reason in a comment on the line where the code needs one.

## U3-F19 — Work repeated for every clip that is the same for the whole run
- Where: src/graph/nodes/finalize_run_node.py:171-176 (`_read_template` parses `timeline.json`), called at 218, 270 and 375 for the same clip; 220 (`video_format_service.read_format(run_input)` inside the clip loop); 215, 264, 364, 380 (`output_root / WORK_DIR_NAME / PRESENTER_DIR_NAME` written four times); 87 and 332 (the outline is read twice)
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop" and "Magic value repeated"
- Evidence: `is_tall = video_format_service.read_format(run_input) == video_format.SHORTS`
- Cause: every call re-reads a JSON file or re-derives a value that does not change within the phase; the four copies of the presenter folder path must change together.
- Fix: build `template_by_slug = {clip["slug"]: _read_template(clip) for clip in clips}` once in `_assemble_video` and pass it; compute `is_tall` before the loop at line 217; add `_find_presenter_dir(ctx)` returning the folder; pass the outline in from `_assemble_video`.

## U3-F20 — A language the settings do not know raises a bare KeyError
- Where: src/services/narration_service.py:155
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Error without the context to act on it"
- Evidence: `narration.chars_per_second[language]`
- Cause: a script language that has no entry in `narration.chars_per_second` fails with `KeyError: 'fr'` and nothing says which setting to change (the neighbouring Kokoro path was just changed to name its setting). `build_pace` is also a public function placed between the private helpers (line 150), against the file order the owner asks for.
- Fix: look the language up with `.get` and raise a `NarrationUnavailable`-style error naming `narration.charsPerSecond` and the supported languages; move `build_pace` below the private helpers.
