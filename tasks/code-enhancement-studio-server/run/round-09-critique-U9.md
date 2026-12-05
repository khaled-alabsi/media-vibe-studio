Read: src/services/final_review_service.py, src/services/fact_check_service.py, src/services/casting_service.py, src/services/avatar_look_service.py, src/services/image_wire_service.py, src/services/chain_dispatch_service.py, src/services/post_call_service.py, src/services/model_endpoint_client.py; for context: src/services/media_probe_service.py (extract_frames), src/services/presenter_wire_service.py, src/models/picture_request.py, src/utils/json_store_utils.py, tests/cases/test_direction_plan.py (grep only)

Rules ranked: owner rules (C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md) above C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md and stacks/python.md, stacks/generic-project.md.

## U9-F1 — A casting second call that gives no answer silently drops every recast look, while the log says "looks kept as they are"
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/casting_service.py:253 and :199-209
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / defect / Suspected bug; module docstring "A call that gives no answer judges nothing: the plan and the scene go on as they were."
- Evidence: `second_dict = _call_casting_agent(ctx, second_inputs, "direct", None, 2) or {}`
- Cause: `_call_casting_agent` returns None on no answer and logs "looks kept as they are". The `or {}` turns that into "second look judged nothing". `_decide_final_looks` then takes the last `else` branch (new_look set, second None, id not in failed_dict) and sets `final_look = ""`. With the input "first call recasts member `ship`, second call times out", the member ends with no look at all and is drawn by its name only, the opposite of the logged and documented behaviour.
- Fix: keep the None (`second_dict = _call_casting_agent(...)`), and in `_decide_final_looks` take a `second_answered: bool`; when the second call gave no answer, set `final_look = entry["look"]` (the first look, as the docstring promises) or the new look, and say which in the log. Both decisions are inside this file; `tests/cases` for casting need a case for it.

## U9-F2 — `invoke_chain` turns every exception into a rejected attempt and keeps no traceback
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/chain_dispatch_service.py:327-329
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: critic-rubric.md / error-handling / Catching too broadly; stacks/python.md / Bare or broad except that continues
- Evidence: `except Exception as exc:  # noqa: BLE001 (a host that refused is a rejected attempt, not a dead run)`
- Cause: the comment names one case (a host that refused), but a `TypeError` or `KeyError` from the wiring of `structured_chain_runner` is caught the same way and read as "a bad model"; the module docstring says wiring errors must raise "and both read as a bad model rather than as bad wiring". Only `type: message` survives, so a bug in the runner cannot be located from the call log.
- Fix: catch the host/transport errors the runner raises (its own error type plus `OSError`/`TimeoutError`), let programming errors rise; if the broad catch must stay, put `traceback.format_exc()` into `detail` or log it at debug level. Name the runner's exception type in the comment.

## U9-F3 — The API key is sent to any absolute URL a server answers with
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/model_endpoint_client.py:26-33 and :69-75
- Chain or concern: None.
- Severity: medium
- Category: security
- Rule: critic-rubric.md / security / Untrusted input reaching a command, query or path
- Evidence: `return path                                           # a full address a server gave (a job's status URL)`
- Cause: `_build_url` returns a server-supplied `http(s)://` address untouched and `_send` then adds `Authorization: Key|Bearer <key>` to it. A status or response URL pointing to another host (or `http://`) sends the secret there. `urllib` also keeps the Authorization header across redirects.
- Fix: in `_send`, add the Authorization header only when the URL's scheme and host equal `endpoint.base_url`'s (`urllib.parse.urlsplit`); otherwise send none, or raise `ModelEndpointError`. Check `presenter_wire_service._read_fal_address` (other file) for fal's real hosts before choosing between "no header" and "refuse".

## U9-F4 — A refusal in any JSON shape other than `{"error": ...}` is reported as the detail "None"
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/model_endpoint_client.py:50-60
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: critic-rubric.md / error-handling / Error without the context to act on it
- Evidence: `error = json.loads(text).get("error")` then `return str(error.get("message", error) if isinstance(error, dict) else error)[:ERROR_DETAIL_CHARS]`
- Cause: for the input body `{"detail": "model not found"}` (FastAPI-style, and several local servers) `.get("error")` is None and the function returns the string "None", throwing away the server's text. For a JSON list body, the `except` returns the text, so the two non-standard shapes behave differently.
- Fix: when `error` is None return `text[:ERROR_DETAIL_CHARS] or refused.reason`; also close the error (`refused.close()` in a `finally`) after reading.

## U9-F5 — A read that fails mid-answer escapes as a raw exception, not a `ModelEndpointError`
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/model_endpoint_client.py:78-86
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/projects/media-vibe-studio/src/services/model_endpoint_client.py module docstring "A request that fails says the URL it called and the HTTP status the server answered, or that nobody answered."
- Evidence: `except (urllib.error.URLError, TimeoutError, ConnectionError) as unreachable:`
- Cause: `response.read()` can raise `http.client.IncompleteRead` (a server that cuts a long image or clip download) or `ssl.SSLError`; neither is in the tuple, so the caller that catches `ModelEndpointError` gets a bare exception without the URL.
- Fix: catch `(urllib.error.URLError, http.client.HTTPException, OSError)` (OSError covers timeouts, resets and SSL), keeping the `reason` extraction; `HTTPError` stays caught first.

## U9-F6 — The picture server refuses seed 0 and negative seeds, but the client's own default seed path allows them
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/image_wire_service.py:25-33 (also :53)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: critic-rubric.md / defect / Suspected bug
- Evidence: `if isinstance(value, bool) or not isinstance(value, int) or value <= 0:`
- Cause: one function reads `seed`, `steps` and `size`-like counts. A request `{"seed": 0}` is refused with "must be a whole number above zero", yet `build_picture_request_body` writes any non-None seed (`if request.seed is not None`) and `PictureRequest.seed` is any int, so a client that sets seed 0 builds a body its own server rejects. Seed 0 is valid for the diffusion generators (`torch.Generator.manual_seed(0)`).
- Fix: give `_read_integer_field` a `minimum` argument (`seed`: 0 or no lower bound, `steps`: 1) or read `seed` through its own check; keep the bool test.

## U9-F7 — `_read_size` raises `ValueError` for a digit string `int()` cannot read
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/image_wire_service.py:36-44
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: critic-rubric.md / defect / Suspected bug
- Evidence: `if not (width.isdigit() and width == height and int(width) > 0):`
- Cause: `str.isdigit()` is True for "²", so `"²x²"` passes the test and `int("²")` raises a plain `ValueError`, not `PictureRequestRefusedError`; every other bad input is refused by name.
- Fix: use `width.isdecimal()` (and `isascii()` if only ASCII is wanted); the same file's `guidance` check (line 71-73) also accepts `nan` and `inf` from JSON, add `math.isfinite`.

## U9-F8 — The same "sub-call" sequence is written three times, with its own wording each time
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/final_review_service.py:258-268; src/services/fact_check_service.py:52-67; src/services/casting_service.py:156-168
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: critic-rubric.md / duplication / Logic duplicated in places that must change together
- Evidence: `call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)` followed by `if result.parsed is None: reason = call_log_service.record_unanswered_sub_call(...)`
- Cause: build the messages, `invoke_chain`, write call metrics, on no answer record it and log a warning, then count `severity == "major"` issues. Each place changes together (a new field in `where`, a new metric) and each already differs slightly (positional vs named arguments, `result.parsed.get("issues", [])` read twice in final_review, once in fact_check). The picture critic in other files likely repeats it.
- Fix: add to `chain_dispatch_service.py` (in scope) `invoke_sub_call(ctx, request, role, where) -> dict | None` that does the invoke, metrics and the unanswered record and returns the parsed dict or None; callers keep only their own warning text. Add `count_major_issues(issue_list)` beside it for the two `major = sum(...)` lines.

## U9-F9 — `review_cuts` mixes reading inputs, deciding face layout, building the request and recording the answer
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/final_review_service.py:226-271
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: critic-rubric.md / structure / Function doing several jobs at different levels; ~/.agents/skills/_usecases/programming/python.md / "Build a loop or a choice on the line above the call"
- Evidence: `"face_animations": build_face_animations(clips=clips, timing=timing, direction=direction, faces=VideoFaceSpec(presenter=presenter,`
- Cause: a 45-line function reads five files, builds a `VideoFaceSpec` and a call to `build_face_animations` inside the dict that is inside the `AttemptRequest(...)` call (three levels of call in one expression), then runs the call, logs and writes. The owner rule asks for a computed value on the line above the call.
- Fix: extract `_read_review_inputs(ctx)` (run_input, characters, presenter, direction) and `_build_request(...)`; build `faces = VideoFaceSpec(...)` and `face_animations = build_face_animations(...)` on their own lines before the request.

## U9-F10 — `is_faced` is passed as `is_tall`, and the name says something else
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/final_review_service.py:244-255
- Chain or concern: None.
- Severity: medium
- Category: naming
- Rule: critic-rubric.md / naming / Name that says the opposite of what the code does
- Evidence: `is_faced = (run_input["outputKind"] == output_kind.VIDEO` ... `is_tall=is_faced)`
- Cause: the value is "a narrated video in the tall format", the comment says "faces are made ... only in a narrated tall video", and it is stored in a field called `is_tall`. A reader of `VideoFaceSpec` takes `is_tall` as the video's shape; a wide narrated video can never reach this, so the field really means "faces apply".
- Fix: rename the local to `is_tall_video_with_faces` and, if `VideoFaceSpec` is owned elsewhere, leave the field and say in the comment that `is_tall` here includes "narrated"; or ask the owner of `models/video_face_spec.py` to rename it (other file).

## U9-F11 — The accepted-clips filter and the scene-by-slug table are rebuilt in every function of final_review_service
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/final_review_service.py:108-109, 142, 159-161, 178, 184, 207-209
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: critic-rubric.md / duplication / Logic duplicated in places that must change together
- Evidence: `accepted = [clip for clip in clips if not clip["isFallback"]]`
- Cause: five copies of "an accepted clip" (the `isFallback` key) and three copies of `{scene["slug"]: scene for scene in timing["scenes"]}`; `build_review_pictures` computes each scene's length as `animations[-1]["end"]` and `build_scene_stills` computes the middle from the same expression, so a change in what "the scene's end" means must be made in three places.
- Fix: add `_list_accepted(clips)`, `_index_scenes(timing)` and `_read_scene_end(scene)` as private helpers above the builders and call them; behaviour is unchanged.

## U9-F12 — Casting module holds two jobs and `_choose_cast_looks` is one long numbered function
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/casting_service.py:215-275 and :391-458
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: critic-rubric.md / structure / Long function; / Module with several reasons to change
- Evidence: `# 1. the cast members with a look, each turned into the picture a viewer would see`
- Cause: phase 4's cast casting (read files, make stills, two agent calls, write plan and record, log) and phase 5's per-scene object check (judged/kept/refused files, repeated refusals, stills, call, three writes) share one 458-line module and share only `_call_casting_agent`. `check_scene_objects` is 68 lines with inline state files, and `_choose_cast_looks` is 60 lines with four numbered steps that name the helpers they should be.
- Fix: extract steps 3 and 4 of `_choose_cast_looks` (`_build_recast_entries`, `_write_cast_looks`, `_log_cast_result`); extract `_load_judged_state` and `_save_judged_state` from `check_scene_objects`. Splitting the module into two files is the larger change; list it for a later round.

## U9-F13 — `check_scene_objects` rereads the files it just read and recomputes a set per entry
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/casting_service.py:414-415, 427, 445
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: critic-rubric.md / performance / Repeated work in a loop
- Evidence: `for entry in pictured if _build_judged_key(entry) not in judged | set(refused_dict)]`
- Cause: `judged | set(refused_dict)` builds a new set for every entry; line 445 `_read_judged(judged_path)[0]` rereads the file read at line 414 (the scene's own judged set, before `|= _read_kept` mixed in the kept ones, which is the reason; undocumented). `_build_judged_key(entry)` runs three times per entry.
- Fix: compute `already = judged | set(refused_dict)` once; keep `scene_judged` from the first read before merging the kept set (`scene_judged = set(judged)` before line 415) and drop the second read, with one comment saying why the kept set is not written into the scene's file.

## U9-F14 — Picture file names are built from model-written object ids
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/casting_service.py:143 and :425-426
- Chain or concern: None.
- Severity: low
- Category: security
- Rule: critic-rubric.md / security / Untrusted input reaching a command, query or path
- Evidence: `Path(entry["file"]), scene_dir / "casting" / f"{entry['id']}.png"`
- Cause: `entry["id"]` is an object id from the model's visual spec; an id such as `a/../../x` or `a:b` (invalid on Windows) writes outside `scene_dir/casting` or fails with an OSError that names no object. The cast ids of phase 4 are cleaned (`clean_cast_ids`), the scene objects' ids are not.
- Fix: one private `_build_still_name(entry_id)` that replaces everything outside `[A-Za-z0-9_-]` with `_`, used in both places; or check the id against the validator's allowed pattern before this point (other file).

## U9-F15 — `clean_cast_ids` renames cast ids but not the script characters that `casting_service` matches them against
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/chain_dispatch_service.py:151-170 (with src/services/casting_service.py:87-93)
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: critic-rubric.md / defect / Suspected bug (unverified; depends on the script's character ids)
- Evidence: `new_id = re.sub(r"[^A-Za-z0-9_]+", "_", old_id).strip("_")`
- Cause: `build_cast_entries` decides "this member is a character with a face" by `member["id"] in face_character_ids`, ids taken unchanged from the script. If the director wrote a cast id `ada-lee` for the script character `ada-lee`, the cast becomes `ada_lee` and the character is no longer found: it is searched as a photo instead of using its talking face. Input: any cast id with a hyphen or space that equals a script character id.
- Fix: before deciding, check that the script's character ids are already of the clean charset (they are validated elsewhere, per `direction_validator.py:197`); if not, either normalise the same way in `_write_script` or compare `clean(id)` in `build_cast_entries`. Needs a look at the script schema (other file) before changing.

## U9-F16 — Schema version, and an outline version, written as a literal 1 in two writers and a named constant in the third
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/chain_dispatch_service.py:135 and :177 against :102 (`output_contract.LOOP_ITEMS_SCHEMA_VERSION`); src/services/model_endpoint_client.py:95, 98, 165, 181 (`status=200`)
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: critic-rubric.md / duplication / Magic value repeated
- Evidence: `payload = {"schemaVersion": 1, "characters": parsed.get("characters") or [],`
- Cause: `_write_script` and `_write_direction` use a bare `1` while `_write_outline` uses the contract's constant; in the client, four errors hard-code `status=200` for "the server answered but the content is wrong" with no name.
- Fix: use `output_contract`'s constants for the script and direction versions if they exist (add them to that file otherwise, other place), and a module constant `ANSWERED_OK = 200` in the client.

## U9-F17 — Two ways to write and read JSON in the same module
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/chain_dispatch_service.py:210; src/services/fact_check_service.py:48; src/services/casting_service.py:221
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: critic-rubric.md / consistency / Two ways to do one thing
- Evidence: `report_path.write_text(json.dumps({"findings": findings}, indent=1), encoding="utf-8")`
- Cause: the rest of these files use `json_store_utils.write_json` (temp file, fsync, atomic rename) and `read_json`; the edit report is written non-atomically, and `loop_items` is read with `json.loads(path.read_text(...))` in two files, so the `json` import exists only for that.
- Fix: `json_store_utils.write_json(report_path, {"findings": findings})` (it creates the folder, so the `mkdir` line goes), and `json_store_utils.read_json(ctx.paths.loop_items)` in fact_check and casting; drop the unused `json` imports.

## U9-F18 — A second positional-argument style in calls that the owner's rule requires by name
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/casting_service.py:237, 253, 407-408; final_review_service.py:258-261; fact_check_service.py:324-326; chain_dispatch_service.py:324-326 (`invoke_structured_chain`)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Pass every argument by name, one per line when the call wraps"
- Evidence: `first_dict = _call_casting_agent(ctx, {**common, "entries": shown}, "direct", None, 1)`
- Cause: `_call_casting_agent(ctx, inputs, "direct", None, 1)` hides that `None` is the slug and `1` the attempt; `build_scene_entries(spec.web_data or {}, timeline..., ...)` and `invoke_chain(ctx.model, FINAL_REVIEW_ROLE, ...)` are wrapped calls with positional arguments.
- Fix: name the arguments at these call sites (all functions accept the names). Also align the continuation lines of `build_face_animations`'s signature (final_review_service.py:195-198 is indented 5 spaces short) and of the `live_layout_service.build_face_animation_list(` call at :217-219.

## U9-F19 — `avatar_look_service` takes any corner string and falls back to bottom-right; its constants are checked only by another module
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/avatar_look_service.py:65-91
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: critic-rubric.md / defect / Suspected bug
- Evidence: `is_left, is_top = corner.endswith("left"), corner.startswith("top")`
- Cause: `corner="middle-right"` or a typo like `"top-rigth"` gives a plausible place with no error (validation lives in `studio_project_service.py:202`, a different module); a caller added later (finalize node) gets silent wrong placement. `_find_side` has no docstring and the "round to even" expression `// 2 * 2` appears three times (lines 47, 48, 52); line 23 has `TALL_DEFAULT_CORNER ="top-right"` with the spacing off.
- Fix: in `find_avatar_place` raise `ValueError(f"no corner {corner!r}: the corners are {CORNERS}")` when `corner not in CORNERS` (callers already pass valid ones); add `_round_to_even(value)`; fix the spacing; add `_find_side`'s docstring.

## U9-F20 — Multipart header values are written unescaped; only the quote of the file name is handled
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/model_endpoint_client.py:104-118
- Chain or concern: None.
- Severity: low
- Category: security
- Rule: critic-rubric.md / security / Untrusted input reaching a command, query or path
- Evidence: `part_list.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8"))`
- Cause: `name` is not escaped at all, and `file_name` only has `"` replaced; a name containing `\r\n` (a file name from a studio upload) adds header lines. `_send` is given `content_type` for GET as "" (unused param noise), and `get_json`/`get_bytes` pass `content_type=""` just to satisfy the signature.
- Fix: one private `_escape_header_value(text)` that replaces `"`, `\r` and `\n` and is used for `name` and `file_name`; give `content_type` a default of "" in `_send` and drop it from the two GET callers.
