Read: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, critic-rubric.md, stacks/python.md, stacks/generic-project.md, C:/Users/Khale/.claude/CLAUDE.md (as loaded), C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md, src/services/scene_build_service.py, tall_check_service.py, tool_index_service.py, web_template_contract_service.py, spec_edit_service.py, video_format_service.py, request_folder_service.py, run_operations_service.py, validation_service.py; callers read in part: src/services/timeline_compile_service.py (lines 340-385), src/utils/request_markdown_utils.py (split_sections), src/cli/render_scene_command.py (stamp)

## U12-F1 — An edit with an unknown or missing `op` is accepted and does nothing, so the answer is reported as applied
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/spec_edit_service.py:33-52 and :87-95
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Refuse guesses" (an answer that names nothing it can be applied to is refused by name); the module's own docstring "One edit that names something the spec lacks refuses the whole answer"
- Evidence: `op = edit.get("op")` ... `elif op == "set_field" and (...)` (no branch for any other op)
- Cause: `_check_targets` has no `else`, so `{"op": "replace_line", ...}` (a misspelled op) passes the check; `apply_spec_edits` then matches no branch, `edited` equals `spec`, `VisualSpec.model_validate` passes, and the caller gets `(spec, [])` as a successful repair that changed nothing. The repair loop cannot tell the worker its edit was ignored. An edit with no `op` key is worse: `edit["op"]` at line 87 raises KeyError.
- Fix: in `_check_targets`, add a final `else` that refuses with `EDIT_INVALID` naming the edit position and the op written, listing the five allowed ops (a module constant); refuse a missing `op` the same way. Do this before line 87 so `edit["op"]` is safe afterwards. The caller's tests of refused edits may need one case for an unknown op.

## U12-F2 — A malformed number in an edit crashes the check with ValueError/TypeError instead of refusing it
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/spec_edit_service.py:35, :43, :58-63, :91-92
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Validate files separately from consuming them"; module docstring "Pure: a spec and edits in, the edited spec or the findings out."
- Evidence: `elif not lowest <= int(edit.get("line") if edit.get("line") is not None else -1) <= len(source_lines):`
- Cause: the edits come from a model's answer. `{"op": "replace_animation", "animation": "two"}`, `"line": "3a"` or `"animation": [1]` makes `int(...)` raise, so the pure function throws instead of returning findings and the whole repair step dies. `int("2")` is accepted silently while `int(2.7)` truncates to 2, so a wrong number is applied to a different line than the model named.
- Fix: add one helper `_read_whole_number(value)` returning an int or None (accept `int` that is not `bool`, and a digit-only string; refuse floats with a fraction), and refuse with `EDIT_INVALID` when it returns None. Use it in `_check_targets`, `_rewrite_source` and `apply_spec_edits` so each number is parsed once.

## U12-F3 — The render cache is published file by file, so an interrupted or concurrent render leaves a cache entry that hits with a missing or half-written file
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/scene_build_service.py:74-100
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write a record that must survive a kill as it changes"; rubric / "Resource not released on failure"
- Evidence: `if (cached / "video.mp4").is_file() and (cached / scene_validator.LAYOUT_REPORT_FILE).is_file():`
- Cause: after a successful render the entry folder is created and `video.mp4`, the layout report and then the times file are copied one by one into it. A process killed or a disk full between the copies leaves a folder where both checked files exist but the layout report is half written, or the times file is missing for a Manim scene (the hit then copies no times file and the cue check later reads nothing, or a stale one from the scene folder). Two runs rendering the same key at once write the same files at the same time.
- Fix: copy into a sibling `cached.with_name(cached.name + ".tmp-<pid>")` folder, then `os.replace` it onto `cached` (ignore the loss when another run won). Keep the hit test as it is. Nothing outside this file changes.

## U12-F4 — `draw_chalkboard_scene_again` restores the old timeline only when the render reports failure, not when it raises
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/scene_build_service.py:346-370
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Give every outcome its own state"; the function's own docstring "A render that fails leaves the scene's earlier clip and timeline as they were."
- Evidence: `json_store_utils.write_json(timeline_path, timeline)` then `outcome = _render_with_cache(scene_dir, timeline, None)` then `if not outcome["ok"]: timeline_path.write_text(old_timeline, encoding="utf-8")`
- Cause: `_render_with_cache` (a copy from the cache, the render process, `media_probe_service.probe_media`) can raise `OSError` or `RuntimeError`; the new timeline then stays on disk beside the old clip, so the folder holds a timeline its video was not rendered from, and the docstring's promise is false. A render that fails after overwriting `video.mp4` also leaves a new clip (the docstring covers the clip too, the code does not).
- Fix: wrap lines 361-366 in `try/except Exception` that restores the old text and re-raises (`try/finally` with an `is_rendered` flag), and make the failure branch use the same restore. Keep a copy of `video.mp4` beside the old timeline text if the render may overwrite it (check `scene_render_service.render_scene` first; that file is outside this review).

## U12-F5 — `lru_cache` hands every caller the same mutable dict, and the contracts are never read again in a long-running process
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/web_template_contract_service.py:58-66, :83-89, :268-271, :322-325
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Hidden module or global state"
- Evidence: `@lru_cache(maxsize=1)` / `def load_web_template_contracts() -> dict[str, WebTemplateSpec]:`
- Cause: `load_web_template_contracts`, `load_models_3d_catalog` and `load_hosts_catalog` return the cached object itself. One caller that does `catalog["vehicles"].append(...)` or `contract_dict.pop(...)` changes the answer for every later caller, and `tool_index_service.render_tool_index` builds `list(contract.actions)` from it. In the control plane or a test run that stays up, an edited `.contract.json` or catalog is never picked up, and the cache cannot be cleared by name from outside (it is on three functions).
- Fix: return `types.MappingProxyType` / `frozenset`-style read-only views, or document read-only and add one `clear_contract_caches()` that calls `cache_clear()` on the three functions; tests that rewrite a contract call it. A name-only addition, no behaviour change for current callers.

## U12-F6 — `check_scene` decides whether to go on from the whole report, so findings added earlier by the caller silently skip its id and event checks
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/web_template_contract_service.py:414-420 (callers: src/services/timeline_compile_service.py:367-375 repeat the same `if report.ok` ladder)
- Chain or concern: None.
- Severity: medium
- Category: coupling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Argument mutated unexpectedly"
- Evidence: `if not report.ok:` / `return`
- Cause: the function means "the schema check of this call found errors", but reads "the shared report has any error". With a report that already holds a finding from an earlier compile step, the schema errors found here are added and the duplicate-id and unknown-target checks never run, so the scene is repaired one finding group at a time (the history comments at the call site describe exactly that). The same `report.ok` test sits at the head of every `check_*_steps` call in the caller, so the order of calls decides what the worker is told.
- Fix: inside `check_scene` count findings before and after the schema loop (a local `error_count_before = len(report.findings)`; use the real attribute of `ValidationReport`) and return only when the schema loop added some. Check the attribute name in `models/validation_report.py` first.

## U12-F7 — A crashed validator is logged without its traceback, so the playbook bug the finding points at cannot be found
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/validation_service.py:223-231
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Catching too broadly" and "Error without the context to act on it"
- Evidence: `ctx.log.error(f"the validator for {request.job_kind!r} crashed: {type(exc).__name__}: {exc}")`
- Cause: the finding says "this is a playbook bug", but the only trace is the exception's type and text: `KeyError: 'timing'` names no file or line. The wrapper also turns the deliberate `KeyError("no validator for job kind ...")` from `validate` into the same crash finding, so the unknown-kind guard the comment above calls "the one failure this whole design exists to prevent" is reported as an artifact finding that the retry loop treats as unrepairable instead of failing the run.
- Fix: log with `ctx.log.exception(...)` (or `exc_info=True`) so the traceback is stored; in `validate_or_report_crash` call `VALIDATORS.get(request.job_kind)` first and let the unknown-kind error rise, catching only around the validator call. Keep `CRASH_CODE` and the report shape as they are.

## U12-F8 — Containers are named for what they hold, not with their type, against the owner's naming rule
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_operations_service.py:54-69, :76-87; src/services/spec_edit_service.py:19-103 (`findings`, `edits`, `source_lines`, `replaced`, `deleted`, `inserted`, `lines`, `kept`); src/services/web_template_contract_service.py:168-176 (`sizes`, `places`, `ids`), :281-285 (`catalog`), :341 (`steps`), :133 (`named`, `steps`); src/services/scene_build_service.py:131-148 (`end_seconds`, `frames`, `mid_frames`, `messages`, `refused`); src/services/request_folder_service.py:45 (`blocks`)
- Chain or concern: None.
- Severity: medium
- Category: naming
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Name data for what it holds" ("A container ends with its type (owner's rule): `customer_list`, `fault_dict`, `score_array`, never `customers`.")
- Evidence: `rows = chat_model_service.describe_roles()` and `lines = []`
- Cause: the rule is broken in the first lines of every file, while the same files elsewhere follow it (`known_id_set`, `unknown_list`, `block_list`, `character_list`); a reader cannot tell a list from a dict from a set at the use site (`sizes[object_id]` is a dict, `places` a list of tuples, `named` a list).
- Fix: rename by the pattern already used in these files: `row_list`, `line_list`, `result_list`, `finding_list`, `edit_list`, `source_line_list`, `replaced_dict`, `deleted_set`, `inserted_dict`, `size_dict`, `place_list`, `id_list`, `step_list`, `message_list`, `frame_list`. A rename inside each function; keyword names of public signatures (`edits`, `findings`, `events` in `apply_spec_edits`, `check_*`) are used by callers and tests and move in a separate pass over those callers.

## U12-F9 — `web_template_contract_service` holds five jobs that change for different reasons
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/web_template_contract_service.py:46-66 (loading), :109-148 (id path resolving), :151-265 and :274-383 (four templates' own rule checks: motion, layer_stack, agenda, scene_3d, hosts), :386-460 (generic contract check)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Module with several reasons to change"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Make every module name state its role"
- Evidence: `MODELS_3D_CATALOG_FILE = config.PLAYBOOK_ROOT / "assets" / "models-3d" / "catalog.json"   # scene_3d's names and moves`
- Cause: the module is named for the contract file, but a new motion rule, a new hosts rule and a new id-path form each land here; its own docstring describes only the contract reading. Module-level constants for templates sit between functions (`RECORDING_MEDIA` at 69, `MOVE_KINDS` at 41), and the caller carries an if-ladder per template that mirrors the five blocks (shotgun surgery for a new template with its own checks).
- Fix: keep this module for loading, `resolve_ids` and `check_scene`; move the per-template checks to their own module (for example `web_template_step_check_service.py`) with their catalog loaders and constants, and update `timeline_compile_service.py` and the tests that call `web_template_contract_service.check_motion_frame` and the other four. A pure move.

## U12-F10 — Magic strings and a duplicated fault code in `validation_service`, and a damaged `validation.json` is skipped without a word
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/validation_service.py:111-116, :128-129
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Magic value repeated"; python.md (stack) / "Paths built from strings"; rubric / "Swallowed error"
- Evidence: `for validation_file in (run_dir / "work" / slug).glob("attempt-*/validation.json"):` and `finding.get("code") == "CAST_REFUSED"`
- Cause: `scene_validator.CAST_REFUSED` already names the code (line 26 of that file, and this module imports `scene_validator`), yet it is spelled out twice here; the folder layout `work/<slug>/attempt-N/validation.json` is written by another module and assumed here, so a change to where attempts are stored makes `is_cast_refusal_binding` return True forever with no error. A `validation.json` that cannot be read is skipped by `except (OSError, ValueError): continue` with no message, and a file whose root is a list raises AttributeError at `.get("findings", [])`.
- Fix: use `scene_validator.CAST_REFUSED`; take the folder names from the module that writes them (find it with a search for `validation.json`; add the two names as constants beside it or in `output_contract`); log one warning line with the file name for an unreadable file; wrap the `.get` result in an `isinstance(..., dict)` test.

## U12-F11 — Hand-edited text and JSON files are read as plain UTF-8, so a byte-order mark from a Windows editor breaks them
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/request_folder_service.py:134; src/services/tool_index_service.py:57; src/services/web_template_contract_service.py:47, :271, :325
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Read a text file people edit by hand with a byte-order mark allowed" (`encoding="utf-8-sig"`); `src/config.py:519` already does this for the settings file
- Evidence: `section_dict = request_markdown_utils.split_sections(request_file.read_text(encoding="utf-8"))`
- Cause: `request.md` is the file the owner edits by hand; a Windows editor or PowerShell redirect saves it with a mark, and the first line then starts with `\ufeff`. `json.loads` of `tool_groups.json`, the contracts and the catalogs fails with "Unexpected UTF-8 BOM" for the same reason, and the message names no file.
- Fix: read all five with `encoding="utf-8-sig"`. Add the file path to the JSON errors in `_read_contract` and `load_use_cases` (catch `ValueError`, raise it again naming the path).

## U12-F12 — A request's length of `nan` or `inf` passes the check and reaches the run as the duration
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/request_folder_service.py:107-122
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Reject legal values that make loops stop advancing"
- Evidence: `if length_s <= 0:`
- Cause: `float("nan") <= 0` is False and `float("inf") <= 0` is False, so `Length: nan` or `Length: inf` returns the value as `durationSeconds`; everything that divides or sorts by it later gets a NaN. The `except ValueError` that assigns 0.0 only to fall into the `raise` below is a detour: the sentinel exists to jump to a line two lines away.
- Fix: replace lines 113-121 with one `try/except ValueError` that raises `BadTarget` directly, and test `math.isfinite(length_s) and length_s > 0`.

## U12-F13 — External `ffprobe` and `ffmpeg` calls have no time limit and their error text is lost; a decoded image is opened without a context manager
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tall_check_service.py:154-158, :168, :171-172, :182-184
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / "File or lock opened without a context manager"; critic-rubric.md / "Error without the context to act on it"
- Evidence: `return measure_frame(Image.open(still))`
- Cause: `check=True` turns any failure into `CalledProcessError: ... returned non-zero exit status 1` with no file, no second and no ffmpeg message (ffmpeg's stderr goes to the console, not the exception); a stuck ffmpeg on a broken clip hangs the check for ever. `Image.open(still)` at lines 168 and 174 is never closed by the code, it relies on Pillow closing after `convert`; on Windows the temp folder cannot be deleted while a handle is open.
- Fix: one helper `_run_media_tool(args, what)` that calls `subprocess.run(..., capture_output=True, text=True, timeout=<module constant>)` and raises `RuntimeError(f"{what} failed: {stderr[-300:]}")`; use `with Image.open(still) as picture: return measure_frame(picture)`.

## U12-F14 — The settle loop re-extracts the frame the next sample is about to extract, and extraction reuses a stale still when ffmpeg writes nothing
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tall_check_service.py:182-186, :197-207, :223-230
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `while not best[1].is_filled and later <= seconds + SETTLE_WINDOW_S and later < duration:`
- Cause: `later` reaches `seconds + 2.0`, which is exactly the next sample's time (SAMPLE_EVERY_S is 2.0), so an unfilled sample costs a second `ffmpeg` call and measure of the same still name `<s>.png` that the next iteration extracts again. Because `-y` overwrites but a failed extraction writes nothing, `still.is_file()` then answers True from the earlier file and the "no frame there" end of the video is missed for that second.
- Fix: delete the still before the ffmpeg call (`still.unlink(missing_ok=True)`) so `is_file()` means "this extraction produced it"; stop the window before the next sample (`later < seconds + SETTLE_WINDOW_S`, or keep the measured frame in a dict by second and reuse it).

## U12-F15 — The module docstring and a comment name the wrong index file and folder
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tool_index_service.py:4-6 and :22-23
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Comment that is now wrong"
- Evidence: `(`agent-context/contracts/tool-index.md`) is that file with each home tool's actions added`
- Cause: the code writes `config.AGENT_CONTEXT_DIR / "base" / "tool-index.md"`, and the link built by `_render_home_line` is `../contracts/...`, which only works from `base/`. A maintainer who follows the docstring looks in `contracts/` and finds nothing.
- Fix: change the docstring to `agent-context/base/tool-index.md` and say the catalogues are one folder over in `contracts/`.

## U12-F16 — Generated and template files are written with the platform's line endings and with a plain `write_text`
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tool_index_service.py:138; src/services/request_folder_service.py:62, :75
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md / "Consistency with neighbours"; python.md (stack) lists no rule, the owner works on Windows (platform of this repository)
- Evidence: `TOOL_INDEX_FILE.write_text(render_tool_index(), encoding="utf-8")`
- Cause: on Windows `write_text` turns each `\n` into `\r\n`, so `mvs export-schemas` rewrites the committed index with different line endings than a Linux run (a diff of every line), and the folder's `request.md` gets CRLF while `split_sections` patterns elsewhere may expect `\n`. `write_tool_index` also assumes `agent-context/base/` exists and fails with FileNotFoundError otherwise.
- Fix: open with `newline="\n"` (use `path.open("w", encoding="utf-8", newline="\n")`) in these three places, and `TOOL_INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)` before the write.

## U12-F17 — `describe_models` crashes on an empty role list, and the exit codes 0, 1 and 2 are bare numbers
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/run_operations_service.py:57 and :29-47, :56, :69, :87
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug" and "Magic value repeated"
- Evidence: `width = max(len(row["role"]) for row in rows)`
- Cause: when `describe_roles()` returns no rows, `max()` raises `ValueError: max() arg is an empty sequence` and the CLI prints a traceback instead of a line. The numbers `0`, `1`, `2` in `OperationResult(2, ...)` are repeated eleven times with three meanings (done, a host is down, refused), written as bare positional arguments.
- Fix: `max((len(...) for ...), default=0)` or return `OperationResult(0, ["no model roles are configured"])` first; add module constants `EXIT_OK = 0`, `EXIT_FAILED = 1`, `EXIT_REFUSED = 2` and pass `exit_code=` by name if the dataclass field has that name (check `models/operation_result.py`).

## U12-F18 — The same validator body and the same scene-check request are written twice
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/validation_service.py:62-72 and :132-157
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"
- Evidence: `return script_validator.validate_script_file(ctx.paths, run_input_service.read_run_input(ctx.paths.output_root))`
- Cause: `_validate_script_file` and `validate_script_by_code` have identical bodies (one with the table's three parameters, one with only `ctx`); a change to the arguments of `validate_script_file` must be made twice. `_validate_scene` and `validate_rerendered_scene` both build a `SceneCheckRequest` from the same four values (`slug`, `scene_duration`, `fps`, `min_text_px`).
- Fix: make `_validate_script_file` call `validate_script_by_code(ctx)`; add `_build_scene_check_request(ctx, request, **extra)` for the shared four fields. `validate_rerendered_scene` and `validate_script_by_code` keep their names (public, in `__all__`).

## U12-F19 — The renderer's hash reads every renderer file on each scene render, and the direction file is parsed twice
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/scene_build_service.py:58-71, :79 and :161-177, :191-198
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `digest.update(path.read_bytes())`
- Cause: `_render_with_cache` runs once per scene and per retry, and each call walks `renderer_web` with `rglob("*")` and hashes every `.js`, `.css`, `.html`, `.json` file and every Manim `.py`, although nothing in a run changes them; a run of 30 scenes with retries hashes the whole tree dozens of times. `_read_video_style` and `_read_video_colours` each read and parse the same `DIRECTION_FILE`. The `except (OSError, ValueError)` of both misses `AttributeError` when the file holds a JSON list.
- Fix: cache the hash per `template_name` for the process (`lru_cache` on `_compute_renderer_hash(template_name)`; tests that edit renderer files clear it), and read the direction file once in a `_read_direction(output_root) -> dict` that both helpers use and that returns `{}` for anything that is not a dict.

## U12-F20 — Comments carry the history of a round, a scene or a past fault instead of the reason
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/web_template_contract_service.py:159-161 ("round 16's scene 4: 18 to 30% of the height") and :440 ("round 12 refused two scenes for a `say` event"); src/services/tall_check_service.py:40-44 ("a title's photo stopped 230 px above the bottom, a cream strip the owner saw at once"); src/services/scene_build_service.py:59-62, :129-130, :190-191
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write every docstring in the owner's plain words" ("No history and no defence: never 'which this replaces', 'the old version did'. Why a line exists goes in a comment on that line, only when the code cannot say it."); critic-rubric.md / "Comment that is now wrong"
- Evidence: `# round 12 refused two scenes for a `say` event: a speech bubble, a hop or a pulse is a move, never an event`
- Cause: "round 16" and "round 12" mean nothing to a maintainer who was not in those sessions and become wrong as soon as the rounds are renumbered; the reason (a speech bubble is a move, not an event) is in the same sentence and is enough on its own.
- Fix: keep the reason, drop the round, scene and size-of-the-fault story: `# a speech bubble, a hop or a pulse is a move, never an event` and `# a tall video is judged on how much of the screen its picture covers: a few things on a plain colour fill under a third of it`. The same in the other places listed.
