# Driving Media Vibe Studio: a guide for an AI agent

Read this before you work in the studio, whether you call its WebMCP tools or click the page with a browser tool such as
Playwright. The studio is a web page where a person builds a video scene by scene. You act as the person who is logged in:
you see their projects and nothing else.

## What a video is made of

1. A **project** is one video. Its **kind** is Short (tall, 1080 x 1920, up to about 90 s, for phones) or Long (wide, 1920 x 1080).
2. A project holds **scenes**, played in order. Each scene is drawn with one **tool** (a pie chart, a flowchart, a chalkboard,
   a text card, ...). The tool decides what the scene's **content** looks like (its fields).
3. A scene holds **animations**. One animation is one sentence the voice says, in a **mood**. The picture changes when the next animation
   starts. An animation can also hold **actions**: what the tool does while that sentence is spoken (show an item, highlight a slice,
   draw an arrow). The actions of one animation start with its first words, in the order written, unless an action has its
   own `at` (a share of the sentence from 0 to below 1). The words you write set how long an animation lasts, about 3 words a second.
4. A scene can show the presenter's **avatar** (a face in a circle in a corner, or large). The voice speaks in the project's
   **language** (en, de, tr).

## The order that makes a good video

1. **New project.** Pick the name and Short or Long. A new project has one opening scene.
2. **Scenes.** Add one scene for each idea. Give each a title (shown in the video's corner, 48 characters at most).
3. **Tool.** Choose the tool that shows the idea best. Read the tool's contract first: its example and its actions. A new scene
   shows the tool's example, so it looks finished before it is yours.
4. **Content.** Replace the example with your own content (labels, numbers, items). Check the scene is accepted.
5. **Animations.** Write the sentence for each animation. With a personality chosen (`set_project_settings`, `personality`; the
   names are in `get_options`), the personality gives the moods and you write no mood tags: a tag in the words is not spoken.
   A mood you set on an animation (`mood`) stays, and `mood: ""` in `set_animation` gives it back to the personality. With
   `custom`, which is also what a project that never chose one is, you write the moods yourself: set `mood` on each animation, or
   put a tag in the words (`[excited]Twelve of twelve! [calm]Here is how.`) to change the mood inside one sentence. Add actions
   so the picture follows the words.
6. **Check.** List what still looks unfinished (a scene still showing the example, still named by the studio, or with an animation
   that has no words). Fix every line.
7. **Fast preview.** A small video with the quick voice and no faces, in a few minutes. Watch it and fix what is wrong.
8. **Full video.** The whole video at full size with the talking face. It takes minutes to hours; only start it when the preview
   is right. It can be stopped, and the next start goes on from what was done.
9. **Export for the agent.** Saves the project as a request folder that the media-vibe-studio skill turns into a video on a machine
   with the program installed. Use it when the server cannot make the full video, or the person wants an assistant to finish it.

Every change is saved by the page itself after a short pause. **Undo** puts back the last delete, tool change, removal, added
scene or move; the page keeps the last 30.

## The screens

- **Login.** User name and password. Nobody can use the studio before this; ask the person to log in.
- **Start screen.** The "New project" card (Name, an optional "What is the video about?", Short or Long, and a button that makes
  the project), then a row "Start from a template" (a video style's template: one click makes the person's own project with
  every scene of the style, grey cards where the pictures go), then a row "Start from a sample" (a picture of a finished video and its title: one click makes the person's
  own project from it and opens it; the sample itself never changes), then the person's projects, then the ones shared with
  them. A project tile opens a project.
- **Editor.** Three panels and a top bar. On a phone the three panels are tabs (Scenes, View, Details).
  - **Top bar.** The logo button ("All projects") goes back to the start screen. "Project name" is a text box. **Undo**.
    **Scenes**, **Details** and **Stage only** show or hide the panels (key F, Escape comes back). **Share** (the owner only)
    lets chosen users open the project. **Make** is a menu: Export for the agent, Fast preview, Full video, Make a Short from this
    video, Keep as a sample (the finished video then shows to every user under "Start from a sample"). Then the colour
    scheme menu. A red line shows only when a save failed.
  - **Scenes (left).** One card per scene, with its picture, title, tool and length. Click a card to choose the scene. Buttons:
    **+ Scene** (adds a text card after the chosen scene), **Copy**, up and down arrows, **Delete**. A card can be dragged to a
    new place. The total length is under the list.
  - **Live view (middle).** The chosen scene drawn by the studio, with a bar over it (the components: Voice, Picture, Avatar and
    the common tools; "All tools" opens the tool picker), the words of the chosen animation under it, the play buttons and the
    timeline of every scene. The scene's avatar can be dragged to a corner.
  - **Details (right).** Tabs: **Tool** (the tool's content form, then "Actions on each animation"; "Change tool" opens the tool
    picker), **Voice** (one box and one mood per animation, with a button for each mood under the box that puts its tag in at the
    cursor when no personality is chosen, **+ Animation**, a button that writes the words with a model, the language, the
    speech model and the personality),
    **Picture** (a picture drawn by the picture model), **Avatar** (None or Circle, size, corner, face), **Scene** (the look, the accent
    colour, and the "Old screen filter" for all scenes or for this scene: faint lines, colour bleed, a fine grille and darker corners,
    shown by the Fast preview and the Full video, not by the live view).
    A red line at the top lists what d2v refuses in the scene.
- **Dialogs.** The tool picker (cards with a small picture of each tool; choosing one adds a scene or changes the tool, and
  "Change tool" replaces the content with the tool's example while the words stay). **Share the project.** **Fast preview**
  ("Make the preview", or "Preview scene N only"; a progress bar; then the video, a download and "Watch on the stage").
  **Full video** ("Make the video", progress with the phase, Stop, then the video). **Export for the agent** (the folder's
  path, the command that makes the video from it, "Download as a zip", "Copy the command").

## Using the WebMCP tools

The tools do what the buttons do, so the person sees every change on the screen and can Undo it. Scene and animation numbers are the
ones the page shows (Scene 1, Animation 1). Start with `get_status`, then:

| To do | Tools |
|---|---|
| Find or start a project | `list_projects`, `open_project`, `create_project` (`presenter: false` for a video with no face in any scene), `close_project`, `make_short_from_project` (a new tall Short that keeps the scenes you number, in your order, with the project's settings; the project stays as it is), `list_video_templates`, `start_from_video_template` (the person's own new project with every scene of a video style, ready for pictures and words), `list_samples`, `start_from_sample` (the person's own new project from a sample, which stays as it was), `save_as_sample` (keep the open project as a sample for every user; its full video must be done, and keeping it again replaces the sample) |
| Learn what exists | `get_studio_guide` (this guide), `get_status`, `list_tools`, `get_tool`, `get_options` |
| Read the project | `get_project`, `get_scene`, `check_project`, `check_scene` |
| Build scenes | `add_scene`, `change_tool`, `set_scene_content`, `set_scene_title`, `delete_scene`, `duplicate_scene`, `move_scene`, `select_scene`, `add_recording` (an .mp4 of your own, fetched from an address the page reaches; its `source` goes in a tool's recording field) |
| Write the animations | `set_animation`, `add_animation`, `remove_animation`, `set_announcer` (speak a scene as an opening by an announcer style: each animation one line of a kind the style has, a name to shout written in its words; the styles and their kinds are in `get_options`) |
| Faces, looks and settings | `set_avatar`, `set_scene_look`, `set_screen_filter` (the old tube-television filter, for the project or one scene), `set_project_settings` (its name, language, narrator voice, personality, face, look, sound effects and the music under the voice; the voices, the personalities and the music tracks are in `get_options`) |
| Take a change back | `undo` |
| Make the video | `start_fast_preview`, `get_fast_preview_status`, `start_full_video`, `get_full_video_status`, `stop_full_video`, `watch_video`, `export_project` |

Rules that save you a round:

- Call `get_tool` before you fill a scene: `set_scene_content` takes the fields the tool's schema names, and a field you give is
  replaced whole (a list is replaced by your list). A wrong shape shows as findings in `check_scene`.
- `set_animation` takes `actions` as a list of `{action, targets}`; the action names and what a target can be come from `get_tool`
  (`actions`, and `ids` for the names of items in the content). An action that names an item the content does not hold is
  refused by the check, so set the content first, then the actions.
- An animation with no words is silent for 2 s. Give it `seconds` (0.5 to 15) in `set_animation` or `add_animation` to hold it that
  long, for example a game film that plays between two spoken lines. `seconds` counts only while the animation has no words, and
  `check_project` does not list an animation with no words that has its own `seconds`.
- A line spoken by a ZONOS3-Mini voice can be spoken again in another voice take: give `take` (a whole number from 1 to 999) in
  `set_animation` or `add_animation`, and `take: null` gives the usual take back. A line that rises in loudness at one take may not
  at another. The Full video speaks the line in that take; other voices and the Fast preview ignore it. The answer shows `take`
  only when the animation has one.
- Run `check_scene` for each scene and `check_project` for the whole video before a preview.
- A preview or a full video reads the saved project; the tools save it first. Poll the status tool, never in a tight loop:
  a preview takes a few minutes, a full video much longer.
- If a tool answers with a problem, it says what to change in plain words. Read it, change the call, try again.

## Using the page with a browser tool (no WebMCP)

Find controls by role and exact name, never by a loose text search. The names to use: "Project name", "Undo the last change",
"Make the video" (the Make menu), "Scene 1: <title>" (a scene card), "What the voice says in animation 1", "Mood of animation 1", "Avatar shape",
"Add Voice" (the bar), "Close" (a dialog's close). Type into a box by its exact name, because "Title" and "Scene title" are two
boxes. Open a menu and click its item: Make, then Fast preview. After a click that changes the project, wait for the page to show
the change; do not sleep, wait for the element you expect.

## Things to know

- The studio calls no model on its own; a model runs only when a button that says "write", "draw" or "make" is pressed. These
  need the server's model hosts and can answer that a host is not set up; say so to the person.
- The Full video needs a machine for the talking faces; when none answers, the build fails with the reason, and the Fast preview
  still works.
- Never delete a project's files or the videos of finished runs; the studio has no tool for that on purpose.
