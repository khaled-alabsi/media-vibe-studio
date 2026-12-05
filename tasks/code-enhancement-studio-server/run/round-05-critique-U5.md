Read: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-brief.md, C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md, C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/generic-project.md, C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/javascript-typescript.md, C:/Users/Khale/.claude/CLAUDE.md, C:/Users/Khale/.agents/skills/_usecases/programming.md, C:/Users/Khale/.agents/skills/_usecases/programming/web-ui.md, C:/Users/Khale/projects/media-vibe-studio/studio/web/src/project_model.js, C:/Users/Khale/projects/media-vibe-studio/studio/web/src/App.jsx, C:/Users/Khale/projects/media-vibe-studio/studio/web/src/LiveView.jsx, C:/Users/Khale/projects/media-vibe-studio/studio/web/src/schema_rules.js (isRecord only)

Paths below are relative to C:/Users/Khale/projects/media-vibe-studio/studio/web/src/. RUBRIC = C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md, JS = C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/javascript-typescript.md.

## U5-F1 — Play-all's stepper loop compares against the animation index of the render that started Play
- Where: LiveView.jsx:236-258 (the `step` function inside `play`)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: JS / "Effect with missing dependencies" (a long-lived closure reads render-time values) and RUBRIC / defect / "Suspected bug"
- Evidence: `if (animationNow >= 0 && animationNow !== animationIndex) {`
- Cause: `step` runs for the whole scene but `animationIndex`, `onAnimationIndex`, `timing`, `timeline` and `onSceneEnded` are frozen at the render where Play was pressed. Press Play with animation 2 selected: playback starts at second 0, so animation 0 and 1 are reported, but when playback reaches animation 2 `animationNow !== animationIndex` is false (stale 2), so the index stays at 1 and the words strip, stepper and timeline show the wrong animation for the whole of animation 2. Before that, every frame calls `onAnimationIndex` again with the same value.
- Fix: keep the last reported index in a ref local to the play (`let reported = -1`, compare against that) or mirror `animationIndex`, `onAnimationIndex` and `onSceneEnded` in refs updated each render and read them inside `step`. Behaviour otherwise unchanged.

## U5-F2 — Two saves can be in flight at once with the same base revision
- Where: App.jsx:120-126 and 137-143 (`saveCounted`, the debounce timer in `changeProject`), 146-149 (`saveNow`)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug" (a race)
- Evidence: `const saved = await api.saveProject({...next, baseRevision: savedRevisionRef.current.revision});`
- Cause: the timer fires 600 ms after the last change and never waits for the save before it. When a save takes longer than that, a second request goes out carrying the same `baseRevision`, so the server sees the first save as "changed elsewhere" and the page shows "also changed in another window" although nobody else touched it. Responses can also come back out of order, and the older one then writes an older revision into `savedRevisionRef`. `saveNow` has the same overlap with a timer save already running.
- Fix: serialise saves in this file: keep a `savePromiseRef` and run each save as `savePromiseRef.current = savePromiseRef.current.catch(() => {}).then(() => saveCounted(next))`, so the next save starts after the previous one has stored its revision. No other file changes.

## U5-F3 — A ready-made scene is added to the project as it was before the server call
- Where: App.jsx:268-278 (`addReadyScene`)
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: JS / "Effect with missing dependencies" (stale closure after an await) and RUBRIC / defect / "Suspected bug"
- Evidence: `applyListChange(model.addReadyScene(project, made.scene, made.pictures, selectedIndex, made.accent, made.music));`
- Cause: `project` and `selectedIndex` are the values of the render that handled the click. Anything the person types while `api.useSceneTemplate` runs is overwritten, because `changeProject(next)` replaces the whole project with one built from the old snapshot, and the save then writes that. The same pattern is in `buildPlannedScenes` (App.jsx:370-377) if `DraftDialog` calls `onUse` after its own await, and in `saveSceneAsTemplate` for the scene it reads.
- Fix: keep `latestProjectRef` (assigned in `changeProject`) and read `latestProjectRef.current` plus a `selectedIndexRef` after the await; build `model.addReadyScene` from those. Check `DraftDialog.jsx` for the same call shape (other file, only to confirm).

## U5-F4 — `saveNow` saves the project of the last render and clears the timer that held the newest one
- Where: App.jsx:146-149 (`saveNow`) against 128-144 (`changeProject`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `await saveCounted(project);`
- Cause: when a change and `saveNow` happen in the same tick (the WebMCP editor's `applyListChange` then `saveNow`, passed in `usePublishEditor`), `project` is still the old state, yet `clearTimeout(saveTimer.current)` removes the timer that was going to save `next`. The change stays in the page and is never sent until another edit happens.
- Fix: `changeProject` writes `latestProjectRef.current = next` (the same ref as F3) and `saveNow` saves `latestProjectRef.current`.

## U5-F5 — The page's frame load is not cancelled when a newer build or another scene replaces it
- Where: LiveView.jsx:184-212 (`onFrameLoad`), 83-97 (`waitForPageKit`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug" and JS / "Effect with missing dependencies"
- Evidence: `kitRef.current = kit;` and `setLastGood(shown);`
- Cause: the function awaits up to 10 s and then writes `kitRef`, `drawnFrameRef`, `loadedKey` and `lastGood` from the closure of the build that started it. Two builds in a row: the first frame is replaced (new `key`), its `onFrameLoad` is still waiting on the old, detached window, and when it finishes it sets `loadedKey` to the old `pageKey` and `kitRef` to the old frame's kit, so seeks and Play go to a dead page until the newer load ends. After the view unmounts, `waitForPageKit` keeps polling a detached window and rejects after 10 s, calling `onPageProblem` for a scene that is fine.
- Fix: at the start of `onFrameLoad` record `const frame = frameRef.current` and an `isCurrent = () => frameRef.current === frame && isMountedRef.current`; return after each await when `isCurrent()` is false, and stop the `setTimeout` polling in `waitForPageKit` through the same check (pass a `shouldStop` function).

## U5-F6 — Page seeks are floating promises
- Where: LiveView.jsx:226 (effect 3), 244 (inside `play`'s `step`, every frame); App.jsx:855-857 (`logOut` awaits with no handler)
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: JS / "Floating promise"
- Evidence: `kitRef.current.seek(Math.min(second, timeline.duration));`
- Cause: line 197 shows `kit.seek` returns a promise (`await kit.seek(...)`). Here a failing seek (a frame that was just replaced) is lost, and in Play it can fire once per frame, filling the console with unhandled rejections while the playhead keeps moving.
- Fix: add a small `seekPage(second)` in LiveView that calls `kitRef.current.seek(second)` and `.catch(error => onPageProblem(error.message))` (or ignores only the expected "frame gone" case with a one-line reason), and use it at the three places. In App.jsx wrap `api.logOut()` in try/catch and show `setProblem`.

## U5-F7 — Typing undo mark for a picked item is not reset when the pick ends
- Where: App.jsx:612-631 (`typedFieldRef`, `fieldText.onChange`, `fieldPick.onRemove`, `onOpen`, `onClear`), 307-313 (`editStageText` sets a new `pickedField`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `if (typedFieldRef.current !== fieldItem.field) {`
- Cause: the ref is cleared only by "Done" (`onClear`). Remove the item at `nodes.0`, then tap the new `nodes.0` and type: the ref still holds `nodes.0`, so `markUndo` is not called and the typing joins the previous Undo step (or none). The same happens after "Open its card" and after tapping a different item and coming back to the first.
- Fix: clear `typedFieldRef.current = ""` in `onRemove`, `onOpen` and wherever `setPickedField` gets a different `field` (`editStageText`), or derive the reset in one `setPickedFieldAndResetTyping` function.

## U5-F8 — A scene check that fails is dropped without a trace
- Where: App.jsx:461-465
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: RUBRIC / error-handling / "Swallowed error" and JS / "Catch that ignores the error"
- Evidence: `.catch(() => {});`
- Cause: when `api.checkScene` fails (server restarting, validation fault), `checkDict[scene.id]` stays `[]`, so the Problems list says everything is fine although d2v's check never ran. The person sees no error and the next edit looks identical.
- Fix: in the catch, write a finding the way line 470 does: `setCheckDict(old => ({...old, [scene.id]: [{code: "STUDIO", detail: error.message}]}))` guarded by the same `token` test. Lines 228 (`listSceneTemplates` catch) has a comment-less `() => setReadyScenes([])`; add one line saying why an empty list is right there.

## U5-F9 — Selecting a scene during "Play all" starts that scene playing by itself
- Where: LiveView.jsx:129 and 266-271 (`playedTokenRef`, the token effect); App.jsx:412-428, 674-675 (`playAll`, `endScene`, `onSelect`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `if (playToken && playedTokenRef.current !== playToken && pageState === "drawn") {`
- Cause: `LiveView` is keyed by `scene.id`, so each scene gets a fresh `playedTokenRef`. While a row plays (`playToken` set), a click on another scene in the scene list mounts a new `LiveView` with the same token; the ref is empty, so it plays that scene as soon as it is drawn and then `endScene` goes on from it. The cancelled scene's `stop` never ran, so the person never pressed Play. Input: Play all, click scene 5.
- Fix: in `Editor`, clear the token in `select` when the change does not come from `endScene` (for example `select(index)` calls `setPlayToken("")`, and `endScene` sets the token after `select`, as it already does), or pass the scene the token belongs to inside the token and compare it in LiveView. If continuing is the wanted behaviour, say so in a comment at line 266.

## U5-F10 — Effects omit values they read
- Where: LiveView.jsx:217-221 (`pageProblem`/`onPageProblem`), 224-228 (`timing`, `isPlaying`, `pageKey`), 229-233, 266-271 (`play`), 403-442 (`scene.data` is in the list but `picked`, `pickedText` and `scale` use is via closure), 760-771 (`onClearPick`); App.jsx:195-222 (keydown effect reads `isStageOnly` through a ref, fine, but reads `model` and `decideDeleteKey` only), 444-476 (`project.folder`, `project.style` are read but not in the list; `sceneKey` carries them)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: JS / "Effect with missing dependencies"
- Evidence: `}, [animationIndex, loadedKey]);`
- Cause: each of these reads state or a callback that is not in its list, and the code is right today only because other values change at the same time. A later change that moves `timing` or `isPlaying` without `loadedKey` leaves the page on the wrong second. The next maintainer must prove each case again.
- Fix: add the missing names, or add one line above each effect saying which value drives it and why the others cannot change alone (for example `// timing and pageKey change only together with loadedKey`). No behaviour change.

## U5-F11 — The avatar's size handle never hears a cancelled pointer
- Where: LiveView.jsx:918-921 (handle button), 324-340 (`onHandleDown`, `onHandleUp`), 779-789 (`onTouchEnd` reads `dragRef.current`)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `onPointerDown={onHandleDown} onPointerUp={onHandleUp}`
- Cause: the face button has `onPointerCancel` (line 915) that clears `dragRef`, the handle has none. A cancelled touch (the browser takes it for scrolling) leaves `dragRef.current = {isResizing: true}`, and `onTouchEnd` then skips the sideways swipe for every later touch (`if (!start || dragRef.current || picked) return;`), until the avatar is dragged again.
- Fix: add `onPointerCancel={() => { dragRef.current = null; }}` to the handle.

## U5-F12 — Editor and LiveView are each one function of 700 to 950 lines
- Where: App.jsx:71-793 (`Editor`), LiveView.jsx:117-1062 (`LiveView`)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: RUBRIC / structure / "Long function" and "Module with several reasons to change"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions"
- Evidence: `export function LiveView({project, scene, entry, preview, isBuilding, animationIndex, onAnimationIndex, component, onComponent,` (about 45 props)
- Cause: LiveView holds page loading, playing, avatar drag, board picking, snapping, arrow aiming, line and pen drawing, phone strip and the markup; Editor holds saving, undo, preview, panels, chalkboard edits and the layout. Every edit needs scrolling through both and 6 to 12 refs shared across parts. The numbered comments (1, 2, 6c, 6c', 6c'', 6c''') show the pieces the author already sees.
- Fix: inside these files, move each numbered part into a custom hook in the same file (`usePageFrame`, `usePlayback`, `useAvatarDrag`, `usePickBox`, `useDrawTools` in LiveView; `useAutosave`, `useUndo`, `usePanels`, `useChalkboardActions` in App) taking and returning what the part uses. Moving them to their own files would need new imports elsewhere, so do it in a later round.

## U5-F13 — State, refs and helpers are used before the line that declares them
- Where: LiveView.jsx:306 and 334 use `avatarBox` declared at 791; 351, 371-382 use `layerDragRef` (651), `pickBox` (393), `setTypingKey` (400), `mainBoxRef` (396); 393-400, 447-449, 481-484, 651 declare `useState`/`useRef` in the middle of the body
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: RUBRIC / structure / "Function doing several jobs at different levels" and C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions"
- Evidence: `const isOnPicked = pickBox && point.left >= pickBox.left && point.left <= pickBox.left + pickBox.width`
- Cause: it works only because handlers run after the whole function body has run (`const` is initialised by then). A reader of `onToolLayerClick` cannot tell where `pickBox` comes from without searching 40 lines down, and a handler called from an effect that runs earlier would hit the temporal dead zone.
- Fix: move all `useState` and `useRef` calls to one block at the top (beside lines 123-144) and compute `avatarBox` before the handlers. Order change only.

## U5-F14 — The whole timeline is turned into a string on every render
- Where: LiveView.jsx:148-150 (`key: JSON.stringify(preview.timeline)`); App.jsx:443 (`sceneKey`), 153 (`reportPageProblem`), project_model.js:250-252 (`isSameProject`)
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: RUBRIC / performance / "Repeated work in a loop"
- Evidence: `template: scene.template, key: JSON.stringify(preview.timeline)}`
- Cause: LiveView re-renders on every animation change during Play, on drag, on pick measuring and on typing; each time it serialises a timeline that can hold every action of a scene just to compare it with `lastBuilt.key`. `Editor` does the same with the scene on each keystroke.
- Fix: in LiveView wrap the build in `useMemo(() => ..., [preview, scene.template])` so the string is made once per new `preview` object (the preview object is replaced only on a new build: App.jsx:458). Same for `sceneKey` with `useMemo` over `[scene, project.resolution, project.style, project.styleColours]`.

## U5-F15 — `listBrokenPathSteps` recomputes every target choice for each label it prints
- Where: project_model.js:1176-1179
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: RUBRIC / performance / "Repeated work in a loop"
- Evidence: `const labelOf = (id) => collectTargetChoices(entry, data).find((choice) => choice.id === id)?.label ?? id;`
- Cause: `labelOf` is called twice per broken step and each call walks every id path of the tool and builds all labels; a path of N targets with many broken steps costs about 2N full scans, on each render of the action's card.
- Fix: compute `const choiceList = collectTargetChoices(entry, data);` once before the `.map` and look up in it. `collectTargetChoices` (line 1584) also runs `labelOf(String(id))` twice per id; call it once.

## U5-F16 — Two copies of the "is this a plain object" and "is this a text or number id" tests
- Where: project_model.js:3 (`isRecord` imported from schema_rules.js) and 615-617 (`isPlainRecord`); `["string", "number"].includes(typeof ...)` at 312, 1034, 1516, 1576, 1666, 1687 against `isIdValue` at 536
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: RUBRIC / duplication / "Logic duplicated in places that must change together" and "Two ways to do one thing"
- Evidence: `return value !== null && typeof value === "object" && !Array.isArray(value);` (schema_rules.js:323-325 has the same line as `isPlainRecord`)
- Cause: `isRecord` and `isPlainRecord` are identical; `findStartBetween` (line 1842) uses the one and the rest of the file the other. If ids ever accept another type (a boolean, a bigint), the six inline copies are missed.
- Fix: delete `isPlainRecord` and use the imported `isRecord` (or the reverse, one direction); replace the inline `["string", "number"].includes(typeof x)` tests with `isIdValue(x)`, moving `isIdValue` above first use.

## U5-F17 — "Cut at the last space before N characters" is written three times with small differences
- Where: project_model.js:53-57 (`splitShortText`), 1485-1486 (`shortenTargetText`), 1866-1868 (`makeHintLine`)
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: RUBRIC / duplication / "Logic duplicated in places that must change together"
- Evidence: `const lastSpace = text.lastIndexOf(" ", TARGET_LABEL_CHARS);`
- Cause: the three differ (one falls back to the limit, one trims trailing `,;:`, one adds "…"), so a fix to one (for example a word longer than the limit) is not carried to the others.
- Fix: one `cutAtWord(text, limit)` returning the cut string; each caller adds its own "…" and trimming.

## U5-F18 — `sayIdWordOfKey` strips the plural wrongly for words ending in "es"
- Where: project_model.js:1017-1026
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `return /[^s]s$/.test(word) ? word.slice(0, -1) : word;`
- Cause: the list keys `boxes`, `branches`, `axes`, `statuses`, `matches` become `boxe`, `branche`, `axe`, `statuse`, `matche`, which become the start of the ids the person sees (`boxe2`). Applies only when the contract names no word for the list.
- Fix: add `if (/(x|ch|sh|ss|us)es$/.test(word)) return word.slice(0, -2);` before the last line, plus the existing `children` case in a lookup table.

## U5-F19 — `followCopiedLists` treats a pair as a plain value in one place and as an array in another
- Where: project_model.js:710-731
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: RUBRIC / defect / "Suspected bug"
- Evidence: `const keyOf = (pair) => String(Array.isArray(pair) ? pair[0] : pair);` against `copy = copy.map((pair) => (keyOf(pair) === lostList[0] ? [gainedList[0][0], ...pair.slice(1)] : pair));`
- Cause: `keyOf` accepts a plain string entry, but the rename and the add use `gainedList[0][0]` and `pair.slice(1)`: for a string "key" they write `"k"`. With a copying list of plain strings the grown table receives one-letter keys. If entries are always pairs, `keyOf`'s string branch is dead and misleads.
- Fix: decide which holds and make both consistent: either `const newKey = keyOf(gainedList[0])` in the rename and add lines (strings kept as strings), or drop the string branch of `keyOf` and name the pair shape in the comment above.

## U5-F20 — Container locals and a few names break the owner's naming rules
- Where: project_model.js:169, 195, 204, 214, 227, 243, 254, 273, 1695 (`scenes`, `animations`, `events`, `pictures`, `moved`, `held`, `copy`); 181-186 (`gotAccent`, `gotMusic`); App.jsx:281 (`scene` shadows the outer `scene`), 98 (`panels`); LiveView.jsx:485 (an effect that can never run twice)
- Chain or concern: None.
- Severity: low
- Category: naming
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Name data for what it holds" ("A container ends with its type") and "Name booleans as questions"; RUBRIC / naming / "Boolean not phrased as a question"; RUBRIC / dead-code / "Unreachable branch"
- Evidence: `const scenes = [...project.scenes];` and `const gotAccent = accent && !(project.styleColours && project.styleColours.accent);`
- Cause: the same file already writes `sceneList`, `eventList`, `animationList` and `idList` (lines 404, 1240, 889), so locals named `scenes`, `events`, `animations` are two ways to name one thing. `gotAccent` and `gotMusic` read as past events but are yes/no tests (and `accent && ...` returns a string when false). In App.jsx:281 `const scene` hides the component's `scene`, which hides which one is meant. `useEffect(() => setDrawTool(""), [scene.id])` runs only at mount, because `LiveView` is keyed by `scene.id` (App.jsx:685), so it is a no-op.
- Fix: rename the locals (`sceneList`, `animationList`, `eventList`, `pictureList`; the field names `project.scenes` etc. stay, they come from the saved file), `shouldTakeAccent` and `shouldTakeMusic` (with `Boolean(...)`), `chosenScene` at App.jsx:281, delete the effect at LiveView.jsx:485 (or the comment saying a scene change resets the tool). Renaming exported names would touch other files, so leave them.
