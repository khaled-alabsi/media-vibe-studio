# Media Vibe Studio: features

Every feature of the studio, with what it does and the parts of the code it lives in. A feature is added here in the
same change that builds it, and each one names the test that covers it. The page's code is in `web/src/`.

## Log in

- **What it does:** the studio opens on a login screen: a user name and a password. The first user is admin, password
  admin; more users come from a file named with `--users-file` (`{"name": "password"}`). A login lasts a month in the
  browser and outlives a restart of the server, so closing the page and opening it again keeps the user logged in. On a
  screen 1100 px wide or more the login screen has the form on one side and a dark stage with the logo on the other
  (none on a phone); the start screen's dark header is the stage's colour, and its user menu ("Logged in as admin")
  holds Log out.
- **Involved components:** `web/src/LoginScreen.jsx`, `web/src/UserMenu.jsx`, `web/src/App.jsx` (`start`, `logOut`), `server/user_store.py`,
  `server/studio_server.py` (`POST /api/login`, `POST /api/logout`, `GET /api/me`; every other call needs a login).
- **Tests:** `tests/test_studio_server.py` ("nothing is answered before a login", "a login outlives a server
  restart"), `tests/studio_page.e2e.test.mjs` ("asks for a login, refuses a wrong password, and lets admin in", "a
  project is still there after the page is closed and opened again").

## Each user's own projects, and sharing

- **What it does:** each project belongs to the user who made it, and only that user sees it, unless they share it.
  The owner's Share button in the top bar opens a list of the other users; a user ticked there finds the project under
  "Shared with you" on the start screen, with its owner's name, and can open and edit it. Only the owner changes who it
  is shared with. A project that is not yours shows "by <owner>" as plain text where Share would be. Projects made
  before logins existed belong to admin.
- **Involved components:** `web/src/ShareDialog.jsx`, `web/src/StartScreen.jsx` (`ProjectSection`), `web/src/App.jsx`
  (the Share button), `server/project_store.py` (`share_project`, `list_projects`, the owner check),
  `server/studio_server.py` (`PUT /api/projects/<folder>/sharing`).
- **Tests:** `tests/test_project_store.py` ("another user neither sees nor opens", "a shared project is listed,
  opened and edited"), `tests/test_studio_server.py` ("a project shared by its owner"),
  `tests/studio_page.e2e.test.mjs` ("the owner shares the project, and the other user finds it").

## New project, Short or Long

- **What it does:** the start screen opens with New project as the large card on top: a name, what the video is about
  (optional) and a kind. Short is tall (1080 x 1920), up to about 90 s, for phones. Long is wide (1920 x 1080), minutes
  long, for YouTube and lessons. "Create project" opens the project on its first scene, a title card with the project's
  name and the avatar large in a circle. Under the kind a "First scene" row chooses the first scene's tool instead:
  "Chalkboard" (offered first, the most used tool) makes the project at once and opens it on an empty board with the
  "Add word" row under it and the presenter's circle small in the kind's corner, so an empty chalkboard is one click on
  a desktop and one tap on a phone after the name is typed (it took 6 clicks and 10 taps before); "Another tool..." opens
  the tool picker, and the tool picked is the first scene with its own example. Both buttons wait for a name, like
  "Create project", and carry the "What is the video about?" text on to the plan of the scenes the same way.
- **Involved components:** `web/src/StartScreen.jsx`, `web/src/first_scene_model.js` (`startWithTool`,
  `buildFirstScene`: the title card the server makes is swapped for the chosen tool's scene, which the page then saves
  before it opens), `web/src/ToolPicker.jsx`, `server/project_store.py` (`create_project`, `build_opening_scene`),
  `server/studio_server.py` (`POST /api/projects`).
- **Tests:** `tests/test_project_store.py`, `tests/studio_page.e2e.test.mjs` ("makes a Short project"),
  `tests/start_first_tool.test.mjs` (what the first scene holds), `tests/start_first_tool.e2e.test.mjs` (Playwright,
  1440 px with a mouse and an iPhone 13 with a finger: one press to an empty board, the other tool, the title card
  still there, no sideways scroll at 320, 390 and 1440 px).

## Make a Short from a finished video

- **What it does:** the Make menu's "Make a Short from this video" opens a list of the video's scenes, all ticked. A line
  under it says how long the ticked scenes speak against the 3 minutes a Short may last on YouTube (red when over; it
  never stops the person). "Make the Short" saves the video, copies it into a new tall project named "<name> (Short)"
  (or the name typed) that keeps only the ticked scenes with their words, actions, content, looks, pictures and every
  setting of the video, and opens it. The video it came from is not changed. An agent does the same with the tool
  `make_short_from_project {scenes, name?}`.
- **Involved components:** `web/src/ShortDialog.jsx`, `web/src/short_model.js`, `web/src/MakeMenu.jsx`,
  `web/src/webmcp_tools.js`, `server/project_store.py` (`make_short_from_project`), `server/studio_server.py`
  (`POST /api/projects/<folder>/short`).
- **Tests:** `tests/test_short_from_long.py`, `tests/short_length.test.mjs`, `tests/webmcp_tools.test.mjs`.

## Keep a finished video as a sample, and start from a sample

- **What it does:** the Make menu's "Keep as a sample" (under "Make a Short from this video") saves the project and keeps
  it as a sample: its scenes and settings with no owner or sharing, the pictures its scenes show, and one picture of its
  newest finished full video. The built videos are never kept. A clip over 95 MB (GitHub refuses a file over 100 MB) is
  kept as a smaller copy, at most 720p, with the same name and length, so a scene's cut still plays the same words; any
  other file that large is refused with a line naming it. A picture or clip several samples use (the same film in three
  versions of one video) is kept one time, in a folder the samples share, and a file no sample uses any more is
  removed. A project with no finished full video is refused with a
  line that says to make it first. Keeping it again replaces the sample and keeps its YouTube link. The samples are kept
  in the repository, so every user of the studio, on every machine, gets them. Under New project the start screen shows a
  row "Start from a sample": each sample's picture, its title, its kind and scene count (and "Watch it on YouTube" when
  it has a link). One click makes the user's own new project from it, named like the sample (or with a number after it
  when a project has that name) and opens it; the sample itself never changes. An agent does the same with the tools
  `list_samples`, `start_from_sample {sample}` and `save_as_sample`.
- **Involved components:** `web/src/SampleDialog.jsx`, `web/src/MakeMenu.jsx`, `web/src/StartScreen.jsx`
  (`SampleSection`), `web/src/api_client.js`, `web/src/webmcp_tools.js`, `server/sample_store.py`,
  `server/project_store.py` (`create_project_from_content`, `find_free_project_name`, `copy_made_files`),
  `server/studio_server.py` (`GET /api/samples`, `GET /api/samples/<folder>/thumbnail.jpg`,
  `POST /api/samples/<folder>/start`, `POST /api/projects/<folder>/sample`).
- **Tests:** `tests/test_samples.py` (the folder's files, the 640 px still, keeping again, no video, no access, starting
  and an unchanged sample, a long name counts up defect, a clip over the size limit kept smaller defect, the routes and
  the login), `tests/webmcp_tools.test.mjs`.

## Start from a video style's template

- **What it does:** above the samples the start screen shows a row "Start from a template": each template's first scene,
  its title, its kind and scene count. One click makes the user's own new project with every scene of the style, with
  grey cards where the pictures go and sentences that say what each line tells, and opens it; the template never
  changes. A style brings a template by keeping one in `agent-context/styles/examples/<style>/template/`, and each of
  its tastes can bring its own in `agent-context/styles/examples/<style>/tastes/<taste>/template/`; each one is its own
  card, titled by the template's own name, and shows in the row with no other change. A style that brings only its
  tastes' templates shows only those cards. The project made from a template names the template's style
  (`videoStyle`) and, for a taste's template, its taste (`taste`), so the build checks what every video of them keeps.
  The first one is "Who is actor". An agent does the same with the tools `list_video_templates` (each template with its
  `taste`, "" for the style's own) and `start_from_video_template {template, taste?}`.
- **Involved components:** `web/src/StartScreen.jsx` (`TemplateSection`), `web/src/api_client.js`,
  `web/src/webmcp_tools.js`, `server/video_template_store.py`, `server/thumbnail_service.py` (the `videoTemplate` and
  `videoTemplateTaste` of a small picture), `server/studio_server.py` (`GET /api/video-templates`, each entry with its
  `styleName` and `tasteName`; `POST /api/video-templates/<style>/start` with `{taste}`, "" for the style's own
  template); a taste name is checked like a style name, one folder name of ours and never a path.
- **Tests:** `tests/test_video_templates.py` (the real templates, and a fixture examples folder with a taste's
  template, a style with only taste templates and names that climb out), `tests/webmcp_tools.test.mjs`,
  `tests/samples.e2e.test.mjs` (the actor template, and the place style's four taste templates by their names with
  their pictures, the vacation card opening a project of that style and taste, on a phone and a desktop),
  `tests/cases/test_studio_build.py` (each refusal of a design setting names the concept, style or taste it comes
  from, a project's taste counts in every design check of
  the build, a taste that switches settings off is honoured, a taste its style lacks and a style that does not exist
  are refused once), `tests/cases/test_workflow_compile.py` (a style's tastes and the concept a style names).

## Open a project again

- **What it does:** under New project and the row of samples the start screen lists every project as a card with a picture of its first scene,
  its name, its kind, its scene count and how long ago it changed ("changed 3 hours ago"), the last changed first;
  there is a search box from nine projects on. The page's address names the open project (`#/project/<folder>`), so a
  reload opens the same project and never shows the start screen meanwhile. The address follows the page both ways:
  "All projects" sets it to `#/`, Back from the editor returns to the start screen (and Back again to the editor), and
  typing `#/` in the address leaves the editor.
- **Involved components:** `web/src/StartScreen.jsx`, `web/src/Thumb.jsx`, `web/src/time_words.js`, `web/src/App.jsx` (the
  address: `readAddressFolder`, the `hashchange` listener), `server/project_store.py` (`list_projects`: the first
  scene, the size and the look for the card's picture, `load_project`).
- **Tests:** `tests/test_project_store.py`, `tests/studio_page.e2e.test.mjs` ("keeps the project after a reload,
  never showing the start screen meanwhile defect"), `tests/stage_round15.e2e.test.mjs` ("D6: ...", "D13: defect: the
  Back button ..."), `tests/round15_model.test.mjs` (how long ago).

## Save as you type

- **What it does:** every change is saved to the project's `project.json` after a short pause in typing. A save that
  works shows nothing at all: no "Saving…", no "Saved". Only a save that failed says so, in a red line in the top bar
  with the reason ("Not saved: ..."), and it goes away at the next save that works. A file is written whole, so a crash
  never leaves half a project.
- **Involved components:** `web/src/App.jsx` (`changeProject`), `web/src/api_client.js`, `server/project_store.py`
  (`save_project`).
- **Tests:** `tests/test_project_store.py`, `tests/studio_page.e2e.test.mjs` ("keeps the project after a reload", "a
  save that works says nothing", "a save that fails is said in a visible message defect").

## Project settings

- **What it does:** the top bar holds only the project's name, its kind as plain text, Share and the colour scheme
  menu. Each setting for all scenes sits in the menu of the part it belongs to: the voice's language (English, German,
  Turkish) in the Voice settings, the face for all scenes in the Avatar settings, the look for all scenes (dark,
  whiteboard, chalkboard, blueprint, neon, candy arcade) in the Scene settings, each beside the same setting for this scene alone.
- **Involved components:** `web/src/App.jsx` (the top bar, `onProjectChange`), `web/src/SceneDetails.jsx`
  (`WordsSettings`, `AvatarSettings`, `SceneSettings`), `server/studio_server.py` (`build_catalogue`).
- **Tests:** `tests/test_studio_server.py`, `tests/studio_page.e2e.test.mjs` ("the language, the face and the look
  for all scenes sit in the Voice, Avatar and Scene settings").

## Scene list

- **What it does:** the left panel shows one row per scene with a small picture of the scene, its number, title, tool and
  length (the picture and what it is for are in "Small pictures of scenes"). Buttons add a scene after the chosen one,
  copy it, move it up or down and delete it (the last scene stays); a scene added later fades in. The total length of
  the video shows under the list. A scene row carries no problem count: the scene's problems are listed in its Scene
  settings. On a phone the Scenes tab is two columns of larger pictures with the title under each, filling the tab.
  Under the list a phone has "Add scene", which opens the same list of tools and ready-made scenes as a wide screen's
  component bar (`tests/phone_add_scene.e2e.test.mjs`).
  A new scene is named by its tool ("Pie", then "Pie 2"), starts with the small avatar of the scene before it, and its
  row says "Example content" while it holds the tool's own example. A scene is dragged to another place (a line shows
  where it lands), in the list or by its title on the timeline, or moved with Alt and the up or down arrow key on its
  row; the arrow buttons stay (a touch does not drag). Add, copy and move are taken back by Undo.
- **Involved components:** `web/src/SceneList.jsx`, `web/src/Timeline.jsx` (the drag by a scene's title),
  `web/src/Thumb.jsx`, `web/src/experience_model.js` (`moveSceneTo`, `isExampleContent`), `web/src/project_model.js` (`addScene`, `duplicateScene`, `moveScene`,
  `deleteScene`, `estimateProjectSeconds`, `makeDefaultSceneTitle`, `carryAvatar`).
- **Tests:** `tests/project_model.test.mjs`, `tests/round16_rules.test.mjs`, `tests/studio_page.e2e.test.mjs` ("adds,
  copies, moves and deletes scenes"), `tests/stage_round15.e2e.test.mjs` ("D4: ...", "D9: ..."),
  `tests/scene_round16_experience.e2e.test.mjs` (the drag, Alt and an arrow key, Undo of add, copy and move).

## The side bands a phone cuts off a tall video

- **What it does:** on a tall (Short) project the live view shades 120 px at the left and the right of the picture, each
  with a dashed line where it ends. TikTok's and YouTube's players show a tall video whole at first, then enlarge it to
  fill a taller phone screen and cut about that much off each side, so nothing that matters is placed in the shaded part.
  The shading is only in the Studio, never in the video. The scene check refuses words placed there.
- **Involved components:** `web/src/LiveView.jsx` (`PHONE_SIDE_BAND_PX`), `web/src/app.css` (`.phone-cut-band`); in the
  program `renderer_web/kit/page_kit.js` (`phoneSideBandPx` in the layout report) and `src/validators/scene_validator.py`
  (`TEXT_IN_PHONE_CUT`).
- **Tests:** in the program `tests/cases/test_video_validators.py` (words in the band), `tests/cases/test_film_reel_template.py`
  and `tests/cases/test_sketch_strip_template.py` (the strips' holes stay out of the band).

## The first video made easily

- **What it does:** (1) A scene's title is its tool's name until the person types one: the video prints no headline for
  a title the studio gave (the server's `find_scene_header`, and the tool pages draw no empty headline), and the Tool
  part says "Not shown in the video until you change it." (2) A scene that still holds the tool's example says so in the
  list ("Example content"), on the stage ("Example: replace with your own") and at the top of its Content ("This is the
  tool's example: change it to your own."). (3) The start screen has an optional "What is the video about?" box; with a
  topic written, "Create and plan the scenes" asks the model (the host of "Write with the model") for a plan, a tool, a
  title and the words of each scene, in a dialog where each row is changed or taken out, and "Build N scenes" adds them
  after the opening scene (one Undo takes them back). The same dialog is "Draft for me" (its own section, below), which also
  has a button of that name under the scene list of every project. A tool the model made up becomes a text card. (4) The Avatar tab has "Use this face in every
  scene": the chosen scene's face becomes the project's face and no scene keeps a face of its own. (5) A click on the
  words strip opens Voice with the cursor in that animation's box; a click on a text of the stage opens Tool with the cursor
  in the box that holds that text. A mouse click on a thing a page marks picks it (shown in the form, with its bar on the
  picture) and leaves the keyboard on the picture: Delete removes it, Escape lets it go, and a typed letter goes into its
  words. "Add" on that bar puts a new thing reading "New" beside the picked one (a flowchart's box is joined to it; "Add
  under" gives a tree's or a mind map's box a child), picked at once, so typing names it. The bar sits below the scene's
  title, and the title and the line under it are typed on the picture like any other text. The pages mark their things
  with `kit.markField`; `tests/cases/test_picture_marks.py` names the tools checked (agenda, funnel, layer_stack,
  stat_blocks, matrix, memory, split_title, chapter, kinetic_text, duel_rows, face_off, text_card, conveyor,
  results_table and gauge among them). A heat map's row and column names and a results table's columns are not marked, as
  removing one would leave its numbers behind. (6) Voice says "One animation is one sentence the voice says; the picture changes when the
  next animation starts." and an empty animation says "(empty: a pause)". (7) Every Make dialog starts with "Not finished yet": a
  line for each scene with a studio-given title, the tool's example or animations with no words, each line opening its scene;
  nothing is blocked. (8) The Fast preview dialog also has "Preview scene N only", which makes the preview of the
  chosen scene alone.
- **Involved components:** `web/src/experience_model.js`, `web/src/DraftDialog.jsx`, `web/src/MakeCheck.jsx`,
  `web/src/stage_text.js`, `web/src/StartScreen.jsx`, `web/src/App.jsx`, `web/src/LiveView.jsx`,
  `web/src/SceneDetails.jsx`, `web/src/PreviewDialog.jsx`, `web/src/MakeMenu.jsx`, `server/maker_service.py`
  (`plan_scenes`, `parse_plan`), `server/studio_server.py` (`POST /api/make/plan`, the preview's `sceneId`),
  `server/preview_video_service.py` (`start_preview`), `server/scene_preview_service.py`,
  `src/services/studio_project_service.py` (`find_scene_header`, `list_tools_for_kind`),
  `renderer_web/kit/page_kit.js` (`buildHeader`).
- **Tests:** `tests/round16_rules.test.mjs`, `tests/test_plan_and_preview_scene.py`,
  `tests/scene_round16_experience.e2e.test.mjs`, `tests/cases/test_studio_build.py`.

## Small pictures of scenes

- **What it does:** the scene list, the tool picker, the component bar, the start screen's project cards, the look cards
  and the Make dialogs show a small picture of a scene or of a tool's example. A picture is the scene's own page drawn at
  the video's size at the end of its first animation, never made by a model. A picture waits as a flat block until it is
  drawn, is drawn only when it comes on screen, keeps the old picture until the new one is drawn after a change (a
  changed title, words, content, look or accent colour draw a new one; a change of the avatar does not), and a scene
  that cannot be drawn shows a flat block with no picture. The server draws many pictures with one browser at a time and
  keeps each by the hash of what it draws, so a picture drawn once is not drawn again.
- **Involved components:** `web/src/Thumb.jsx`, `web/src/thumbnail_client.js` (batches the calls: 6 pictures at most
  in one call), `server/thumbnail_service.py`, `server/thumbnail_frames.mjs` (the drawing: Playwright with Chromium),
  `server/studio_server.py` (`POST /api/thumbnails`, `GET /api/thumbnails/<key>.jpg`).
- **Tests:** `tests/test_thumbnails.py`, `tests/stage_round15.e2e.test.mjs` ("D4: ...").

## Undo for delete, change tool and remove

- **What it does:** Delete scene, Change tool and every Remove button (an animation, an action, a list item, a chalkboard
  cell, arrow, sentence or part) ask no question: the page keeps the project as it was just before the change and shows
  a notice at the bottom ("Scene deleted." with an Undo button, 8 seconds). Undo in the top bar (greyed out when there is
  nothing to take back), the notice's Undo and Ctrl+Z or Cmd+Z put the project back as it was, with the same scene
  chosen, and the saved project follows. Each press takes back one change, the newest first, up to the last 30. In a
  text box, a number box or a choice list Ctrl+Z keeps taking back the typing there. Undo puts back the whole project
  as it was before the change, so words typed after the change are taken back with it.
- **Involved components:** `web/src/App.jsx` (`markUndo`, `undo`, `changeProject`, the top bar's Undo, the notice),
  `web/src/undo_mark.js` (`useUndoMark`, which each Remove button calls right before its change),
  `web/src/SceneDetails.jsx` (the animation and action Remove), `web/src/SchemaForm.jsx` and `web/src/ChalkboardDiagrams.jsx`
  (the list, map, edge and coordinate Remove), `web/src/ChalkboardForm.jsx` (`ItemButtons`),
  `web/src/project_model.js` (`addUndoStep`, `isSameProject`, `isTypingIn`), `web/src/app.css` (`.undo-notice`).
- **Tests:** `tests/undo_and_stop.e2e.test.mjs` (at 1280 and 375 px: the delete, the several steps by Ctrl+Z, Cmd+Z and the
  top bar's Undo, the text box that keeps Ctrl+Z, the tool change, the animation, action and list item, the chalkboard's
  piece; each read back from the saved project), `tests/project_model.test.mjs` ("the undo steps keep the newest ones").

## Animation timing from the words

- **What it does:** each animation lasts as long as the voice takes to say its words, at 3.1 words a second with a 0.63 s
  pause between animations (both measured on 7 finished videos); an animation with no words yet lasts 2 s, or the `seconds` it was given (0.5 to 15). The scene list, the
  animation bar and the live view all use it.
- **Involved components:** `server/animation_timing_service.py`, `web/src/project_model.js` (a copy of the same numbers).
- **Tests:** `tests/test_animation_timing.py` (also checks the page's copy matches), `tests/project_model.test.mjs`.

## Tool picker

- **What it does:** "Change tool" (in the Tool settings) or "All tools…" (in the component bar) opens a dialog with
  d2v's web tools (chalkboard, pie, map, terminal, mind map, 3D scene and the rest) as cards, each with a small picture
  of the tool's example (drawn in the project's look) and one line on what it is for. The cards are grouped by the use
  cases a video starts from (Maths graphs and geometry, Maths equations and numbers, Statistics and probability, Machine
  learning and clustering, Numbers shares and rankings, Processes and flows, Software and networks, Data structures and
  algorithms, Science and nature, Time and plans, Places and geography, People and stories, Ideas comparisons and
  hierarchies, Words and language lessons, Titles and plain text, Anything else; a tool no use case is the home of
  shows under More). Under "All" a tool stands once, at its home use case; a use case's button also shows the tools that
  serve it from another home (a scatter plot under Machine learning and clustering). The use cases come from the
  program's own file `agent-context/tool_groups.json`, the one the workers' tool index is written
  from. A row of use-case buttons and a search box sit above the cards. A tool whose name holds the search words comes before one whose
  description only mentions them. The everyday words for a kind of picture ("bar chart", "compare", "workflow",
  "section") count as the name (`tests/tool_search.test.mjs`), and typing a new search looks in every use case again,
  whatever button was pressed before. "Change tool" changes the chosen scene's tool: the scene is filled with the new tool's own example,
  so it shows something at once; the animations' words and moods are kept, and the scene takes the new tool's number of
  animations, plus any later animation that holds words. A scene whose content is the person's own keeps its names and
  numbers when the new tool does the same job, in place of the example (`web/src/look_content.js`,
  `tests/look_content.test.mjs`): pie and funnel; flowchart, state machine, process path, board path and cycle; versus,
  face-off and lineup; tree, mind map and breakdown; chapter and split title; dialogue and retro dialogue (the speakers
  and their lines, each line with an animation of its own); duel rows and score screen (the first two contenders and
  every row's values). Words are never cut: a name longer than the
  new tool takes is listed as a problem of the scene. "All tools…" in the component bar adds a new scene with the picked tool
  after the chosen scene, and leaves the chosen scene as it was. The dialog's title and the line under it say which one
  it is: "Add a scene with this tool" ("It comes after scene N; this scene stays as it is.") or "Change this scene's
  tool" ("Names and numbers go over to a tool of the same job; any
  other shows its example. The words stay."). A tool's line in the list, and the tool's
  line in the Tool settings, show the first part of its description (up to its first semicolon or about 120
  characters), without code quotes; the Tool settings and every action's help have a "More" button for the rest. On a
  phone the dialog fills the screen and its list scrolls inside it.
- **Involved components:** `web/src/ToolPicker.jsx`, `web/src/tool_groups.js`, `web/src/SceneDetails.jsx` (`ShortText`),
  `web/src/App.jsx` (`pickMode`), `web/src/project_model.js` (`changeSceneTemplate`, `splitShortText`),
  `server/template_catalogue_service.py`.
- **Tests:** `tests/test_template_catalogue.py`, `tests/project_model.test.mjs`, `tests/studio_page.e2e.test.mjs`
  ("changes the tool", "the tool picker fits the screen and lists the tool named by the search first defect"),
  `tests/usability_fixes.e2e.test.mjs` ("the tool picker says whether a pick adds a scene or changes this scene's
  tool", "the Tool tab shows the tool in a short line with More"), `tests/stage_round15.e2e.test.mjs` ("D5: ..."),
  `tests/round15_model.test.mjs` (every tool is the home of exactly one use case), `tests/tool_groups.test.mjs` (the
  picker's groups equal the program's grouping file, and the page's code names no tool itself).

## The geometry tool

- **What it does:** the card "geometry" (in the use case "Maths graphs and geometry") draws a figure like a ruler and
  compass drawing: named points, segments, circles, triangles, squares on the sides, perpendiculars and bisectors, and
  angles that read their own degrees. Its form is built from the program's contract, so a teacher edits the points and
  the parts as lists, picks the unit (cm, m, mm, km or none), the decimals of lengths and of angles, the size of the
  words and the graph paper, and under "Look of the figure" the thickness of the lines, the size of a point, whether
  the names of the points, the names of the parts and the measures are written, and the colour of each kind of part
  (a name of the look or an own `#rrggbb`). Each animation's actions are one of place, draw, label, measure, highlight,
  move, orbit, shade, equation, caption, clear, show grid, hide grid; an action may carry the seconds it takes. The
  scene's tool example is an angle sum: the three corners, the triangle, the angles with their degrees, a corner that
  moves while the degrees change and add up to 180. The live view plays the figure with the figure's own page, in a
  font that has the angle sign, and the Fast preview makes the video with the same page.
- **Involved components:** no code of the studio's own: the card, the form, the live view and the preview all read
  `renderer_web/templates/geometry.contract.json` and `geometry.html`, and the use case comes from
  `agent-context/tool_groups.json`.
- **Tests:** `tests/scene_geometry.e2e.test.mjs` (the catalogue entry, the card in the picker, the form's titles, the
  live view's degrees and font, a colour set in the form drawn in the live view, the Fast preview's video, at 1280 and
  375 px), and in d2v `tests/cases/test_geometry_template.py`.

## The function plot and the number line

- **What the function plot does:** the card "function_plot" (in the use case "Maths graphs and geometry") draws one to
  four curves written as formulas (`x^2 - 3`, `2*sin(x)`) and works them. Its card says "A maths graph of formulas, with
  a moving point, tangent, area, roots and tops". Each animation's actions are one of draw, formula, trace, tangent, slide,
  area, roots, maxima, minima, zoom, reset view, show grid, hide grid, clear; an action may carry the seconds it takes.
  The teacher edits the curves as a list (a formula, the text shown for it, a colour, a width, dashed or not), the
  range of both axes, the numbers on the horizontal axis (counted or in multiples of pi), the grid, the size of the
  words, and under "Look of the plot" the width of the curves, axes, grid and tangent, the size of the rings, the
  strength of the grid and of the area, the decimals, the numbers and the curves' names on or off, and the colour of
  each part (a name of the look or an own `#rrggbb`). The tool's example is a cubic and a dashed sine, 12 animations from
  drawing to roots, tangent, area and a zoom.
- **What the number line does:** the card "number_line" (in the use cases "Maths graphs and geometry" and "Maths equations and numbers") draws numbers
  on a line: points, jumps that add and take away, a shaded interval for an inequality, a unit split into equal parts
  for fractions, two numbers compared, a zoom into tenths. Its card says "A number line for jumps, inequalities,
  fractions and comparing numbers". Each animation's actions are one of show, mark, jump, shade, split, take, compare, zoom,
  clear, caption. The teacher edits the line's range and ticks, the direction (a phone frame stands the line upright by
  itself), the points, jumps, intervals, splits and zooms as lists with a colour for each, and under "Look of the line"
  the thickness, the size of a dot, the height of the arcs, the strength of a shaded band, and the numbers and arrows
  on or off.
- **Involved components:** no code of the studio's own: the card, the form, the live view and the preview all read
  `renderer_web/templates/function_plot.contract.json` and `function_plot.html`, and
  `number_line.contract.json` and `number_line.html`; the use cases come from `agent-context/tool_groups.json`.
- **Tests:** `tests/scene_new_tools.e2e.test.mjs` (the catalogue entry, the card in the picker, the form's titles with no
  setting key shown, the live view playing the example, a width and a colour set in the form drawn in the live view, the
  Fast preview's video, for both tools at 1280 and 375 px), and in d2v `tests/cases/test_function_plot_template.py` and
  `tests/cases/test_number_line_template.py`.

## The transform plane tool

- **What it does:** the card "transform_plane" (in the use case "Maths graphs and geometry", also listed under "Machine
  learning and clustering") shows what a matrix does to the plane or to space. Its card says "What a matrix does to the
  plane or to space: the grid moves, arrows turn, eigenvectors stay on their line". The teacher picks 2D or 3D, the
  range of the picture, the speed of the moves, the size of the words, the name of the matrix and a matrix to start
  from, adds shapes as a list (a fan of arrows, the letter F, a square, a circle, one arrow; in space a cube and a
  sphere) and, under "Look of the picture", the thickness of the lines, the decimals, which parts are drawn (the
  matrix panel, the faint grid, the numbers, the basis arrows, the ghost of each shape, the determinant) and the colour
  of each part (a name of the look or an own `#rrggbb`). Each animation's actions are one of show, hide, stretch, squeeze,
  shear, rotate, flip, project, matrix, undo, determinant, eigen, eigenvalues, equation, camera. Stretch, squeeze,
  shear, rotate, flip and project offer their axis, direction or mirror as buttons (different ones in 2D and in 3D),
  the matrix action offers one number box for each entry, and show and hide offer the parts of the picture and then the
  shapes of the scene as buttons. The tool's example is the eigenvector lesson in six animations.
- **Involved components:** no code of the studio's own beyond one rule: an action with fixed names and ids of a kind
  (`fixed_targets` with `target_ids`) offers the names first and then the ids, in `web/src/project_model.js`
  (`listActionTargetIds`) and `web/src/target_check.js` (`findMissingTargets`). The card, the form, the live view and the
  preview read `renderer_web/templates/transform_plane.contract.json` and `transform_plane.html`, and
  the use cases come from `agent-context/tool_groups.json`.
- **Tests:** `tests/scene_transform_plane.e2e.test.mjs` (the catalogue entry, the card, the form's titles with no
  setting key shown, the live view playing the example, a setting changed in the form drawn in the live view, the
  buttons of show and of the axis, the Fast preview's video, at 1280 and 375 px), `tests/project_model.test.mjs` and
  `tests/target_check.test.mjs` (the shapes offered beside the parts), and in d2v
  `tests/cases/test_transform_plane_template.py`.

## Content form

- **What it does:** the scene's content is a form built from the tool's own contract: a text box per text (with its
  length limit counted), a number box, a choice list, a tick box, lists of items with Add, Remove and move up or down,
  a short list of numbers as one row of boxes (a point's x and y, a range's from and to), a value that may be one of
  several kinds (a point's name or its coordinates) as a choice of the kind and then the box for it, and a map of names
  (a heading for each part). A part the form cannot draw, or the whole content, can be edited as JSON ("Edit as JSON").
  A tool with a form of its own (the chalkboard) shows that form in place of this one, and the same toggle still shows
  its content as JSON. The cursor put into a content box moves the picture to the scene's last animation, so a thing
  that comes in later is on the picture while it is edited (`tests/stage_shows_edited.e2e.test.mjs`; not for the
  chalkboard, which moves to what it adds by itself). A form opens with what the tool needs, its lists and what the
  scene already sets; the settings left alone, and an item's hidden name, are behind "More settings"
  (`tests/more_settings.e2e.test.mjs`).
  On a desktop a double-click on a text of the picture opens a box over it that writes into that text's box (Enter or a
  click elsewhere keeps it, Escape puts the old words back; `web/src/PictureTyping.jsx`, `web/src/picture_typing.js`,
  `tests/type_on_picture.e2e.test.mjs`). The chalkboard types in its box under the board.
  On a desktop a click on a marked item of the picture also shows a bar at the picture's top: Move earlier, Move later,
  Add, Remove and Done, which press the item's own buttons in the details; Delete removes it while the drawing has the
  keyboard (`web/src/ItemBar.jsx`, `tests/picture_item_bar.e2e.test.mjs`).
  A thing of a tool's picture that can be dragged shows a grab hand under the mouse, and while it is dragged the thing it
  would be dropped on is outlined; each page names what moves with `kit.setDragFilter` beside its `kit.onDrag`
  (`tests/picture_drag_hint.e2e.test.mjs`). A matrix item, a physics body, a motion thing and a screen recording's ring
  or arrow are dragged to a new place, and their numbers follow (`tests/cases/test_drag_places.py`). A device of the
  isometric grid is dragged by its name to another tile and swaps with the one there. A person or thing of the 3D scene
  is dragged by its name over the floor; one that has walked is moved where it walked to
  (`tests/cases/test_drag_3d_scene.py`).
  In the tool picker the tools that do the same job (compare, conversation, section title, tree, steps, computer memory,
  game, map) share one card, with each of them as a style button on it; a search lists every tool by itself
  (`web/src/tool_families.js`, `tests/picker_one_card_per_job.e2e.test.mjs`).
  On a phone the Details tab keeps the picture on top, so what is typed shows on it while it is typed; a phone lying on
  its side shows the details alone (`tests/phone_picture_while_editing.e2e.test.mjs`). A text box stops at the limit its contract gives and counts against it. Under a box sits the first
  sentence of the contract's help for the field. A tool whose content has a kind (a text card: quote, definition, myth
  and fact, quiz) shows only the boxes of the chosen kind, a star on the ones it needs, and none of the other kinds'
  boxes; a change of kind also removes the actions of the old kind from the animations. A new item of a list whose items
  have an id gets a free id (`phrase`, `phrase2`), and a changed id of such an item is changed in the animations' actions
  that name it and in every box that is a choice from its list. A box that must name another part of the content (a
  flowchart arrow's two ends, a dialogue line's speaker, a gantt task's waits: `choose_from`) is a choice of the scene's own
  boxes, people or tasks, each shown by its text and saved by its id; a new arrow starts joining two different boxes no
  other arrow joins, a new line starts with the first person and a new wait with a task the others do not name; a
  renamed box, person or task is renamed in those boxes and in the actions that name it (an arrow by its ends). A new
  item copies the example's text for a text the schema needs non-empty (`minLength`) and the example's number for an
  optional number every item beside it holds (a funnel level's number, so the pour keeps working); a text that must not be
  empty and a number below its least turn red. "More than 0" (`exclusiveMinimum`) is read like a least number: the hint
  beside the label, red at 0, and the checker's sentence in the form's words. A number that must end inside another
  (`fits_in`: a gantt task's start plus its length stays inside the timeline) turns red, with its help line, when it runs
  past. A choice whose saved words read badly shows plain words (`enum_titles`: "Input or output (slanted)", "Green"); the
  saved value is the contract's. A list item that is a pair whose places have their own kinds (`prefixItems`: a hash
  table's key, text or number, and its bucket, a whole number) is one row of boxes titled by the places, a new entry starts
  with a key no entry has ("key") and bucket 0, and a bucket outside the table (`less_than`: below the table's buckets, or
  the buckets after a resize) turns red with its range; a number that names an animation of the scene (`animation_number`: the hosts'
  steps and shots) is red past the scene's last animation and says "1 to 3". A list of numbers that fills a grid of two other lists
  (`grid_of`: the heat map's numbers under its rows and columns) is one box for each cell under its row's name, a new row or
  column adds zeros, and a moved or removed row or column moves or removes its numbers. A list inside each item that follows
  a list by place (`follows_places`: a bar chart's numbers of a case, one per measure) moves, loses or gains the same number,
  whether the measure is changed in the form or removed on the picture. A list that may not repeat a value
  (`uniqueItems`: the hosts' cast) starts a new value with one it does not hold and has no "+ Add" when none is left. Items
  that may not share a place (`distinct`: the isometric's tiles by column and row) take the first free place when added and
  say "Same place as <name>" in red for a shared one; a new item of a list that shows its items by a text starts with a text
  no other item shows (a new tile is "Laptop", not a second "Web server"). An object the content may leave out whose parts are
  required (a hash table's table after resizing) is set by a box, "Set <title>", and left out when it is not ticked.
  An object whose keys are the ids of a list of the content (`keys_from`: a racing period's value of each thing that races) is one
  number box for each thing the list holds, named by the thing's own name; a new thing has a 0 in every period, a removed thing's
  numbers go, and a renamed thing keeps its numbers. A list of flows whose boxes may not lead back (`no_loops`: the sankey's flows) starts a
  new flow on two boxes with no way back and says in red under each flow that closes a loop, by its two boxes ("Rent to Salary closes a
  loop: a flow cannot lead back to where it started"). A box shown for a ticked box (`shown_for` with `[true]`: the pie's figure in the
  centre, only for a donut) is hidden while the box is unticked, and its numbers stay for when it is ticked again. A number box shows the
  start the contract names (`default`: "Number of bars shown" shows 8) when it is empty. An optional box typed as JSON (the data a request
  sends) is empty when the part is missing, and emptying it takes the part out, while a required one says "needs a value". A text that must
  not be empty turns red when it is, also inside a part (a request's method and path), and a new item copies the example's words for the
  required texts and numbers at every depth. A period named by a number (2000) is renamed like any other id, and the actions that name it
  follow.
  A box that names a person or a thing (the 3D scene's "Who does it", "Person or thing to face" and the camera's framed ones) is a choice of
  the people and then the things (`choose_from` as a list of paths); a new move starts on the first person, a renamed person follows into the
  moves and shots, and a person that is gone is red with "names nobody the scene holds". A place that belongs to one choice only (a move's
  "Place they go to": `only_while_shown` with `shown_for`) is not there for another choice, starts at 0 and 0 when the move becomes a walk, a
  run or a drive, and goes when it turns to anything else. A box with one sentence for each option (`enum_hints`: "Where it happens", "Which
  person", "What they do") shows the sentence of the chosen option under it. A pair of numbers with places of their own (`prefixItems`) is
  two boxes: a scatter's axis "From" and "To", a point's "Across" and "Up", a trend line's ends. A scatter note's targets are three boxes
  (across, up, words) through `target_slots`, and its curve action is offered only once the data holds the curve (`needs_data`). Its trend line
  is worked out from the dots, so it follows a moved dot, and "Set Line of the trend" is only for typing other ends. A list
  whose parts are drawn only when an action names them (the terminal's lines, the state machine's states and moves, the scatter's groups) says so
  under its title (`hint` on a list), and the actions that play them in order (`ordered_targets`) number their buttons.
  A tool whose parts refer to a definition is laid out box by box where each part stands: the tree's top node and every node below it
  (to 6 levels) has "Name to refer to it", "Text of the node", "Colour of the node" and "Nodes below it", where the top used to be one text
  box that broke the scene when typed in (`expandSchemaRefs`). A tree's show and walk number their buttons, the buttons say the nodes' words
  ("my-site/", not "site": `shown_text`), and a walk step to a node that is not below the one before is red ("app.js is not directly below
  index.html, so the walk cannot go from one to the other": `path_through`). A venn thing's "Circles it belongs to" offers each box only the
  circles the others do not hold, has no "+ Add" once it holds every circle, and the same circle twice is said in the form's words
  (`uniqueItems`). A unit chart's "Picture of the thing" is a choice, "A picture from the library" or "A photo of a real thing", then the
  words (`prefix_choices`); its grow is a choice of the room's things and a box "Places it takes" (`target_slots`), so a name the room lacks
  is red and told; "Places it takes" is red above the total, and every group's "Number of icons" is red while the groups together count more
  than the total (`fits_in` with `sum_of`); "Things in the room" and the actions put, grow and take out exist only while the icon is a
  square, and `caption` is offered only while the chart has a caption (`only_while_shown`, `needs_data`). When an action names a part the
  content lost and the action has no buttons to choose from, the Problems list says to take it out of the box "Targets, typed", and says
  "tap <name> (missing)" only where that button is drawn.
  A new item of a list goes on from the items before it: a racing bars period takes the next name of the series ("2025" after "2024", "Q3"
  after "Q2", 2040 after 2000 and 2020: `series: "next"`), a funnel level's number narrows as the last two levels do (1000, 300, 90 go on to
  27: `series: "narrowing"`), and a gauge bar is named "Bar 1", "Bar 2" (the first number no other bar's name holds). A key added to a hash
  table that is set to grow is added to the grown table too, in the same bucket, a key taken out leaves it and a key renamed is renamed there
  (`copies_into`). A quiz's "Right answer" is a choice of the answers' own words, and the choice follows its answer when an answer before it is
  removed or moved (`index_of`); when the right answer itself is removed, the box is empty and the picture asks for it. A text
  card changed to another kind takes that kind's own actions (`starts_by_kind`): a quiz shows, thinks and reveals. A new
  pendulum hangs a step from the others (`distinct` on the pair `pivot`), and a 3D walk, run or drive starts
  a step from the person or thing it belongs to (`start_between` with one name and a step). A tree's walk starts at its top node, new or changed
  from another action, and the first node chosen in an empty walk adds the top node before it (`path_through`'s `tree`).
  The text card stands in the tool list as "Word cards" with a button for each kind (Quiz, Quote, Definition, Myth and
  fact): the scene starts with that kind's own example, actions and name, and its form shows that kind's boxes only
  (`example.by_kind` of its contract; `tests/word_cards.test.mjs`, `tests/word_cards.e2e.test.mjs`). The typed tools' actions
  have a box of their own kind for each place (`target_slots`): the bits' set and shift, the clock's run and mark, the cycle's start, advance and
  spin, the data structure's compare, swap, set, point, count, push and enqueue, the gantt's today, progress and delay, the gauge's set (one
  number for a dial, a bar and a number for bars: `shown_for` on a slot), and the hash table's put, get and remove (the buckets are as many as the
  table has after it grows: `positions` with `count_of`; `optional` leaves a place out). A data structure counter's name needs one character
  (`minLength`), and an older clip with an empty name draws a dash.
  Each tool, each action with code words in its model text, and about twenty fields say in everyday words what they do (`hint` on the contract, the
  tool's `useFor` stays the models' text): the tool picker, the component bar's tooltip and the Tool tab show the sentence, with no "More" for the
  models' long text. A picture box of a tool offers "A picture you made" (`resource:`) when the project has pictures: a choice by the picture's words
  with its small picture, never the saved prefix. A chalkboard `mark` has a choice "Wiped off at the end of animation": "Never: it stays to the end" keeps the ring until the
  scene ends and in the scenes after it; this animation or a later one, the chalk wipes the ring off over half a second ending with that animation, and no later scene
  starts with it (`until` on the event).
  Seven tools let a teacher change how they look, each in its "Look of ..." group of the Tool tab, every box left empty keeping today's picture:
  the gauge (decimals, numbers on the scale, marks across the arc, the dial's shape and thickness, the needle's colour, the number and caption under the
  dial; for its bars a colour, a highest value, a thickness, round or square ends, the highlight colour and the number as value or percent), the
  funnel (a colour for each level, the share between levels, the width and place of the shape, where the names stand, the gap and outline of the
  bands, the fading and the dots), the heat map (the colours of the lowest, middle and highest numbers, the value of the middle colour, a fixed
  scale, the colour bar, the cells' gap, corners, line and decimals, the frame, the row and column names), the sankey (a colour for each box, the
  flows' colour and strength, the amount on each flow, the width of the boxes, a gap, the totals, a backing behind the labels, the alignment of the
  columns and their order), the pie (the hole, the first slice's angle, the gap, the pull-out distance, the order, what a label shows, where it
  stands, its decimals, the unit, the lines to moved labels, a colour for each slice), the racing bars (a colour for each bar, their thickness and
  gap, the numbers and their decimals, the period's name and size, the highlight colour and glow) and the bits (the colour of a 1 cell, the number
  as decimal, binary, octal or hexadecimal, the place values as numbers or powers of two, bits in a row, the size of the cells, the gap after 4
  bits, the colours of the lit bit and the number). A colour box offers the look's colours and "A colour of my own". The seven tools also take the
  "Size of the words" box. A gauge zone that ends past the gauge's highest value turns red like any number that must fit.
  Seven tools of structures and processes let a teacher change the words they print, how they draw and what they show, every box left empty keeping
  today's picture: the tree (a second small line under a node's text, the nodes as rounded boxes, pills, square boxes or plain words, the branches
  curved, straight or at right angles, the lines' width, the space between the nodes, the lit node's colour, the walking dot's colour and size),
  the hash table (the hash function's name, the colours of a found key, a missing key and the lit parts, the arrows' width, the bucket numbers,
  the arrows inside a chain and the rule under the function's name on or off), the linked list (singly, doubly or circular, the word after the
  last node, the next box on or off, the nodes' size, the arrows' width and dashes, a colour for head, current and prev), the data structure
  (numbering the cells from 0 or 1, the queue's end words on or off and in the video's language, where the counters stand, a colour for each cell
  from the start, the cells' size, gap and corners, the colours of a lit cell and a finished cell, the cross-out's colour and width), the memory
  (under "The two areas": the stack and the heap on or off, their names, their widths, the heap on the left, the newest frame at the bottom; under
  "Look of the memory": the objects' shape, the arrows' width, the lit part's and a freed object's colour), the state machine (a state's shape, its
  start dot or double ring, a colour and dashes for a move, the lit state's colour and glow, the dot, hand-drawn lines, the space between the
  states and their size) and the flowchart (the same look boxes, and arrowheads on or off). All seven take "Size of the words". The tree's show and walk,
  the flowchart's show and send, and the state machine's show and transition have "How long it takes".
  Seven more tools let a teacher change how they draw, every box left empty keeping today's picture: the scatter plot (the names of its groups as a
  legend, and under "Look of the plot" the dots' size, the grid and the numbers on or off, the lines' width and style, the trend line's and the bell
  curve's colour, a fill under the curve), the matrix (a colour for each item and each corner, the dots' size, the grid lines and the axis words on
  or off, how much a lit item grows), the physics tool (gravity, shown as 1 with the hint "1 is Earth; 0.17 is the Moon", air drag, walls and floor on
  or off, a speed for slow motion, a body's fill, outline and trail, the labels' size, the pendulums' strings on or off), the graph walk (a shape and
  a colour for each node, a word on each line, lines with or without arrow heads, the waiting list's name and its hint line, the colours of the
  current, visited and found nodes, the walk's speed), the Venn diagram (a colour for each circle and thing, the fill's strength, the lit part's
  colour and strength, the circles' names on or off, the things as pills or plain words), the unit chart (the groups' names as a legend with
  counts on request, the icons' size and gap, the colour of empty icons, filling by rows or by columns; in a room the places' colour, corners and
  outline, a colour for each thing, the speed of things coming in, growing and going out) and the chalkboard (in "The chalk and the look of the
  board": the speed of the writing, the thickness of the chalk, the camera's move time, the falling dust, the board's colour green, black or
  blue-grey, the size of the words and the pointer's colour; every chalk colour box takes "A colour of my own"). All seven also take "Size of the
  words" (Small, Normal, Large), and every colour box offers "A colour of my own", which opens a colour picker and saves `#rrggbb`; a name of the
  look still saves as the name. An action that moves has "How long it takes" and, where it brings in parts one by one, "Gap between the parts"
  (`seconds` and `step` on the action; empty keeps today's timing). Every tool of the program has these two boxes on its moving actions, not only the seven; where today's timing follows the animation's length, the box shows the longest time and the hint says so.
- **Involved components:** `web/src/SchemaForm.jsx` (`ChoiceField`, `ContentContext`, `PairField`, `GridField`, `MapKeysField`, `JsonField`),
  `web/src/schema_rules.js` (which boxes a kind needs, `isOverFit`, `fillRequiredText`, `isPairSchema`,
  `resolveNumberLimits`, `findSharedPlaces`, `findFreePlace`, `followGridEdit`, `findLoopFlows`, `readJsonBoxText`, `readDefaultOf`,
  `expandSchemaRefs`, `listFreeChoices`),
  `web/src/project_model.js`
  (`changeSceneContent`, `fitMapKeys`, `makeFreeId`, `makeHintLine`, `listOfferedActions`, `listChoicesFrom`, `chooseNewItemIds`,
  `chooseNewShownText`, `fillNewPairText`, `followCopiedLists`, `findPathStartId`), `web/src/section_memory.js`.
- **Tests:** `tests/round14_tool_rules.test.mjs` (the series, the narrowing, the gauge bar's name, the grown hash table, the quiz's answer, the new pendulum, the 3D walk, the tree walk, the typed tools' boxes, the remembered sections), `tests/scene_round14_keys.e2e.test.mjs` (the same in a browser at 1280 and 375 px), `tests/studio_page.e2e.test.mjs` ("edits the content"), `tests/chalkboard.e2e.test.mjs` (the lists, rows of
  numbers, kinds of value and maps of the drawn diagram), `tests/tool_fixes.e2e.test.mjs` (the text card's kinds and
  stars, the chapter's limit, a renamed and a new phrase, the help lines), `tests/project_model.test.mjs` (the same
  rules without the page, read from the real contracts), `tests/form_rules.test.mjs` (range words, `fits_in`, a new
  item's copied number), `tests/scene_link_tools.e2e.test.mjs` (the flowchart, dialogue, funnel and gantt boxes in a
  browser), `tests/round8_tool_rules.test.mjs` (the pair, the number limits, the shared places, the grid, the cells, the
  settings of an action, the link names), `tests/scene_round8_keys.e2e.test.mjs` (the hash table, heat map, hosts and
  isometric boxes in a browser), `tests/round9_tool_rules.test.mjs` (the places of an action's targets, the positions of a list at that
  moment, the rules that size a list, the step place, the start between, the known names, the lost targets),
  `tests/scene_round9_keys.e2e.test.mjs` (the layer stack, linked list, map and matrix boxes in a browser),
  `tests/round11_tool_rules.test.mjs` (the values that follow a list, the loops, a box shown for a ticked box, the renamed cards, the path
  steps, the play range, the start of a number box, the JSON box, the words of a new item at every depth),
  `tests/scene_round11_keys.e2e.test.mjs` (the pie, racing bars, request and response and sankey boxes in a browser),
  `tests/round13_tool_rules.test.mjs` (a schema that refers to itself, the sum a number fits inside, a list that may not repeat, the
  tree's walk, the unit chart's room and grow, the fix text for a missing thing), `tests/scene_round13_keys.e2e.test.mjs` (the tree, unit
  chart and venn boxes in a browser, at 1280 and 375 px), `tests/scene_round19_tool_settings.e2e.test.mjs` (the new boxes of the tree, hash
  table, linked list, data structure, memory, state machine and flowchart at 1440 and 375 px with touch: each title, one saved change, the last
  box in reach, the colour box's own colour, the cells' first number) and the six `tests/cases/test_round19_*_settings.py`
  files (what each page draws for each new setting, and that no setting left out changes the picture), `tests/scene_round18_tool_settings.e2e.test.mjs` (the new boxes of the gauge,
  funnel, heat map, sankey, pie, racing bars and bits at 1280 and 375 px with touch: each title, one saved change, the last box in reach, the
  colour box's own colour, the red gauge zone) and `tests/cases/test_round18_tool_settings.py` (what each page draws for
  each new setting), `tests/scene_round17_tool_settings.e2e.test.mjs` (the new boxes of the matrix, scatter, physics, graph walk, venn, unit
  chart and chalkboard at 1440 and 375 px with touch: each title, one saved change, the last box in reach, the colour box's own colour, the
  chalkboard's look group, the two timing boxes of an action) and `tests/cases/test_round17_tool_settings.py` (what each
  page draws for each setting, against the same scene without it).

## Chalkboard, every option

- **What it does:** the chalkboard's content has a form of its own with a control for every option of the tool:
  - the board: the teacher writes the title in this scene, the colour of the line under it, start on a wiped board;
  - the parts of a board wider than the screen (at most 4): add, rename, move, remove, the heading of each part, the
    part the camera starts on; renaming or removing a part changes every cell, sentence and camera move that names it;
  - the cells, each a word, a formula, a ready-made diagram or a drawn diagram: add of each kind, copy, move up or down,
    remove, change what it holds, its id, its meaning written small, its frame (none, box, circle), its chalk, the chalk
    of the ring a `mark` draws, its stage (1 to 4) and its part; a formula has a row of maths keys always open (fraction,
    power, index, root, matrices, sum, integral, limit, signs, Greek letters, vector), each showing the piece as it is
    drawn, put where the cursor stands with its first letter selected, with its length counted against 90, and the
    formula drawn under its box while it is typed (fractions, roots, powers, matrices in the browser's own maths), and
    each matrix of it as a grid of boxes with rows and columns to add or take off; a formula
    is named in plain maths ("1/2 + √9") and a matrix's places in words ("row 1 column 2");
  - a ready-made diagram: its kind, chosen from a grid of small drawings with the kind's plain name under each (all 15: bar
    chart, histogram, pie chart, line chart, scatter clusters, regression, classes, number line, unit circle, venn,
    network, triangle, normal curve, vectors, 3D point; each button is at least 40 px tall, the chosen one is ringed and
    ticked, an arrow key moves from one kind to the next and Space or Enter picks it) and only the settings
    that kind reads, the settings the board works out left out until set, a network's edges picked from its names, and
    the number of steps it is drawn in with the ids an action names them by (`chart:2`, `chart:3`);
  - a drawn diagram: its axes (2d, 3d, number line, none), equal units, the ranges, the axes' names, the ticks, the
    guide lines of 3d, and lists of points, lines and arrows, curves, shaded areas, bars, circles, arcs, angles, words and
    rings round groups of points, each piece with its colour and step, and the names of the points offered where a line
    or an angle names one; with the diagram picked on the board, a tap inside its 2D axes adds a point there;
  - the arrows: each end picked from the cells and from the rows, columns and entries of a formula's matrices, its
    chalk, move and remove;
  - the sentences: its words, chalk, the line under it, the chalk of the second line, the one word to ring (chosen from
    the sentence's own words as buttons, on its card and under a phone's board), its part, move and remove; "Ring it"
    goes into the animation that writes the thing when the stage shows an earlier one, and says so.
  Renaming a cell or a sentence renames it in the arrows and in every action that names it; removing one removes its
  arrows and its targets in the actions, and an action left with nothing to name is removed. An action's targets are
  listed by kind: `write` offers the cells, the later steps of a diagram and the sentences; `arrow` and `erase` the
  arrows; `point` the cells, the places in a formula's matrices and the sentences; `mark` the cells and the sentences; `go`
  the parts. A `point` action also has a "Laser" choice for how the red dot marks its target: "Automatic (underline a
  line of text, circle the rest)" (the board chooses from the target; it is what a new action has), "Underlines it" (the
  dot sweeps to and fro along a line under the target) or "Circles it" (it goes all the way round the target); the dot
  never rests on a point, is always one small point, and there is no size box.
- **Involved components:** `web/src/ChalkboardForm.jsx`, `web/src/ChalkboardDiagrams.jsx`, `web/src/chalkboard_model.js`,
  `web/src/chalk_formula.js`, `web/src/SchemaForm.jsx`, `web/src/SceneDetails.jsx` (`GroupedTargetPicker`).
- **Tests:** `tests/chalkboard_model.test.mjs` (the buttons' effect on the scene, the places of a matrix as the board
  reads them, the diagram kinds and pieces against the contract, the laser's way of marking), `tests/chalkboard.e2e.test.mjs`
  (every group of the form driven in the page at 320, 390, 768 and 1440 px, read back from the saved project, the
  laser's choice among them); the dot's size and its underline and circle are checked in
  `tests/cases/test_chalkboard_template.py`.

## Chalkboard, editing on the board

- **What it does:** the board in the live view is the editor, with a mouse or a finger:
  - a tap picks the word, formula, sentence, diagram, arrow or drawn line under it (the nearest chalk within 22 screen
    pixels, 40 for a finger on a thin line); a box marks it, the line under the board names it, its card in the form gets
    the cursor and keeps a tint, and a tap on an empty spot, on the dark stage or Escape lets it go;
  - a picked thing is dragged to its own place, snapping to the other things' edges with a guide line, or stepped with
    the arrow keys; the "Picked on the board" card puts it back, moves it in the order, rings it when the voice says it,
    underlines it, and removes it (Delete on a desktop, Remove under the board on a phone);
  - a row under the board adds a word, a formula, a sentence, a ready-made or a drawn diagram, or an arrow, each as one
    Undo step; a new thing is picked and placed by the next tap on an empty spot;
  - a round handle beside a picked word, on the side where it covers no other word, is dragged to another word to draw
    an arrow between the two;
  - the Line and Pen buttons draw chalk lines by hand, saved as the board's drawings and written by an animation; a
    drawn line is dragged or stepped like a word;
  - each chalk is chosen from round swatches in the board's own colours;
  - a thing added is drawn at once: the stage moves on to the animation that brings it in;
  - the example note on the stage has a "Remove the example" button, and a board left with no word, formula or diagram
    shows an empty board and the line "The board is empty. Add a word, a formula or a diagram with the buttons under
    the board.", never the removed example faded under an error;
  - on a phone one strip under the board holds the animation stepper, the picked thing's buttons and the add buttons,
    the box that writes its words (with the maths keys for a formula), and its chalk, "Written in" and ring, so nothing
    needs the Details tab and the board stays in sight.
- **Involved components:** `web/src/LiveView.jsx`, `web/src/PickBox.jsx`, `web/src/stage_text.js`, `web/src/board_move.js`,
  `web/src/ChalkboardForm.jsx`, `web/src/ColourControl.jsx`, `web/src/chalkboard_model.js`, and the board page
  `renderer_web/templates/chalkboard.html` with its contract.
- **Tests:** `tests/chalkboard_model.test.mjs`, `tests/board_move.test.mjs`, `tests/stage_pick.test.mjs`,
  `tests/chalkboard_tap.e2e.test.mjs`, `tests/chalkboard_arranging.e2e.test.mjs`, `tests/chalkboard_drawing.e2e.test.mjs`,
  `tests/chalkboard_phone.e2e.test.mjs`;
  the board page's drawings, underlines and bent arrows in `tests/cases/test_chalkboard_template.py`.

## Component bar

- **What it does:** a bar over the live view has two groups. "In this scene" holds the parts a scene is made of, each
  with its own icon and colour: Voice, Picture, Avatar. "New scene" holds "All tools…" and six tools, each with a small
  picture of its example: the tools the project's scenes use most come first, then the usual ones (chalkboard, text
  card, pie, flowchart, terminal, map). On a phone the bar is in a sheet (the + button of the View tab). Tap one, or
  drag it onto the scene, to add it: a tool adds a new scene with that tool right after the chosen scene and leaves the chosen scene as it was (the
  chosen scene's own tool changes only through "Change tool"), the avatar appears (dropped on the scene, in the corner
  it was dropped in), and the part's settings open on the right (on a phone, the Details tab opens).
- **Involved components:** `web/src/ComponentBar.jsx`, `web/src/bar_tools.js` (which tools, in which order),
  `web/src/App.jsx` (`addComponent`, `addToolScene`), `web/src/LiveView.jsx` (`onDrop`, `findDropCorner`).
- **Tests:** `tests/studio_page.e2e.test.mjs` ("a tool tapped in the component bar adds a scene after the current one
  and leaves the current scene alone defect", "adds a tool and the avatar from the component bar, and each one's
  settings open", "drags the avatar onto a corner of the scene"), `tests/chalkboard.e2e.test.mjs`.

## Settings of the chosen part

- **What it does:** the details panel shows the settings of one part of the scene at a time, chosen by its tabs (Tool,
  Voice, Avatar, Scene) or by tapping that part on the live view: the drawing opens the tool's settings, the avatar its
  own, the words line under the scene the words. The Scene tab holds the look and, when d2v's checks find any, the
  problems; the tab carries no count. Each part is a section the user opens or folds, and the choice is remembered for the scene in that browser
  (the language and "Write with the model" start folded, the content and the actions on each animation start open). The Avatar tab names each face as
  a person ("Young woman, long dark hair") and "See every face" shows a card with each face's picture.
- **Involved components:** `web/src/SceneDetails.jsx` (`SceneDetails`, `COMPONENT_TABS`), `web/src/LiveView.jsx` (the
  tool layer, the avatar, the words line), `web/src/App.jsx` (`chooseComponent`).
- **Tests:** `tests/studio_page.e2e.test.mjs` ("tapping the avatar or the words on the scene opens their settings").

## Animations: words, mood and actions

- **What it does:** each animation holds the sentence the voice says and its mood (calm, happy, surprised, sad, angry, warm,
  excited, serious, curious, unsure), in the Voice settings, and the actions on screen while it is said, in the Tool settings:
  chosen from the tool's own actions, each with one line on what it does and the things it acts on as buttons to tick.
  Animations are added and removed. The title of the scene shows its length against the limit of 48 characters. An action
  whose targets are not ids of the content (a cell number, a count, a word, a key and a bucket, `null`) takes them as a
  typed line labelled "Targets, typed" (shown only for an action that has no buttons, or whose targets are typed
  values), where a number stays a number; an action that takes no target shows no target line at all. While no button
  is chosen, an action that takes any number of targets says "none chosen: all", and one that needs a target says
  "Choose at least one." in red; a new action that needs a target starts with the first one the tool offers, and a
  change of action keeps the targets the new action can name. A tool whose contract lists the only targets an action
  takes (the chapter's `fixed_targets`: card and subtitle) offers them as buttons. An action whose contract counts its
  numbers from the content (`target_numbers`: an agenda's stops from 1, an atom's shells from 1, a bit row's positions
  from 0) offers one button for each, a number kept as a number, and a number the content no longer has shows in red as
  "<number> (missing)"; the contract's own words for the targets ("[stop number]", `["left" or "right", count]`) show as
  one quiet line under the typed box or the buttons, and an action that takes anything with nothing to offer (an
  agenda's show) has no typed box. An action that takes one target (`max_targets: 1`: an agenda's light, an app
  screen's click and type) lets a new choice replace the earlier one, and says "This action takes one target only." in
  red when a saved scene holds more; "Choose at least one." in red also stands under a typed box when an action that
  needs a target has none. An action limited to some kinds of part (`target_kinds`: click offers buttons, type offers
  inputs) offers only those, each as the part's text and kind ("Sign in (button)", its id in the tooltip); `target_kinds:
  []` offers no id button at all (a data structure's cell actions and a cycle's advance and spin name no part). A
  `target_numbers` rule with `shown_for` counts only for the content it names (a data structure's cell buttons show
  for an array, so a stack or a queue keeps its typed box). A tool whose content has a kind offers
  only the actions of that kind; an action limited to some kinds of the content (`for_kinds`: a data structure's push
  and pop for a stack, enqueue and dequeue for a queue, compare, swap, set and point for an array) is offered only for
  those, and a change of kind drops the old kind's actions (the kind is the content's `kind`, or the field its schema's
  `kind_field` names: a funnel's `pour` is for a funnel, so a change to a pyramid drops it). An action that takes one kind
  of id (`target_ids`: a flowchart's send takes arrows, a dialogue's say takes lines and its wave, point and nod take
  people, each one target; the same in the graph walk, git history, globe, gauge, isometric, state machine, sankey, map, venn,
  unit chart and the other tools of the round 7 sweep) offers only those, and no typed box stands beside the buttons; a list's
  buttons show the text its contract names (`shown_text`: "Visited",
  "User submits form"), with the id in the tooltip and the part's kind in brackets only for a part that has one. An action whose
  targets are an ordered pair of ids (`target_slots`: a git history's branch, "Branch" then "Starts on", fast forward "Branch"
  then "Moves to", conflict "Merged into" then "Merged") shows one choice for each place, saved in that order whatever order
  they were chosen in; an id the place does not take stays shown as "<id> (not in the list)" in red until it is chosen again.
  A commit's branch and parents, a graph walk's line ends, a globe's arc ends and the other tools' link, move, flow and route
  ends are choices from the scene's own parts (`choose_from`, also from a list of plain texts such as the branches), and a renamed
  branch follows into the commits on it and into the actions that name it. A gauge shows the zones only for a dial and the bars
  only for bars, offers highlight only for bars, and says "Bars that fill up is needed" while its bars are missing; the page's
  error "This scene cannot be drawn" goes as soon as the content is put back to one the page already drew. Typed
  pairs that name a task (a gantt's today, progress and delay) offer no task button and say in words what to type
  (`target_hint`: "A task, then the share done from 0 to 1"). The action list shows each name in plain words ("cross
  out"), the saved name unchanged. The settings of an action besides its targets that its contract describes
  (`event_fields`: the host that raises a hologram, chosen from the cast, the label under it, where it floats to, how far
  into the animation it ends) each have a box of their own under the targets, and a new action starts every required one with a
  value that exists (a hologram opens from a host of the cast); a setting no contract describes is typed as a JSON object in
  a box labelled "Other settings", folded under "More settings", which leaves out a value a box
  above already sets (the laser's way of marking). An action that names one show of a fixed list (`fixed_targets` with
  `max_targets` 1: the hosts' hologram and its nine shows) replaces the first choice with the second, and so does naming the
  winner of a versus or a face-off, which has one winner. A box with a limit counts its letters and says "full" in orange at
  the limit, where it stops taking more; the box typed in on the picture counts them too. An action that
  needs a part of the content (`needs_data`: a hash table's resize) is offered only while the content holds it. The numbers
  an action takes can be counted from a number of the content (`count_of`: the hash table's buckets, and the buckets after a
  resize). An action may name a cell of a grid by a chosen row and a chosen column (`target_cells`: the heat map's highlight,
  buttons for the rows, the columns and each chosen cell, "Row | Column", red when its row or column is gone); a renamed row or
  column follows into the cells. A link whose two ends are choices from the scene's own parts is a button named by those parts
  ("Your laptop → Web server", its id in the tooltip), the buttons of an action that plays its targets in order
  (`ordered_targets`) show the number of each chosen one, and an action may title its buttons by kind
  (`target_group_titles`: "Tiles", "Links"). The words box of an animation grows with its sentence, up to six lines. The ids of
  edges (`a->b`), cards (`order.request`) and parts inside parts (a memory frame's variable) are offered and known, so
  Problems lists only a target the content really lacks. An action whose places are of different kinds
  (`target_slots`) shows one box for each place of its own kind: a text with its length (a layer stack's packet, "Packet text"),
  a value (a linked list's new node), a number inside its range (a matrix's move, "Place from left to right"), fixed words (an
  arrow's name), a choice of ids with an empty choice for a place that may be left out ("the bottom": the layer a packet stops at),
  or a choice of the positions a list holds at that moment, after the actions before it (a linked list's `point`, `insert` and
  `remove`; `highlight` and `done` offer those nodes as buttons: `target_numbers` with `changed_by`), with "no node" where a
  place may be none. A matrix's quadrants read "Quick wins (top left corner)" under "Quadrants". A layer stack's `send` is offered
  only while "Two stacks side by side" is ticked (`needs_data` with a value), and ticking it gives the names above the stacks their
  second name (an `allOf` rule's `else` and a list that follows the box the rule reads). A new matrix item or map place starts a
  step from the last one (`distinct` with `step`), and a map's new bend starts half way between its route's two places
  (`start_between`) in boxes named Longitude and Latitude. A map's "Part of the world shown" is a choice ("Fit the places
  (default)", "The whole world", "A region" with its four edges: `kind_choices`); its country and river names suggest the names the
  map knows and are red when none (`names_from`, read by the server from the files the map draws from); "What travels the
  route" shows only the words and saves `object:<words>` (`value_prefix`). An action that names a layer, a node or a value the
  content does not hold is told by its action, its animation and the place ("Action 1 of animation 2: Stops at layer is "transport", which the
  content does not hold") in the Problems list and in the live view in place of the page's own error.
  A new item of a list inside a list (a memory frame's variable, a mind map's idea) or of the pendulums gets a free id (free in the
  whole content, from the contract's id word or the list's own name) and the example's words, and a rename of such an id is followed
  into the actions. A new motion scene in a Short project has its places scaled to the 1080-wide frame, its place boxes say the frame's
  range (`frame_range`), an object's width and height boxes stop at the frame's own 1080 and 1920 in a Short project (`tall_frame_maximum`;
  1600 and 900 in a wide one), and a picture outside the frame is told by the object's name without the tool's name and code marks. A motion
  example names only animations its scene has, a move starts as a move with only the boxes of its kind, its object is a choice of the
  scene's objects, its places are named boxes ("Place from the left", "Place from the top"), and its picture is a choice of where it
  comes from plus the words (`prefix_choices`). A memory push or free takes one id of its own kind, a pointer's "Object it points
  to" is a choice with "No object: cut the arrow" (`or_null`), a physics push has a speed to the right and a speed down (0 when
  left out), a new physics body, ramp or pendulum starts in a free place, and the mind map's and memory's buttons are named by the
  idea's or the variable's words (`shown_text` on nested lists).
  A request's send and reply take one exchange and a highlight takes cards (`target_ids` with `max_targets`), so a new highlight starts on a
  card; a renamed exchange follows into the cards that name it ("order.request" after "order" becomes "buy"). A racing bars play range is
  two choices of the periods, "Current period" and "Last period" for a place left empty, and the end shows once a start is chosen; a
  renamed period follows and a lost one is red. A sankey's trace and flow number their chosen buttons in play order (`ordered_targets`),
  a trace says "Choose at least two." until it has two boxes (`min_targets`), and a step no flow follows is red ("No flow runs from Food
  to Salary, so the path does not light it": `path_through`).
- **Involved components:** `web/src/SceneDetails.jsx` (`AnimationWords`, `AnimationActions`, `TargetPicker`, `TargetText`,
  `ActionOptions`), `web/src/project_model.js` (`addAnimation`, `removeAnimation`, `collectSceneTargets`, `collectIds`,
  `parseTargetText`, `describeTargetNeed`, `buildNewAction`, `changeEventAction`, `listFixedTargets`, `listTargetNumbers`,
  `describeTargetRule`, `collectTargetChoices`, `listActionTargetIds`), `web/src/target_check.js`.
- **Tests:** `tests/tool_fixes.e2e.test.mjs` (the actions of a card's kind, a new action's first target and the red line,
  the chapter's two buttons, no empty typed box, the folded settings), `tests/number_tools.e2e.test.mjs` (the number
  buttons, the red lines, the app screen's buttons named by text and kind), `tests/time_and_cell_tools.e2e.test.mjs`
  (the data structure's cell buttons and typed actions, a stack's cap of 10, the clock's start for its mode, the cycle's
  targets, a new station and stage, a list of plain values), `tests/test_web_template_fixed_targets.py`,
  `tests/test_web_template_page_only_keys.py`,
  `tests/project_model.test.mjs` ("a typed list of targets keeps numbers, null and words ... defect"),
  `tests/target_check.test.mjs` ("an edge, a card, a nested id and a typed action target are not missing defect"),
  `tests/studio_page.e2e.test.mjs` ("writes an animation"), `tests/usability_fixes.e2e.test.mjs` ("the typed targets box
  shows only when there are no target buttons ...", "the words of an animation show whole ...").
- **Not done:** no event ends in the timeline, so the live view's glide of the laser cannot be shown ending at an animation
  (the timeline carries only an event's start).

## A voice take for one animation

- **What it does:** an animation has an optional "Voice take" box under its words in the Voice settings (a whole number from 1
  to 999, empty by default). A voice of the ZONOS3-Mini family speaks the line again in another way for another take, which
  helps a line that rises in loudness at the usual one. The Full video speaks the animation in its take; every other voice and
  the Fast preview ignore it. A new take is a new sound, so only that line is spoken again. An (i) button by the label says
  what the box does. An agent sets it with `take` in `set_animation` and `add_animation`, and `take: null` gives the usual
  take back.
- **Involved components:** `web/src/SceneDetails.jsx` (the box), `web/src/project_model.js` (`changeAnimationTake`),
  `web/src/webmcp_tools.js`, `src/services/studio_project_service.py` (writes `take` into the script),
  `src/services/narration_service.py` and `src/services/tts_service.py` (the take is the request's `seed`).
- **Tests:** `tests/animation_take.test.mjs`, `tests/animation_take.e2e.test.mjs`, `tests/webmcp_tools.test.mjs` ("... its own
  voice take ... defect"), and `tests/cases/test_animation_take.py` in the program's own suite.

## Live view

- **What it does:** the middle is a stage: the scene as the video will be, the tool's real page at the video's size
  scaled to the largest size the middle allows, at the chosen animation, on a dark backdrop with a darker floor (the panels
  round it stay lighter, in light and in dark scheme). Play runs the scene with the animations' timing and Play all runs
  the scenes one after the other (see "Timeline"). It is rebuilt by d2v half a second after each change; nothing is
  rendered. While it is built, the old picture stays and a plain "Building the view…" line shows over it; the new
  picture takes its place once it is drawn. Pointing at the picture shows "Edit the drawing". The pictures a scene names (a library object, a photo d2v found) show too: the server
  serves the program's library and the folder of found pictures. A flowchart, state machine or graph walk scene shows
  its boxes and arrows too (the graph kit copies the scene's lists into the template page's own window before it
  lays the graph out). On a phone, a scene changed in Details is drawn while View is hidden, so the page measured its texts in a box
  with no width and View showed them squeezed over each other; now View draws the page again at its real size the first time it is
  shown after such a drawing. When two notes show over the picture (what the checker found and what the page's own drawing refused),
  they stand one under the other.
- **Involved components:** `web/src/LiveView.jsx`, `renderer_web/kit/graph_kit.js`, `server/scene_preview_service.py`, `server/studio_server.py`
  (`POST /api/preview`, the template pages under `renderer_web/`).
- **Tests:** `tests/test_scene_preview.py`, `tests/studio_page.e2e.test.mjs` ("shows the scene live"),
  `tests/live_view_pictures.e2e.test.mjs`, `tests/test_studio_server.py` (found pictures are served),
  `tests/scene_round13_keys.e2e.test.mjs` ("a scene changed in Details is drawn at its real size when View is opened", "two notes over the
  live view are both readable"), `tests/stage_round15.e2e.test.mjs` ("D1: ...", "D3: the old picture stays ...").

## Panels and stage only

- **What it does:** the scene list and the details panel can be resized by their borders next to the stage (drag a
  border, or focus it and press the left or right arrow key: 16 px a press) and folded away (Enter on a border, or the
  "Scenes" and "Details" buttons in the top bar). "Stage only" in the top bar, or the F key, hides both panels and the
  component bar; Escape brings them back. The widths and the folds are kept in the browser, per user of the browser,
  and a narrow window never leaves the stage under 300 px. On a phone the panels are the three tabs below, and these
  controls are not shown.
- **Involved components:** `web/src/PanelHandle.jsx`, `web/src/App.jsx` (`panels` state, `isStageOnly`, the F and
  Escape keys), `web/src/app.css` (`.panels`, `--scenes-w`, `--details-w`).
- **Tests:** `tests/stage_round15.e2e.test.mjs` ("D2: ...").

## Timeline

- **What it does:** under the stage every scene is a block as long as its time, with its animations inside it (each as long
  as its seconds, showing its first words) and a playhead. Clicking an animation jumps to it (the scene and the animation); the left
  and right arrow keys on an animation step to the one before and after, across scenes. "Play all" plays the scenes one after
  the other from the chosen one, the playhead moves, the next scene's page is drawn when its time comes, and "Stop all"
  ends it; a click on the timeline during a play stops it. A label "0:07 / 0:21" says the second of the whole video.
  The timeline scrolls sideways inside its own box when the video is longer than the screen. A scene not built yet uses
  the page's estimate of the voice's pace for its length.
- **Involved components:** `web/src/Timeline.jsx`, `web/src/timeline_model.js`, `web/src/playhead.js`,
  `web/src/LiveView.jsx` (`PlayTime`, the transport row), `web/src/App.jsx` (`playAll`, `endScene`, `seek`).
- **Tests:** `tests/round15_model.test.mjs`, `tests/stage_round15.e2e.test.mjs` ("D7: ...").

## Movement

- **What it does:** menus, dialogs, tab changes, the folding of the panels, a scene added to the list and the new
  picture of the stage move for 120 to 160 ms (never over 250 ms) with an eased fade or slide. A user whose system asks
  for less motion gets none of it (Mantine's own components and this page's own).
- **Involved components:** `web/src/theme.js` (`MOTION_MS`, `respectReducedMotion`), `web/src/app.css` (the
  `prefers-reduced-motion: no-preference` block).
- **Tests:** `tests/stage_round15.e2e.test.mjs` ("D3: ...").

## Problems from d2v's checks

- **What it does:** the same checks a video's scene passes run on every change: a title too long, a value the tool
  does not take, an action the tool does not have. Each problem shows in the Scene settings' Problems section with what
  to do, and in the live view when the scene cannot be shown; it never blocks editing. With no problem the section is
  not shown. A scene d2v's checks accept is also drawn once by d2v, a few seconds after the last change, and what d2v
  refuses only when it draws (a hash table step naming a key the table does not hold yet, a layout the scene's text
  breaks) joins the same list with d2v's own reason. A scene the tool's own page cannot draw shows "This scene cannot be
  drawn: <its first words>" over the live view and the same sentence under Problems, with the page's whole text under a
  "More" there, without code quotes; a long word in the Problems list wraps. A page error that names no kind (a venn thing in the same
  circle twice) is listed by its own sentence ("a thing is in the same circle twice: purr"), never by a line of the program's stack. While a scene cannot be built, or the tool's
  page cannot draw it, the live view keeps the last picture of the same tool that was drawn, dimmed, and the message of a
  scene that cannot be built is in the form's
  words ("Name of the stop (Stops of the route 1) is empty", "Number of protons must be 1 to 36, not 99", "Action 1 of
  animation 1 names sam, which the content no longer holds"); the checker's own
  sentence ("agenda: stops/0/label: ...") stays only in the Problems list.
- **Involved components:** `server/scene_preview_service.py`, `server/scene_check_service.py`, `web/src/SceneDetails.jsx`,
  `web/src/LiveView.jsx`, `web/src/App.jsx` (`reportPageProblem`).
- **Tests:** `tests/test_scene_preview.py`, `tests/test_scene_check.py`, `tests/studio_page.e2e.test.mjs` ("shows a
  problem"), `tests/scene_check.e2e.test.mjs` (a hash table step, a 3D `sit` given a `to` and moving pictures outside a
  Short frame, at phone and desktop widths), `tests/usability_fixes.e2e.test.mjs` ("a scene the tool's page cannot
  draw is listed under Problems in words").

## Avatar: none or circle

- **What it does:** each scene sets its avatar: none or a circle (a face always stands in a circle, never a box); small
  in a corner or large over the scene; and its face, or the project's. A project saved when the page still offered a
  box opens with a circle in its place. The live view draws it where it will be. Faces are named in words ("Young man
  kenji", not the file name), the scene's Face box has a row of its own, and the chosen face shows as a small picture
  beside it, also beside "Face for all scenes". On the stage the circle is dragged to one of the four corners (the
  places show as dashed circles while it is dragged; a drop makes it small there), and a handle on its edge changes
  the size: drag it out to make the circle large, in to make it small.
- **Involved components:** `web/src/SceneDetails.jsx` (Avatar section, `FaceSelect`), `web/src/MakerParts.jsx`
  (`sayFace`), `web/src/LiveView.jsx` (`placeAvatar`, `findDropCorner`, the drag and the size handle).
- **Tests:** `tests/studio_page.e2e.test.mjs` ("sets the avatar to a small circle in a corner, and offers no box
  defect"), `tests/test_project_store.py` (a Long project's avatar is a circle, and a saved box opens as a circle),
  `tests/usability_fixes.e2e.test.mjs` ("faces are named in words, the face box has its own row, and the face shows as
  a picture").

## Look per scene

- **What it does:** a scene can take its own look (dark shown as "Night", whiteboard, chalkboard, blueprint, neon arcade,
  candy arcade) instead of
  the project's, chosen from cards that each show the scene in that look; "Same as the project" is the first card and
  "Use this look for all scenes" makes the project's look the scene's for every scene. The project has one accent
  colour (the colour of what matters in the drawing) to change: a colour box and "Back to the look's own accent". It
  shows in the live view, the small pictures and the Fast preview; the Full video and the export keep the look's own accent.
  This is the video's look in the live view; the studio's own colours are the theme below.
- **Involved components:** `web/src/LookCards.jsx`, `web/src/SceneDetails.jsx` (Look section), `server/scene_preview_service.py`
  (`_build_style`, `list_style_colours`), `server/preview_video_service.py` (the Fast preview's look).
- **Tests:** `tests/test_scene_preview.py`, `tests/stage_round15.e2e.test.mjs` ("D8: ...").

## Phone layout

- **What it does:** on a screen up to 820 px wide, the scene list, the live view and the details are three tabs at the
  bottom, each with an icon; tapping a scene opens its live view. Every panel scrolls by touch to its last line. The
  View tab changes scene itself: "Previous scene" and "Next scene" buttons (44 px) with "Scene 2 of 4", and a swipe
  of 60 px or more across the stage; the + button opens the component bar in a sheet.
- **Involved components:** `web/src/app.css`, `web/src/App.jsx` (`PHONE_TABS`, the sheet), `web/src/LiveView.jsx`
  (the scene stepper, the swipe).
- **Tests:** `tests/studio_page.e2e.test.mjs` (the phone run, on an iPhone 13 with touch),
  `tests/stage_round15.e2e.test.mjs` ("D9: ...").

## Small screens from 320 px

- **What it does:** 320 px is the smallest screen width. At 320, 390, 768, 1100 and 1440 px nothing runs past the
  screen's side and the page never scrolls sideways: not the login or start screen, the editor, any of the four
  details tabs, the tool picker, the share dialog or the colour scheme menu. A box that is meant to scroll by itself
  (the component bar) does so inside its own width.
- **Involved components:** `web/src/app.css`.
- **Tests:** `tests/studio_page.e2e.test.mjs` ("nothing runs past the side of the screen at 320 px ... 1440 px").

## Theme from one or two hues

- **What it does:** every colour of the studio's own page, in both colour schemes, is made from two hue values in one
  file, `web/src/theme.js`: the primary hue (teal, 180, taken from the docs website's accent) for buttons, the chosen
  part and links, and an accent hue (red-orange, 14) for problems and the failed-save line. The greys carry a trace of
  the primary hue. Change either value and the whole page changes colour. No colour code is written anywhere else, and
  nothing is violet, indigo or purple, and nothing has a gradient, a glow or a pill.
- **Involved components:** `web/src/theme.js` (`buildTheme`, `buildCssVariables`, `buildFaviconHref`),
  `web/src/main.jsx`, `web/src/app.css` (only Mantine's variables).
- **Tests:** `tests/theme.test.mjs` (a new hue gives a new primary colour and tinted greys, no purple in any scale,
  text contrast, no colour code outside the theme file), `tests/studio_page.e2e.test.mjs` ("no element paints a
  gradient or a violet, indigo or purple colour, in either scheme").

## Light and dark

- **What it does:** the page follows the device's light or dark setting until the user chooses. The colour scheme menu
  in the top bar (also on the login and start screens) offers Light, Dark and Same as device, and Mantine keeps the
  choice in the browser.
- **Involved components:** `web/src/ColorSchemeMenu.jsx`, `web/src/main.jsx`.
- **Tests:** `tests/studio_page.e2e.test.mjs` ("the colour scheme follows the device and the menu switches it").

## Name and logo

- **What it does:** the studio is called Media Vibe Studio, MVS for short: a flat square in the theme's primary colour
  with an M and a play mark. The full logo (mark and name) sits at the top of the login and start screens, the mark in
  the top bar and, drawn in the same colour, in the browser tab. It changes with the primary hue.
- **Involved components:** `web/src/Logo.jsx`, `web/src/theme.js` (`buildFaviconHref`), `web/src/main.jsx`.
- **Tests:** `tests/studio_page.e2e.test.mjs` ("shows the logo").

## Served under a base path, and set by environment

- **What it does:** the studio can be served at `https://host/mac/vibe-studio/` behind a reverse proxy. Started with
  `--base-path /mac/vibe-studio` it serves only below that prefix (the bare root answers 404, the bare prefix goes to
  its slash form), sets the login cookie for `Path=/mac/vibe-studio/` and clears it on the same path at log out. Behind
  a proxy that strips the prefix, the server keeps the default base path `/`, and the cookie takes its path from the
  proxy's `X-Forwarded-Prefix` header. The built page names every file, API call and tool page relative to itself, so it
  works under any prefix. Every setting (`--host`, `--port`, `--projects-dir`, `--samples-dir`, `--users-file`,
  `--base-path`) can also come from the environment (`MVS_HOST`, `MVS_PORT`, `MVS_PROJECTS_DIR`, `MVS_SAMPLES_DIR`,
  `MVS_USERS_FILE`, `MVS_BASE_PATH`); the flag wins.
- **Involved components:** `server/studio_server.py` (`read_settings`, `normalize_base_path`, `_handle`,
  `_find_cookie_path`), `web/src/base_path.js`, `web/src/api_client.js`, `web/src/LiveView.jsx`,
  `web/vite.config.mjs` (`base: "./"`).
- **Tests:** `tests/test_studio_server.py` ("under a base path ...", "the bare base path goes to its slash form",
  "every setting is read from the environment and a flag wins"), `tests/theme.test.mjs` (the base path functions),
  `tests/studio_page.e2e.test.mjs` ("serves nothing at the root, and the login and an editor action work below the
  prefix defect").

## Words written by a model

- **What it does:** in the Voice part, "Write with the model" sends the scene's title, tool and content, what each animation
  shows (its actions and their targets), and the words already written, to a language model, which answers one sentence
  for each animation; it is told the words are spoken, so "3x3" comes back as "three by three". An answer that is a JSON
  list with its braces left off, or a list with a broken escape, is still read as the sentences it holds. "Use these
  words" fills only the animations still there. The model tested is `qwen3.6-35b-a3b-mtp` in LM Studio on another Mac
  (2.5 to 8 s a scene). The sentences show as a numbered
  draft; "Use these words" puts them into the animations, "Discard" drops them. A language host that is not set, or does not
  answer, shows one plain line beside the button ("No language model host answers at <address>"). The host is any
  OpenAI-compatible chat host (LM Studio is one): `MVS_LM_URL` (without it, `lmstudioBaseUrl` of the program's
  `playbook.local.json`), `MVS_LM_MODEL`, `MVS_LM_API_KEY`, `MVS_HOST_TIMEOUT_S`.
- **Involved components:** `web/src/MakerParts.jsx` (`WordsMaker`), `web/src/SceneDetails.jsx` (`WordsSettings`),
  `web/src/api_client.js` (`makeWords`), `server/maker_service.py` (`write_words`, `parse_sentences`),
  `server/studio_server.py` (`POST /api/make/words`).
- **Tests:** `tests/test_maker.py` (the prompt, the sentences, the missing and the dead host), `tests/project_model.test.mjs`
  (`applyDraftWords`),
  `tests/details_makers.e2e.test.mjs` ("the model writes the words of each animation, and the owner keeps them", "each maker
  says in plain words that no host answers").

## The voice of an animation, spoken by Kokoro

- **What it does:** "Make the voice" under an animation's words has Kokoro, the fast local voice, speak them in the avatar
  face's own voice (`voice_id` of the face's entry in the presenter credits, else the narrator `bf_emma`) and plays the
  sound on the page, with a player to repeat it. The sound is a file of the project, made once for the same words and
  voice. Kokoro speaks English only: another language says so in one line.
- **Involved components:** `web/src/MakerParts.jsx` (`VoiceMaker`), `server/maker_service.py` (`make_voice`),
  `server/studio_server.py` (`POST /api/make/voice`, `GET /api/projects/<folder>/media/<file>`).
- **Tests:** `tests/test_maker.py` ("the voice is really spoken by kokoro ..."),
  `tests/details_makers.e2e.test.mjs` ("the voice of an animation is really spoken by Kokoro and played on the page").

## The narrator's voice: Pocket TTS and the owner's own voice

- **What it does:** in the Voice tab, "The narrator's voice, for all scenes" (English) offers "Jean (Pocket TTS)" and "Your voice
  (female-me)" beside Kokoro's voices; for either, "Speed of the voice, for all scenes" offers Normal, A bit faster (1.15) and
  Faster (1.25). Jean starts at Normal, the owner's voice at Faster (1.25). The voice is spoken by the `pocket_en` engine of
  the speech model server, in the fast preview, "Make the voice" and the full video. The agent tool `set_project_settings`
  takes `voice` (`pocket-jean` or `pocket-copy`) and `voice_speed` (a number); `get_options` lists both. A project keeps the
  speed inside its voice (`pocket-copy@1.3`). Pocket TTS's Alba and Marius are never offered: the owner rejected them.
- **Involved components:** `web/src/voice_choices.js`, `web/src/SceneDetails.jsx`, `web/src/webmcp_tools.js`,
  `src/services/pocket_english_speech_service.py`.
- **Tests:** `tests/webmcp_tools.test.mjs` ("an agent chooses Pocket TTS's Jean ...", "the speed of a Pocket TTS voice ..."),
  `tests/test_maker.py` ("a pocket tts voice is asked of the pocket english model ...", "a locked cloning model reaches the page ...").

## The speech model: VelvetVoice, and a voice made from a sentence

- **What it does:** in the Voice tab, "Language and narrator", "The speech model, for all scenes" offers VelvetVoice beside
  Chatterbox and ZONOS3-Mini. With it chosen, "The narrator's voice, for all scenes" lists its 27 English voices
  (Alba first) and each saved sound it can copy as "Copy of <name>". Under "Upload a sound to copy its voice" a box,
  "Describe a voice", takes a sentence ("a calm older man, slow and warm") and a name; "Make this voice" is disabled until both
  are written. While the voice server works the box says "Making the voice. This takes about 2 minutes."; then the new voice
  is spoken once (a short sample, with a player to hear it again), and it becomes the project's voice and stays in the voice
  list, also after the page is loaded again. A voice server with no VelvetVoice installed, or one that refuses the sentence,
  is told in one red line beside the button, and what was written stays. A voice that was made but whose sample could not be
  spoken is kept, and the line says so. VelvetVoice speaks English only. This is the production use: the full video speaks the
  chosen voice through the voice server, as it does for the other speech models.
- **Involved components:** `web/src/VoiceModelPicker.jsx` (the `VoiceDescriber` box), `web/src/voice_choices.js`,
  `web/src/api_client.js` (`describeVoice`), `server/voice_library_service.py` (`SPEECH_MODELS`, `describe_voice`,
  `describe_voice_with_sample`), `server/studio_server.py` (`POST /api/voices/describe`), `web/src/MakeSummary.jsx` (a
  VelvetVoice voice is named by its own name in the preview's summary line).
- **Tests:** `tests/test_voice_library.py` (the catalogue, the 27 voices, the description sent with no file, a missing
  installation, a refusal, the sample, another user's project), `tests/velvet_voice.test.mjs`,
  `tests/velvet_voice.e2e.test.mjs` (1440, 1100, 768, 390 and 320 px, a fake voice server).

## A voice copied from a long recording of your own voice

- **What it does:** `POST /api/voices/from-recording` takes a name and a long recording of one person speaking (a sound file
  on the studio's computer, `path`, or an upload, `fileName` and `data`), finds where that person speaks, and saves the
  cleanest 10 seconds as the voice `clone:<name>` on the voice server, ready for Chatterbox, VelvetVoice and ZONOS3-Mini to
  copy. The recording may hold silence and game sound: a loud noise with no pitch is not taken for the voice, speech with
  noise under it or clipped speech loses to clean speech, one stretch of speech of 10 seconds is preferred to short phrases
  joined, and the sample is made one channel at one loudness. A recording with no speech or under 3 seconds of it is
  refused with the seconds found; a missing file or one that is not sound is refused naming the file. The same is the
  command `mvs voice-from-recording --recording FILE --name NAME`, which saves into this computer's voices folder. The page
  has no button for it yet.
- **Involved components:** `server/voice_library_service.py` (`save_voice_from_recording`), `server/studio_server.py`
  (`POST /api/voices/from-recording`), the program's `src/services/voice_sample_service.py` (the picking),
  `src/cli/voice_sample_command.py`.
- **Tests:** `tests/test_voice_from_recording.py` (a file on this computer, an upload, the API with a login, the refusals,
  the size limit, no voice server), the program's `tests/cases/test_voice_sample.py` (the picking, on synthetic speech, game
  noise, clipping and short phrases).

## An announcer opening

- **What it does:** in the Voice tab, the "Announcer style" section chooses a saved announcer style for the scene (None, or
  "Arena: a title fight announcer"). With a style, each animation is one line of the opening: a menu "Kind of line" (the
  style's kinds), a box "Name to shout" (the name must be written in the words) and a box "How the voice should spell it".
  The Full video speaks each line in the style's voice with the kind's numbers, checks with the speech reader that each
  name was heard (a line not heard right is spoken again with another seed), lays the style's sounds and music, plays that
  sound under the scene's pictures and keeps the finished sound while the style, words, kinds and names are unchanged. The
  Fast preview speaks the scene in the draft voice. The ready-made scene "Opening: arena announcer" holds seven lines and
  two names. The agent tool `set_announcer` sets the same; `get_options` lists `announcerStyles` with each style's kinds.
- **Involved components:** `web/src/announcer_choices.js`, `web/src/SceneDetails.jsx`, `web/src/webmcp_tools.js`,
  `server/studio_server.py` (the catalogue), `scene_templates/intro-arena-announcer/`, `src/services/announcer_style_service.py`,
  `src/services/announcer_opening_service.py`, `src/services/announcer_mix_service.py`, `assets/announcer-styles/`.
- **Tests:** `tests/announcer_choices.test.mjs`, `tests/webmcp_tools.test.mjs` ("set_announcer ..."),
  `tests/test_announcer_studio.py`, `tests/announcer.e2e.test.mjs` (a browser walk on five screen sizes); the program's
  `tests/cases/test_announcer_*.py`.

## Make a picture

- **What it does:** the Picture part (also a chip in the component bar) has a prompt box and "Make a picture". The
  picture model draws it at the video's shape (long side 1024 px); the owner keeps it in the scene, draws again, or
  discards it. Kept pictures are listed with their prompt and their name (`resource:<file>`, the name a picture field
  takes), and "In this scene" ties each to the scene; a line above the list says to type a picture's name into a picture
  field of the tool to show it. Files live in the project's `media/` folder. The host is any
  OpenAI-compatible images host: `MVS_PICTURE_URL`, `MVS_PICTURE_MODEL`, `MVS_PICTURE_API_KEY`; without a URL the page
  says "No picture host is set".
- **Involved components:** `web/src/MakerParts.jsx` (`PictureMaker`), `web/src/SceneDetails.jsx` (`PictureSettings`),
  `web/src/ComponentBar.jsx`, `server/maker_service.py` (`make_picture`), `server/studio_server.py`
  (`POST /api/make/picture`).
- **Tests:** `tests/test_maker.py`, `tests/details_makers.e2e.test.mjs` ("a picture is made from a prompt, kept in the
  scene, and listed with its prompt"), `tests/usability_fixes.e2e.test.mjs` ("a kept picture says what to do with it").

## Find a free photo on the internet, and each picture's credit

- **What it does:** the Picture part has "Find a free photo on the internet": the words typed ("Patrick Stewart 1990")
  are searched on Wikimedia Commons, which gives up to 12 free JPEG photos (CC0, public domain, CC BY, CC BY-SA), each
  shown with what it shows, its author, its licence and its size. "Keep in this scene" downloads the photo into the
  project's media, adds it to the project's pictures with its credit (`what it shows | author | licence | Commons
  page`) and joins it to the scene. Every picture in the list has a "Credit" box, filled for a found photo and typed by
  hand for any other. `GET /api/projects/<folder>/credits` gives the video description's credits: the photos the scenes
  show with their credits, the `Narrator voice:` line with the voice engine's maker and licence
  (`internal/_usecases/licence-credit.md`), and the names of the photos with no credit yet. Only Commons' own photo
  addresses are downloaded.
- **Involved components:** `server/photo_search_service.py` (the program's `services/wikimedia_commons_service.py`),
  `server/credits_service.py`, `server/studio_server.py` (`POST /api/make/photo-search`, `POST /api/make/photo`, `GET
  /api/projects/<folder>/credits`), `web/src/MakerParts.jsx` (`PictureMaker`), `web/src/api_client.js`.
- **Tests:** `tests/test_photo_search.py`, `tests/test_run_import.py` (the credits text).

## Check the facts

- **What it does:** Make, then "Check the facts", opens a dialog where the owner pastes the sources the video's words come
  from (an obituary, an article, the facts file). "Check the facts" gives every spoken sentence, numbered, with the
  sources to the language model of "Write with the model", which answers, for each sentence, the words of the sources that
  state the same fact, "-" for a sentence with no fact (a question), or none. A sentence counts as said by the sources
  only when its quote is at least 12 characters and stands in the sources (small letters, quotes, dashes and spaces made
  one form); an invented quote, a missing one or a sentence the model left out is "not in the sources", shown in red with
  its scene, the model's note and "Open scene N". The first line says how many sentences the sources do not say.
- **Involved components:** `web/src/FactCheckDialog.jsx`, `web/src/MakeMenu.jsx`, `web/src/api_client.js` (`checkFacts`),
  `server/fact_check_service.py`, `server/studio_server.py` (`POST /api/make/fact-check`).
- **Tests:** `tests/test_fact_check.py` (a stand-in language model).

## Read as a viewer

- **What it does:** Make, then "Read as a viewer", gives the project's spoken words, scene by scene, to the program's
  story critic (the worker `story-check`, instruction `agent-context/instructions/story_check.md`). The critic writes, for
  every sentence, what in the sentence before leads to it, then judges the whole video as its viewer: the opening and
  welcome, someone to follow, scenes that read as lists, scene ends with no reason to go on, the ending. Every sentence
  it finds nothing leading to is a major "Nothing leads to this sentence" fault; a flat opening, no one to follow and a
  list scene are always major. The dialog lists each fault in red with its scene, what the viewer hears, the words the
  critic proposes and "Open scene N", and quotes where the critic would have stopped watching. The model is
  `MVS_CRITIC_MODEL` on the language host of `MVS_LM_URL` (else the language model), both from the environment only;
  a local Gemma 4 26B (Q4) found the owner's three faults of a 13-minute place video in about a minute, but marked 15
  and then 85 sentences on nearly the same words; a local Qwen4 35B A3B (Q5) gave the same 20 faults on two runs, in
  about 95 s, and is the steadier reader. Run the check twice on a new model before you trust its sentence rows.
- **Involved components:** `web/src/StoryCheckDialog.jsx`, `web/src/MakeMenu.jsx`, `web/src/api_client.js` (`checkStory`),
  `server/project_story_check_service.py`, the program's `services/story_check_service.py`, `server/studio_server.py`
  (`POST /api/make/story-check`). The same check runs from the command line: `mvs check-story <script or project .json>`.
- **Tests:** `tests/test_project_story_check.py` (a stand-in language model); the program's
  `tests/cases/test_story_check_command.py` (a stand-in host).

## Check the pictures

- **What it does:** Make, then "Check the pictures", checks one scene of the project's newest finished full video. The
  owner picks the scene (the one open in the editor is chosen first). The server reads each sentence of that scene
  from the build's run folder (`full/video-N/03_timing.json`), cuts the picture on screen 0.3 seconds before the
  sentence ends from `full/video-N.mp4`, and sends the pairs to a model that reads pictures (the worker
  `picture-read`), which says what each picture shows and what can be read on it. A second model (the worker
  `picture-check`) then judges those descriptions against the sentences: a picture of another subject, one held over
  three sentences or more, one shown again, an empty frame, words on the picture that do not fit. The dialog lists each
  picture it names with its sentence, what the reader saw and the picture itself, red when the fault is major (another
  subject and wrong words always are), with "Open scene N". The check can be wrong, so the owner judges each named
  picture by eye. The reader is `MVS_PICTURE_READER_MODEL` and the judge `MVS_CRITIC_MODEL` (else the language model),
  both on the language host of `MVS_LM_URL` and both from the environment only; `MVS_PICTURE_MODEL` is another
  setting, the model that makes pictures. A project with no finished full video is told to make one first.
- **Involved components:** `web/src/PictureCheckDialog.jsx`, `web/src/MakeMenu.jsx`, `web/src/api_client.js`
  (`checkPictures`), `server/project_picture_check_service.py`, the program's `services/picture_still_service.py` and
  `services/picture_check_service.py`, `server/studio_server.py` (`POST /api/make/picture-check`). The same check runs
  from the command line: `mvs check-pictures <run folder> --scene N`.
- **Tests:** `tests/test_project_picture_check.py` (two stand-in models and a three-second video); the program's
  `tests/cases/test_picture_check_command.py` (a stand-in host).

## Upload to YouTube

- **What it does:** Make, then "Upload to YouTube", opens a dialog with the title (the project's name), the description
  with the project's credits already below it (each photo shown, the `Narrator voice:` line), a red line naming the
  photos with no credit yet, the search words (tags) and a publish time in UTC. "Check what goes out" runs the program's
  `scripts/youtube_upload.py` with no `YT_CHECKED`, which sends nothing and gives back the title and the whole
  description as they will go out (with the disclaimer it adds) and its check list; only then is "Upload" enabled, and a
  changed field asks for the check again. "Upload" sends the newest full video, private, made public by YouTube at the
  publish time, and the dialog shows the link; the script's own refusals (no tags, no `Narrator voice:` line, "Shorts" in the
  title, the description or the tags, since YouTube makes a tall video under 3 minutes a Short by itself) and its
  Nextcloud copy hold as on the command line. One upload runs at a time on the server.
- **Involved components:** `web/src/YouTubeDialog.jsx`, `web/src/MakeMenu.jsx`, `web/src/api_client.js`,
  `server/youtube_upload_job_service.py`, `server/studio_server.py` (`POST` and `GET /api/projects/<folder>/youtube`).
- **Tests:** `tests/test_youtube_upload_job.py` (a stand-in upload script).

## Bring a video made on the command line into the studio

- **What it does:** `python studio/server/run_import_service.py output/<run> [--owner admin] [--voice velvet:jane]
  [--name "..."]` makes a project of the user's from a finished command-line run: every scene's tool, content, words,
  moods and actions, a Short or a long video by the finished video's shape, no presenter's face, and every photo the
  scenes show copied into the project's media under a studio picture name, with its credit read from the request's
  `resources/README.md` lines (`- \`file\` | credit`). The run folder is only read. A photo the run's copy lacks stops
  the import by name. The project then makes its full video and is kept as a sample like any other, which is how a
  command-line video becomes a sample (constitution rule 39).
- **Involved components:** `server/run_import_service.py`, `server/project_store.py` (`create_project_from_content`).
- **Tests:** `tests/test_run_import.py`.

## Cut out, point at and turn into a drawing

- **What it does:** under each kept picture in the Picture part (not under a recording) are three buttons. "Cut out" has the
  program cut the picture's subject out of its background (the model server's BEN3, else the program's small silueta model)
  and keeps it as a new picture of the project, in the scene, and shows it on the stage. "Point at", with a box for the
  words ("each engine"), asks the pointing model where they are and draws a numbered dot on the stage for each place (at
  most 4); each place has a words box, a Circle or Arrow choice, a label and "Keep as a mark", which keeps it in the scene's
  picture (`scene.picture.marks`: id, find, shape, label; listed under the pictures with a remove button). "Turn into a
  drawing" adds a drawing scene (the "svg drawing" tool) after the open scene, made from the picture; the drawing itself is
  made when the video is built, about 2 minutes the first time, which the button's note says. "Back to editing" closes the
  stage's picture. A phone shows the stage's picture in the View tab.
- **Known limit:** the kept marks are saved with the scene, but nothing draws them yet: the studio's scenes are web tools,
  and only the program's own `picture` scene reads `picture.marks`.
- **Involved components:** `web/src/MakerParts.jsx` (`PictureTools`), `web/src/picture_tools.js`, `web/src/LiveView.jsx`
  (`.stage-picture`), `web/src/App.jsx`, `web/src/SceneDetails.jsx`, `server/picture_tools_service.py`,
  `server/studio_server.py` (`POST /api/make/cut-out`, `POST /api/make/points`), `src/services/image_cutout_service.py`,
  `src/services/mark_pointing_service.py` (read only).
- **Tests:** `tests/test_picture_tools.py`, `tests/picture_tools.test.mjs`, `tests/picture_tools.e2e.test.mjs` (1440 and 320 px).

## Make a face

- **What it does:** in the Avatar part, "Make a face" takes a description of a person and has the picture model draw a
  512 x 512 head and shoulders, looking at the camera with the mouth closed. "Use in this scene" or "Use in all scenes"
  adds it to the faces to choose from (listed as "Made: <description>") and sets it; the avatar over the live view shows
  it at once.
- **Involved components:** `web/src/MakerParts.jsx` (`FaceMaker`, `findFaceUrl`), `web/src/SceneDetails.jsx`
  (`AvatarSettings`), `web/src/LiveView.jsx`, `server/maker_service.py` (`make_face`), `server/studio_server.py`
  (`POST /api/make/face`).
- **Tests:** `tests/test_maker.py`, `tests/details_makers.e2e.test.mjs` ("a face is made from a description and becomes
  the scene's avatar face").

## An action that names something the content no longer holds

- **What it does:** when the content is replaced (for example through "Edit as JSON"), an animation's action can still name an
  id the new content does not have. The animation's target buttons then show that id in red as "<id> (missing)", and a tap
  removes it; the Scene part lists each one under Problems ("Animation 1: the action write names wir, which the content no
  longer holds"), so it is fixed before a video is built, not refused during the build.
- **Involved components:** `web/src/target_check.js` (`findMissingTargets`), `web/src/SceneDetails.jsx`
  (`TargetPicker`, `SceneSettings`).
- **Tests:** `tests/target_check.test.mjs`, `tests/details_makers.e2e.test.mjs` ("an action target the content no
  longer holds is shown as missing, removable, and listed as a problem defect").

## Export for the agent (way A)

- **What it does:** Make, then Export for the agent, saves the project and writes it as a request folder, the form
  `mvs run --request` and the media-vibe-studio skill read: `request.md` with a section per worker (The video, Planner,
  Scriptwriter, Director, Scene designer, Notes) and `studio-project.json`, the whole project (not `project.json`, which
  d2v reads as a step-by-step project), plus `resources/` with the owner's pictures named `resource:<file>` in a scene's
  content. Every scene's tool, content (as JSON), words with their mood, actions per animation, look and avatar are in it, and
  the Planner and Notes sections tell the agent to keep them. The dialog names the folder on the studio's machine, the
  command that makes the video from it, "Download as a zip" for an agent on another machine, and any picture a scene
  names that the project lacks. Its text says what the user gets ("Your scenes are saved as a folder an assistant can
  turn into the finished video"), not the names of files and skills; the words "Fast preview" in its last line open the
  Fast preview dialog.
- **Involved components:** `web/src/MakeMenu.jsx`, `web/src/ExportDialog.jsx`, `web/src/App.jsx` (`saveNow`),
  `server/export_service.py`, `server/studio_server.py` (`POST /api/projects/<folder>/export`,
  `GET /api/projects/<folder>/export/download`).
- **Tests:** `tests/test_export.py` (d2v's own `read_request` reads the folder and finds the owner's words, moods, tools,
  avatar and content), `tests/test_ways_server.py`, `tests/studio_page.e2e.test.mjs` ("the Make menu at N px").

## Fast preview (way B)

- **What it does:** Make, then Fast preview, opens a dialog with a short description, what it will make (a small picture
  of each scene and one line: "4 scenes · 0:26 · English voice · no faces") and a "Make the preview" button (a
  preview already running is shown at once); a finished preview has "Watch on the stage", which plays it on the stage
  with "Back to editing"; the button saves the project and makes a small MP4 of it: Kokoro speaks the words (the
  language's own d2v voice for German and Turkish, which Kokoro lacks), each scene's tool page is laid out at the video's
  size and drawn at a quarter of the pixels and half the frames (540 x 960 at 15 frames a second for a Short), no
  avatar, no model. Each animation lasts as long as its spoken sentence. The dialog shows a progress bar (voice, drawing,
  joining), then plays the MP4 and offers "Download the MP4", with the seconds of work per second of video. A scene d2v's
  checks refuse stops the preview and the dialog says which scene and why. A sentence already spoken and a scene
  already drawn at the same timing come from the project's `preview/cache/`, so a small change redoes little; a scene is
  drawn again when its tool's page or the shared page kit changed, and a preview of an unchanged project joins the
  cached clips. One preview runs at a time on the server. The video answers byte ranges, which a phone's player needs.
  An English project with VelvetVoice on the voice server also sees "Draft voice" in the dialog, with "Kokoro" (the default,
  at the final voice's pace) and "VelvetVoice" (at its own pace, in the project's VelvetVoice voice, or in Alba when the
  project uses another voice). With Kokoro chosen, a project whose voice is a VelvetVoice voice is drafted in Kokoro's usual
  voice. A project in another language sees no choice. The other people an animation names speak in Kokoro either way.
- **Involved components:** `web/src/MakeMenu.jsx`, `web/src/PreviewDialog.jsx`, `server/preview_video_service.py`,
  `server/preview_clip.mjs` (Chromium at a device scale factor of one half), `server/scene_preview_service.py`
  (`compile_scene_timeline`), `server/studio_server.py` (`POST` and `GET /api/projects/<folder>/preview-video`,
  `GET .../preview-video/file`).
- **Tests:** `tests/test_preview_video.py` (timing from the sound, the cache, a refused scene, a real Kokoro and Chromium
  preview; the draft voice: VelvetVoice for the narrator only, Kokoro as the default, a VelvetVoice project drafted in Kokoro,
  an unknown draft voice or another language refused), `tests/test_ways_server.py` (the job, byte ranges, the draft voice in
  the start request), `tests/velvet_voice.e2e.test.mjs` (the Draft voice menu and the request it sends),
  `tests/studio_page.e2e.test.mjs` ("the Make menu at N px": the video plays in Chrome).

## Pre-video

- **What it does:** before anything is drawn, the server speaks every line of a project in the project's own voice over
  the picture its scene shows at that line, and makes one MP4 of it (one frame per line, its words written on the
  picture) and a page of cards, in the project's `pre-video/` folder. It counts the lines against the longest length the
  project's style allows, or 15 minutes when the style names none. The maker watches it to hear the words, see each
  line's picture and the running length, before the long build. Make, then Pre-video, opens a dialog with a short
  description: a pre-video already made plays at once, with "Download the MP4", "Watch on the stage" and "Make it
  again"; a project with none shows "Make the pre-video"; while it is made the dialog says which step runs.
- **Involved components:** `web/src/MakeMenu.jsx`, `web/src/PreVideoDialog.jsx`, `web/src/api_client.js`
  (`startPreVideo`, `readPreVideoJob`), `server/pre_video_service.py` (`build_pre_video`, `write_pre_video_mp4`, `start_pre_video`),
  `server/studio_server.py` (`POST` and `GET /api/projects/<folder>/pre-video`, `GET .../pre-video/file`), the
  program's `services/studio_project_service.py` (`find_longest_seconds`), the page `pre_video/index.html`.
- **Tests:** `tests/test_pre_video.py` (each line's picture, the MP4's frames and words, the job in the background),
  `tests/test_ways_server.py` (the job over the server, its MP4, another user's project refused).

## Full video (way C)

- **What it does:** Make, then Full video, opens a dialog with a short description, what it will make (a small picture
  of each scene, a face mark on the scenes that have a face, and one line with the length, the voice and the time the
  faces take) and a "Make the video" button (a video running or finished is shown at once); a finished video has "Watch
  on the stage"; the button saves the project and makes the whole video on the server: the voice, every
  scene drawn at the video's full size, and the face of each scene that has an avatar TALKING with the voice, in the
  corner, shape and size the project chose; a scene whose avatar is none shows no face. The faces are made on the first
  machine of the local settings that answers (about 20 seconds of work for each second of video). The
  dialog shows a progress bar and what is being made ("Making the talking face 1 of 2 on the GPU box") with how long it has
  run, then plays the MP4 and offers "Download the MP4"
  and "Make it again". The dialog can be closed while the video is made and opened again: it shows the running or the
  finished video and starts nothing new. When neither machine answers, or no face can be made, the dialog shows
  the reason in plain words (for example "The presenter's face was not made, so no video was assembled: this Mac: ...; the
  GPU box: ... Operation timed out; mac-box: ... Operation timed out"), no video and never a still photo in its place, and "Try again" goes on from what
  was made. A talking clip already made for the same face and voice is kept in the project and not made again. One full
  video is made at a time on the server. The video answers byte ranges, which a phone's player needs. While the video is
  made the dialog has a Stop button: the server ends the build and every program it started (FFmpeg, the browser, the
  connection to the other computer), the button reads "Stopping…" meanwhile, and the dialog then says "Stopped." with
  "Make the video" again; the scenes already drawn and the faces already made are kept, so the next start goes on from
  there. A video waiting for the one made before it is stopped at once.
- **Involved components:** `web/src/MakeMenu.jsx`, `web/src/FullVideoDialog.jsx` (also `stop`), `web/src/api_client.js`
  (`stopFullVideo`), `server/full_video_service.py` (the child process `mvs build --project --talking --profile
  studio-full` in its own process group, its progress from the lines it prints, the kept clips, `stop_full_video`, which
  ends the whole group), `server/studio_server.py` (`POST` and `GET /api/projects/<folder>/full-video`, `POST
  .../full-video/stop`, `GET .../full-video/file`),
  the program's `cli/build_command.py` (`--talking`), `graph/nodes/finalize_run_node.py` (a required face that cannot be
  made fails the phase), `playbook.studio-full.json` with the machines of `playbook.studio-full.local.json`.
- **Tests:** `tests/test_full_video.py` (the command, the progress from the lines, the reason of a failure, the output
  names, the job over the server with a stand-in build, the kept clips, a refused other user; the stop: "a running full
  video is stopped with every program it started and reads stopped defect", "a video started again after a stop goes on
  from the run folder and the clips it made", "stopping a video that is not running changes nothing and is the owner's
  alone"), `tests/full_video.e2e.test.mjs` (the menu, the progress line while the face is made, the video playing, the
  dialog opened again, the failure shown, "Try again", at 320, 390, 768 and 1440 px), `tests/undo_and_stop.e2e.test.mjs`
  ("Stop ends a running full video, the dialog reads Stopped, and a new start makes the video", at 1280 and 375 px),
  `tests/studio_page.e2e.test.mjs` (the
  menu's three entries), and in d2v `tests/cases/test_studio_build_talking.py` (the face talks where the project chose and
  none where it said none, a face that cannot be made stops the build with no video).

## Music videos

- **What it does:** the start screen has a section "Music videos" with a name box and "Start a music video", and a tile for
  each music video the user made; a tile opens the music video's own page (`#/music/<folder>`, with "All projects" in the
  header to go back). The page has the jobs at the top and six tabs. (1) **Song:** bring a song from the computer, play it,
  press "Find the beats and the loudest jumps of this song" (how many jumps get an effect, 0 to 5) and read one sentence
  about it ("The song lasts 0:12 and has 24 beats at 120 beats a minute, 6 of them strong.") with the loudness drawn along its
  time, its strong beats as ticks and each loud jump as a line with its effect; "Split the voice from the music of this
  song" makes the voice on the model server. (2) **Singer:** bring her picture and make its grey mask; the licence of Vidu S3
  Avatar stands in a framed box above "Make her sing this voice" and "Make her listen with her mouth closed", which stay off
  until it has loaded (it says that the model's output is banned in the European Union, the United Kingdom, the United
  States and South Korea without written authorization); "Close her mouth wherever the voice is silent" joins her
  singing and listening clips. (3) **Shots:** a video model's shot from a prompt, with her picture for the model that takes
  one, the length, size, seed and what to leave out, each model with its licence, and a list of shots to join in the order they
  play. (4) **Scenes:** tick the singer clips (each with the colour of its glass and light), then "Plan the scenes of this song";
  the planned scenes can be changed one by one: each scene's idea, the strong beat it starts on, its singer clip and glass,
  each loud jump's effect and second, and each singer clip's colour and glass; the song's drawing shows the scenes as
  bands, and a change the program's check refuses shows its reason and cannot be saved ("Save the scenes", "Put the saved
  scenes back"). (5) **Clip:** "Draw the clip" with the time it takes said first, the seconds to also write a picture of,
  the whole path from the song in one go, and the finished clips with a player and their pictures. (6) **Licences:** every
  model the music video uses, with its maker, its licence, what the licence asks and whether the model server named in
  the computer's settings has it.
  Each tool runs as a job on the server: the jobs list shows what it says now, how far it is when that is known, how long it
  has run and a Stop button, a job goes on when the page is closed, and a failed one shows the program's own reason ("The
  model server at ... did not answer: ..."). A file the user brings or a tool makes is kept in the music video and offered in
  every part that can use it, the newest first. Every label is a whole sentence; choices are the phone's own pickers; the
  page runs from 320 px up, in light and dark.
- **Involved components:** `web/src/MusicVideoSection.jsx`, `web/src/MusicVideoPage.jsx`, `web/src/MusicJobs.jsx`,
  `web/src/MusicSongPart.jsx`, `web/src/SongChart.jsx`, `web/src/MusicSingerPart.jsx`, `web/src/MusicShotsPart.jsx`,
  `web/src/MusicScenesPart.jsx`, `web/src/MusicSceneEditor.jsx`, `web/src/MusicClipChoice.jsx`, `web/src/MusicClipPart.jsx`,
  `web/src/MusicModelsPart.jsx`, `web/src/ModelLicence.jsx`, `web/src/MusicChoice.jsx`, `web/src/MusicMedia.jsx`,
  `web/src/job_starter.js`, `web/src/music_video_model.js`, `web/src/api_client.js`, `web/src/StartScreen.jsx`,
  `web/src/App.jsx`, `web/src/app.css`; `server/music_video_workspace_service.py`, `server/music_video_job_service.py`,
  `server/music_video_spec_service.py`, `server/music_video_models_service.py`, `server/process_group_service.py` (also
  used by `server/full_video_service.py`), `server/studio_server.py` (`/api/music-videos`); the program's
  `mvs music-video` command and `renderer_web/music_clip/music_clip.contract.json`.
- **Tests:** `tests/test_music_video.py` (15 tests: the owner-only folders, uploads and their refusals, the jobs and the
  files they make, the licence line and the model card for her clips, a failed tool's reason, the progress of the whole
  path, the stop of a held job, a restart, the scene contract, the scenes' read, check and save, the program's real `plan`
  command, the model cards with and without a model server), `tests/music_video_model.test.mjs` (25 tests of the plain
  functions), `tests/music_video.e2e.test.mjs` (the whole path at 320, 390, 768 and 1440 px with the stand-in tool
  `tests/fake_music_video.py`).

## An AI agent in the browser drives the studio (WebMCP)

- **What it does:** an AI agent that runs in the user's own browser (Chrome 146 and later with its WebMCP flag, or any
  browser with an extension that reads WebMCP tools, such as the MCP-B extension) can work in the studio the user has
  open, wherever it is hosted: no export and no import. The page offers 39 tools: it lists, opens, makes and closes
  projects, lists the samples, starts a project from one and keeps the open project as one; reads the project, one scene, a tool's contract and the choices the studio offers; adds, copies, moves,
  deletes and renames scenes, changes a scene's tool and fills its content; writes each animation's words, mood and
  actions; sets a scene's avatar and the project's name, language, face and look; checks a scene or the whole
  project and lists what still looks unfinished; starts the Fast preview and the Full video, reads their progress,
  stops the Full video and shows a finished video on the stage; exports the project for the agent. Scene and animation
  numbers are the ones the page shows (Scene 1, Animation 1). Each change goes through the same functions as the page's
  buttons, so the user sees it appear at once and the Undo button takes it back; a wrong call (a mood or an action
  the tool does not offer, a scene that does not exist, the last scene or animation) is answered with what to change, and
  changes nothing. The tool `get_studio_guide` gives the agent a guide to the screens, the dialogs and the order that
  makes a video, which also serves an agent that clicks the page with a browser tool. The agent acts as the logged-in
  user and calls the routes the page calls: it has no tool to delete a project or a video, to share a project or to
  log in, and the server has no new permission for it. In a browser without WebMCP the page loads the MCP-B polyfill
  (`@mcp-b/global`) as its own file after the page is drawn, answering only pages of the studio's own address; a person
  with no agent sees no difference.
- **Involved components:** `web/src/webmcp_tools.js` (the tools, with no React: each one reads the open project through a
  small view the page publishes and changes it through the page's own change function), `web/src/webmcp_bridge.js` (the
  page publishes who is logged in, the open project and the page's functions; registers the tools with the browser's
  `document.modelContext`, or `navigator.modelContext` in earlier drafts, and loads the polyfill when there is none),
  `web/src/App.jsx` (three lines that call the bridge), `docs/agent-guide.md` (the guide, built into the page),
  `docs/webmcp.md` (how a user connects an agent), `package.json` (`@mcp-b/global`).
- **Tests:** `tests/webmcp_tools.test.mjs` (the tools against a fake page, a fake model context and a fake server:
  registration, the refusals, each change, the videos, and that the guide names every tool). Run:
  `node --test studio/tests/webmcp_tools.test.mjs`.

## Draft for me

- **What it does:** "Draft for me" turns an idea and some context into scenes, in one scene or the whole video. (1) It
  is a button on the start screen (beside "Create project"; it needs a project name) and a button under the scene list
  of every open project. (2) The dialog has "What is the video about?" (the idea), "Context for the draft" (free text:
  who watches, what they know, what to keep or leave out), and "How many scenes to draft": "The whole video (as many
  scenes as it needs)", which the model sizes to the topic (usually 4 to 12, at most 20), or 1 to 20 scenes. A project with more than one scene starts at 1 scene, an empty one at the whole video.
  "Kind of video" offers the program's video styles (news, a language lesson, hardware speed research and the rest,
  a paused style left out), each with the line that says what it fits; the chosen style's workflow gives the model, with
  the idea, its concept's and its own parts for every step and their planner and scriptwriter parts, so the draft
  follows that kind's order and wording. "Any
  (the model decides)" sends none. When the chosen kind of video has tastes (variants of the style with other colours,
  voice, music or scene designs, `agent-context/tastes/<style>/`), a second menu "Taste" shows: first "The style as it
  is", then each taste by its name, with the line that says what the chosen taste changes (its `Changes:` line); the
  chosen taste's parts are compiled into the workflow too and win over the style's. A kind of video without tastes
  shows no Taste menu, and a taste the style does not have is refused by naming the style's tastes. The draft's scenes
  go into the project; the project does not keep the kind of video or the taste.
  (3) "Draft the scenes" asks the language model (the host of "Write with the model") for each scene's tool, title and
  words; the model is told the scenes the video already has and where the new ones go, and the context is given to it
  as text to read, never as an instruction. A tool whose content is plain text (the text card) also gets its content
  written by the model, kept only when it fits the tool's form, with the actions it names; the row says "The model
  also wrote this card's own content." (4) Each row is changed (title, tool, words) or taken out; changing a row's tool
  drops the content the model wrote for it. "Build N scenes" adds them right after the chosen scene (after the opening
  scene from the start screen), and one Undo ("Scenes drafted") takes all of them away. (5) Push to talk: each of the
  two boxes has a microphone button that is held while speaking (the mouse, or a finger on a phone) and let go when
  done; the words are written down by Whisper small on the transcription model server (484 MB, kept in the Hugging
  Face cache of the computer that runs it) and added after what the box holds. A recording shorter than 0.4 s is
  ignored. The page says in plain words when the browser refuses the microphone, when no microphone is found, when the
  microphone is busy, and when the page is opened over plain http (the browser offers a microphone only on https or on
  localhost). No sound leaves the machine the studio runs on.
- **Involved components:** `web/src/DraftDialog.jsx`, `web/src/video_style_choices.js` (the Taste menu's choices and
  its line), `web/src/PushToTalk.jsx`, `web/src/microphone_words.js`,
  `web/src/experience_model.js` (`addPlannedScenes`, `buildScenesFromPlan`), `web/src/StartScreen.jsx`,
  `web/src/App.jsx`, `web/src/api_client.js` (`makePlan`, `transcribeAudio`), `web/src/app.css`,
  `server/maker_service.py` (`plan_scenes`, `parse_plan`, `find_fillable_tools`), `server/video_style_service.py`
  (each style with its tastes, the guidance compiled with the taste), `src/services/workflow_compile_service.py`
  (`list_style_tastes`), `src/services/transcription_service.py`,
  `server/studio_server.py` (`POST /api/make/plan` with `style` and `taste`, `POST /api/transcribe/<language>`).
- **Tests:** `tests/test_draft_for_me.py` (the request, the content kept or dropped, the recording, the routes, the
  tastes of each kind of video and a taste the style lacks), `tests/draft_for_me.test.mjs` (the places the scenes go,
  the Taste menu's choices, the microphone words), `tests/draft_for_me.e2e.test.mjs`
  (the whole dialog at 1440, 1100 and 768 px and on a 375 px phone with touch, the Taste menu shown for a kind of
  video with tastes and its choice sent, none for a kind without tastes, a real recording played by Chromium's fake
  microphone and written down by Whisper, a refused microphone, a page that is not https),
  `tests/scene_round16_experience.e2e.test.mjs`.

## Take in a game recording

- **What it does:** takes the owner's own game recording into a project, with no page control yet (the page's "recording"
  project kind is a later step). The OBS recorder (`scripts/game_recorder_obs.py split`) writes three files that start
  together: `<base> - game picture.mp4`, `<base> - game sound.wav` and `<base> - my voice.wav`. (1) `POST
  /api/projects/<folder>/recording-import` with `{source, language}` starts the import in the background and gives its job
  `{status: running | done | failed, phase: finding | looking | cutting | words | done, message}`; `source` is the
  recording's folder (its newest recording with all three files), a base name, its `.mkv` or any of its files, and
  `~/Movies/game-recorder` when none is named. `GET` on the same address says how far it is; when it is done the job holds
  `result` `{recording, fullSeconds, cutSeconds, keptSeconds, wordCount, sentenceCount, text, files}`; with no job since the
  server started, a project that holds an earlier import is still `done` (read from its `words.json`), else `idle`. A
  missing file, or no transcription server named, is `failed` with the reason in plain words, and a failed import leaves no
  file in the project. Another user's project answers 403. (2) The picture is a screen recording, so it ends with the
  macOS desktop and an editor when the recording is stopped. It is read as small grey pictures, ten a second; the game ends
  at the first jump to a picture that is at least 25 grey steps (of 255) from every game picture before it, and from 2 s
  later on every picture stays that far away, so a desktop that shows for a moment and goes away, or the game's own change
  from menu to race, is no end. All three files are cut 0.15 s before that jump (the swipe to the desktop starts one
  picture earlier), as they are, with no re-encoding; a recording that never leaves the game is kept whole (`cutSeconds`
  null). (3) The voice track is brought to 16 kHz mono and written down with word times by the transcription server
  (`providers.transcription.url`, Whisper small unless `MVS_WHISPER_MODEL` names another size on the machine that runs the
  server). (4) The project's `media/` folder gets `game-picture.mp4`, `game-sound.wav`, `my-voice.wav` (kept as input only,
  never played in a video) and `words.json`: `{recording, language, text, fullSeconds, cutSeconds, words: [{word, start,
  end}], sentences: [{text, start, end, firstWord, lastWord}], segments}`, every time in seconds from the recording's start;
  the start is never cut, so the three files and the words stay in step. The same import runs on the command line: `mvs
  import-recording SOURCE --into MEDIA_DIR [--language en] [--here]` (`--here` runs Whisper on that machine; without it the
  server the settings name is asked, and Whisper here when none is named). On the owner's first recording (144.8 s) the game
  ended at 134.85 s and the words are 155.
- **Word times from any recording:** `POST /v1/audio/transcriptions` of the model server (`mvs serve-models`) answers `{text}`
  as before, and with the form field `timestamp_granularities[]=word` (or `words=1`) the verbose JSON `{text, language,
  duration, words: [{word, start, end}], segments: [{id, text, start, end}]}`; a server with no word function answers 400.
  Push to talk is unchanged. A recording for word times may be up to 256 MB (push to talk: 20 MB), and the client sends 16 kHz
  mono sound, so 10 minutes are 19 MB.
- **Involved components:** `server/recording_import_job_service.py` (the job), `src/services/transcription_service.py`
  (`transcribe_words`, `transcribe_words_here`), `server/studio_server.py` (`POST` and `GET
  /api/projects/<folder>/recording-import`); in the program `src/services/recording_import_service.py` (the files, the
  game's end, the cut, `words.json`), `src/services/transcription_wire_service.py` (`get_transcription_words`),
  `src/cli/recording_import_command.py`, `model_server/endpoint_replies.py` (`build_transcription_reply`).
- **Tests:** `tests/test_recording_import.py` (the endpoint with real small files cut by FFmpeg and a stand-in server for the
  words), `tests/test_transcription_words.py` (Whisper's word times, the 10-minute limit, the model setting); in the program
  `tests/cases/test_recording_import.py` (the game's end on small pictures, the files, `words.json`, the cut; the cases that cut
  real files run with `--integration`) and `tests/cases/test_transcription_words.py` (the request and the server's answer).
