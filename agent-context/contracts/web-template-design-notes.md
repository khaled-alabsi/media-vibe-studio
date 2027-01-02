# How to design a scene in this template

## `agenda`

- Choose the `look` whose picture fits the subject, so it is never the same in every video: a `climb` for a topic that gets harder step by step, a `road_trip` or a `metro` for a process with stations, a `puzzle` for parts that make one whole, a `game_map` or a `board_game` for a playful everyday subject. Light each stop by its number in the animation that names it.

## `arcade_machine`

- This tool is the one exception to constitution rule 16: a game's recording plays inside a frame, the arcade machine's screen. Choose it only for the opening of a video that shows several games and only when the request asks for the arcade machine; every other game or app recording is `screen_recording`, full screen.
- One scene is the whole opening: `marquee` is the sign's words (the video's own title or topic, 24 letters at most), `games` is the menu, one entry for each game with its recording in `src` and its start second in `clip_start` so the film opens on the game and not on a blank page, and `credit` holds the closing words (`lines`: Made by, then the model's name). Give every game an id of its own; a game's name is 14 letters or fewer when the video is tall, so a phone reads it big, and a menu of up to five games keeps its size.
- Every word comes in at the word that names it: the machine and the sign are off until a `show` names them, and in a scene that has a `show` every game's name is off until a `show` names it (a scene with no `show` has the whole machine and menu from the first frame): one `show` with no target in animation 1 brings the machine, the sign and all the names in one after another, or name the machine and the sign in animation 1 and each game in the animation whose words say its name, so the menu is built as the narration lists the games. The credit lines are off until `credits`.
- The run of the opening: `select` a game when the words introduce it (the cursor hops to it, its line blinks, the screen flashes and its recording plays on the big screen); `back` when the words move on (the film stops, the menu returns, the camera zooms out); `select` the next game; and so on. A `highlight` before the select moves the cursor to the game the words are about to name without selecting it, so the name is lit as it is said. After the last `back`, a `credits` shows who made the games on the screen.
- The camera follows by itself: a `select` and a `credits` zoom onto the screen, a `back` zooms out to the whole machine, and the scene's last seconds zoom out to the whole machine, as every scene's end does. Put `camera` to still to keep the whole machine in view all the time, and use `look` (screen or machine) to move the camera by hand. A wide film fills about four fifths of a wide video's width on the screen; in a tall video the machine fills the width and the film about four fifths of it. A tall video's games are best given the phone's recording of each game (390 by 844): on a `select` the screen grows, with the camera on it, to the whole frame edge to edge, so the game fills the video and its words read on a phone (the recording is shown whole, never cut, with a blurred, darkened copy of the same film in the strips beside it, as `screen_recording` does); a `back`, a `credits` or a `look` at the machine shrinks it to the machine's screen again. A wide recording in a tall video plays on the machine's own screen, as in a wide one.
- The words of the menu and of the credit come in with their own effects (typed letters on the menu, the credit's `effect` on the screen); never put other words on the machine, and keep the sign's words short: a long sign shrinks until it wraps on two lines.
- To show how each game turned out, give the game a `result` (`good` or `bad`) and name it in a `judge` event when the words give the verdict, with the menu on the screen (after a `back`): its name lights green with a check mark or amber with a cross and stays lit to the end of the scene, so the menu ends as a list of verdicts. A game with no `result` is never lit. A `judge` with no target lights every game that has a result, one after another.
- `colour` is the sign's, the screen frame's and the side stripes' colour; the machine itself is black like the real ones, in a dark room. A video about several games can give each opening scene the same colour.

## `boardgame_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- Take a board whose print is free to use, and name it in the credits.
- At the end of the video use the same photo, the same words and the same board with `still`.

## `boardgame_trip`

- Let the figure do what the voice says: it hops where the person travels, goes back where they lose days, stands where they are held.
- Let the storm rage only at words of a storm or of the hardest hour, and end it at the words that end it.
- Look at the pictures of the fields the viewer goes near: an old game can mock people. Go past such fields in the whole view, or name others.
- Give every sentence of more than about 6 seconds two actions, or tell it on full screen photos.

## `book_pages`

- One page holds one sentence or two short ones, and its photo shows what they say. Turn the page at nearly every sentence: a page that lies open for more than about 6 seconds needs a second page or a shorter sentence.
- Every word the voice says in this scene stands on its page, word for word, a year in figures: the viewer reads along, and there are no subtitles.
- Nothing is underlined here. The pencil belongs to the person's own words at the start of the video.
- Tear at most one or two pages in a video, only where the sentence says that two people parted or that something ended, and never a page the viewer has not seen whole.
- An empty page is strong once in a video: for a silence, or for somebody who is suddenly gone.
- Put two photos side by side only for two people of one sentence, the one who leaves on the right.

## `book_quote`

- The pencil belongs to this scene alone: it underlines the person's own words at the start of the video, and no later page is underlined.
- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- Give `marked_words` only when one, two or three words carry the quotation, never to decorate.
- Never write where or when the words were said here: the next page says it, at the sentence that names it.
- Use it for the opening, and once more at the end with `still` true: the same `src`, `words`, `title` and `marked_words`, one animation with `words` "", `seconds` 5 (7 for 80 characters or more) and `mark` at 0.

## `braille_note`

- The scene's first animation needs an event: `look` when nothing happens yet.
- Keep `lamp` for a second scene that starts `risen`, late in the video.
- Tell in words who may not speak to whom before the dots come up.

## `brush_photo`

- Use this when the voice says more than the photo shows and you would otherwise hold one still for many seconds: put a mark on each thing the words point at, so something is drawn in the photo about every 3 to 4 seconds. Never mark for the sake of it: a mark that points at nothing the voice says is noise.
- Open the photo's file and look at it before you write a box: every box is read off the picture, never guessed. `x` and `y` are the top left corner, `w` and `h` the width and height, all as shares of the whole photo (0.5 is half way). A `circle` goes round a thing (a face, a car), so give the box of the thing; an `underline` goes under the box, so give the box of the words or the name in the photo, with its letters inside it.
- Put the event on the word that names the thing, as the stroke is drawn while the word is said: `circle` on the person's name, `underline` on the title the voice reads out. One mark per event, one thing per mark.
- At most 2 marks stand at once; the third replaces the oldest, and a new `scribble_note` replaces the earlier note. So a thing you circle and then underline stays marked while the next thing is circled; do not rely on a mark staying for the rest of the scene.
- A `scribble_note` is one short word or number, 16 characters at most, written beside the box in big hand-writing whose letters are at least 64 px high in the tall frame (a phone reads it), and it says what the voice does NOT say at that moment: the year, the place, the age. The subtitles are burned in, so a note that repeats the spoken words is the same text twice. Use at most one note for each 6 seconds.
- `paint_in` is for a scene's opening: the photo is painted in as the voice begins, so the first event of the scene is `paint_in` and every mark comes after it. A scene that holds a photo from its first moment leaves it out. Use it at most once in a scene, and not in every scene of a video.
- The photo fills the tall frame as far as the marks let it: the page picks the largest size at which every box you mark, with its ring, line and word, is whole on the screen, never over 1.25 screen pixels per photo pixel, and then pushes in slowly toward the marked things so the photo never stands still. So mark things that stand near each other in the photo: boxes spread over the whole photo make the photo small. A small photo is smaller on the screen: that is right, never ask for a bigger one. A box whose longer side is under 3% of the photo is refused: the brush is thicker than a thing that small.
- When the photo has text burned into it that the narration or the viewer reads (a film's credit, a sign), list its whole box in `keep`: the camera then never crops it at the frame's edge, and the photo is shown smaller if that is what it takes. Reviewers refuse any text cut at an edge. A `scribble_note` stands within about 40 px of its spot, so it reads as said about that thing.
- Box a face from the hairline to the chin and from ear to ear, and set `person` to true: the ring is then grown to take in the hair, the ears, the chin and the neck, so it never cuts the face. Never draw the face's box big to make room for the ring.
- When the voice moves from one photo to another inside one scene (a biography: the first film, then the next), give `photos`: a list of `{src, from_animation}`, the first at animation 1 and each next at the animation where the voice moves on. The photo on screen changes at that animation's start: it is cut in, or, with a `paint_in` as the first event of that animation, painted in by the brush over the photo before. Each photo fills the tall frame by itself, so a landscape photo fills it too, and pushes in from its own start.
- In a scene of `photos` every mark is drawn on the photo on screen at its animation and leaves when that photo is replaced: put a `circle` on a face of the second photo in an animation from the second photo's `from_animation` on. Read each spot's box off the photo it is drawn on, give each photo's things their own spot ids, and never name one spot on two photos. Each photo has its own `keep` boxes, and a photo with no mark may give a `focus` point, so a face off to one side is the middle of the push-in.

## `card_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- Give the person here the rank and suit they have on every other card of the video.
- Cut the paper rim, the stamp and the handwriting off a scanned photo first: on the card they look like a fault of the print.
- Never write where or when the words were said here: the next card says it, at the sentence that names it.
- Use it for the opening, and once more at the end with `still` true: the same `src`, `words`, `rank` and `suit`, one animation with `words` "", `seconds` 5 (7 for 80 characters or more) and `print` at 0.

## `card_table`

- What a card does says what happens: a card is turned face down only for a death or an end, leans only for closeness, leaves only for a journey or a parting. Where nothing of that happens, `deal` the next card.
- Deal or join a new card at nearly every sentence: a table on which nothing moves for more than about 6 seconds needs a second card, a `look` or a shorter sentence.
- A person keeps one rank and suit in the whole video, on every photo of them; a place, a thing or a page has none.
- Use `face_down` for a person whose name comes a moment later: the card lands with its back up and is turned at the name.
- No card ever lies on another photo. The fan is the one pile, and all its cards are empty.
- Use `fan` and `reveal` once in a video, for a number of people the voice says and who never answered.
- Let the light go once in a video, where the words themselves put it out or an evening ends.

## `cell_farewell`

- Choose a calm portrait a family could put on the funeral card.
- Give the scene at least 6 seconds, so the name and the years can be read.

## `cell_night`

- Use it only for time a source says somebody spent in a cell, and give the number of days the source gives.
- The light moves for the whole scene; still give a scene over 10 seconds a second event.

## `cell_quote`

- The whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- All lines have letters of one size, which the longest line sets: cut the words so that the lines come out alike.

## `cell_wall`

- The words of the scene say that the person came to people in prison; without them a viewer may take the cell for the person's own.
- Give the scene at least 2 seconds after `leave` has ended, so the other cells can be seen.

## `chalk_drawing`

- Draw a thing at the word that names it, and let something change at least every 8 seconds: a new drawing, a move, a ring or a wipe.
- Explain with the shapes. A word stands there only when nobody could name the thing without it.
- Fill the board: the drawing that matters is at least a third of its width, and nothing covers anything else.
- Look at the drawings with no words: when somebody cannot name one of them, draw it anew with its outline alone.

## `chalkboard`

- `web_data` describes the whole board as it stands at the end of the scene, and the events say which parts the teacher writes live in this scene.
- Give again every word, arrow and sentence an earlier scene of the lesson wrote, with the same id, text, stage, frame and colour, so the board looks the same across the cut; add the new ones. The parts no event names are on the board from the first frame, and make no sound. The program lays every scene out from the whole lesson's board, so a word stays where and as large as an earlier scene had it, an arrow an earlier scene drew stays on the board without being given again, and a word or sentence an earlier scene marked is drawn marked from the first frame, so it needs no new `mark`.
- Name in `write` and `arrow` events only what this scene teaches. A word written live is written as one hand-drawn box or circle, the word and its small meaning; a long sentence takes longer, so give it an animation of its own.
- `title_written` is `true` only in the scene that opens the lesson board; in every later scene leave it out, so the title is already there. The title is the scene's `header`.
- Every animation writes, draws an arrow or marks something the animation's words name. In a later scene the title and the earlier words are already on the board, so an animation with no event shows nothing new and is refused: give its animation 1 the first new word or sentence, such as the example sentence its words open with.
- A practice sentence with a gap (`___ lernen Deutsch`) is answered on the board: give the answered sentence as a sentence of its own (`Wir lernen Deutsch.`, the answer marked) and write it at the animation the voice gives the answer, so the viewer sees the gap filled when the teacher says it is right.
- Write words in Latin letters only; a letter the board's handwriting lacks leaves a gap in the word.
- A cell holds a formula when you give `math` instead of `text`, written in a part of LaTeX: `\frac{a + b}{2}` (a fraction), `x^{2}` (a power), `a_{1}` (an index), `\sqrt{x + 4}` (a square root), `\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}` (a matrix in round brackets; `bmatrix` for square ones; keep it to 2x2 or 3x3), `\sqrt[3]{8}` (a cube root), `\sum_{i=1}^{n} i` and `\prod_{k=1}^{n} k` (a sum or a product, its bounds written above and below the sign), `\int_{0}^{1} x^{2} \, dx` (an integral, its bounds at its top and foot), `\lim_{x \to \infty}` (a limit), `90^{\circ}` (a degree), `|x|` (an absolute value), `5!` and `20\%`, the signs `\times`, `\div`, `\cdot`, `\pm`, `<`, `>`, `\le`, `\ge`, `\neq`, `\approx`, `\infty`, `\to`, `\cdots`, `\ldots`, the Greek letters `\pi`, `\theta`, `\alpha`, `\beta`, `\gamma`, `\lambda`, `\mu`, `\sigma`, `\phi`, `\omega`, `\Delta`, `\Sigma` and the rest of the Greek alphabet, calculus (`\partial`, `\nabla`, `\oint`, `f'(x)`), sets and logic (`\in`, `\subset`, `\cup`, `\cap`, `\emptyset`, `\forall`, `\exists`, `\neg`, `\Rightarrow`, `\iff`, `\equiv`), brackets as tall as what they hold (`\left( \frac{1}{n} \right)^{n}`), `\binom{n}{k}`, a norm `\|v\|`, `\vec{v}`, `\hat{x}`, `\bar{x}`, `\mathbb{R}`, a determinant in `vmatrix`, a function in `cases`, and a function's name as `\sin`, `\cos`, `\log`, beside the plain characters 0-9, a-z, A-Z, `+ - = ( ) / . , :`. The parts nest (`\frac{x^{2}}{\sqrt{y}}`). A sign the board does not know is written as its letters, so say anything else in words in a `note` or a sentence. A formula is written like a word: the top of a fraction, its bar, then its bottom; a power after its base; a matrix's bracket, its entries row by row, its other bracket. It takes more time than a word, so give each formula an animation of its own and keep one to 90 characters at most. A `frame`, a `note`, a `colour`, an arrow to it and a `mark` work on it as on a word.
- A diagram is drawn while the voice explains it, one step a sentence. For a common one give `chart` with its `kind` and its numbers, and nothing more: `{"id": "sales", "chart": {"kind": "bar_chart", "names": ["Jan", "Feb", "Mar"], "values": [3, 5, 2]}}`, then events `write ["sales"]` (the axes) in the sentence that introduces it, `write ["sales:2"]` (January's bar) in the next, `write ["sales:3"]` and so on; the `chart` field lists each kind's steps. A step no event names is on the board from the first frame, so write every step the voice talks about. Give each step its own animation of about 3 to 6 seconds; the pause between steps is the animation's sentence. Use `plot` only for a diagram no kind covers, and give its pieces a `step` the same way.
- A cell holds a diagram when you give `plot` instead of `text` or `math`: 2D axes (`"axes": "2d"`, the default) or 3D axes (`"3d"`: z up, y to the right, x towards the viewer), or none (`"none"`, for a triangle or a graph of nodes); its points (`{"at": [3, 4], "name": "P"}`, `[x, y, z]` in 3D), straight lines through named points or coordinates (`{"through": ["A", "B", "C", "A"]}` closes a triangle, `"arrow": true` makes a vector), smooth curves through points (a function's graph as about 9 to 15 points along it, `"name": "y = x^{2}"`), and clusters (give each point a `group`, then `{"group": "1", "colour": "yellow", "name": "A"}` rings that group in its chalk: a scatter plot's clusters, the classes of a data set). The axes' ranges come from the points when left out; give `x`, `y` (and `z`) to fix them, and `labels` to name the axes (`["height", "weight"]`). The hand draws it as a teacher does: the axes and their ticks, the points and their names, the lines and curves, then the rings, so a diagram takes several seconds: give it an animation of its own, a long one (8 seconds or more for a scatter plot of 20 points), and keep it to 40 points. A diagram is as wide as a long formula, so it stands alone in its stage, and a formula about it (`A = (1, 1)`, `\vec{OP} = (2, 3, 4)`) goes in the next stage.
- A number line (`"axes": "1d"`, from just below 0 so its 0 is written) is a thin line, so its arrows stand above it in rows of their own to make the drawing tall: give each arrow its own height (`"through": [[0, 3], [3, 3]]`, the next at 6, the next at 9) and its number in `texts` about 1.3 above it at `"size": 1`. Adding is the next arrow starting above the tip of the one before: the arrows of 3 + 2 = 5 are 0 to 3 at height 3, 3 to 5 at height 6 and 0 to 5 at height 9. A plane on a tall board gets a square frame, so give its two axes about the same range (`"x": [0, 4.6], "y": [0, 5.6]`) to make it stand tall; put an arrow's label beside its tip or under its middle, never where a later arrow will cross.
- In a maths lesson, write the worked example with the numbers the animations say, never a letter standing where the narration gives a number. Each step is a `math` cell of its own, in the order the voice says them, one `write` per animation: an equation as `3x - 2 = 13`, then `3x = 15`, then `x = 5`; a matrix product as the two matrices, then one cell for each entry worked (`2 \times 1 + 1 \times 2 = 4`), then the result matrix. Show which numbers each step takes with slow arrows, drawn in the animation whose words name them, before the sum is written: for a product entry, an arrow along the row of the first matrix (`A:row 1->A:row 1`), one down the column of the second (`B:column 2->B:column 2`), then one from the worked sum to the entry it makes (`s12->C:entry 1 2`); for a sum of two matrices, an arrow from an entry of each to the entry of the result (`A:entry 1 1->C:entry 1 1`, `B:entry 1 1->C:entry 1 1`). The board holds 8 arrows a scene, so arrow the first entry worked and the one the voice dwells on, and let the voice carry the others. When the next sum takes another row or column, `erase` the band that sum no longer uses in the same animation, before the new band is drawn, so the board shows only the pair the voice multiplies; a band wanted again later is a second arrow naming it another way (`B:matrix 1 column 1`). A number an arrow leaves from is written without a note under it, in the row with what it acts on: a scalar as `3` beside `\times` and its matrix, its name said by the voice, and its arrow goes to the entry being worked (`k->A:entry 1 1`), then from that entry to the result's entry; an arrow leaving from under a note ("a scalar" under the 3) reads as the note pointing at that entry. Count the cells before you write them: the board holds 8, the earlier scenes' cells included, so a step with no room left is said by the voice and written only as its result. The board writes its cells at one size, the size its widest line fits at, so one long worked line (`= 1 + 2 + 3 + 4 = 10`) under a sign leaves the sign the scene is about small in an empty board: keep each line to about 15 characters and break a longer one into short cells written one after the other (`= 1 + 2 + 3 + 4`, then `= 10`).
- Start a scene on a wiped board (`clean_board` true, with `title_written` true) when the earlier scenes have filled the board and this scene teaches a new word with its own example sentences, as each word of a long lesson does: its board then holds only its own words and sentences, and the scenes after it go on from it. A scene that builds on the words just written never wipes the board.
- Keep at most 8 words and 6 sentences on one board (the wiped boards are counted apart), and give each stage a number from 1: the first stage is written at the top of a tall board and at the left of a wide one. A word keeps its size however full the board is (at least 90 px tall in a 1080 x 1920 frame, its meaning about half of that): when stages and sentences do not fit one screen, the sentences and the gaps shrink first, so put the extra sentences on another part instead of crowding one.
- A `mark` rings a word inside the room around it; where the words of a stage stand close together, it is drawn as a thick chalk underline instead, so marking every word of a full row stays readable. When the voice points at one word inside a sentence ("in a question, du comes after the verb" over `Kommst du mit?`), give that sentence `mark_word` (`du`) and `mark` the sentence: only that word is ringed, so the viewer sees which word is meant.
- A sentence stands clear of the words above it and of the next sentence, and a sentence you underline or mark (the scene's point) is never written smaller than about 60 px (48 px on a board of more than four sentences); when the board is full, the gaps between the stages shrink first and then the sentences, so give the scene's point an `underline`.
- A board may be bigger than the screen: `parts` lists its parts from left to right (`["rules", "plural"]`, at most 4), each one screen wide and laid out like a board of its own, with its own stages from 1. Put `part` on every cell and sentence to say where it stands. Use parts only when the lesson already uses them or the scene teaches two groups that should not share a screen. Every scene of the lesson lists the same `parts` in the same order, and `starts_on` names the part the previous scene ended on (leave it out for the first part). The scene's title is written at the top of the part it starts on, and every other part gets a heading at its top: give it in `part_titles` (`{"plural": "Mehrzahl"}`, the lesson's own words), else the part's name is written. A part with only one or two stages gets larger words and spreads its stages over the screen by itself. The camera rests with a slight drift, so keep the words clear of the screen's edge.
- Move the camera with the event `go` and a part name when the lesson moves to the other part: `{"animation": 3, "action": "go", "targets": ["plural"]}`, put before the `write` of the animation that teaches there. A `write`, `arrow` or `mark` of something on another part makes the glide by itself, so a `go` is for moving the camera without writing, or to move while the voice still speaks about the part before. The glide takes about 3 s and the hand waits for it, so give the animation that moves the camera at least 4 s of speech.

## `clipping_photo`

- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed.
- The quote is the press's own words from the research note, never words of your own: a clipping shows what was printed.
- The year on the clipping is the year the voice says over it.

## `comic_farewell`

- Choose a photo with the face in its upper half and the chest under it: the print stays whole only down to two fifths of the frame, and a chin below that is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.

## `comic_page`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it, and never gets a panel of another year.
- Each event's `year` is the year the voice says over it; leave it out where the voice says none, and give the panel a `caption` instead. A photo taken in another year than its event is not shown with that event.
- End the scene with `whole`: the viewer sees all events together, and the page is what makes this tool. A panel no `show` named is printed only then and has no year, so name every event.
- Choose 4 or 9 events when the story allows it: every panel then has the tall frame's shape. With another number the wide panels need photos of about 1000 pixels of width.
- Give a `caption` only where it adds a place or a name; it needs its own `caption` event or it never shows. No box ever stands on a face: a portrait so close that no place is left is refused, so cut such a photo wider round the person.
- The camera goes to a panel only for its own event, so an event the voice stays on for more than about 8 seconds is told as two events with two photos.

## `comic_photo`

- For a person's opening, give one photo of the face or two, and put the name's `caption` on the very word that says the name.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- The box never stands on a face: a portrait so close that the face fills every height is refused, so cut such a photo wider or give it no caption.

## `comic_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The photo before `show` carries the lead-in, which says who said the words, when and to whom. Keep it on the screen at most about 6 seconds. Speak the lead-in in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `comic_roles`

- Draw every picture for this page: large shapes with ink outlines and few strong colours, one role each, known by its sign (a car, a mask, a place), and any person seen from behind. The panel's leaning edges take a little off each side, so keep the sign in the middle.
- Draw the last picture tall (9:16), since it fills the whole frame; the others a little taller than wide (1080 x 1280).
- Six pictures in 4 seconds is the pace the eye can follow; with eight, give the run 5 seconds.
- Put the best known role last: the scene after it prints the person's photo over it.

## `depth_photo`

- Look at the drawn scene once the person has come forward: when an ear is lost or a stranger came along, take another photo of the person, one where they stand clear of the others.
- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed.
- The depth shows best on a photo with a room, a crowd or a stage behind the person; on a plain black background only the person's step forward shows.
- A statue or a dressed figure that stands free before the sky, water or a room comes forward like a person: give the box of its head as `face`. A white figure before a pale wall loses its head, and a photo of a place alone stays flat.

## `duel_fight`

- Put each `strike` on the word that names the attack, and explain the attack in the words that follow while its clip plays.
- Move `lead` with each blow that changes who is ahead, and leave it near the middle until the last one. A later part of the same fight opens with `lead_at_start`, the last `lead` of the part before.
- Give each blow that lands its `sounds`, at the second of its clip where the eye sees it; a blow that misses has none.
- When a blow leaves a mark, such as a hurt leg, give it the `stance` clip in which the two stand that way: it plays after this and every later blow.
- The clips hold the camera, the slow motion and the dust: write no label and ask for no effect over them.

## `duel_files`

- `tag` stands over every page: it says the fight is imagined while the real people are shown.
- Every fact is from the research, sourced, and about the real person in the past: nothing about the imagined fight stands on these pages.

## `duel_poster`

- A real person's photo goes in as it is: never a cut-out, never a weapon or a background added. The tool never cuts it.
- A scene of the closing question holds the two drawings and only the question.

## `duel_strip`

- Each beat follows from the one before and turns something: say in its label what it turns, and move `lead` with it.
- No gore, nothing that hurts badly: a fighter drops to a knee at most.

## `dust_steps`

- The scene's first animation needs an event: `dance` at the word that speaks of her dancing, or `light` or `rise` for the empty stage.
- Say in the description that the stage is drawn and the dancer is the person's own film.
- One dance and one curtain in a video at most: full screen photos stand between them.

## `face_tour`

- Open the photo's file and look at it before you write a box: every face box is read off the picture, never guessed. `x` and `y` are the top left corner of the head, `w` and `h` its width and height, all as shares of the whole photo (0.5 is half way). A head is the hair, the face and the chin, and a face box that holds a neighbour's shoulder or a wall makes the camera zoom on the wrong thing and the card stand beside it.
- Give one face for each person the narration names, in the photo's own coordinates; the order of the faces in `faces` is free, the order of the visits is the order of the words. A person the narration does not name needs no face.
- The scene opens on the whole photo with no card. Put one `visit` on each word that names a person, one person per event, and end on `overview` when the words sum up the group or the scene has a last sentence to fill. The camera moves from one face to the next by itself.
- A tall frame shows a part of a wide group photo, so the camera must cross it one way: visit the people in the order they stand, left to right or right to left, and have the words name them in that order. The scene opens on the side of the first visit. After two or more visits leave `overview` out in a tall video, since it walks back over the group; the build refuses a tour that turns back. End the tour on the person the scene's last sentence speaks of, and leave about 2.5 seconds between a name and the next move.
- In a wide video the photo covers the whole frame when its pixels allow it (a photo at least 1536 pixels wide and 864 tall), and the frame cuts what the photo has more above and below its faces; a smaller photo stands whole in the middle with dark beside it, so give a wide video a photo of that size or larger.
- The zoom is limited by the photo's own pixels, so a small or soft photo zooms little or not at all: that is right, never ask for a bigger zoom and never put the photo in another way to make it look larger. When the camera does not move, each card still fades in beside its face on the whole photo, one at a time.
- Names are short: the person's first and last name as the words say them, at most 24 characters, and a `role` of at most 32 characters when the narration says who the person is (a character, a job). The card is small and quiet, so never put a sentence in it. More than eight people in one photo are two scenes, or the ones the narration names.

## `film_archive`

- Give a can a `photo` only when you have a scene of that work or its poster that is free to use (a stage, a set, a portrait in costume), never a photo of a premiere, a festival or an interview; a can with no photo stays shut and shows only its label. Choose photos of at least 450 x 560 pixels, portrait or near square: a landscape photo loses more than half of its width.
- The scene is slow on purpose: every camera move eases in and out over at least 0.8 seconds (1.6 by default) and the camera never comes close to one can. Plan 7 seconds for a descent to the first row and one opening, and 2.2 more seconds for each further can that opens in the same row, 3.8 more for one in the next row. Keep the cans that open to 3 or fewer.
- Events: the first animation (the spoken question) gets a `visit` with the target `photo` at 0, so the scene opens on the portrait; the next animation gets a `visit` for each work the voice names. Events without `at` spread evenly over their animation; give `at` to start one later.
- The labels are the only writing and they stay on the cans: write the name and the year the voice says in the words of that visit, or leave the year to the label and the name to the voice, but never write words the voice says at the same moment as a caption.
- The cans fill the cabinet from the top left in the order you give, three in a row, and no empty can is drawn: a last row with fewer than three stands in the middle of its board. Put the cans in the order the voice names them.
- Use it once, as the closing of a biography in the tall frame; it keeps the bottom 420 pixels dark for the subtitles and draws no title. In a wide frame the whole vault stands in the middle.

## `film_cans`

- The photos are free photos of the roles (a stage, a set, a portrait in costume), or their posters or covers, and every one is 700 x 875 pixels on the screen: choose photos of at least 450 x 560 pixels, portrait or near square; a landscape photo loses more than half of its width.
- Give each can its own sentence: `open` a can on the words that name its role, and let the next `open` take the one before home. A scene of four cans needs 4 animations of about 3 to 4 seconds each; one more `close` at the end shows the whole shelf again.
- The label is the only writing and it stays on the can, so never give it the words the voice says at that moment: give the year and the production, and leave the role's name to the voice, or the other way round.
- Put the cans in the order the voice names them: the first lies on the left of the upper row. With 1 or 2 cans the shelf has one row of them and dim empty cans on the other boards; 5 or 6 cans fill three rows.
- Use it once, as the closing of a biography in the tall frame; it holds the bottom 420 pixels dark for the subtitles and draws no title. In a wide frame the shelf stands whole in the middle.

## `footage_mix`

- Give every sentence something new on the screen: a `show`, an `insert` or a `cut` about every 2 to 4 seconds, on the words that name what it shows. A `focus` comes only at words that name a part of the photo on screen, copied into its `named_by`: a rock under a person's name is a needless move. With no such words the photo keeps its own very small push.
- Choose real clips of the place first; a photo goes where no clip shows the thing the words name, shown as if filmed with `move`.
- Cut each clip to the seconds that show the thing (`clip_start`, `clip_end`): a clip still on screen past its `clip_end`, or past its file's end, is refused; `stretch` slows a short clip to fill its time.
- One thing in colour in a grey photo (`thing`) is for the two or three moments of a video that hang on that thing, such as the opening and the finding: it is the same thing each time, and every other picture keeps its natural colours.
- A clip plays without its own sound: the video's music plays under the voice.
- Words over the footage are short (a year, a name), never the words the voice says at that moment, and leave with their item unless they hold for the next pictures too (`until`).

## `function_plot`

- One scene is one graph that the voice builds up: draw the curve in the first animation, say what it is in the second, then one action per sentence (a point, the slope, the area). `clear` a drawing before the next one so two do not crowd the curve.
- Which settings for which lesson: slope and derivative, `tangent_colour` another colour than the curves and `decimals` 1 or 2; area and integral, `area_colour` and a `fill_opacity` of 0.3 to 0.5; trigonometry, `x_ticks` pi with `x_range` [0, 6.2831853]; a phone, `text_size` large and `curve_width` 8; a quiet picture of a shape, `show_numbers` false and `grid` false; two functions compared, a `dashed` second curve and a second `style`.
- Choose `slide` for 'the slope is zero at a top', `tangent` for the slope at one point, `trace` for 'as x grows, y goes ...', `roots` for 'where does it cross zero', `area` for 'the integral from a to b'. A zoom shows what a wide view hides, such as a root near 0.
- How values spread round their middle (heights, test points, measuring errors): give the curve a `bell` with its middle and width instead of a formula, leave `y_range` out, and shade one width on each side with `area` (middle - width to middle + width) for 'about 68 in 100'.
- Formulas are read by a small parser in the page (no eval): a wrong formula stops the page with a message naming the formula and the unknown part. A curve with a pole (tan, 1/x) is broken at the pole; give `y_range` so the view does not stretch to it.
- A tag (a curve's name, a readout, a slope, an area value, a mark's coordinates) is put at the spot round its point that touches the fewest curve points and no other tag, and where it stands is found again every frame, so a tag follows its point through a zoom.
- Roots and tops and bottoms are found by sampling 4000 points over the view the animation starts in and narrowing in on each; a root at the very edge of the view is marked; a root where the curve only touches y = 0 and does not cross it is found only when a sample lands on it.
- In a tall frame the plot stands in the free part with larger words and a plot up to 1.45 times as tall as wide; the area's value is written on two lines so it never reaches past the plot.

## `game_cabinet`

- Not chosen for a game's or app's recording: a recording plays full screen with `screen_recording`, never inside this cabinet or its phone (constitution rule 16).
- One scene shows one game: `name` on the marquee, `desktop` always, `phone` when the game was also played on a phone. Give the film's start second in `clip_start` so the scene opens on the game, not on a blank page; the film plays only on a `play` and stands still on a `pause`, so put a `play` in the animation that says the game is shown.
- Make a chip for each number the narration says (`Build 9 min`, `Fix rounds 1`, `Tests 24/24`) with an id of its own, and name it in a `show` in the animation whose words say the number: it pops up while the number is spoken. At most six chips; a label of 14 characters and a value of 10 are the most the chip's box holds. `tone` `good` colours a chip green and `bad` grey; leave it out for the friendly colours.
- End the scene with a stamp, one per result: `mood` follows the result, never the words. A game that works and does what was asked is `good` (the stamp pops in bright and stars burst); a game that is broken, empty or only half there is `bad` (the stamp sinks in grey and settles tilted). A scene may hold two stamps one after the other (the first build bad, then the repaired one good): the new stamp replaces the old.
- `point` circles a place on a recording for a fault (red) or a strength (green) and writes its words beside it; `marks` give the place as shares of the recording's width and height. Name only one or two places in a scene; a `stamp` or a `clear` takes them away. In a tall video the phone is small, so a place on the phone shows its circle and no words.
- `look` `light` (the default) draws a pale page with a candy-coloured cabinet whatever the video's look is, and `colour` picks the cabinet's colour: give each game of a video its own. `look` `video` takes the page and the colours from the video's look, for the neon look's glowing arcade.
- In a wide video the cabinet stands in the middle with the chips in a column beside it (round it when there is no phone) and the phone on the right; in a tall video the cabinet is on top and the phone with the chips under it.

## `geometry`

- One figure per scene, one event per sentence of the voice: place the points the sentence names, draw the parts, then label, measure, shade, and last write the equation or the caption. A scene holds at most 16 points and 24 parts; more belongs in the next scene.
- Give the points the lesson's real numbers. A 3-4-5 triangle is C at (0, 0), B at (4, 0) and A at (0, 3); a triangle given by two sides and the angle between them puts the corner at (0, 0) and the third point from the angle: (length x cos, length x sin). Units are the drawing's own: with the unit `cm` one unit is one centimetre and the lengths read 5 cm. y goes up.
- A point that must move is a free point (`at`); a point that must slide round a circle is `polar` (centre point, radius, degrees). `move` and `orbit` show what stays the same (the angle sum, the inscribed angle) while the rest changes: say it in the animation's words and highlight the part that stays constant. Angles, lengths and equations are read from the live points, never typed in.
- An angle is the corner `at` and a point on each side (`from`, `to`), always the smaller angle up to 180 degrees. Its text is a Greek letter (α, β, γ) or ∠ and the points (∠APB); Measure writes the degrees beside it, and a 90 degree angle draws its small square by itself, also while a point moves. Mark equal angles with the same count of `arcs`.
- Choose the settings by the lesson: the angle sum needs no unit and whole degrees; Pythagoras turns `grid` on, takes the three squares in three colours and ends with an `equation` of the squares; a circle lesson sets `unit` cm and `decimals` 1 so the chord and the diameter read 4.6 cm and 6 cm; a video for a phone sets `text_size` large and a larger `line_width` and `point_size`; a quiet figure turns `show_point_names` or `show_measures` off until the animation that needs them.
- Layer order is the order of `parts`: list squares and polygons before the segments that bound them, or their outlines cover the segments. Equal ticks and parallel marks name segment parts (a half of a side can be a segment that is never drawn) and take the colour of the first one.
- Leave `camera` on `grow`: the picture starts close on the first points and zooms out as parts and moved points arrive, so nothing is small at the start and nothing leaves the frame. Give `view` only to hold one window for the whole scene. Names, values and the line under the figure are placed by the page where they touch no line and no other word: write only their words (a name of at most 16 characters), never positions.
- A tall frame keeps the figure at the width of the content area with larger words and wraps the line under it, so write the caption as one sentence of at most 70 characters.

## `gold_disc_wall`

- Give every work its own `award`, on the word of the voice that names it, in the order of `records`, and only works the voice names.
- The year on a plate is the year the work came out, from the research note.
- Give a work `certified` gold or platinum only when the research note holds that record award for it, with its source; a work with no award in the note keeps the default, a plain black record. A television or film award is never shown on this wall: it is shown as that award in a scene of its own.
- Leave about 3 seconds after the last `award` before the scene ends: the camera then zooms out to the whole wall and holds it.
- Name the kind of music once for the video, the same one every singer tool takes.

## `gramophone_quote`

- Use it only when the video plays the person's own record: name the record in the project's `musicRecordings`, and write the same record on the label.
- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `gramophone_table`

- Use it only when the video plays the person's own record: name the record in the project's `musicRecordings`, and write the same record on the label.
- Let the record say what the voice says: it stops where the person gives up or the news comes, and plays on where they begin again. Never stop it only to change the picture.
- After a `stop`, give every later `gramophone_table` scene `starts_silent` until one plays the record again.
- Write only words a source quotes on the telegram.
- Give every sentence of more than about 6 seconds two actions, or tell it on full screen photos.

## `hall_doors`

- Put `doors` at least 3 seconds after `open`, or the camera leaves the open air before a viewer has seen it.
- The hall is no real one: never name a real hall over it. Show a real hall by a photo of that very hall.

## `hall_farewell`

- Choose a calm portrait a family could put on the funeral card.
- Give the scene at least 8 seconds, so the name and the years can be read.

## `hall_quote`

- The whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- All lines have letters of one size, which the longest line sets: cut the words so that the lines come out alike.

## `hands_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `hands_wall`

- Show a hand only after the voice has said whose it is or what it says, and only where the sentence speaks of hands, a sign, touching or silence.
- A hand shows the very number of fingers the voice says.
- Give a sentence of more than about 6 seconds a second event, or tell it on full screen photos.

## `hardware_stack`

- The machine's numbers come from a measurement of that machine (the model server's load lines, the system's memory report), never from memory: give every part the exact gigabytes it takes in every block it sits on, one decimal, and the context as its own part, because the prompt's memory is what makes a long prompt fit or not.
- A model split over the card and the main memory is one part with one place on each; a model that fits the card is one place. Nothing spills by itself: what a block holds in all, its `used_gb` and every part's place there, may not pass its `gb`.
- A part whose size nobody measured (a model's file on a disk, say) is never given a made-up size: set `measured` to false on it, leave `gb` out of its places, and it is drawn as one hatched area named by its title only, with no number and no words about measuring in its label or the colour key. It fills the room its block has left, or `share` of it.
- Every block that already holds something gets `used_gb` and `used_label`: the card's desktop and system, the main memory's system and programs, and above all the disk, which is never empty (its system files are most of a disk drawn as a `bar` at its real size, such as 1000 GB, where the model's share is then a thin slice). Never draw a disk or any memory as empty unless it was measured empty.
- `used_kind` says what a block's `used_gb` is, so the picture never calls it something else: `already_used` (the default) is Windows and other programs' files, drawn as the grey hatch; `kept_free` is memory the engine keeps empty (the main memory a run leaves free), drawn as an empty dashed outline and named "Kept free" in the colour key; `model` is layers of the model that sit in that block (the second graphics card's share), drawn in the model's colour. A kind's colour-key item shows only when a block draws it. Never leave a kept-free or model amount as `already_used`: the viewer reads the grey hatch as files.
- A block's `note` is a different fact from its size and never repeats it: the size already stands at the right of the name, so a `note` of "only 16 GB" beside "16 GB" prints the size twice. Use the note for the part's model name or its role ("RTX 5060 Ti", "second card").
- Set `unit_gb` so a block has between 8 and 48 cells (1 for a card of 8 to 16 GB, 2 to 4 for a main memory of 48 to 64 GB); a part smaller than one cell is drawn as a partly filled cell and its exact number stands under the block, so say the numbers, never the cells.
- Order of the animations: `show` the blocks (what is already used comes with them), then one `fill` for the model, one for the context, so the viewer sees them take memory in turn; a `callout` on a block says what its number means. Use `parts` for every measured machine and `file` only for a plain file-fills-memory lesson.

## `hidden_globe`

- The scene's first animation needs an event: `look` when nothing happens yet.
- Show the closet at the words that tell of the hidden present, and the flags late in the video, once every name is known.
- When a second sentence follows the last flag, give it `near` within its first words: a falling flag is small, and a picture that hardly changes for 10 seconds is refused.
- Leave the last picture on screen for a second after the last word.

## `highway_farewell`

- Choose a photo with the face in its upper two thirds: the plate stands low on the photo, right or left, and a photo with a face on both sides there is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.

## `highway_life`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it. An event no `show` names is not on the road at all.
- Each event's `year` is the year the voice says over it; leave it out where the voice says none, and give a `caption` instead. A photo taken in another year than its event is not shown with that event.
- The ride takes about 2 seconds, so each event needs at least 3 seconds of words; one the voice stays on for more than about 8 seconds is told as two events with two photos.
- The shield stands low before the photo, left or right of the faces the program finds; leave the caption out on a crowd, and the year stands over the billboard instead.
- Set `light` so the day goes on through the video: morning in the first life scene, afternoon in the next, evening in the last one before the quote.

## `highway_photo`

- For a person's opening, give one photo of the face or two, and put the name's `caption` on the very word that says the name.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- The letters stand over the photo, never on it, so any photo can carry a caption. Keep it short: a long one is written smaller to fit the billboard's width.

## `highway_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The photo alone carries the lead-in, which says who said the words, when and to whom. Keep it at most about 6 seconds, in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `highway_roles`

- A sign is one thing of the role, never a person, letters or what only the film's own poster shows: a basketball for a film about a basketball coach, a bus for a film on a bus.
- Take a `thing` where one fits, since it is solid and catches the sun; a drawing is a flat black shape, as on a real road sign. Give no two signs the same thing.
- Five or six signs in 4 seconds is the pace the eye can follow; with eight, give the run 6 seconds.
- Put the best known role last: the ride stops before it.

## `hosts`

- A `hosts` scene is a conversation filmed in a studio. The speaker of each animation moves the mouth by itself; you give the faces and the cuts. Give each host a `feeling` where the animation's mood or words change it (Milo `thinking` or `doubtful` when he asks or doubts, `surprised` at a big number, `happy` when it clicks; Ada `happy` when she answers; the robots the same way, their screens show each feeling), `look` `camera` when a host speaks to the viewer, and a `head` `nod` when one agrees.
- When a cue makes the hosts dance, give both the `move` `dance` or `robot-dance` (the arms snapping between stiff robot poses, funniest on Bit and Byte) with `feeling` `happy`, from that animation until a later step gives another move; a dance is for a funny moment, a celebration or the ending, never while a host explains.
- Open a `hologram` from the speaker's hand when the words describe a thing or a step the shows cover, with a 1 to 4 word `text`, and close it with `hologram_off` or the next `hologram`; `hologram_move` to `middle` when both hosts look at it.
- Cut between a `two-shot` for the exchange, a `medium` on the host who holds a hologram, and a `close` for a strong reaction. Frame every animation whose words the hologram explains as a `medium` on its holder: in a `two-shot` a hologram is small, and planets and orbits could not be told apart there. A `close` on one host leaves the other host and their hologram out.

## `jewel_farewell`

- Choose a photo with the face in its upper half and the chest under it: the photo stays in the light only down to the middle of the frame, and a chin below that is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.

## `jewel_necklace`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it, and never gets a locket of another year.
- Each event's `year` is the year the voice says over it; leave it out where the voice says none, and give the locket a `caption` instead. A photo taken in another year than its event is not shown with that event.
- End the scene with `whole`: the viewer sees all events on one chain, and the necklace is what makes this tool. A locket no `show` named opens only then and has no year, so name every event.
- Five or seven events look best: the turning point of the life then hangs in the pendant, so choose the events until it is the middle one. A life of more than nine events is told on two necklaces, with another scene between them.
- Give a `caption` only where it adds a place or a name; it needs its own `caption` event or it never shows. No plate ever stands on a face: a portrait so close that no place is left is refused, so cut such a photo wider round the person.
- An event the voice stays on for more than about 8 seconds is told as two events with two photos.

## `jewel_photo`

- For a person's opening, give one photo of the face or two, and put the name's `caption` on the very word that says the name.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- The words never stand on a face: a portrait so close that the face fills every height is refused, so cut such a photo wider or give it no caption.

## `jewel_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The closed locket carries the lead-in, which says who said the words, when and to whom. Keep it on the screen at most about 6 seconds. Speak the lead-in in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `jewel_roles`

- A sign is one thing of the role, drawn large and simple in gold with a dark edge: a horseshoe for a film about a race horse, a boat, an oil derrick, a telephone. No person, no letters, and nothing that only the film's own poster shows.
- Each sign must be told apart from the others at a glance, so give no two of them the same outline.
- Six signs in 4 seconds is the pace the eye can follow; with eight, give the run 5 seconds.
- Put the best known role last and give it the sign with the most to see, since it fills the frame.

## `lamp_room`

- The scene's first animation needs an event: `wake` on the first word, or `look` when nothing happens yet.
- The room by day shows nothing of the sewing, so the story can keep it back until the night.
- The two views are two scenes, one near the beginning and one near the end: full screen photos stand between them.

## `laptop_xray`

- Every gigabyte comes from a measurement of that machine, one decimal. One part can stand for the model and its context and working memory together ("On the card 2.6 GB"); never invent a split nobody measured, leave the part out.
- The opening: `show` the blocks, `show` `model` (it arrives from outside and its bar carries the card's size, so the file is seen to be too big), `label` each block and the model at the words that name them, then `fill` the parts one by one. The laptop and its screen are on from the first frame, so the scene never starts empty.
- Every word comes in at the word that says it: block names and sizes with `label`, the key of a part with its `fill`. A scene about something else (a trial on the screen) either shows the blocks with parts marked `placed` and no `label`, so no unspoken words stand on the laptop, or sets `start` to `filled`, which draws the laptop open with its labels and parts in place at the first frame, so a trial scene never replays the opening's fill.
- The screen is for what the laptop shows. A trial is a picture, never a card of bullets: kind `haystack` for a needle in a haystack (the lines scroll, the needle is found, the result is said), kind `app` for an app build (a back end and a front end linked, the steps light up as the voice names them), kind `phone_game` for a game build (a phone with a game and its score). `lines` stay for a short list and a number for a speed. Give each stamp the colour of its meaning (`pending` for a result not in yet or a placeholder). Keep a screen with a stamp to 3 lines.
- Every number on the laptop shows the value the voice says, at once: the big number and the sizes in the keys never count up through values between. A screen leaves before the next one comes, and a highlight ends when the next event starts.
- A speed that changes (a spill, the dial) replaces the one big number: give it in `spills[].speed` or in the dial position's `speed`; the screen with the number is shown by itself when it is not up.
- Tall: the file sits on top, the laptop under it, the stack of blocks inside the deck and the dial under that, all inside the area a phone's player leaves free.

## `letter_desk`

- The scene's first animation needs an event: `write` at the first word read from the letter, or `near` for the kept one.
- Say in the description that the letter is drawn, and name the source that holds its words.
- The writing and the kept letter are two scenes, one near the beginning and one near the end: full screen photos stand between them.

## `letter_flight`

- The scene's first animation needs an event: `ice` or `fall` at its word, or `glide` when nothing happens to the aeroplane yet.
- Never two flights one after the other: full screen photos stand between them, and a fall and a leaving are two scenes.
- The empty sea stands for somebody who is gone: use `leave` only at words that say so.

## `lobby_wall`

- Read each photo before you set its crop: `focus_x` and `focus_y` are the place of the photo, in percent, that stays in the frame's middle (a face: its middle), and `zoom` crops tighter round it. The frame is almost square, so a tall photo of a figure needs a zoom of 1.3 to 1.6 on the face, and a wide photo of a crowd a zoom of 3 or more on the one face that matters.
- Use a free photo or a drawing of each role, or its poster or cover; a sign or a title printed in a photo is cut out by the crop, so frame the face and the costume.
- Number the frames 1 to 4 in reading order when the narrator asks the viewer to answer by number, and light them in that order at the words that name them; end with `wide` on the question.
- The sign shows the role and the year so the voice need not say them: write nothing on the screen that the voice says at that moment, and give the scene no title.
- The tool keeps the bottom of the tall frame (row 1500 and below) free of everything but the wall's dark panelling: the burnt subtitles stand there.

## `march_farewell`

- The others raise their signs behind the wall: no sign ever passes before the person's face.
- Give the scene at least 2 seconds after the last sign, so its words can be read.
- Choose a calm portrait a family could put on the funeral card.

## `march_quote`

- The words come only after `open`, and the whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Four signs of two to four words read best; no sign holds a single small word such as `the`.

## `march_rise`

- The signs under the portrait are carried by other people: each is raised at its own word, never before.
- Use this look for a person whose life was about standing up for others, never for a singer who once sang about a street.

## `march_walk`

- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- A place and a year come at least 2 seconds before the next `show`, so they can be read.

## `medal_case`

- Hang a medal only at words of something the person won or reached, and melt them only when a source says they were melted.
- The medals are drawn and no copies of real ones: say so in the video's description.
- Give a sentence of more than about 6 seconds two medals at two words, or tell it on full screen photos.

## `medal_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `memorial_fade`

- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed. `x` and `y` are the box's top left corner, `w` and `h` its width and height, all as shares of the whole photo.
- Choose a photo of the person late in life. The paper covers the frame from about its middle down, and the photo is drawn smaller until the whole head stands above it: a photo with room around the head keeps filling the frame.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person, in a light look. A sentence spoken before `remember` (what the person left, how the last years went) is heard over the photo in colour.

## `memorial_photo`

- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed. `x` and `y` are the box's top left corner, `w` and `h` its width and height, all as shares of the whole photo.
- Choose a photo of the person late in life, facing the camera, with the head and shoulders in it; the portrait is cut around the face.
- Every year on the screen is a year the voice says in this scene: give `born` only when the death line says the year of birth too ("He was born in nineteen forty. He died ... in twenty twenty-six.").
- Use it once in a video, for the death of the video's own person, and never with the brush: it is the scene's only change.

## `mushroom_stone`

- The scene's first animation needs an event: `look` when nothing happens yet.
- Keep the first scene to `stir`, so the lifted stone is still to come, and start the second one `stirred`.
- A viewer knows why it is a mushroom when the person's own link with mushrooms or the ground is told and shown right before.

## `musicbox_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `musicbox_rolls`

- Say in the words what the rolls do for the story before a name comes in, so the viewer knows what the lamps mean.
- Each name needs its own event: a name with no event never appears.

## `musicbox_works`

- The scene's first animation needs an event: let the lid open at the word that names the box.
- Take the works out only where a source tells that somebody took a thing apart.

## `number_line`

- One scene is one picture that the voice builds up: `show` first, then one event per sentence. Everything a later event draws is laid out when the scene loads, so nothing moves when it arrives.
- Which settings for which lesson: adding and taking away, jumps in a row (`from` only on the first); an inequality, an interval with `closed` and a `variable`; ordering, `compare` on two points; fractions, `denominator` 4 and a `split` of 0 to 1 then `take`; decimals, `step` 0.1 and a zoom; a phone, `text_size` large and a bigger `dot_size`; a line the voice reads out, `show_numbers` false.
- Fractions in two ways: `denominator` on the line writes every tick as a fraction; a `split` on a line of whole numbers writes only the new part ticks, the way a unit is cut. For three quarters: data `{"range": [0, 2], "splits": [{"id": "q", "from": 0, "to": 1, "parts": 4}]}`, then `split` ["q"] and `take` ["q", 3].
- A zoom adds a line under the one it opens (3 zooms at most); points, jumps, intervals and splits go on a zoom's line with `on`. A zoom's `from` and `to` lie inside the line it opens; for decimals, zoom 2 to 3, then 2.4 to 2.5, then mark 2.45 on the last line.
- Jumps with arcs nested (+4, then -3 back inside it, then +2) draw each arc one lane higher than the one it contains. Two jumps that only partly overlap must cross (the picture is flat), so they cross at a clear angle with their sizes apart; `clear` between them for a calmer picture.
- A named point where a jump leaves or lands stands beside its dot, on the side the arc does not go to, so its name never sits on the arrow head; a point whose number the line does not write is named with it (`a = -3`).
- In a tall frame the line stands upright and fills the frame; the arcs open to the left, the notes and the comparison arrow stand on the right. A line too crowded to stand upright is drawn across.

## `pc_build`

- Every gigabyte comes from a measurement of that machine (the model server's load lines), one decimal; the context is its own part.
- The tags name the settings the voice names, one tag per block at a time, in the voice's words.

## `pixel_fx`

- Give each effect an id of its own (`count`, `medal`) and play it with `play` in the animation whose words it underlines: the effect starts when the animation starts and runs its own length, so a short animation runs into the next one. Plan one effect per beat; two effects played at once stand on top of each other unless `x` and `y` put them in different places.
- The effects that show words (`countdown`, `level_up`, `combo`, `achievement`) stay on screen after they play, so the words are still there for as long as the narration goes on (a held `level_up` keeps its fireworks bursting round the title, so the card never freezes); a `glitch_wipe` or `crt_off` played later clears them. Set `hold` to false on one that must leave after its own length, as the example's countdown does, or its last word stands on the next effects.
- Where an effect stands is its middle, as a share of the free part of the screen: `x` 0 is the left edge and 1 the right, `y` 0 is the top and 1 the bottom. The toast defaults to the top, the rest to the middle. In a tall video the combo and the toast fill the whole width, so leave their neighbours the rows above or below them.
- `crt_off` and `glitch_wipe` cover the whole screen, the title too. `part` `both` switches off and on again, with the screen black for a moment between: put it between two ideas. `part` `out` switches off and stays dark until the scene ends: use it on the last animation. `part` `in` starts black and switches on: use it on the first animation, with the event at the start. The effects behind the transition go on: play nothing under the dark moment that must be seen.
- Capital letters, digits and ! ? . , : + - / % only, at most 12 characters in the big words and in the small ones: a longer word runs off the pixel screen or out of its toast. Use `night` for a quiet purple, `matrix` and `cyber` for hacker and cyberpunk scenes, `neon` for arcade scenes, `gold` for rewards.

## `place_dive`

- Read each picture's ground width from its source (a satellite service's box, a photo's caption): the zoom is only continuous when the widths are right.
- Order the pictures widest first. A picture's km across, divided by its width in pixels and times 540 (tall) or 960 (wide), is the least width the next picture may show: a 1320 px picture 330 km wide is followed by one at least 135 km wide in a tall frame.
- Give the steps in their order: `country`, `city` when the scene names the nearest city, `map`, one `zoom` per picture, `name`, `photo`; each at the word that names what it shows. The scene's words and the camera then fall together.
- The photo at the end shows the place on the ground; it is a picture of this scene only (constitution rule 28).
- A closing scene that goes back to where the video began gives the same pictures and one `rise` step at its first word: the camera rises from the closest picture to the earth while the closing line is spoken.

## `poker_bet`

- Use the events in the order the story had them, each at most once and at least 1.7 seconds apart; `rival` is needed, every other only when the story holds it.
- Use `win` only when a source says the person won: a settlement whose terms nobody told is no win.
- The chips stand for what was at stake, never for money: put no sum on the screen, and never use the scene for a story about gambling.

## `poker_farewell`

- Choose a photo with the face in its upper two thirds: the plate stands before the lower part, and a photo with a face there is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.

## `poker_photo`

- For a person's opening, give one photo of the face or two, and put the name's `caption` on the very word that says the name.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- The plate stands low before the card: a photo with a face down there is refused. Keep the caption short, since a long one is written smaller.

## `poker_place`

- All four events are needed, in the order `come`, `leave`, `take`, `turn`: the scene tells the whole chance, about 8 seconds at the least.
- Say in the words what the free place led to: the turned card is the outcome.
- Leave the photo at least 2 seconds after `turn`.

## `poker_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The photo alone carries the lead-in, which says who said the words, when and to whom. Keep it at most about 6 seconds, in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `poker_roles`

- A card is one thing or one place of the role, never a person, letters or what only the film's own poster shows: a steamboat for a gambler on the river, a tunnel for a prisoner who digs his way out.
- The page engraves the picture by itself: give it a plain picture with one large thing and strong light and shade. A pale or busy one turns into grey lines.
- Give each card at least 0.9 seconds: five cards take 5 seconds, seven take 7.
- Put the best known role last: it is the King of Spades, and the eye rests on it.

## `popup_farewell`

- Choose a calm photo with the chest under the face: the sign stands before the lowest part of it, and a face that reaches down there is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.

## `popup_life`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it, and never gets a page of another year.
- Choose each event's `scenery` for where the event happened, never for the look alone: a film set in space on `space`, a childhood in the north on `snow`, a theatre on `stage`.
- Cut the person out when the photo's own background says nothing: a figure standing in paper scenery is what makes this tool. Keep the whole photo as a card when its background is the event (a place, a crowd). A person cut off at the waist is right, since the front papers cover the cut.
- Each event's `year` is the year the voice says over it; leave it out where the voice says none, and give the page a `caption` instead. A photo taken in another year than its event is not shown with that event.
- Leave each page at least 2 seconds before the next one falls, and tell an event the voice stays on for more than about 8 seconds as two events with two photos.
- Neither sign nor ribbon ever stands on a face: a portrait so close that the chin reaches the sign is refused, so choose one with the chest under the face.

## `popup_photo`

- For a person's opening, give the photo the first words speak of and one from another occasion that shows the surprise, and put the name's `caption` on the very word that says the name.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- Two photos of the same size of face make the turn strongest: the eye sees one face change.
- The ribbon stands before the card's lowest part: a photo whose face reaches down there is refused, so choose one with the chest under the face.

## `popup_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The tall card carries the lead-in, which says who said the words, when and to whom. Keep it on the screen at most about 6 seconds. Speak the lead-in in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `popup_roles`

- Give each page about 1.5 seconds: under 1 second the page falls before its thing has acted. Four roles take 6 seconds.
- A thing is one object of the role, drawn large and simple in flat colours: a flying saucer, an ocean liner, a police car. No person, no letters, and nothing that only the film's own poster shows.
- Let the act tell the joke or the danger of the role: an ocean liner that rolls over, an airliner that loops.
- Give neighbouring pages different sceneries, so that each fall changes the whole picture.

## `poster_column`

- Give a black and white photo a tint and each photo that follows it another one; keep a colour photo natural. A tint is the look of the print and says nothing about the photo.
- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- Several people of one story go here: give each person's photo a `place` with the name at the word that says it.
- Give a `place` and a `year` only where the voice says them.

## `poster_fold`

- Give a black and white photo a tint and each photo that follows it another one; keep a colour photo natural. A tint is the look of the print and says nothing about the photo.
- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- Two photos of the scene are never of one shoot, and a photo whose face fills the whole frame leaves no place for words: leave its place and year out.
- Give a `place` and a `year` only where the voice says them.

## `poster_print`

- Open the portrait's file and look at it before you write the face box: it is read off the picture, never guessed. The words take the frame from row 1,000 to row 1,500, so choose a portrait whose chin stands above that; one with almost nothing under the chin is refused.
- Choose a portrait with strong light and a coloured background: the print lives from large areas of colour. A face half in deep shadow is hard to know again in one ink.
- Give all three inks, each on its own sentence, so the picture changes with every sentence. `photo` comes last: nobody has seen the portrait's own colours before the name is said.
- Use this tool for the first scene of a singer's video, once.
- Name the kind of music once for the video, and give every scene that takes `genre` the same one.

## `poster_quote`

- The words are printed only after `open`, and the whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Put `open` close before the words: the paper under the photo is empty until they come.
- Only words that say something special go on a poster: a belief, a wish, a turning point. The scene before tells the story they belong to.

## `poster_tear`

- Give a black and white photo a tint and each photo that follows it another one; keep a colour photo natural. A tint is the look of the print and says nothing about the photo.
- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- A tear runs across the photo that leaves, its face too. Never tear off a photo while the voice tells that this person died or grieves: take `poster_column` or `poster_fold` for such a sentence.
- Give a `place` and a `year` only where the voice says them.

## `poster_wall`

- Two songs told well are enough: add two posters of songs or a band the video named before with `hangs`, so the closing view fills the wall with four.
- The photo of a poster is the singer or the band near the song's year. A photo already used in another scene may stand on a `hangs` poster once more.
- The wall shows no award: a sentence that says a prize goes to a scene that shows it. A `foot` says in words what the voice says.
- Keep the time between `paste` and `title` under about 2 seconds, or the poster stands there without its song.

## `pub_counter`

- The scene's first animation needs an event: `look` when nothing happens yet.
- Keep each scene under about 10 seconds before its change comes, since only the slow camera moves until then.
- The two views are two scenes, with full screen photos between them.

## `recital_farewell`

- Choose a calm portrait a family could put on the funeral card.
- Give the scene at least 8 seconds, and put `leave` at least 5 seconds after `remember`, so the name and the years can be read.

## `recital_opening`

- Put `open` at least 2.5 seconds after `name`, or the name is gone before a viewer has read it.
- The room is no real one: never name a real library or school over it.

## `recital_quote`

- The whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Up to about 14 words fit: a longer quotation needs another tool.

## `recital_seats`

- Tell the four steps in at least 12 seconds, one sentence to a step: each camera move takes two to three seconds.
- Never say what somebody was called or how they looked over this scene when no source holds it: the picture shows seats, no people.

## `record_crate`

- Give every work its own `pull`, on the word of the voice that names it, and only works the voice names.
- The year printed on a sleeve is the year the work came out, from the research note.
- Name the kind of music once for the video, the same one every singer tool takes.

## `request_response`

- With `parties` (two to five) and `messages` the scene is a sequence chart: the parties stand in a row from left to right, each with a dashed line down, and each message is a row under the one before, in the order of the list. A message goes from its `from` party to its `to` party, and its `response`, when it has one, gets a row of its own and comes back.
- Give each party a short name of at most 16 characters and a `label` that is what the viewer calls it; pick the `icon` that fits (a phone, a database, a cloud). Send the messages in the list's order: the first `send` is the first message in the list.
- A message that needs no answer leaves out `response`; `reply` on it is refused. A message that is no web request leaves out `method`: its `path` holds its words. Five parties leave each card only a part of the frame's width: keep the words (`method` and `path`) short, and the `body` small, since a card shows its body on one line.

## `role_run`

- Draw every picture in the frame's own shape (tall, 9:16, for a tall video) and cut off any margin the image model left round it: each picture fills the whole frame, so a margin shows as a border.
- Give the pictures one look (the same few colours, the same kind of shapes), so the run reads as one set; each shows one role by the sign a viewer knows it by, with every person seen from behind.
- Six pictures in 4 seconds is the pace the eye can follow; with eight, give the run 5 seconds.
- Put the best known role last: the run rests on it, and the scene after it opens on the person's photo.

## `scene_3d`

- A `scene_3d` scene is staged like a small film set. Stand people where the place's description says they stand (on a street's pavement, never on its road unless they cross it), at least 2 m apart so their names stay clear of each other.
- Give each animation the move its words name: `walk`, `run` or a car's `drive` with `to`, the rest in place, `toward` to turn someone to whom they react. Give each animation a shot of whom its words name: `close` for one person's small gesture, `medium` for two people, `wide` when cars or a crowd move.

## `score_screen`

- Choose the look with `skin`. `arcade` (the default) is a score board of thick black-edged boxes with segmented bars and a green typed line: for a speed test, a duel or a game. `rpg_menu` is the menu of an old role-playing game: framed blue windows, status bars in the player's colour (lime and cyan), a typed line in a dialogue box with a blinking arrow, and the row you `highlight` gets a yellow ring and a pointing hand: for a quest, a party or character comparison, or a retro-game video where a score board does not fit. The words are the same in both; only the drawing changes.
- Use `show` once, with every player, row and the banner as targets, in the animation that says the result; then `highlight` one row in each later animation that talks about it (in the menu skin the hand moves to that row, the way a player moves the cursor down a menu). Keep the row labels short (24 characters) and the values short (14 characters): the box shrinks the words of the whole screen until the longest fits, so one long label makes every word small.
- Two to four players, up to five rows. Give every row one value for each player, in the players' order. Three or four players share the width, so their names wrap onto two lines and the values stay short (7 letters like `14 / 14` fit, 14 letters do not): in a wide video all of it reads well, in a tall video three players read well and four are tight (the words are about two thirds of the usual size). The BEST tag becomes a small flag over the cell's top edge.
- The score screen takes the whole drawing area, in a wide and in a tall video. Do not put it beside a picture; it is the scene's one picture, for the end of a comparison.

## `screen_recording`

- A recording of a game or an app is always this tool, full screen (`layout` left out): it fills the whole video edge to edge, with no frame, cabinet, phone or browser window round it and no second film beside it. Words, a circle or an arrow may lie over it. In a wide video the scene's title lies over it on a soft dark band; in a Short nothing lies on the film but the maker's own words, circles and arrows: the title has a solid strip above it and the burnt captions a solid strip under it.
- A recording is shown whole, never cut, in a wide video and in a Short alike, and never under the title or the captions. A Short reserves a solid strip at the top for the title (as tall as the title is, about 330 px from the top; none when the scene has no `title` event) and a solid strip at the bottom from row 1674, where the burnt captions start (none when the video burns no captions); a wide video that burns captions has the bottom strip too. The recording is fitted into the band between the strips: when its shape differs from the band's by more than 5% it stands in the middle at the band's full height (or full width), with a blurred, darkened copy of the same film playing in sync in the room beside it (a recording within 5% of the band's shape covers it edge to edge). A phone film (390 x 844) in a Short stands about 620 px wide and 1340 px high. So a phone film's own top bar and bottom controls, or a 16:10 desktop recording's top and bottom rows, stay on the screen and in view, and a mark, a zoom, a clip that comes in with `next` and the words all lie on the whole recording, inside the band. `crop` (the part to keep, as shares) chooses which part of the film is shown, and that part is shown whole in the same way. The scene check reports a recording shown cut by more than 5% (`FILM_CUT`), and a recording with no `crop` whose shape would fill less than half of the video's area (`FILM_TOO_SMALL`: a 1280 x 800 desktop film in a 1080 x 1920 Short fills 35%, a phone film in a Short 82% and a 16:10 film in a 16:9 video 90%; the strips are not counted against the film), since its words are then too small to read on a phone. A wide video shows the desktop recording and a Short the phone recording. The other screen's recording is shown only to show a fault seen on it: set `crop` to the app (or the part the words are about) so it fills the video and is shown large, and play it whole only when a zoom would cut the fault away.
- A mark gives its place as shares (`x`, `y`, `width`, `height`), or names it in words with `find` ("the Save button", "the score at the top") and leaves the four numbers out: the program then points at that place on the recording's picture at `clip_start` (the first picture when it is left out) and fills the numbers in, a small box round the place. `find` needs a model server for pointing; the scene is refused when none is set or it finds nothing, so a place that is not on that picture needs its numbers.
- Every component comes in at the word that names it, the scene's title and the words over the recording too: a `title` event brings the title in at its word (without one the full-screen scene has no title; in a Short the title then stays in its strip to the scene's end), and each of `texts` is off until a `text` event names it, with its `effect` (`pop`, `slide` or `type`). Words are short, on a dark plate, and `place` keeps two of them apart.
- A montage is one scene with `clips`: `src` is the first recording and each clip follows it, full screen too (with `layout` framed, each clip stands in a frame at its own shape, like the first recording). A `next` event at the word that names it brings the next clip in over the one showing, and it plays from its `clip_start` on: in a wide video it slides in from the clip's `from` side; in a Short it stays in the film's place and the picture dips through black while it is put in (the clip's `from` is not used), so the old film and the new one are never in view together and nothing crosses the screen. `point`, `zoom` and the marks belong to the first recording: use them before the first `next`.
- A recording of a game is played with its own sound: set `film_sound` to true on the scene's content and give the scene few words. While the scene lasts the project's background music fades out (half a second before the scene) and comes back after it, the recording's own sound plays, levelled to sit a little under the voice and ducking under it, and the voice stays on top. The sound follows the picture: it starts at `clip_start`, plays at `speed` (pitch kept), stops while a `pause` holds the recording, jumps with a `play`'s `jump_to`, and a clip that comes in with `next` brings its own sound in place of the one before it. `film_sound_level_db` makes it quieter (below 0) or louder (above 0) than the usual level, never past the voice's own peak. A recording with no sound track leaves the music on. Leave `film_sound` out for every other scene.
- An interview, a talk or a film clip (never a game or an app) plays on a TV with `layout` tv: the TV stands in a dark room lit by its own screen, the clip whole on its screen. At the first `play` the TV's volume bar shows on the screen and fills, and the clip's sound rises from silent to full with it over 1.5 seconds; over the scene's last 1.5 seconds the bar empties and the sound goes down to silent with it, so the next scene comes after the TV was turned down and never cuts the clip off. Give the clip `film_sound` true, start it at the start of a sentence, let it play on about 3 seconds past the last words you want so the turning down falls after them and the person is never cut off, and let the scene's wordless animations last as long as the clip plays. When the clip's sound comes from a line's `recording:` cut instead and that line ends the scene, the program plays the person on for 2 seconds past the cut while the sound fades to silent, and the clip's picture plays on with it.
- The camera follows the words in a wide video: in a Short a zoom leaves the whole film as it is and the circle or the arrow on the place does the pointing. `zoom` onto the place the words name, `zoom` onto the next place as the words move on, `zoom` with no target when the words need the whole picture. The scene's last 2 seconds hold the whole recording still; when the last event left the view zoomed in, the scene zooms back out by itself before them.

## `sea_dawn`

- Keep a night short: a photo in moonlight gets its `dawn`, or gives way to a photo in daylight, within about 8 seconds.
- Mark a photo `night` only where the words speak of a night or of work before the morning, never to make a sad part darker.
- One photo to a sentence, or two to a long one.

## `sea_farewell`

- The wave has one meaning here, the life that is gone and what stays: use it once in a video, and use no other wave near it.
- Put `wave` at least 5.5 seconds after `remember`, so the name and the years can be read, and end the scene at least 5 seconds after it, so the wet sand is seen.
- Choose a calm portrait a family could put on the funeral card.

## `sea_prints`

- One print to a song or a moment; a print that lies longer than about 8 seconds needs its title or its smaller line in between.
- Put a `title` at least 1.5 seconds after its `show`, so the camera rests before the letters come.
- A song that holds a gold record is shown as a photo here, never as an award: tell the award in another look's tool.

## `sea_sand`

- The words come only after `open`, and the whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Put `open` close before the words: the sand under the photo is empty until they come.
- Words of up to about 70 characters stand large, longer ones grow small.
- Only words that say something special go into the sand: a belief, a wish, a turning point. The scene before tells the story they belong to.

## `sea_shore`

- Choose portraits whose chin stands above the middle of the photo: the sand begins a little under the frame's middle and never covers a face.
- One portrait to a sentence. One song and one name stand in the sand, whichever portrait they belong to.
- The wave comes by itself, once, and has gone before the first word: add no other wave in the scenes after it but the farewell's.

## `sea_steps`

- One photo to a sentence, or two to a long one: a photo that lies longer than about 8 seconds needs another after it.
- The walk to the next photo takes about two seconds: put `show` at least 3 seconds after the one before it, and a `place` or a `year` at least 2 seconds after its `show`.
- Give a `place` and a `year` only where the voice says them.

## `set_take`

- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed. The board needs at least 330 px of the frame under the chin, so choose a photo with the head in its upper half; a photo with less room is drawn closer until the chin is free, and one with almost nothing under the chin is refused.
- A row never shows before its own word: give every row its `write` on the word of the voice it holds, and give `slate` no earlier than the sentence of the first row.
- When the photo itself is the picture of the first sentence (the person as the role the voice names), let it stand whole through that sentence: put `slate` on the second sentence and give the board the rows of the second and third.
- Two or three rows at most, the name last and `big`. The burned-in subtitles show every spoken word, so keep a row to the few words that name the thing.
- Use it once in a video, for the opening on the person's photo; it has no zoom of its own beyond a slow push in.

## `sheet_farewell`

- Choose a calm portrait a family could put on the funeral card.
- Leave `out` and `in` away when the person never changed the song; the line then stands as it is.
- Give the scene at least 2 seconds after the last word, so it can be read.

## `sheet_quote`

- The whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Four lines read best; no line holds a single small word such as `the`.

## `sheet_secret`

- The hidden writing is the meaning of this look: use it only for a person whose story holds something hidden in the music, and at most twice in a video.
- Give the scene at least 2 seconds after the last hidden line, so it can be read.
- The notes are a waltz made for the program, nobody's song.

## `sketch_strip`

- Draw the sketches before the scene, one per best known role or scene, in one style. Write each prompt as a generic scene with every person seen from the back: "seen from behind, an older bald man in a plain dark uniform of an invented design on the command deck of an invented starship", never the person's name, a character's, a film's or a logo.
- Look at every sketch before you use it: a sketch with letters, a logo or a face is drawn again.
- Stop the strip on the sketch of the role the person is best known for.

## `sound_bars`

- Give two or three portraits of different ages or clothes, one to a sentence, so the picture changes with every sentence; the name stands on the last one.
- The columns beside the face move at most 64 pixels, slowly, with the voice: that is all the movement they have. Choose a portrait with nothing important at its upper edge, where the coloured page shows above a lowered column.
- Choose portraits with the chin above the middle of the frame and room under it: the words stand there, never on a face.
- Leave a colour photo in daylight natural. Give a black and white or dark one a tint, and two neighbouring photos different ones.

## `sound_quote`

- The words come only after `open`, and the whole quotation stands at least about 2.5 seconds before the scene ends: give the last animation a `hold` when the words are short.
- Put `open` close before the words: the page under the photo is empty until they come.
- The letters are wide: words of up to about 90 characters stand large, longer ones grow small.
- Only words that say something special go on the page: a belief, a wish, a turning point. The scene before tells the story they belong to.

## `sound_rings`

- Give a black and white photo, or a dark one from a stage, a tint, and each photo that follows it another one; keep a colour photo in daylight natural. A tint is the look of the picture and says nothing about the photo.
- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- Give a `place` and a `year` only where the voice says them.

## `sound_string`

- Give a black and white photo, or a dark one from a stage, a tint, and each photo that follows it another one; keep a colour photo in daylight natural. A tint is the look of the picture and says nothing about the photo.
- One photo to a sentence, or two to a long one: a photo that stays longer than about 8 seconds needs another after it.
- The string is fast and bright. Never bring a photo in with it while the voice tells that somebody died or grieves: take `sound_rings` for such a sentence.
- Give a `place` and a `year` only where the voice says them.

## `sound_wave`

- Take a photo of the singer or the band near the song's year, the face in its middle: the photo is highest there and its outer columns end earlier.
- Keep the time between `show` and `title` under about 2 seconds, or the photo stands there without its song.
- Two songs told well are enough. Show the next one only after the words about the first have ended.
- The page shows no award: a sentence that says a prize goes to a scene that shows it.

## `spotlight_photo`

- Open the photo's file and look at it before you write a box: every box is read off the picture, never guessed. `x` and `y` are the box's top left corner, `w` and `h` its width and height, all as shares of the whole photo.
- Put `light_up` on the scene's first animation when the photo is new to the video; leave it out when the scene follows straight on from one that showed the same person.
- Put a `focus` only at words that name a part of the photo, and copy them into its `named_by`: a rock under a person's name is a needless move. A sentence that names nothing on the photo gets another photo, or stays on the photo's own very slow push. A scene of one sentence needs only `light_up`.
- Box the whole face, from hairline to chin, never the eyes or the mouth alone: nobody looks at a mouth while a life is told. On a close portrait give each sentence one change of light: `light_up`, then `focus` on the face so the rest goes dark, then `wide` so it is light again.
- A card never repeats a word the voice says at that moment (the subtitles already show it), and never stands on a face.
- This tool draws nothing on the photo: it is the choice when a video must not use the brush more (the brush takes at most ten percent of a video's time).
- To show a place's photo as if it were filmed, set `light` to `none`, leave out `light_up`, and give a sentence that names a part of the photo a `focus` on it with `seconds` 2.5 to 3, so the camera glides there at an even pace. A sentence that names no part gets no `focus`: the photo's own very slow push-in keeps it moving.

## `stage_3d`

- Let something happen at least every 6 seconds: a turn, a cut, a closer look or a name, each at the word that asks for it.
- Go close to the part the voice names, and go back to the whole only when the words speak of the whole again.
- Look at the first picture without words: when somebody cannot say what the thing is, find a better model, turn it, or show its photo first.
- Give each layer of a cut thing a colour of its own, and name at most three of them.

## `stage_bar`

- Open the portrait's file and look at it before you write the face box: it is read off the picture, never guessed. The bar takes the frame from 380 px above the safe bottom, so choose a portrait whose chin stands above that; a photo with the chin lower is drawn closer until the chin is free, and one with almost nothing under the chin is refused.
- The window is a small picture on the portrait: the owner allowed it for this one opening only. Use this tool for the first scene of a singer's video, once, and never put another picture on a photo elsewhere.
- The stage photos are of the singer performing, never the portrait and never one used again later in the video. Aim each one's camera so it ends on the face or the hands.
- Nothing in the window plays: a still stage photo with a moving camera promises no sound, as the singer's own recordings are never played.
- Name the kind of music once for the video, and give every scene that takes `genre` the same one.

## `thread_cloth`

- The thread means the same in the whole video: whole and tied is help, love or success; torn is what failed or ended. It shows only what the sentence says at that moment, never a decoration.
- One thing on a photo, or two when the sentence names two; none on a photo that says enough alone. A photo that stays longer than about 6 seconds needs something sewn or another photo.
- Read every place on the photo as it fills the tall frame. Words and figures never lie over a face: the page refuses it. The free part of a portrait is under the chin, between 0.6 and 0.78 of the height.
- Put `stitched` letters where the photo is evenly dark or evenly light, never half on each.
- Give a `tear` its `sew` a second or more before its `tear`, so the viewer sees the thread hold first.
- Let the thread run from photo to photo (`lead`) where one sentence leads to the next, not on every photo.

## `thread_quote`

- Choose a photo with the head in its upper half: the words need the linen under the chin. A quotation that does not fit there is refused by name: cut it to its strongest sentence, marked with "...".
- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- `torn_word` and `held_word` show the quotation's own opposition (failure against success, alone against together). Give one or both only when the words hold it, never to decorate.
- Never write where or when the words were said here: the next scene says it, at the sentence that names it.
- Use it for the opening, and once more at the end with `still` true: the same `src`, `words`, `torn_word` and `held_word`, one animation with `words` "", `seconds` 5 (7 for 80 characters or more) and `sew` at 0.

## `tour_photos`

- One photo to an event, in time order; the year on the pass is the year the voice says over the photo, so a photo of another year is shown only when it shows the person or the place of that sentence.
- Give every stop its own `stop` event, the first one on the scene's first word, so its pass drops in too.
- The pass stays about three seconds and never past its stop's end: leave each stop at least three seconds before the next `stop`.
- Aim each stop's camera along the photo's own subject (down a building, across a stage), ending on the face when there is one; never move the camera off the person.
- Name the kind of music once for the video, the same one every singer tool takes.

## `train_farewell`

- Choose a photo with the face in its upper half and the chest under it: the photo stays in the light only down to the middle of the frame, and a chin below that is refused.
- Every year on the screen is a year the voice says: give `born` only when the video has said the year of birth.
- Start the scene with a few words that lead to the death, so the tunnel is seen under them and `remember` stands about three seconds in.
- Use it once in a video, for the death of the video's own person. Give each sentence after the death its own photo in `photos`; with none, keep at most one short sentence after the death.
- Give a photo of anybody else its `name`: under the name of the one who died, a viewer takes the friend for that person.

## `train_life`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it.
- Each event's `year` is the year the voice says over it; leave it out where the voice says none, and give the station a `caption` instead. A photo taken in another year than its event is not shown with that event.
- No sign ever hangs over a face: a portrait so close that no height is free is refused, so cut such a photo wider round the person.
- An event the voice stays on for more than about 8 seconds is told as two events with two photos.

## `train_photo`

- For a person's opening, give one photo of the face or two, and put the name's `caption` on the very word that says the name.
- The raindrops belong to the scene's first photo only, so use the tool once in a video for the opening and `train_life` for the events.
- A photo the voice stays on for more than about 8 seconds needs a second photo with its own `show`.
- The sign never hangs over a face: a portrait so close that the face fills every height is refused, so cut such a photo wider or give it no caption.

## `train_quote`

- Give the exact words of the source, at most about 25 words: the letters grow smaller with a longer quote, and one that does not fit is refused.
- The photo alone carries the lead-in, which says who said the words, when and to whom. Keep it alone on the screen at most about 6 seconds. Speak the lead-in in the same animation as the quote, with `show` at the lead-in's last words: a scene's first animation with no event is refused.
- A chin that would lie under the ticket is refused: choose a photo with the chest under the face.
- Leave the words at least 1.5 seconds on the screen after the voice has ended: this frame is also the video's thumbnail.

## `train_roles`

- A thing is one real object of the role, solid, with material and shadow, never a flat sign: scales for a judge, a wheelchair, a dagger, a candle. No person, no letters, and nothing that only the film's own poster shows.
- Draw a thing with `scripts/night-train/piece.py`, which lights it as the carriage is lit; a new thing gets a function of its own in `role_things.py`.
- Each thing must be told apart from the others at a glance, so give no two of them the same outline.
- Put the best known role last: its window is the one the viewer looks at longest. With eight windows, give the run 5 seconds.

## `transcript_quote`

- Open the photo's file and look at it before you write the face box: it is read off the picture, never guessed. Choose a photo with the head in its upper half, so the card has room under the chin.
- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it; a quotation that does not fit under the chin at the least size is refused by name: cut it to its strongest sentence, marked with "...".
- Give `mark` on the quote's first word.
- Never write where or when the words were said on this card: the next scene says it, at the sentence that names it.
- Use it for the opening, and once more at the end with `still` true: the same words and the same photo as the opening on a card that stands whole from the first moment, with no voice, no rise, no word by word and no push in, for about 5 seconds, which a card of 80 characters or more needs to be read again at all (one animation with `words` "", `seconds` 5 and `mark` at 0). The build refuses any other later scene that shows or says the same words again: the narrator says why the person said them in the scene before.

## `transform_plane`

- One idea per animation, one event per sentence of the voice, in the order the voice says it. The eigenvector lesson is six animations: show the fan (many arrows of one length), apply the matrix (nearly every arrow turns off its line), eigen (two lines light up and the arrows on them have not turned), eigenvalues (×3 and ×0.5 stand at their tips), equation (A v = λ v), equation numbers (A v1 = 3 v1 and A v2 = 0.5 v2). A step takes at most 3.2 seconds, so give an animation 4 seconds or more.
- Choose the matrix by the lesson, and give its numbers to a `matrix` action as one flat list, row by row: the matrix with rows 1.75, 1.25 and 1.25, 1.75 is the targets [1.75, 1.25, 1.25, 1.75], never a list inside a list. That symmetric matrix has two real eigenvectors at right angles with the eigenvalues 3 and 0.5, the cleanest first example. The matrix with rows 1, 2 and 2, -2 (targets [1, 2, 2, -2]) has a negative eigenvalue (×-3), so one arrow flips to the other side of the origin. A rotation has no real eigenvector and the picture says so. A projection has det 0 and a flat picture. A shear with rows 1, 1 and 0, 1 (targets [1, 1, 0, 1]) has only one eigenvector line.
- Move first, light after, or light before: `eigen` after the step shows the lines for the matrix standing; `eigen` with [next] before a step lights the lines while the grid moves, and the arrow on each line is then seen to stretch, squeeze or flip along its line. A new step or an undo fades the lines.
- The determinant lesson: show a unit square (a polygon shape, preset square), apply a stretch or a matrix, then `determinant`: the shaded square's area is the determinant. A squeeze of y by 0.5 after a stretch of x by 2 gives det 1; a flip gives -1 and shades red; a projection gives 0 and the square is flat. Say in the voice that the area is the determinant.
- Composition and inverse: every step takes a letter (A, then B), and from the second step the panel writes B·A, the later step first. `undo` runs the last step backwards and writes its inverse with a small -1; `undo` with [all] returns to the unmoved grid. A step with determinant 0 (a projection) has no inverse, so an undo of it is refused by name: do not plan one.
- Shapes: the letter F (preset f) shows a flip or a turn because it has no mirror symmetry; a square shows a shear and the determinant; a circle becomes an ellipse under any matrix; a single arrow (kind vector) shows where one vector goes; a fan of 15 arrows is the 'many arrows' of the eigenvector lesson (an odd count keeps a 90 degree turn from mapping the fan onto itself). At most 8 shapes; a shape shows only after a `show` action names it, or when `shown` is true.
- Settings by lesson: the eigenvector lesson uses a quiet grey grid (`grid_colour` muted) and `show_faint_grid` false so the lit lines stand out; a first look at a matrix keeps the faint grid so the viewer sees how far each line moved; a lesson for a phone sets `text_size` large and a thicker `line_width`; `matrix_position` none lets the plane fill the picture when the voice never mentions the numbers; `decimals` 0 for whole-number matrices; `start_matrix` continues a lesson from the matrix an earlier scene ended with.
- Space (`dimension` 3d): a 3 x 3 matrix, a `cube` and a `sphere`, a camera that turns slowly by itself and glides with `camera`; the cube's volume after the matrix is the determinant. Plane actions that need an axis take x, y or z. Eigenvectors are not drawn in space: the eigen actions are refused there by name. The floor is a small patch of grid, the three edges behind the cube are faint.
- The picture is one square plane in units, so the unit square stays square and a shear or a stretch reads true; the picture clips the infinite grid. In the tall frame the plane stands on top and the matrix panel below it. Names, numbers and the panel text are placed by the page and keep their place while the grid moves: write only the words, never a position.

## `verse_book`

- Take lines that a source connects with the person, and name their writer in the video's description.
- A scene that comes back to the same words later leaves `rise` out: they still hang there.

## `verse_desk`

- Only words that are said in the story rise: a scene of silence ends with its words on the paper.
- Show the lines close with `look` before they rise, so the viewer has read them once.

## `verse_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `video_shelf`

- A scene that asks the viewer to choose a role ("which of these would you watch first") tips each box once, left to right, about one box every 3 to 4 seconds; the camera follows by itself.
- The box's title is printed on its cover when it comes close, so tip a box at a moment the voice does not say that title.
- Use a photo of the role as free of rights (a stage still, a press photo), or its poster or cover, and give each box the year of that role only when the photo shows that role.

## `wardrobe_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`.

## `wardrobe_rail`

- Give a sentence of more than about 6 seconds a second event.
- Leave the garments the story ends on alone on the rail: what is gone tells as much as what stays.
- At most two scenes of a video stand at the rail; full screen photos of the person tell what is between.

## `workshop_motorcycle`

- One scene holds the crash or the rebuilding, never both.
- Put `crush` only on words that say a helmet was run over.
- Give a sentence of more than about 6 seconds a second event, or tell it on full screen photos.

## `workshop_quote`

- Write in `words` exactly the quotation the voice says in this scene, and nothing the narrator says around it.
- At the end of the video use the same photo and the same words with `still`, and `anew` when the video has built the motorcycle again.

## `year_ruler`

- One photo to an event, in time order, and every event of the scene's words gets its own `show` on its first word; an event with no photo of its time is spoken over the photo before it, and never gets a frame of another year.
- Each frame's `year` is the year the voice says over it. A photo taken in another year than its event is not shown with that event.
- Give a `caption` only where it adds a place or a name; it needs its own `caption` event or it never shows. The tab never stands on a face: it moves up under the band by itself, and a portrait so close that both places lie on the face is refused, so cut such a photo wider or give it no caption.
- Cut a wide photo tall around its subject before you give it: each photo fills the frame under the band, so a wide one would lose its sides.
- The band is low on purpose and takes its colour from the photo; never ask for a white band.
- A photo the voice stays on for more than about 6 seconds changes once more by a second photo of the same event (a frame of the same year with its own `show`), or by a `focus` when the words name a part of it. When the words name no part and there is no second photo, the photo rests. A small photo has no room for a `focus`.
