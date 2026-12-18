# Style: who is actor

Fits: a short biography of one actor ("Who is XXX?"), told by a narrator over photos, as a YouTube Short. A
politician has `who-is-politician`. Not for a news event (`news`) or a lesson (`teaching` styles). **Why:** the
owner: "we make it actor style ... maybe we make a style for actors, another one for politician ... rename the
current one to actors."

Concept: `who-is` (`agent-context/concepts/who-is.md`). Tastes: `film-reel`, the style as it
is written here, on black with the film strip and the reel, and `film-set`, a light look set on a film set in
daylight, with its own tools for five scenes (`agent-context/tastes/who-is-actor/`).

Example and template: `agent-context/styles/examples/who-is-actor/` (`README.md` lists them). The example is the Studio
sample "Who was Patrick Stewart" (`studio/samples/who-is-patrick-stewart-v4/`); read its `project.json` before you plan.
Start a new video of this style as a copy of the folder's `template/` (constitution rule 39). Seven steps take something
from them again, each as its own part below says: the planner, the scriptwriter, the scene plan, the words-against-plan
check, the drawing of the strip's pictures, the scene designer and the scene review. The other steps take nothing from them.

Every video keeps three parts of the template: the opening film strip of the actor's best known roles, then the opening
on a photo of the actor, and the time rail, which shows every important event the research collected, sorted in time.
The honour comes after the time rail. The strip is about 4 seconds long, in silence, and stands before the face, which the concept
asks for in the first second: in this style the face comes right after the strip. The owner, of a video that started on
the photo: "we forgot the intro that we used in the last film, which is a strip of film ... I need to figure out the
problem for future film to come with it and how to create it, because you know you need to generate images." A project of
this style names it (`"videoStyle": "who-is-actor"`, which the template already holds), and the build refuses an
actor's video that does not open on the strip. Every other scene of
the template can be redesigned, enhanced and extended, and the brush is used only where it helps, never by default.
The owner's words: "the time rail, so it should sort all the events ... we collected all the important events for this
actor and we have to sort them and show them in this time rail. Then I think the honor come ... the time rail and the
start image of the actor are the things that must be in the template. Another thing can be redesigned and enhanced and
extended." And: "it doesn't need to always start with a brush ... We don't use brush so much ... but it need of course
start with the person image."

The time rail is the reel. The owner's words: "When you start working on the reel, you don't leave it until the video
is finished." And: "for the time rail, when you enter it you never leave it ... you leave it only when you will never
come back to it ... But you are allowed to zoom in in images you are showing it if you want to."

Follow the concept's rules for every worker first; this style adds only what is its own. Follow the part
written for you (the style has parts for the scene plan, the scene designer and assembly; the concept has the others). Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The video is tall (1080 x 1920) and uses the full length YouTube gives a Short: about 170 seconds, never 180
  seconds or more, since YouTube counts a tall video as a Short only up to three minutes. The template is tall; write
  words enough for about 170 seconds. **Why:** the owner: "There is a limit on YouTube video for the short format.
  So you should use the maximum of it."
- When the person's life is a body of work (films, songs, books, games, buildings), one scene is their work board: a
  wall that fills up one piece at a time in the order they were made, each with its year, while the year line moves
  on. Each piece is a free picture of it (a film's free photo or a free poster, a cover), kept with its source; never
  a poster or a cover under copyright. **Why:** the owner: "this character have contribution in many films ... we
  show ... the poster of the films in one place in animated way, one after the other."
- A recording of the actor's own voice is introduced before it plays (rule 33): "He told the BBC in 2010 how
  he got the part."

## Timeline research

- Collect how known people describe the actor: public figures or people outside public life, political figures,
  religious leaders or groups, and anyone else whose words are on record. For each one write who said it, their words,
  when and where, and its source. Keep only the positive descriptions, and drop every negative or harmful one. The
  owner: "how public character or non-character, political, [religious], or any other people describe the character.
  In the actor style, I would like to prefer the positive description and ignore, drop the non-positive or harmful
  text."

## Research enhancement

- For each description the research kept, search for a picture or a recording of that person saying it, free to use.

## Planner

- Take the template's scene list (the table in the example's README) as a menu, never as the plan. Keep the three
  parts every video keeps: the film strip of his roles as the first scene, the opening on one photo of the actor, and
  the time rail with every event of the note, sorted in time, with the honour after it. Plan the strip's 4 seconds into
  the length, and list six to eight of his roles for it from the note, the best known one last. For every other scene of the template, ask whether the actor's life has events
  behind it: keep the scene when it has, leave it out when it has not, and add the scenes this life needs.
- Take from the example, in its `project.json`, how many words each part speaks, and size the parts of the plan for
  about 170 seconds from that.
- Each event of the time rail needs room for its link, what happened in it and what its role is. When the events do
  not fit the length that way, plan fewer events, the lesser ones left out, and never a thinner sentence for each. An
  actor's side roles, cameos, stage name and roles they turned down are minor; their marriages and divorces are major
  and get their story. The owner, of a draft of twenty events with a marriage in five words: "too many fact with less
  details".
- The number of scenes, their order (except the three parts above) and their first-guess `kind` are never copied from the
  template.

## Scriptwriter

- Take from the example the words of its hook, of one scene of the life and of its closing question, for the tone
  (plain, one fact to a sentence), the length of a sentence, and how the hook comes to the person's name; never a question that asks who.
- Hint, not a rule: the closing question asks for the viewer's favourite film of the actor, named the way people say
  it: "What is your favourite Patrick Stewart film?". The owner: "What is your favorite movie ... for the main
  character? ... the main character is a part of the film so we don't say from it."
- No voice over the intro film strip: it runs about 4 seconds in silence, with no spoken word, no caption and no
  subtitle, and the voice starts with the opening. The actor's work is said after the strip, in the hook and in the
  time rail, each work named with what he did in it (the concept's rule of at least three works). ❌ A line that names
  the strip's roles while it rolls. ✅ A silent strip, then "You know him as Dawson Leery, from Dawson's Creek", and a
  rail sentence that names two more works. The owner, of a Short with a spoken line over the strip: "No speaking in the
  intro film strip. Make the rule."
- A hook names a film, then says more about the actor in a new sentence. ❌ "You know him as Colonel Kilgore of
  Apocalypse Now, who loved the smell of napalm in the morning." ✅ "You know him as Colonel Kilgore of Apocalypse Now.
  Kilgore is the man who loved the smell of napalm in the morning." The owner heard the first as a new sentence starting
  at "Now, who loved".
- A life on the reel is a story, never one fact per picture. ❌ "In nineteen fifty-one he joined the Air Force, for
  four years. He was so shy that he tried a play, just to get over it. In nineteen sixty-two came War Hunt." The owner:
  "it's not natural. It's just a throwing fact without a smooth transition". ✅ Each sentence starts from the one before
  it: how the four years ended, that he was still shy when they did, and that the play led to the first film. Where the
  research holds no link between two facts, search for it; where none is found, leave the lesser fact out. This holds
  for words written straight into a Studio project too: read the script writer's rules before the first sentence.
  ❌ "Another new friend, the director Robert Altman, became his teacher." "Another" says an order, not how the actor
  came to him; say what brought the two together, from the research.
- Who got the actor the part is named. ❌ "Two filmmakers saw him on stage, and put him in War Hunt." The owner: "Who
  are those filmmakers? ... this is important information and you just omitted it." ✅ "The brothers Denis and Terry
  Sanders happened to see him in a community play, and asked him to be in their war film." The names were in the
  actor's own interview.
- A cause leads to its effect in words the viewer hears, and the outcome is told. ❌ "He met Sarah Fisher, and he was
  so stunned that he called his pick-up line the worst ever." The owner: "what is the relation between getting stunned
  and the feeling the pick-up line is bad". ❌ "His opening line came out badly, the worst pick-up line ever, he said
  later. It still worked." The owner: "What?" ✅ "He met Sarah Fisher. He was so stunned by her that he made a mess of
  his first words to her. He later called them the worst pick-up line ever. Even so, the two of them became a
  couple."
- No set phrase stands in for what happened. ❌ "The part cost him, because for eight years he was away from his
  daughters." The owner: "Bad wording". ✅ "His work as Giles kept him far from home. For eight years he was away from
  his daughters for months at a time, so he flew home every few weeks."
- What the family said after the death comes with that occasion. ❌ "His daughters said his work will live on." The
  owner: "Said up on what?" ✅ "When they announced his death, his daughters said that he will live on in his shows and
  in the audiences who love them."
- A death beside another death says one caused the other. ❌ "In December twenty twenty-five Sarah died suddenly, and
  six months later Anthony Head died of pneumonia." The owner: "Where is the cause and effect and relationship?" ✅
  Her death is told where her story is told, with what she was to him, and his death stands on its own.
- The actor's children are all named, with their number. ❌ "Their daughter Emily grew up to be an actress." for a
  man with two. ✅ "They had two daughters, Emily and Daisy, and both grew up to be actresses."
- An advert is shown by its own product or by the other person in it. ❌ A plain cup of coffee for the Gold Blend
  adverts.
- Every sentence answers what and why. ❌ "In nineteen seventy he phoned Altman, and the next day he was in MASH."
  The owner: "Someone called him and the other day he is in MASH. There is no context here. What is MASH? Why he is in
  MASH?" ✅ "He had not seen the director Robert Altman for a couple of years. He was writing something, and phoned
  Altman to hear what he thought of it. Altman was choosing the actors for MASH, a comedy about army surgeons in the
  Korean War. The call reminded him of Skerritt, and the next day Skerritt had a part." The whole story was in the
  actor's own interview, and the research had kept only the call and the part.
- A film says what it is about, and a no says why. ❌ "Years later came Alien, with no director and little money,
  and he passed." The owner: "you didn't say what is alien ... what is about ... why did he pass? ... why the alien
  didn't have money or director." ✅ Say first that it is a film about a space crew hunted by a creature, then that the
  script looked like a cheap film to him, with no director yet, and what changed that.
- A dinner or a meeting says how the actor came to be there and what came of it. ❌ "Away from the cameras, in
  Seattle, he had dinner with twelve soldiers still troubled by war." The owner: "where is the context of that?" ✅
  "He also ran a film school, which taught people to write stories. At a dinner he then met soldiers back from Iraq,
  so hurt that they could hardly say hello, and he wondered whether writing could help them." The dinner was not in
  Seattle: that was the school.
- An offer is accepted or rejected. ❌ "... the money grew, and Skerritt said yes." The owner: "it's not marriage to
  say yes or no." ✅ "... the money grew, and Skerritt accepted."
- The actor's own clip says something worth hearing, and keeps its short introduction (what it is about, then the
  clip), which the owner called very good. ❌ A story of being invited to dinner by six women, "as long as I kept my
  mouth shut". ✅ What he told the room about every person: an experience that is theirs alone, and that has value.
- A role is named with what it is. ❌ "He made him Viper, in Top Gun." ✅ "He made him Viper in Top Gun, the commander
  who runs the school for the navy's best pilots." ❌ "An actor broke his leg, and he took his part, a motorcycle cop,
  in Harold and Maude." The owner: "give more detail ... when you say someone take a role, you need to describe a ...
  role a bit. What is this role about?" Say what the film is about, what the cop does in it, and how the other actor
  was hurt, or leave the story out.
- No comparison in the narrator's voice. ❌ "So he followed the director like a puppy." The owner: "if it's not someone
  said that, you never use it yourself". ✅ "He later said he followed the director like a puppy", only when the
  research shows he said it.
- Keep the personal stories: the few beers with friends before an actor joined the air force is what the owner liked
  ("There is more personal information which I like, like the beer stuff"). Tell each one linked and whole.
- Never take a fact, a name, a year or a sentence from the example. The template's placeholder sentence of a scene
  says only what that scene must tell: replace it with sentences from the research note.
- Tell how a known person described the actor, from the research note, positive words only: say who said it and
  when, in the narrator's words ("When he won the award, the director called him ..."). Put it on a quote card only
  when the words hold a moment a viewer remembers (constitution rule 43); a bare "he is great" stays in the narrator's
  sentence. Never a negative or harmful description.

## Fact critic

- Refuse as `major` a negative or harmful description of the actor by anyone, and a script that leaves out the
  positive descriptions the research note holds.

## Scene plan

- For each scene you plan, look at the example's scene of the same role (the hook, who he is, a reel of the early
  years, the break, the actor's own voice on a TV, the honours, the closing, the death): its tool, what it holds, and
  when something changes in it. It shows a level of design to reach and tools that worked. It never sets the tool: choose
  by the sentence's words and the pictures you have, and take the example's tool only when your sentences call for it.
- When the actor died, the death is the last event of the time line: the `memorial_photo` scene comes after every
  other dated event, and nothing told after it is dated later. Only the closing question follows it, in its own scene
  (the concept's part 8): a pause on the actor's last good photo, such as Patrick Stewart in 2023 in a blue chair at his
  memoir evening, painted in by the brush, then "What is your favourite Patrick Stewart film?". The owner: "Make
  sure the dying scene is last in time line as i said before".
- The template's grey placeholder cards show only what a scene holds. Never keep a template scene's tool, layout or
  marks because the template has them. **Why:** the owner: "using the template some kind disables your ability to
  design. So I don't want that."
- The actor's world is film: the life is a reel of film, drawn by the `film_reel` tool, his photos as whole frames
  of a strip that rolls under a projector's light, each with its year, and a theatre sign of bulbs for a new name or
  an honour. The subtitles are burned in, so a sign never shows the words the voice says at that moment (the owner:
  "This double text annoys"): it lights up before the voice names the thing, or it shows what the voice leaves out
  (the year, the place), and it never stands over the scene as a title. A sign belongs to the one photo it drops in
  over, so give it at that photo's event (the knighthood): it leaves as the next photo rolls in, and its board is as
  tall as its words. The owner, of a name sign over a later photo: "This sir xxx stuck on next image", and of its
  board: "It has 2 lines spacing, but it have only one line". In the tall frame the reel takes portrait or
  near-square photos only: each frame is filled by its photo, so a landscape photo loses most of its sides there,
  and a landscape photo goes to a `spotlight_photo` (which fills the frame) or is left out. No tool pads a photo with a
  copy of itself (constitution rule 4). **Why:** a scene of four
  landscape photos in the reel was sent back six times for photos filling a third of the screen.
  Each photo's year stands at the top of its picture, never lower over it. The owner: "The year should be to image
  top now its bad".
  In the tall frame the reel's strip, its holes, the years and the sign stand inside the 120 px a phone cuts off each
  side, so the film frame is narrower than the screen and a square photo's frame a little shorter than it; keep them
  there. The owner, of the Sam Neill Short on TikTok: "this film strap, left and right in the timeline event, they are
  hardly seen."
- Most photos of the video show the person; a street, a building or a thing comes only beside photos of him, never in
  place of them. The owner: "A video that has all only generic photos or images is not accepted. I mean most of the
  video are photos of street and building."
- Fetch photos of him from different years and occasions before the reel is planned: one talk, one premiere or one red
  carpet counts as one picture, however many shots it has (constitution rule 28). The sentences a photo of him cannot
  carry get the place, the thing or the person they name, searched for on the internet. The owner, of a video with one
  talk's photos in scene after scene: "For me that is one photo because it's the same closes, the same background".
- To find the picture of a sentence, look at its words. The owner: "look at the text at this moment. What is the
  speaker says? Maybe the text already mention things that can be shown. Some other character, some things." The step
  "Words against plan" checks every sentence for it.
- The video holds an interview video, a known film scene or audio from an interview of the person (free to use, with
  its credit). The owner: "There are no interviews videos or some known filems scenes or audios from some interviews.
  Videos should have been rejected."
  Such a clip plays on a TV (`screen_recording` with `layout` tv), its sound in step with its picture, cut at the
  start and end of a sentence. The owner, on a clip in a small frame that started silent and ended in a hard cut: "the
  design of this scene is not good and the cut off of the scene doesn't look good also. It started silent for two
  seconds, but the video was playing, and it was a hard cut off also." Then: "Maybe you design a special scene for
  videos that we embed, make it look as if it's a cinema or the TV playing some video." "When you start the
  recording, you show that you are turning the volume up, and the volume of the video should at the same time be from
  low to high." "When you're leaving the scene of the playing video, if you are putting the video inside the TV, you
  show that you are turning the volume down and then switching to the next scene." A clip that stands paused on the TV
  while the narrator introduces it starts with its play button pressed, not with the volume going up (the tool does
  this when the first `play` comes after the scene's start). The owner: "it was paused and then the volume turned up but
  we didn't unpause it ... we just need to unpause it and press play button." The paused picture stands for one sentence
  at most. When the narrator leads in with two, the TV stands on a picture of another free film for the first one, a
  moment that shows what that sentence names, and changes to the clip with `next` and `pause` at the second. When the clip's words end the scene, the
  program lets the person speak on past the cut at full sound for 1.5 seconds, then fades him out over 1.5 seconds, so
  the scene never stops on a hard cut and he is clearly heard going on; the words chosen still end at the end of a
  sentence. The owner: "it was hard cut off so let him speak this video let's just play a bit and reduce it. Give it
  one or two seconds", then, of a fade that started at once: "The embedded video has a hard cut I said let it speak a
  little bit even if what it say is out of the context ... fade it out by reduce the sound".
- The opening scene shows one photo of the person, tall enough to fill the screen, never the same photo twice at two
  sizes (a small sharp copy over a big one). The owner: "I'm not sure why the introduction scene should have the same
  picture in two sizes inside each other. Redesign it please." A landscape photo in a `motion` scene as both the
  scenery and an object makes exactly that; use a portrait photo in a `spotlight_photo` that lights up out of the dark.
- The opening photo of Robert Duvall was a flash photo, mouth open before a lettered wall, while a calm close-up
  looking at the viewer sat at the end of the video. The owner: "i need better image for the main character for the
  start scene". Give the start scene the best portrait there is.
- The first scene is always the strip of drawings of the actor's roles (`sketch_strip`, look `negative`), rolling past
  before the photo opening, with no words and only the music: one animation with `words` "" and `seconds` 4, and one
  `run` of 4 seconds that stops on his best known role. It wears an old projected film (`old_film` true): grain,
  scratches, dust and a warm light that flickers. The owner liked this strip and asked for the old film's light faults
  and noise on it. Order its pictures here: six to eight "new sketch:" lines, one role each, with the sign a viewer knows
  the role by. No photo in the usable media replaces them, and a research note with no gap does not cancel them.
- Hint, not a rule: when the closing question asks the viewer which of the actor's works to watch, show those works
  in one place while it is asked, never a film poster. The owner: "when the speaker says which your favorite movie ...
  create a shelf ... films posters I know we cannot use films poster for legal stuff but maybe we find the internet
  some photo for his work ... that should be hint for next video also". He picked `film_archive`: closed film cans on a
  shelf, each label the film's name and year, the camera coming in from afar and moving along it, and only a can with a real published photo of that work opening to show it: a scene of the work or
  its poster, free to use, never a photo of a premiere or a festival. The owner: "we open only the ones that we have a
  nice photo to show, a real photo, a published photo. If we don't have, we don't open it", and "What you are showing
  are not films posters or scene from it". The camera stays wide and slow, the actor's portrait hangs framed above the
  shelf, and the shelf is a fine dark wood cabinet. The owner, of a first try: "The image position of main character
  is silly / The speed it too much", "We can move slower but with wider zoom", "The shelf is ugly". Of the redesign,
  a cabinet and cans drawn by the tool itself: "Bad / Cheap"; of FLUX.2 klein's pictures of the same shelf: "They look
  better than yours, but they're still bad. The boxes of the film are not good ... maybe you'll try another model", and
  "Or ask it to make videotapes. Maybe videotapes can do better on a regular shelf. Don't give it any reference images,
  only the movie names." So the shelf is a picture model's picture, asked with words only. The owner: "the boxes don't open, they just stay where they are, and we put the film name and
  the year. This is a good solution to solve the image problem since we don't have images to show ... We walk through
  it ... a little bit fast because we don't have a lot of time in the short video." He liked the other designs too and
  kept them for later videos: `film_cans` (the cans open and a photo of each role rises), `video_shelf` and
  `lobby_wall`, each when there is a free photo of every role.
- When a quote is quoted from someone, or from the person himself, show it in a quote design with the face of the
  person who says it. The owner: "when a quote is quoted from someone or from the character itself, you should show
  it in a quote textual design with the face of the person who says it ... There is standard design for quoting more
  or less." The scene is a `text_card` of kind `quote`: the exact words, who said them, and their face photo. In the
  tall frame that photo fills the screen while the voice leads into the quote, so give a tall one, head and shoulders,
  with the face in its upper half, and put `show` on the quote's first word. Keep this large photo in every video of
  the style. The owner, of the first quote made this way: "much better than the last video. The last video just used a
  very tiny image, but now ... half screen image which is much nicer. I want it in the future video as well." A photo
  too small for it falls back to the tiny round face, so check its size when you pick it: it needs at least 540 pixels
  in width and 960 in height to fill the screen. The words on the card are worth quoting (constitution rule 43).
  The owner called both of these bad: ❌ "He was the best person." (a co-star) and ❌ "The most influential person in
  my life." (the actor on his partner). An actor's own words on the part that made him, on fear, failure or a wish,
  or a co-star's words that hold a moment a viewer can picture, are what to look for.
- The strip's frames and the lights show him, not a stand-in thing. Look at each photo you put in the project's media
  at the size the video shows it, and write beside it what a viewer sees and why it belongs to this man's story.
  ❌ An empty bed in a hospital, shown twice; empty theatre seats; a street with nobody in it; a desk with a laptop.
  ✅ A photo of him in that year; the set, the costume or the poster of the show he was in; the stage he stood on.
  The owner, on this video: "you show some bed in some hospital more than once. That is useless", then "the other
  images, they look so random and useless. Didn't you look at them yourself?"
- A drawing is judged exactly as a photo is: a drawn man in a gown, a drawn bed, a drawn corridor is a stand-in of the
  same kind, and a drawing shown twice in one video is a repeat. Draw only the one thing of his story the words name, and
  name beside it what makes it his (the set of the show, the object he is known for), never a type of place.
  ❌ A drawn figure in a hospital gown, used once for "he became the plastic surgeon" and again for "he told the world it
  was ALS". The owner: "Where this shitty image about plastic surgery came from?"
- Every video of this style has at least one `spotlight_photo` scene: the photo darkens, a light falls on the face, and
  the camera zooms in at the same time. The owner: "I do like this zooming and spotlight with zooming. It's very nice.
  Where you make the image darker and you drop a light on the face and you zoom at the same time. I like this. I want
  it also always to be in this style." Take a photo with room for the zoom (head to chest or waist). The opening's
  close-up portrait has none: there the light and the dark change with each sentence and the camera stays. The owner, of
  an opening that zoomed from such a portrait to the mouth: "you cannot zoom in it because it already zoomed ... You
  don't need to zoom in those cases."
- The whole video is in the look `black` (the project's `style`), so the TV scene's room and the quote card stand on
  the same black as the film reel, with no blue anywhere. The owner: "The background color of the scene where you show
  the video should be black as the theme itself. And also the scene where you show the quotation, it's blue. We don't
  have anything blue, so it should be also a better color."
- Words laid over a recording (`texts` of `screen_recording`, such as "In his own words") are never drawn with the
  yellow bar on their left. The owner: "I hate this tool with yellow bar for text ... Never use this tool in this style
  again." Give such words the look `film_title`, the one the owner picked: one line grows, splits into two lines that
  open a space, the words appear between them, and at a `clear` event the words fade, the lines close and the line
  shrinks away. The owner: "the third one is good ... we start when we show it with one line, then the line split in
  two and then make space for the text. Then the text appear, then the close again and the line disappear." Use such
  words only where the scene needs them: the TV scene of the actor's own voice needs none, since the narrator already
  introduces the clip. The owner: "it's nice, but I think we don't need it at all in this scene. So keep the tool."
- On a photo of a group of people, zoom in on the faces and move the camera to show each person, with one small name card
  at a time (no arrow, no ring), and zoom only as far as the photo stays sharp. The scene is a `face_tour`: the request's own
  photo, one visit for each person the narration names at the word that names them, and a last overview of the whole
  group. Once the camera rests on a face a small name card (the name, and the role under it when the narration gives one)
  fades in beside the face and fades out before the camera moves on; the overview shows no card. The tool never draws the
  photo over 1.25 screen pixels per photo pixel, so a small photo zooms little or not at all and its cards show beside the
  faces on the whole photo: choose it for a small group photo too, and never enlarge
  the photo another way. A photo of one person is no face tour. The owner: "if you zoomed in on the faces and move
  the camera to show all people would be nice and maybe you show some name tag with arrow and of course if the
  picture is not pixelated if it will be pixelated we do not zoom too much or we don't zoom at all". On the first
  face tour: "it looks very ugly. I mean especially the arrow ... arrow is really ugly. And they are too big. The name
  tag. Maybe you show it until the other. Then you hide it. So you show one tag at a time while the camera is moving.
  And you make some other design ... So it won't be annoying."
  A face tour visits each person once and never comes back to a face it left (constitution rule 32).
  This holds for every photo of several people in the video, not only one scene: a group photo on the work board or in
  a `brush_photo` scene zooms in on the actor's face at the word that names him, or the photo goes into a `face_tour`
  of its own. A reviewer refuses a group photo shown whole with no zoom on a face as `major`. **Why:** a remake kept
  the face tour in one scene and showed four cast photos whole, and the owner: "The zoom in effect in images wirh
  muliple people i asked for is gone".

- When the narration stays on one photo for more than about 6 seconds (more words than the photo can say), pick a
  technique from the scene designer's recipe "One photo that stays while the voice keeps talking" in
  `agent-context/base/motion-recipes.md`, a different one for the next such scene.
  The brush is one option, never the default: brush scenes take at most ten percent of the video's time, and two brush
  scenes never follow each other (constitution rule 37). The death of the person is a `memorial_photo`. The owner: "I don't want the brush to be the must-have in
  these videos. As I say, it's option, it's not the only option. And you use it two times after each other. So reduce
  the usage of it of ten percent of the time of the videos." And: "can't be brush is the only creative way to buy time
  in a scene that has only one image."

## Words against plan

- Add to the check of each scene: the plan keeps the three parts of the style (the film strip of his roles as the
  first scene; the opening on one photo of the actor; the time rail with every event of the note sorted in time, the
  honour after it). A missing one is a fault.
- Put the strip's six to eight drawings on the sketch list, whatever the gap list says. An empty sketch list is a fault
  in this style.
- Add this fault: a scene whose tool, layout or marks equal those of the template's or the example's scene of the same
  role while its own words and pictures call for another. Look at the example for this check only, never to take its
  pictures or words.

## Draw sketches

The film strip's pictures are always drawn, never replaced by photos: free photos of an actor's roles hardly exist, and a
film's own pictures are protected. Make them by the picture protocol (`agent-context/base/picture-protocol.md`), in
this order:

1. Write one description per role: "Seen strictly from behind, <the man or woman with the actor's own hair style, hair
   colour, head shape, height and body shape at the age of that role>, <the clothes of the role>, <the place>, <the one sign a viewer
   knows the role by>; no other people, we see only the back." For a role in a dinosaur film the sign is the
   tyrannosaur, for a captain the starship's bridge. Never name the actor, a character, a film or a ship, and never ask
   for a logo or letters. Take his look from his free photos, the one nearest the role's year: ❌ "a man with short
   dark hair" for an actor whose photos show thick sandy curls.
   Pick roles whose sign is a thing, a place or a body, never print. A role known by a newspaper, a book, a letter, a
   screen or a sign cannot be drawn without letters or the faces of the people around it, so leave it out of the
   strip and take another role. ❌ A newspaper owner: four drawings showed printed pages, labels, a screen facing us or
   reporters' faces. ✅ A villain on a dock at night, a football player alone in a locker room.
2. This style's look (the protocol's part 2): put it first in each: "Drawn as a charcoal sketch on white paper,
   black and grey charcoal strokes with soft smudged shading, clearly a hand drawing and not a photo, the figure clear
   and whole, no text, no letters, no numbers, no logos, no signature, no faces." A hand-drawn look invites the
   artist's signature in a corner, which reads as letters, so the sentence forbids it by name. A drawing of a real person never looks like a photo
   of him (the protocol's part 4): a critic fails a strip picture that reads as a photo. **Why:** an actor Short's
   strip drawn in natural colours, then as a pencil and ink sketch with colour washes, came out photo-like from klein
   again and again, and its critics refused it; the owner asked for charcoal, which is easier for the model. The strip tool (`sketch_strip` with look `negative`) makes the old colour negative itself: it turns light
   and dark around, tints the picture amber and softens it. Never ask the picture model for a negative, an amber film
   base, grain or a glow: the tool turns that picture round a second time into a cold blue one, and a critic who reads
   such a look sentence fails right pictures for being sharp. Give the critics this sentence as the look. **Why:** an
   actor Short's strip was drawn from a negative look sentence; the critics failed half the drawings on their look,
   and the tool, shown one of them, turned its amber edge blue.
3. Draw each one square, 1024 x 1024, with `klein`, from a free photo of the actor as its reference, one picture at a
   time, so the back is his: `mvs draw <list.json>`, as the concept's "Draw sketches" says. A model that takes no reference picture (`zimage`) draws a stranger and is
   used only for a role drawing with no person in it.
4. Judge each one yourself the moment it is drawn: one figure seen from behind, his build and hair, the role's
   place, no letters. Put the picture beside a free photo of him and ask whether the back is his: the hair colour and
   cut, the head's shape, the height and the build, never a stranger's back in his clothes. A picture that fails is
   taken out and drawn again with the hair and build written in the description. The owner, of a strip picture of a
   young man with a camera on a jetty: "Remove the image ... It doesn't look like his back". Send it to no critic: the strip shows it in the negative look, which hides what a critic would
   refuse, and the build passes a drawing shown only there with no review. The owner, of a strip of three drawings:
   "It look useless for me. Maybe you generate more images from some scene. Since they are this negative effect, so
   you not don't need a critic", and "It's a quick job, finished quickly". Keep six to eight pictures, never fewer:
   draw a role again once or take another role, and never send a strip of three. A drawing that also goes into
   another scene needs the critics there.
5. Cut off a wide white margin the model drew round a picture, keeping it square, so each picture fills its frame of the
   strip. Save each kept one in the project's `media/`, with its `pictures` entry: `file`, `prompt`, `credit` ("Picture
   made by FLUX.2 klein 4B (Black Forest Labs), Apache 2.0" or "Picture made by Z-Image (Tongyi-MAI), Apache 2.0") and
   `"drawn": true`. Name them in the first scene's `sketches`, the best known role last.

The example's `project.json` holds eight such pictures with their entries.

## Scene review

- Refuse as `major` a video whose first scene is not the film strip of the actor's roles, a strip of fewer than six
  pictures, a strip that does not stop on his best known role, and a strip with any spoken word, caption or
  subtitle over it.
- Refuse as `major`, and name the frame: a strip frame where a person is cut by the frame; a light that does not cover
  the whole face; a picture of a generic thing that could stand for anyone's story (an empty bed, empty seats, a street
  with nobody); a picture shown twice in the video; a drawn figure of the actor whose hair style, hair colour, head
  shape, height or body shape is not the one his photos show. Count the frames of the whole video that show the actor: when fewer
  than half of them do, refuse the video as `major` and name the frames that should show him instead.
- Check every scene against the constitution and the owner's remarks first; the example comes after them and never
  excuses a fault. A part of the example that breaks a rule (a brush scene where the owner asked for none, a copy of a
  photo behind the photo, a clipping over a photo) is a fault in the new video too, never the look to reach. **Why:**
  a critic told to take the example as its bar passed a brush scene and photos over their blurred copies, because the
  example had both.
- A quote with no photo of its speaker, or whose speaker shows as a small round face on the card where a large photo
  could fill the screen, is a `major` fault: the quote keeps the large photo the owner chose for every video of this
  style. ❌ The actor's words on a black card with no face at all, because his free photos were spent on the reel.
- Give the critic the example's scene of the same role (its entry in the example's `project.json` and its pictures)
  beside each new scene's pictures, as the bar for how alive a scene is. A new scene that is plainer or less alive than the example's is
  a `major` fault. A new scene that looks the same as the example's while its words call for another picture is a
  fault of copying. The critic judges the new scene's words and pictures against each other, never against the
  example's facts.

## Scene designer

- Take from the example the data of a scene of the same tool (how its `spots`, `frames`, marks and events are written
  and timed in `project.json`) as a model of the care, and copy no value: every box, year, caption and event comes from
  your photo and your sentence. The template's grey placeholder cards hold no design to keep.
- A spot of a `spotlight_photo` stands on the face: write it from hairline to chin, ear to ear, and after the build look
  at a frame of the light and ask whether the whole face is lit and nothing above the eyebrows or below the chin. The
  tool lights the face the program found, so a box aimed at the face lights the whole face; the owner sent a light that
  covered only the forehead and the nose: "it is not covering the whole face it is on forehead and nose it is very bad,
  this happened in multiple scenes".
- A `film_reel` frame shows a person whole, or the photo is not used: the tool keeps the faces it finds inside the frame
  and refuses a photo it cannot hold this way, so you choose another photo rather than a tighter `focus`. Look at every
  frame of the strip at full size, and refuse any frame where a person is cut at the chin, the chest or the side.
  The owner: "you show half of the first one and you show the second one ... some images are not well fitted".
- Build each scene as its checked scene plan says. A `brush_photo` scene, when the plan chose it: the request's own photo held, filling the tall frame and pushing in slowly, while a brush draws on it at the
  words, so something is always being drawn. Mark things that stand near each other in the photo, so the photo stays large. List text burned into the photo (a film's credit
  line) in `keep`, so the camera never crops it at an edge. When the voice moves on to another photo inside the scene
  (Zulu, then The Ipcress File, then Alfie), give `photos` instead of `src`: each photo starts at the animation where the voice moves on (`from_animation`), is cut in or
  painted in by a `paint_in` first in that animation, fills the tall frame and pushes in, and each mark is drawn on the photo on screen at its animation.
  Put a `circle` on the face (box it from hairline to chin, ear to ear, with `person` true so the ring takes in the whole head)
  or on the thing the words name, an `underline` under a name or a title that stands in the photo
  (a film's title card), and at most one `scribble_note` beside a box, a word the voice does not say at that moment
  (the year, the place, the age; the subtitles already show every spoken word). The narration never tells what the
  screen shows or what the brush does ("his name in yellow across the screen"). **Why:** the owner, of a demo whose
  voice said that while the brush lined his name: "I don't have a problem with the brush lining under name. It maybe
  it is good, but it should be never spoken." Open with `paint_in` when the photo is
  new to the video, so it is painted in instead of faded in; leave it out otherwise. Read each box off the photo itself, and
  give each mark its own event on its own word, about one every 3 to 4 seconds. A group photo whose people the words name one
  by one is a `face_tour`, never this. **Why:** the owner: "sometimes we have more text to speak as what an image could say,
  so we stay too much on this image or a scene. So maybe if we draw it while we talking, or we draw around it, or continue
  drawing it with a brush or something, it could be amusing, satisfying."

## Assembly

- The finished file is under 180 seconds; a longer one is not a Short and is cut back at the planner, never sped up.
