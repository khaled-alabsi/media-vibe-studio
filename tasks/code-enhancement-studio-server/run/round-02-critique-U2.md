Read: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py, picture_source_service.py, image_generation_service.py, screen_look_service.py, template_data_service.py (same folder), C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, critic-rubric.md, stacks/generic-project.md, stacks/python.md, C:/Users/Khale/.agents/skills/_usecases/programming.md, programming/python.md

Rule paths: R = C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md, P = C:/Users/Khale/.agents/skills/_usecases/programming.md, PY = C:/Users/Khale/.agents/skills/_usecases/programming/python.md, S = C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md.

## U2-F1 — A `screen:` picture that resolves to an icon SVG or an mp4 crashes the drawing instead of giving a finding
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:435-437 and 575-579; C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:161 (and the comment at 34-36)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: R / Suspected bug
- Evidence: `picture = Image.open(picture_path).convert("RGBA")` (screen_look_service.py:161)
- Cause: screen_look_service says "an icon is an SVG Pillow cannot draw" and only allows `object|photo|person|make|resource` pictures. But `make:` falls back to `str(_build_icon_file(stand_in))`, an `.svg`, when the image model cannot cut the thing out. `resource:step.mp4` is also allowed by the pattern and resolves to an mp4. Input: `screen:ad {"headline": "x", "picture": "make:coffee mug", "button": "Buy"}` while the image model fails to key it. `_resolve_screen` passes the path on, and `Image.open` raises `UnidentifiedImageError` from deep inside the render, with no finding.
- Fix: in `_resolve_screen`, after `resolve_look`, if the path ends in `.svg` or `CLIP_SUFFIX`, add a finding (for example `SCREEN_PICTURE_UNDRAWABLE`, fix: name the thing as `object:` or `photo:`) and return None. screen_look_service needs no change.

## U2-F2 — The scene picture's file name is built from unsanitised words, so a title's `image_prompt` can make an invalid or colliding file name
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/image_generation_service.py:503 and 511; caller C:/Users/Khale/projects/media-vibe-studio/src/services/template_data_service.py:258
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: R / Suspected bug (and R / Untrusted input reaching a command, query or path)
- Evidence: `return CACHE_DIR / f"scene-{'-'.join(words.split()[:6])}-{spec.name}-{key}.png".replace("/", "-")`
- Cause: `build_generated_cutout` reduces its words to `[a-z0-9]+` first, but `build_generated_scene` only normalises spaces. `card.image_prompt` goes in raw (template_data_service.py:258). Only `/` is replaced. On Windows, where this repository runs, `:`, `?`, `"`, `\`, `*`, `<`, `>` and `|` make `picture.save` fail with OSError. Input: `image_prompt="Why? A kitchen: 3 chefs"`. The first six words also make a long name, and `..` is not handled.
- Fix: in `build_generated_scene` use the same normalisation as `build_generated_cutout` for the file-name part (`re.findall(r"[a-z0-9]+", words.lower())`). Keep `words` as written for the prompt and the subject. Drop the `.replace("/", "-")`.

## U2-F3 — A chat message of only spaces crashes the chat drawing
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:344-347 and 362
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: R / Suspected bug
- Evidence: `width = int(max(font.getlength(line) for line in lines)) + 56`
- Cause: the schema is `minLength: 1`, so `"text": "   "` passes. `_wrap_text` splits on whitespace and returns `[]`, and `max()` of an empty sequence raises ValueError. The ad code at line 300 already passes `default=0` for the same case. A 60-character word also gives a bubble wider than the 640 px phone, because the width is not clamped to the bubble width.
- Fix: in `_draw_chat` use `max((...), default=0)`, or treat a message with no lines as one empty line. Clamp `width` to `bubble_width` (or break the word).

## U2-F4 — `is_kind_spec` accepts `ad{...}` with no space, and `read_screen_spec` then splits the kind wrongly
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:497 and 505
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: R / Two ways to do one thing (two parsers of the same syntax that disagree)
- Evidence: `kind, _, json_text = words.strip().partition(" ")`
- Cause: `is_kind_spec` matches `^(ad|shop|...)\s*\{`, so `ad{"headline": "x"}` and a tab after the kind count as a kind spec. `read_screen_spec` splits only at a space. For `ad{...}` the kind becomes `ad{"headline":...}` and `json_text` is empty. The finding then says "`screen:ad{...` is not followed by one JSON object", which tells the worker nothing about the missing space. With a tab, the `SCREEN_SCHEMAS[kind]` lookup is a latent KeyError.
- Fix: parse with one regex in both functions: `re.match(r"^(ad|shop|chat|receipt|signup)\s*(\{.*)$", words.strip(), re.S)`, and have `read_screen_spec` take kind and JSON from that match.

## U2-F5 — Library index and credits files are read without the guard the scenery library has
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:240, 277, 484, 497 (guarded model: 162-164, 287, 315)
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: R / Error without the context to act on it
- Evidence: `credits = json.loads((PROP_DIR / "credits.json").read_text(encoding="utf-8"))`
- Cause: `_resolve_library_scenery`, `build_object_menu` and `find_object_path` check `is_file()`. `_resolve_prop`, `find_object_file`, `_resolve_object` and `_resolve_sticker` do not. On a machine where `mvs fetch-assets` has not run, `prop:`, `sticker:` or `object:` ends in a bare FileNotFoundError out of the scene validation, while `scenery:` degrades to None. `_resolve_prop` also lists props before it reads credits.json, so a missing file fails after a valid prop was found.
- Fix: one helper (for example `_read_index(path)` returning None when the file is missing) used by every reader. `_resolve_sticker` and `_resolve_prop` then add a finding such as `STICKER_NOT_FOUND`, or carry the fix "run `mvs fetch-assets`", as tts_service does.

## U2-F6 — `prop:<name>` builds a file path from the worker's text
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:234-246
- Chain or concern: None.
- Severity: medium
- Category: security
- Rule: R / Untrusted input reaching a command, query or path
- Evidence: `path = PROP_DIR / f"{name}.png"`
- Cause: `name` is the model's text. `prop:../objects-3d/x` or an absolute-looking name resolves outside `PROP_DIR` if a `.png` is there, and the file is then published as the scene's picture. `_resolve_resource` and `_resolve_sample` avoid this by matching `name` against a directory listing. `_resolve_prop` has the listing too (line 236) but checks `is_file()` first.
- Fix: build `known = sorted(prop.stem for prop in PROP_DIR.glob("*.png"))` first and test `name in known` (as `_resolve_resource` does), then build the path.

## U2-F7 — Kokoro with a language other than `en` raises a bare KeyError
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:100 (map at 41)
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: R / Error without the context to act on it; P / Refuse guesses ("require the value and name what is missing")
- Evidence: `samples, sample_rate = _load_kokoro().create(text, voice=voice, speed=speed, lang=KOKORO_LANGUAGES[language])`
- Cause: every other engine checks the language and raises NarrationUnavailable naming the setting to change (`_speak_ming`, `_speak_pocket`, `_speak_tiny_voca`). Kokoro does not. `narration.engines.de = "kokoro"` gives `KeyError: 'de'` on the model server, which the client sees as a plain failure with no hint. The same function is the reference-clip maker for Chatterbox, which always passes `en`, so only the direct case breaks.
- Fix: at the top of `_speak_kokoro`, `if language not in KOKORO_LANGUAGES: raise NarrationUnavailable(f"Kokoro speaks only {sorted(KOKORO_LANGUAGES)}, not {language!r}: set another engine for it")`.

## U2-F8 — Cache files are written in place, so a crash leaves a half file that later runs treat as finished
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:222-223; C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:153; C:/Users/Khale/projects/media-vibe-studio/src/services/image_generation_service.py:470 and 547; C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:577
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: R / Two ways to do one thing (the same module writes `.partial.wav` then `replace`, and also writes in place); P / "Persist resumable records as they change" (loaders must stop at the last complete entry)
- Evidence: `soundfile.write(target, samples, sample_rate, subtype="PCM_16")` (tts_service.py:223)
- Cause: the rest of tts_service writes `<name>.partial.wav` and `replace`s it, because the cache test is `target.is_file()`. The chatterbox reference clip, the coloured icon (`target.write_text`), the drawn picture (`picture.save(picture_path)`), the scene picture and the screen PNG (`canvas.save(target)`) are written straight to the final name. A kill in the middle of a render leaves a truncated file, and every later run serves it. The picture file is not the cache test for cutouts (the cutout is), but the scene picture and screen PNG are.
- Fix: one small helper per file kind (or one in each module) that saves to `target.with_suffix(".partial" + target.suffix)` and `replace`s it. Use it at the five places.

## U2-F9 — An ffmpeg failure surfaces as CalledProcessError without ffmpeg's message, in two copies of the same step
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:699-705 and 724-730
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: R / Error without the context to act on it; R / Logic duplicated in places that must change together
- Evidence: `subprocess.run(args=command, check=True, capture_output=True)`
- Cause: `capture_output=True` hides ffmpeg's stderr, and `check=True` raises `CalledProcessError: ... returned non-zero exit status 1`, so the reader never sees why (a bad filter graph, a missing ffmpeg gives FileNotFoundError). `speak_lead_in` and `speak_term` repeat the same build-partial-run-replace sequence with a different filter. Neither has a timeout.
- Fix: one `_run_ffmpeg_filter(source, target, filter_flag, filter_text, sample_rate)` that builds the `.partial.wav`, runs with `timeout=`, catches `CalledProcessError` and raises `NarrationUnavailable` (or RuntimeError) carrying `error.stderr.decode()` last line, then `replace`s. Both functions call it.

## U2-F10 — The "which engine speaks this voice" ladder is written three times
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:167-172 (`find_final_engine`), 405-411 (`find_narrator_voice`), 500-505 (`_build_speech_request`)
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: R / Logic duplicated in places that must change together; R / Type switch repeated in several places
- Evidence: `elif voice.partition("@")[0] == CHATTERBOX_COPY_VOICE:`
- Cause: nano, Pocket English and chatterbox-copy voices are recognised by the same three tests in three functions. A fourth voice family has to be added in all three, and `find_final_engine` and `_build_speech_request` must agree on the answer or a draft and its final video use different engines. `find_narrator_voice` repeats the three tests as three consecutive `if ...: return face_voice` blocks.
- Fix: one `_find_voice_family_engine(voice) -> str | None` returning the engine name for these voices (or None). `find_final_engine` and `_build_speech_request` call it. `find_narrator_voice` tests `_find_voice_family_engine(face_voice) is not None` once.

## U2-F11 — `synthesize_speech` repeats `_speak_chatterbox`'s work
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:555-566 and 254-263
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: R / Logic duplicated in places that must change together
- Evidence: `base_voice, voice_speed = split_chatterbox_voice(request.voice)`
- Cause: both build the voice split, the reference clip, `speed * voice_speed`, and `_should_use_english_model`, and call `speak_chatterbox`. They differ only in where the `DeliverySettings` come from. A change to how chatterbox is called (a new argument) has to be made twice, and `_speak_chatterbox` also reaches the `ENGINES` path through the same `synthesize_speech`.
- Fix: give `_speak_chatterbox` an optional `delivery` parameter (default: `_find_chatterbox_delivery(mood)`), and have `synthesize_speech` pass the request's own delivery to it. Remove the second block. Behaviour is the same.

## U2-F12 — The scene subject is worked out in two places, and the no-server branch of the scene cache key cannot be reached
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/image_generation_service.py:282-288 and 526-527; 498-501
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: R / Logic duplicated in places that must change together; R / Unreachable branch
- Evidence: `subject = description.strip().rstrip(".") if description else words`
- Cause: `_find_subject` already holds `description.strip().rstrip(".")` and the describer call. `_draw_scene_through_server` copies it with another fallback (`words`, not `f"a {words}"`). `_build_scene_path` has an `else` for "no image endpoint", but it is only called after `build_generated_scene` has checked that an endpoint exists, and its comment ("the key a scene drawn before the picture writer had") describes an older design.
- Fix: give `_find_subject` a `fallback` argument and use it in both places. In `_build_scene_path` keep only the `_build_cache_key` branch (or delete the comment and `else` if `_build_cache_key` already covers it).

## U2-F13 — Every resolver takes `credit_list` as an out-parameter and `report` beside it
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:158-173, 175-226, 229-246, 396-441, 475-489, 492-513, 548-581, 592-650; duplicated credit code at 207-209 and 240-244
- Chain or concern: None.
- Severity: medium
- Category: interface
- Rule: R / Argument mutated unexpectedly; R / Data clump; R / Logic duplicated in places that must change together
- Evidence: `credit = image_search_service.build_credit(picture)` followed by `if credit not in credit_list:`
- Cause: `report`, `credit_list`, `resource_dir` and `language` travel together through ten functions, and the resolvers write into `credit_list` as a side effect while returning only the path. `_add_credit` exists to dedupe, but `_resolve_photo` (207-209) and `_resolve_prop` (243-244) copy its test by hand, so a change in how credits dedupe is made in three places. `_add_credit` also sits below its first user.
- Fix: inside this file, make `_resolve_photo` and `_resolve_prop` call `_add_credit`, and move `_add_credit` above its users. Larger change (a small `PictureSourceContext` holding report, credits, resource folder and language) touches `resolve_look`'s public signature, so name callers (web template and worker validation) before doing it.

## U2-F14 — Library lookups re-read the index file and recompute each object's word sets in every loop
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:273-277, 287-305, 314-321, 349-351
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: R / Repeated work in a loop; R / Quadratic scan over a growing collection
- Evidence: `found = [entry["name"] for entry in entries if word in _find_own_words(entry)[0]]`
- Cause: `build_object_menu` calls `_find_own_words(entry)` (a regex over every keyword) for every word and every entry, twice. `_find_in_index` recomputes it for each entry of each lookup, and `find_object_path` reads and parses `index.json` from disk for each object source of each scene (the 3D set has a few thousand entries). A scene with ten objects parses it ten times.
- Fix: a cached `_load_index(path)` (`lru_cache` keyed by path and file mtime, or simply path since the files change only on fetch) and a cached `_find_own_words` by entry name, or precompute the two sets once per `build_object_menu` call into a list of tuples.

## U2-F15 — `resolve_look` is a long prefix ladder, and `is_picture_name` repeats its prefix list
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:584-650
- Chain or concern: None.
- Severity: medium
- Category: complexity
- Rule: R / Type switch repeated in several places; R / Long function
- Evidence: `return source.startswith((PHOTO_PREFIX, SCENERY_PREFIX, SCENE_PREFIX, PROP_PREFIX, ICON_PREFIX, PERSON_PREFIX,`
- Cause: a twelfth prefix means one edit in the tuple of `is_picture_name` and one new `if` in `resolve_look`, and the two must agree: a prefix in only the tuple gives `LOOK_UNKNOWN`, a prefix in only the ladder is never resolved because `resolve_picture_sources` skips it. The icon branch is 17 lines inline, with its own logging and a stand-in search.
- Fix: a dict `prefix -> resolver` built once (each resolver taking `words`, `report`, `credit_list`, `resource_dir`, `language`), `is_picture_name` tests `source.startswith(tuple(RESOLVERS))`, and the icon branch moves to `_resolve_icon(name, report)`.

## U2-F16 — Template builders repeat one length check about a dozen times, and the finding code for "too few" says "too many"
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/template_data_service.py:116-121, 153-154, 233-237, 305-310, 331-336, 364-368, 380-389, 403-415, 428-436, 441-447, 456-465, 475-482; wrong code at 403-405, 456-457, 475-477
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: R / Logic duplicated in places that must change together; R / Name that says the opposite of what the code does
- Evidence: `report.add("TOO_MANY_ITEMS", f"{len(table.columns)} columns",`
- Cause: each builder writes `if len(x) > MAX: report.add("LABEL_TOO_LONG", ..., fix=f"keep ... under {MAX} characters")` by hand, so the wording, the fix text and the limit drift between builders. `TOO_MANY_ITEMS` is also raised for a table with 1 column, a chart with 1 bar and a timeline with 1 card (the minimum), and its message "1 columns" does not say which side of the range was broken. `MAX_PICTURE_POINTS` is reused as the limit of points per comparison side, and `MAX_BULLET_CHARS` for picture points and a number's note, so a change to one template silently changes another.
- Fix: two helpers inside this file, `_check_text_length(report, name, text, limit)` and `_check_item_count(report, name, count, low, high)`, called by name. Keep the finding codes (other files read them) but build the message as "N items, needs low to high". Give comparison and number their own constants.

## U2-F17 — `_build_plot` catches KeyError around the whole block and parses the same expression again for every point
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/template_data_service.py:176-195
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: R / Catching too broadly; R / Repeated work in a loop
- Evidence: `except KeyError as unknown:`
- Cause: the `try` covers the sampling, the point list and the tangent list. A KeyError raised anywhere inside `expression_utils` (a missing variable name in an expression, for example) is reported as "a point or tangent names function <key>" with a fix listing function ids, which sends the worker the wrong way. Each point and tangent also calls `parse_expression(by_id[...])` again, although the function was parsed once in `sample_curve`.
- Fix: look up `by_id` in an explicit check before the lists (`if point.function not in by_id: report.add(...)`) and drop the `except KeyError`. Parse each function once into a dict and reuse it.

## U2-F18 — Library code prints diagnostics to the console
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/tts_service.py:445-446; C:/Users/Khale/projects/media-vibe-studio/src/services/image_generation_service.py:464, 479, 481, 543, 548; C:/Users/Khale/projects/media-vibe-studio/src/services/template_data_service.py:262, 283, 299, 354 (picture_source_service.py uses `logging` at 435 and 636)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: S / print used for diagnostics in library code
- Evidence: `print(f"  make: {words} ({spec.name} on {device}, {screen} {'background' if screen == WHITE_SCREEN else 'screen'})",`
- Cause: picture_source_service already logs through `logging.getLogger(__name__)`, so the caller can send these lines elsewhere. The `print` lines go to stdout or stderr from a server thread (the model server answers `POST /v1/images/generations` with `synthesize_picture`) and cannot be filtered. If the console format is deliberate, the owner can overrule this.
- Fix: replace with `log.info` / `log.warning` using a module `log` as picture_source_service does. Check that the run's console handler shows INFO before changing the image lines, since the user sees them as progress.

## U2-F19 — Many calls pass arguments by position, against the owner's rule
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/template_data_service.py:524, 526, 527, 532, 125, 179, 182-183, 187, 493; C:/Users/Khale/projects/media-vibe-studio/src/services/picture_source_service.py:166, 170, 277, 317, 389; C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:566-570 area (`_load_font`, `font.getlength` calls are builtin/library and exempt)
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / Pass every argument by name, one per line when the call wraps
- Evidence: `return _build_custom(spec, report, animation_count)`
- Cause: a reader cannot tell which of `spec, report, animation_count` is which without opening `_build_custom`. `_require(report, spec.custom_code, "custom", "custom_code")` takes four positional values of mixed type. `_find_in_index(index, words)` is called positionally in four places.
- Fix: write `name=value` in each of the listed calls. For `TEMPLATE_BUILDERS[spec.template](spec, report)` use `spec=spec, report=report` (all builders use those two names). No behaviour change.

## U2-F20 — `draw_screen` and `build_plain_shop_spec` index `SCREEN_WORDS_DICT` by language with no fallback, and an unknown kind draws a receipt
- Where: C:/Users/Khale/projects/media-vibe-studio/src/services/screen_look_service.py:538, 560, 566-575
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: P / Refuse guesses; R / Suspected bug
- Evidence: `words_dict = SCREEN_WORDS_DICT[language]`
- Cause: the table has `en`, `de` and `tr`. A video in any other language raises `KeyError: 'fr'` inside the render with no setting named, even for an `ad` that prints no fixed word. In the `if/elif` chain the final `else` draws a receipt for every kind not listed above it, so a kind added to `SCREEN_KINDS` without a drawer silently gets a receipt.
- Fix: look the language up only for the kinds that print fixed words (chat, receipt, shop button) and raise a plain error naming `SCREEN_WORDS_DICT` and the language. Make the last branch `elif spec["kind"] == "receipt"` with an `else: raise ValueError(f"no drawing for screen kind {spec['kind']!r}")`.
