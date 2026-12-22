# Motion recipes

Each card is one motion a viewer meets in an explainer video: what it is for, when to use it, which template action
makes it, its numbers and where it goes wrong. Pick the card that matches what the narration says happens, then use the
template and action on its "Made by" line. A motion with no card here has no tool: choose the nearest card, and never ask a
template for an action its entry lacks. A video with no motion (a still picture) ignores this page.

- **The numbers are today's defaults and a band to stay inside.** Leave an event's `seconds` and `step` out to get the
  default; set them only to move toward the calmer end of the band.
- **The director chose your template; you place its actions.** Use a card's "Made by" action only for the template named
  beside it, and when your template has no line on a card, the motion is not yours to add.

## Word-by-word text reveal

- **For:** the one phrase the viewer must remember, said big, its key words arriving as the voice says them.
- **Use when:** the narration states a takeaway, a rule or a definition in one short phrase. Never for a list, and never
  for a sentence the voice already reads in full.
- **Made by:** `kinetic_text` `say` (words fly in; the phrase before leaves). A phrase one by one: `headline` `show`. A lesson
  written by hand: `chalkboard` `write`.
- **Numbers:** `say` takes 0.35 s a word (a strong word 0.5 s) with at most 0.22 s between words, so a six-word phrase is
  complete after about 1.5 s. In a short animation the gap shrinks so the words finish within 60% of the time left: put `say`
  in an animation of at least 3 s. Mark one to three words strong.
- **Pitfalls:** the next `say` removes the phrase, so the finished phrase stands about a second before the next one starts. A
  phrase begins where the voice begins it (`at`), never ahead of it.

## A line or arrow drawn along its path

- **For:** showing how one thing leads to, or travels to, another, so the viewer sees the road before the thing on it.
- **Use when:** the narration says "goes from A to B", "then", "leads to", or a route between places.
- **Made by:** `diagram` `connect` draws the arrows, then `send` runs a token along one (about 1 s: 0.15 in, 0.7 along, 0.15
  out); `map` `route` draws a route and runs a dot along it (2.2 s); `process_path` `show` grows each arrow, then its card
  (0.8 s each); `function_plot` `draw` draws a curve with a pen, left to right; `geometry` `draw` draws a part the way a ruler
  and compass do; `motion` `move` with `trail` true and `via` points for a thing walking or driving across a picture.
- **Numbers:** a drawn line takes 1 to 2.5 s. Under 1 s it reads as a jump, over 3 s the viewer waits for it.
- **Pitfalls:** `send` draws an arrow that is not drawn yet, so when the viewer must see the road first, `connect` it in the
  animation before. Never run two tokens along different arrows at once. In `motion` a path never passes over a label.

## A list revealed item by item

- **For:** points that arrive in the order the voice says them, so the eye is always on the newest one.
- **Use when:** the narration walks through steps, parts or points, one after another.
- **Made by:** `bullets` `show` (one or two items an animation); `breakdown` `show` (a line grows to each part, 0.8 s each,
  0.8 s apart); `process_path` `show`; `table` `show` one row at a time; `headline` `show` (one phrase at a time, each
  replacing the one before).
- **Numbers:** one item at a time, each arriving where the voice starts naming it (`at`); the earlier items stay, only the
  newest is `highlight`ed.
- **Pitfalls:** all items at once gives the viewer a page to read while the voice talks about one line. An item that appears
  before the voice names it spoils the next sentence. More than four points drawn as words only is a slide: draw them as the
  things they are (`breakdown`, `process_path`).

## A before and after comparison

- **For:** the viewer sees the first state, then the change, and the difference is the point.
- **Use when:** the narration says "before", "now", "instead", "the old way", "the new way", or sets two things side by side.
- **Made by:** `compare` `show` one side and its points, then the other side, and `cross_out` the point that loses; `versus`
  `show` (0.6 s a part), `highlight` the winning side (the other dims), `result` (a tick or a cross); `bar_panels` `show` two
  cases (bars grow, 0.9 s each, cases 0.4 s apart); `motion` `label` move for a number that changes ("$50", then "$80").
- **Numbers:** the "before" stands alone for at least 1 s before the "after" starts, in the animation that names it. The
  difference is marked once, with one `cross_out` or `highlight`.
- **Pitfalls:** both sides arriving together hides the change, since nothing is seen to happen. Two things that swap
  places read as a trick, not a comparison; show the second in its own place.

## A gauge or meter reading

- **For:** a level the viewer must feel (load, speed, a score, how full), not only read.
- **Use when:** the narration gives a value on a scale with a good and a bad end.
- **Made by:** `gauge` `show` (the dial or bars appear empty, 0.5 s), then `set` (the needle or bar moves and its number
  counts along). `clock` `run` for a countdown ring that empties. A share of a whole: `unit_chart`, `pie`.
- **Numbers:** `set` takes the smaller of 1.6 s and 70% of the time left in its animation, eased in and out. Place it where
  the voice says the reading, with at least 2.3 s of the animation left, or the needle rushes. One `set` an animation; the
  next change starts at least 1 s after the needle stops.
- **Pitfalls:** `show` and `set` in one animation give no moment at rest, so `show` the meter an animation earlier or start
  `set` at `at` 0.3 or later. Give a score with a decimal `decimals` 1 (4.7 reads 5 otherwise). Colour the zones, so the place
  the needle stops already says good or bad.

## A value counting up

- **For:** a number whose size is the point, so the viewer watches it reach its value.
- **Use when:** the narration says a number grows, passes a limit, or ends at a total.
- **Made by:** `gauge` `set` (the number counts along with the needle or bar); `bar_panels` `show` (bars grow, their numbers
  count up); `racing_bars` `play` (values change period by period); `diagram` `set_value` (a badge on a box that changes:
  "3 orders", then "4 orders"; the old value fades in 0.3 s); `bars` `show` (a bar grows, its value appears).
- **Numbers:** a count takes 0.9 to 1.6 s. The final number and its label stand at least 1 s before anything else changes.
- **Pitfalls:** `number`, `motion` and `table` show a figure whole and never count: a count there is a change of text, so say so
  in the narration, not in the picture. Count only from and to numbers the voice says.

## Moving along a timeline

- **For:** the viewer feels time pass, or a story advance, one stop at a time, with the past still in view.
- **Use when:** the narration walks through dates, versions, hours or phases.
- **Made by:** `timeline` `show` one or two cards an animation and `highlight` the one being told; `clock` `run` to a time (the
  hands run over the animation); `racing_bars` `play` with two period labels; `gantt` `highlight`; `git_history` for commits.
- **Numbers:** one or two stops an animation, each arriving as the voice names its date; a `clock` `run` sits in an animation
  of 3 s or more, so the hands can be followed.
- **Pitfalls:** all stops at once is a table. A `run` across many hours in a short animation is a blur. A stop that
  arrives before the voice says its date spoils the date.

## One photo that stays while the voice keeps talking

- **For:** keeping one photo alive (a portrait of the person, a place, a thing) while the voice says more than the photo
  can, so the viewer never looks at a still picture for long.
- **Use when:** a scene holds one photo for more than about 6 seconds. Pick one technique below by what the words say at
  that moment, and give the next such scene a different one, so no technique becomes the video's only way. A style's
  template shows what a video must have, never how each scene must look: you still pick the technique.
- **Made by:**
  - Brush: `brush_photo` paints the photo in and draws on it at the words, a circle round a face, a line under a name, a
    short note beside it.
  - Spotlight: `spotlight_photo` brings the photo up out of the dark, glides the camera to the part the words name under
    a soft light while the rest dims, and raises a caption with a place and a year. Zoom only on a photo with room
    around the face (head to chest or waist). On a portrait whose face already fills the frame only the light and the
    dark move, and the camera draws back; never plan a move to the eyes or the mouth.
  - Face tour: `face_tour` visits each face of a group photo the words name, with one small name card at a time.
  - Memorial: `memorial_photo` turns the photo black and white into a framed portrait at the words of the person's
    death, with the name, the years and the place under it. Once in a video, only for the video's own person.
  - Never a newspaper clipping laid on the photo (`clipping_photo` is a person's choice, and an agent's build refuses it): a clipping over
    a photo is a picture on a picture (constitution rule 4). When the voice quotes the press, the photo's caption card names the
    paper and the year, and the subtitles carry the words.
  - Depth pop: `depth_photo` cuts the person out of the photo, so the person stands forward while the background drifts
    back and blurs, when the voice names who the person is or what made them known.
- **Numbers:** one change on the photo about every 3 to 4 seconds of narration.
- **Pitfalls:** the brush takes at most ten percent of a video's time, and two brush scenes never follow each other
  (constitution rule 37). Two scenes in a row with the same technique read as a template copied. The owner, on why this
  card exists: "if we have more spoken text as the scene where the scene is a single image like a person image we use
  technique to make it more interesting to the viewer than solid image ... in this way brush will be not the only way
  to go and zoom in will be also not the only way to go and the worker can pick one each time."

## A camera move to a detail

- **For:** pulling the eye into one small part so its words can be read, then back out to the whole.
- **Use when:** one animation is about one detail of a picture the viewer already knows as a whole.
- **Made by:** `diagram` `focus` on a box, then `reset_view` (every built-in template takes both); `function_plot` `zoom` (the view glides to
  a range, drawings stay and grow); `screen_recording` `zoom` (0.9 s; with no target it moves back out); `number_line` `zoom`;
  `transform_plane` `camera`; `chalkboard` `go` to the next part of a wide board; `motion` `sceneries` `zoom` for a slow push
  on the background.
- **Numbers:** the zoom starts where the voice starts on the detail, the detail stays for that whole animation, and the way
  back out comes at the animation about the whole. Never two zooms in one animation.
- **Pitfalls:** while zoomed in, show and move only parts inside the view; `reset_view` first when the next part lies
  elsewhere. A zoom on a detail the viewer has not seen whole shows them a fragment with no place.
