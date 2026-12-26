# What a video can show

This page lists the looks, scenes, pictures, sounds, voices, and presenters you can ask for in a video.

You never pick these one by one. The workers choose them for the topic, and you can name a choice in
the request folder to override them. See [Request folders](https://khaled-alabsi.github.io/media-vibe-studio/request-folders/) for where each
choice goes.

## Which look can a video have?

Every scene of a video is drawn in one look, and the director picks it for the topic.

- **`dark`:** navy background with bright lines.
- **`whiteboard`:** cream paper with marker lines.
- **`chalkboard`:** a chalkboard.
- **`blueprint`:** a blueprint.
- **`neon`:** a retro arcade at night, with cyan and magenta lines on near-black blue.
- **`arcade`:** a light candy arcade for a video about games, with a pale page, violet for what matters, deep green for a good result and pixel titles.

A `motion` scene has its own look, which is `clean`, `sticker` (a white outline and a shadow), or
`paper` (faded print colors and stop-motion steps).

## Which scene templates exist?

There are 63 templates, 16 drawn by Manim and 47 web pages, and the planner and the director choose
one for each scene. All of them work in the tall format, and you can name a template for a scene in
the Planner or Scene designer section of a request folder.

Pick from the groups below by what the scene must show.

### Words and numbers

- `title`: the video's title and subtitle, with a photo behind them if you want.
- `bullets`: a short list of points, up to 6.
- `headline`: a few big phrases, one for each sentence.
- `kinetic_text`: a key sentence word by word, with the important words large.
- `text_card`: a quote, a definition, a myth stamped and corrected, or a quiz.
- `number`: one striking number in large type, up to 12 characters.
- `chapter`: a card between the parts of a video.
- `agenda`: the video's stops as a route, right after the introduction only.

### Comparing and counting

- `compare`: two things side by side, up to 3 points each.
- `table`: up to 4 columns and 5 rows, with rows lit, crossed out, or flagged red.
- `bars`: a bar chart of 2 to 6 amounts.
- `racing_bars`: a ranking that changes over years.
- `pie`: shares of one whole, as a pie or a donut.
- `unit_chart`: a count as small figures, like "1 in 3 people".
- `gauge`: a needle on a dial, or progress bars.
- `heat_map`: a grid colored by value, like busy hours by weekday.
- `scatter`: dots on two axes with a trend line, or a bell curve.
- `plot`: curves on axes, with a point running along a curve.
- `function_plot`: one to four curves written as formulas, with a running point, a tangent, the area under a curve, and the roots.
- `number_line`: numbers on a line, with points marked, jumps between numbers, and shaded intervals.
- `matrix`: a 2 x 2 matrix with items placed by two scores.
- `venn`: two or three overlapping sets.
- `sankey`: amounts that split and join, like where a budget goes.
- `funnel`: people dropping out stage by stage, or a pyramid.

### Steps, time, and cause

- `flowchart`: steps, yes/no decisions, and loops.
- `cycle`: stages that repeat in a ring, like the water cycle.
- `state_machine`: named states and the events between them.
- `timeline`: 2 to 6 dated cards along a line.
- `gantt`: a schedule of tasks, what waits on what, and a slipping task.
- `clock`: a clock running from one time to another, or a countdown ring.
- `conveyor`: items piling up on a belt before the slowest station.
- `mind_map`: one idea in the center with its parts around it.
- `tree`: a root and branches, like an org chart or a decision tree.

### Systems and software

- `diagram`: boxes, groups, and arrows, with tokens travelling along them, up to 14 boxes.
- `sequence`: messages between two to five parties over time, up to 9 messages.
- `request_response`: one API call, the request going and the response coming back.
- `app_screen`: an app as its user sees it, like a form being filled in or a chat.
- `terminal`: a command typed and what it prints.
- `code`: up to 12 lines of code, shown line by line.
- `layer_stack`: layers like OSI, with a packet gaining and losing headers.
- `isometric`: a system in 3D, like laptops, routers, and servers with a packet travelling.
- `git_history`: commits on branches, merges, and conflicts.
- `log`: rows of cells with writers, readers, and pointers, like a partitioned log.
- `data_structure`: an array, stack, or queue with an algorithm running on it.
- `linked_list`: nodes walked, inserted, and removed.
- `hash_table`: keys hashed into buckets, with collisions and a resize.
- `graph_walk`: a breadth-first or depth-first walk with its queue or stack.
- `memory`: stack frames, heap objects, and pointers.
- `bits`: a byte of 0 and 1 cells with bits flipped.
- `equation`: a formula worked step by step, up to 5 steps, which needs LaTeX installed.

### Maths and handwriting

- `chalkboard`: words, arrows, and formulas written stroke by stroke on a school chalkboard.
- `geometry`: a ruler-and-compass figure of points, lines, circles, and angles that read their own degrees.
- `transform_plane`: a matrix bending the plane, with its eigenvectors.

### Places and things

- `picture`: a real photo of a thing found by search, with up to 3 points.
- `map`: a flat world map with pins, routes, and shaded countries.
- `globe`: the earth turning to a place, with arcs flying between cities.
- `atom`: a nucleus, electron shells, and an ion forming.
- `physics`: balls and boxes falling, rolling, colliding, and swinging.
- `motion`: pictures moving about the frame or over a photo of a place, to tell a story of who goes
  where.

### People talking

- `dialogue`: one or two flat figures talking in speech bubbles.
- `scene_3d`: up to six 3D people in a street, a park, or a beach, walking, waving, or crossing.
- `hosts`: the two hosts Ada and Milo, described under [Who can appear on screen](#who-can-appear-on-screen).

A last-resort `custom` template runs Manim code that a worker writes, and it fails more often than
the others. The [template gallery](https://khaled-alabsi.github.io/media-vibe-studio/templates/) shows what each web template is for.

## Where do the pictures come from?

A scene names a picture with a prefix, like `object:chocolate bar`, and Media Vibe Studio looks for it in this
order: its own libraries, then a photo search, then an image model.

| Prefix                | What you get                                                              |
| --------------------- | ------------------------------------------------------------------------- |
| `object:`             | one of 1,625 everyday things as 3D pictures, plus 59 made food and goods |
| `prop:`               | one of 40 props a figure can wear, like a crown or money bags             |
| `sticker:`            | one of 167 animated emoji                                                 |
| `scenery:`            | one of 4 whole-screen skies, or a photo of a place                        |
| `icon:`               | one of 5,203 line icons                                                   |
| `photo:`              | a photo found on Openverse, its credit kept for the video's description   |
| `make:`               | one thing drawn by an image model, 1 to 4 words, never a landscape        |
| `scene:`              | a whole place drawn by an image model                                     |
| `screen:`             | an ad, a shop page, a chat, or a receipt that the program draws in the video's language |
| `resource:`           | a picture, or an `.mp4` screen recording a `motion` object plays, from the `resources/` folder of a request folder |

A photo search needs the internet and allows about 20 searches a minute. A `photo:` search finds a
place on Wikimedia Commons first, and it can cut one thing out of its background but never a place.

Four image models draw the pictures no library holds: Iris-3B, FLUX.2 klein 4B, Z-Image Turbo, and
SDXS-512. The best one that fits the free GPU draws, only SDXS runs on the CPU, and a model waits
while another language model holds the GPU. A second worker checks the description before the model
draws it. The model server draws them, so install the ones you want there with `mvs-sp setup-model-server`.

## What does a video sound like?

A narrated video has a voice for each language, and `--language` picks it.

| Language | Voice                                                                       |
| -------- | --------------------------------------------------------------------------- |
| `en`     | Chatterbox, copying the British woman `bf_emma`, with a mood for each sentence |
| `de`     | Piper, `de_DE-thorsten-medium`                                              |
| `tr`     | Pocket TTS, `female_1`, with a mood for each sentence                       |

English is the default, and `--language` takes `en`, `de`, or `tr`. A new hard term is said in a second
voice after a short pause. The people of a script can speak in their own voices when you name them
in the Scriptwriter section of a request folder, although German has no man's voice and he speaks
in the narrator's.

Under the narration, one of 10 music tracks plays looped and lowered, and quiet sound effects,
like a ding or a pin drop, mark what happens on screen, at most one for each sentence.
The director picks the track.
Change the voices, their speed, and the sound in [Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/).

## Who can appear on screen?

A narrated video has a presenter, `young-woman` by default, who speaks each scene's narration in a
round frame. In a tall video she opens large beside the title and then stays as a small round face at the top right,
and in a wide video she stands beside the diagram. Pick another face with `--presenter older-woman`,
`--presenter man`, or `--presenter cartoon-woman`, give the path of a front-on head-and-shoulders photo,
or leave her out with `--presenter none`. A silent video, an animation, or an image has none.

The faces that come with the program are `young-woman`, `older-woman`, `man`, `cartoon-woman`, `anime-man`,
`anime-woman`, `donkey`, and eight young people with a name each. A face in `assets/presenters/` works by its file name.

A face whose picture shows more than the head (head and shoulders in a room) talks sharper when it has a crop box: its
entry in `credits.json` carries `crop`, the square of the picture where the head fills about 60% of the width (`left`,
`top`, `side`) and an ellipse round the head (`head_center_x`, `head_center_y`, `head_radius_x`, `head_radius_y`), all in
pixels of the picture. The presenter model is given that square, and each talking frame is pasted back into the whole
picture through the ellipse, so the clip is as big as the picture and everything outside the head stays as sharp as the
picture itself. A face with no `crop` is given to the model whole. Pictures of a real person stay on your computer: put
them in `assets/presenters/local/` with a `credits.json` of their own, a folder git ignores, and they work by file name too.

A new video shows her as a still portrait, and `--resume --presenter-final` animates her through a presenter model
server, which makes the last phase much slower. Without a server, the final run says why it came out without her.
To add, change, or remove her on a finished video, run it again with `--phase 6` and the new `--presenter`,
but without `--resume`. See [Making a video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/#shape-and-presenter).

The hosts Ada and Milo are two 3D cartoon hosts who talk to each other and the viewer in a studio.
Ask for hosts in the request folder. Hosts do not fit numbers or a diagram, since the nine holograms
that a raised hand opens cover space topics only.

See [Limitations](https://khaled-alabsi.github.io/media-vibe-studio/limitations/) for what a video cannot do yet.
