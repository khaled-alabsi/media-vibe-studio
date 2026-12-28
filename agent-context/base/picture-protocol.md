# Picture protocol: how every picture a picture model or code draws is asked for, drawn and checked

This protocol holds for every picture a picture model draws for a video, in every concept, style and taste: a drawing of
a moment, a drawing of a role, a whole scene, a cut-out object, a presenter's face or a new angle of a room. Read it to
its last line before you write the first prompt, before you draw the first picture, and before you judge one. You read
it whether you write prompts, draw, or judge drawn pictures. A concept, a style or a taste adds only what is its own
(its look, its sizes, how many drawings it allows, which moments it draws); it never repeats this file, and where it
says nothing, this file holds.

The owner's words: "some generated images could be much better that fit more the context and if it has a person in it,
the person look more similar to the main character, mean the body shape, tall, height, width. And also the style of the
images. Is it sketch, is it a drawing ... the instructions are not in one place for that, but I think they should be
the same for any style or any taste."

A drawn picture is good when a viewer who has not heard the sentence sees in it the very person, place, thing and
moment the sentence names, in the look of the video, with nothing in it that is wrong for that person, time or place.

## 1. Draw only what no real picture shows

Look for a real picture first: the program's own libraries, then a search of the internet for a picture whose licence
allows reuse. Draw only when both find nothing, and write the searches you made (the words and the sites) beside the
picture you order. A concept or a style may name the pictures it always draws (an opening strip of roles, a presenter's
face); those are drawn without a search. A drawing shown only in a sketch strip of the negative look skips the critics
(parts 7 and 8): its maker looks at it and puts it in (constitution rule 42; the owner: "Since they are this negative
effect, so you don't need a critic").

## 2. Name the picture's look before the first prompt

Every picture of one video has one look, and the prompt says it in words: a frame of old colour negative film, a flat
screen print in three colours, an ordinary unedited phone photo, a pencil sketch, a 3D cartoon. The style or the taste
names its look in its drawing part, as the exact sentence that opens every prompt. When the style and the taste name no
look, choose one that fits the video's look, its subject and what the video wants the viewer to feel before the first prompt, write it in
the video's plan as that sentence, and open every prompt of the video with it (`mvs draw` puts a list's look sentence before each prompt).
A video that informs or praises gets a bright look: ❌ black drawings in deep shadow, which make it feel cynical.
A look is drawn from the first line: it says how the lines, shapes, colours and bodies are made (few lines, simple shapes, long figures), and
the picture model draws the people in it too. Never lay a filter over a finished realistic picture to give it a look: its bodies, folds and
light stay those of a photo. A viewer of three such samples: "that's a filter not a style".
A look sentence that names people draws people into a picture that shall hold none: open such a prompt with the same sentence without its words
on people. A look said after a long prompt is drawn past: klein drew a charcoal look in full colour and a pencil look like a
photo, and drew both right once the look came first. When the look is black and grey, name no colour anywhere in
the prompt ("dark scrubs", never "dark blue scrubs"): a colour the prompt names wins over the look, and a charcoal
drawing came out with green walls and navy scrubs. Two drawings of one video in two looks read as pictures from
two videos. When the tool that shows the picture changes its look itself (a filter that turns it into a negative,
tints or softens it), the look sentence describes the picture before that change, and the critics get that sentence:
a look asked of the model and made again by the tool comes out twice, and right pictures fail their look check.

## 3. Write the prompt in three passes

Draw only from the third pass, and keep all three. The owner: "I want the prompt ... to be enhanced in three passes."

1. **The moment.** Copy the source's own words on this very moment first: where it happens (inside or outside, day or night), who is
   there, who holds or wears what, and where each thing is before somebody reaches for it. Search for them when the research note only
   names the moment ("the boy touches the gun"), and write `not told, searched <where>` for what no source says. Never make up a place
   for a thing: ❌ a gun lying on a rock in the sun, when the source has the boy pull it out beside the man, in a room at night. Then
   write, from the sentence and these words: the thing and how it looks at a glance in the first sentence,
   under 20 words (some picture models read only the first 60 words), then each part a viewer will see: shape,
   material, colours, how many of each thing, where each stands from the front to the back, the angle, the light. Name
   nothing that is not part of the picture: a picture model draws every noun it reads, so "a hand would reach halfway
   up" draws a hand. Choose the moment's things so that none of them carries print (a newspaper page, a sign, a neon
   sign, a screen, a poster, a label) unless the moment cannot be told without it: a picture model fills every such
   surface with garbled letters, even when the prompt says "blank". Give every person seen from behind a head pose:
   "his head facing straight ahead, away from us", or "her head" for a woman, and never both words for one person; a head that looks down, aside or at another thing turns and shows
   a cheek, an ear or a profile. In a square or tall frame, ask for each person whole, from head to feet. When the look
   draws people as plain shapes of one colour, two people never touch: ask for a wide empty gap between them, each with
   the arms close to the own body, and tell the touch in the words. Two black arms that meet are drawn as one arm. The
   owner, of a doctor who held a boy: "the doctor hand and the young boy hand are connected together ... it look like
   one hand, but it's two hand."
2. **The people and the time.** Each person's look (part 4 below), and the details of the sentence's year and place:
   clothes, cars, phones, buildings, as they were then. Leave out clothing true to its time that reads otherwise today
   (a 1940s mill worker's headscarf reads today as a religious veil).
3. **The story.** A fresh critic reads the prompt against the whole story (every scene's words) and the shot it is
   for, and you fix every note it gives. It asks: is this the very thing the sentence names, or a type of thing next to
   it (an empty bed for "he had plastic surgery" is a stand-in); is it of this person's time and place; does it show an
   interesting moment, never an everyday one (someone walking, two people talking).

Open each pass with the look sentence of part 2. Write no letters, numbers or logos into a prompt unless the thing's job
is to carry fixed words (a street sign), and then at most three short words.

## 4. Draw a person as that person, from a real photo of them

A drawn person who is a real person of the video (the subject, their mother, their co-star) is drawn from a free photo
of that person, given to a picture model that takes a reference picture (`canTakeReferencePicture` in
`image-models.json`), the photo nearest the year of the moment. Write the photo's file as the picture's `reference` and
the person's name as `person`. Describe in the prompt what the photo shows of them, so the drawing is that person and
nobody else:

- the hair style and the hair colour;
- the head shape;
- the height: tall, of middle height or short, and how they stand beside the other people and things in the picture
  (a door, a chair, a car);
- the body shape and width: slim, broad-shouldered, stocky, heavy, narrow;
- the age in the year of the moment, and how they hold themselves.

❌ "Seen from behind, a man in a dark jacket at a window." ✅ "Seen from behind, a tall broad-shouldered man of about
40 with thick sandy-brown hair in loose curls over his collar, a round head, standing a head taller than the window
frame, in a dark jacket." "A man" or "an actor" alone draws a stranger. The owner, of figures from behind with short
dark hair and a slim back, for a man whose photos show thick sandy curls and broad shoulders: "the back of those
characters will not look like the character in any way ... a different hair style, different body size, different hair
color, different head shape."

A real person is never drawn with a face: they are seen from behind, whole. The owner: "all the character inside it
shows from back, never from front, because we don't want to show faces." A drawing of a real person never looks like a
real photo of them: it reads at once as a drawing. An invented person (a presenter of the program, a host) is drawn as
their own face picture describes them, from that picture as the reference. No protected photo or film frame is ever
given to the model as a reference, and no prompt asks for a known shot of a film or a photographer's picture.

**A person of the story who is no real person (a character of a film, a book or a legend) gets one written look before the first
prompt.** Read in the research how they look and how old they are, and write five parts, a few words each: age, hair, build,
clothes, and marks. The marks are what a viewer knows their body by, each with the place where it sits (a scar over the left eye, a metal
hand, an opening in the head of a machine), or `none`. Search for the place, and never move a mark to another part of the body, also when it is
easier to draw there or a check likes it better: ❌ an android opened in the back, when the series opens his head. When the copyright review
refuses a mark, leave it out or draw it our own way in its true place. Write beside each part the source's words that tell it. When none tells it, search for that part alone (a transcript, a
costume sale, the costume designer's interviews, reviews), and only then write `not told, searched <where>` and choose something plain
that says nothing false.

- **Clothes say who somebody is.** Name the army, the country, the trade or the people, the year, and each piece a viewer knows them by,
  on the head and over the chest and back too. ❌ "A green field jacket", drawn as the belted coat of another country's army. ✅ "An
  American Air Force soldier: moss green field jacket and trousers, a black beret, a black mesh vest with pouches, black boots." A
  soldier's plain clothes are nobody's design: draw the pieces the source lists, and leave out the work's own patches and emblems. Green
  cloth, straps and boots alone say no country, so let one sign say it that shows from the side we see, such as the country's small flag on
  the sleeve.
- **Hair is written so that it can be drawn one way only**: the length at the neck, at the sides and on top, and the colour ("shaved at
  the neck and sides, a flat brush of light brown on top"). "Short hair" is drawn another way each time.

When the story changes them (long hair at home, cut short in the army), write one look for each time. Copy each part a picture shows into its prompt,
word for word, the age always, also when only a hand or an arm is seen: a boy of about thirteen has a boy's hand, never a small
child's. ❌ "A small child's hand" for a thirteen-year-old, and a boy with other hair, another build and another tunic in each
picture. The owner: "he look different in each image", and of a man on a bed: "dont look like [him], no one sit like this".

A picture with no real person of the video in it (a thing, a place, a moment told by its things, a role's sign with
nobody in it) may be drawn by code instead, when you play the worker and have the Code2Image Master skill
(https://github.com/Correr-Zhou/code2image-master): you write code that draws it in one of the skill's named styles,
with no graphics card and no model server, and every line of it can be changed and drawn again. Pick the one style
whose card (`node scripts/c2i.mjs styles show <id>`) matches the video's look sentence, and draw every code drawing of
the video in it. Never draw a real person of the video by code: code copies nobody's hair, head or build from a photo,
so that picture goes to the picture model as above, and the build refuses a drawing made by code that names a `person`.
Keep the code beside the picture, start its credit with "Illustration made by code with Code2Image Master, style
<id>", and give it the whole review of parts 3 and 5 to 8: its three passes are the three passes of the words you write
the code from. When a critic's fix changes what the picture shows (a thing added, taken out or moved), rewrite pass 3
first and change the code from it: the prompt critic judges the picture against pass 3, and a truck drawn while pass 3
still named only its tyre track failed it as a thing the prompt never asked for. The CLI's built-in model has no such skill and draws every picture with the picture model.

## 5. Draw it in the frame's shape

Draw a picture in the shape it fills on screen: tall (9:16) for a tall video, wide (16:9) for a wide one, square for a
square frame such as a strip's. Cut off a white margin the model drew round the picture, keeping its shape. **Why:** 41
drawings for a tall Short were drawn wide, and every scene showed a band of drawing between blurred empty areas; the
owner: "Why its not short format".

## 6. Check your own picture before anyone else sees it

You drew it, so look at it first, at full size, before a critic sees it. The owner: "the model that generates the image
itself should validate the output images and ... ask itself couple of questions like a quality gate." Judge it in the
same step as the drawing, as hard as the critics of part 7 will: every check they make, you make first, and a picture
that would fail one of them never reaches them. The owner: "Before passing the images to the critical step, I want you
to do self-rejudge. This will save time ... you judge it yourself ... in the same step, before you jump to the next
step." So in your answers below, go through the prompt line by line as the prompt critic does, put the reference photo
beside the picture as the people critic does, name the picture blind before you read its sentence as the blind critic
does, and ask whether it shows the sentence's very moment as the story critic does. ❌ A maker passed a football player
whose critic then found bare knees under the jersey, and a figure that read as a photo: both were faults of the prompt's
own lines that the maker never read against the picture. Answer each of these questions in writing, one line each, and
keep the answers as the picture's `self_check`:

1. `shows`: what does it show, in a few words, as a viewer would name it? Write this before you read the prompt again.
2. `scene`: is it the scene the prompt describes? Go through the prompt's things one by one: each one there, where the
   prompt puts it, in its colour and number. Answer "very close", "close enough" or "not close", and name every thing
   that is missing or different.
3. `person`: could this person be the one we want to draw? Put the reference photo beside it, and compare the hair
   style, the hair colour, the head shape, the height and the body shape and width. Name each one that differs. For a character
   with a written look (part 4), compare each part of that look, the age of every hand too, and lay all pictures of them
   side by side. "No real person" is no answer when somebody of the story is seen. Answer "no person" when the picture has none.
4. `look`: is it in the video's look (part 2)? A screen print that came out as a photo, or a dark picture where the look
   is light, is no. So is a realistic picture under a layer of paint or grain: look at the folds of the clothes, the hair and the hands, and
   answer no when they have a photo's detail and the look asks for simple shapes. A picture that gives another mood than its sentence (dark and cynical over praise) is no. A picture of a real person that could pass for a photo is no (part 4), whatever its look sentence
   asked for.
5. `body`: count each person's head, arms, hands, legs and feet, and look for a face of a real person and for letters.
   A part too many or too few, a face, or garbled letters is no. **Why:** the owner, of a sketch of a man in a
   wheelchair: "this image by the way has 3 feet". Do it as these five looks, one at a time, and write what each
   found:
   - the edges of every head: a cheek, the tip of a nose, a jaw line seen from the side, a mask or glasses is a face
     (the back of an ear is not: a head seen from behind shows its ears);
   - every surface that could carry print (paper, a sign, a screen, a wall, clothes): marks that read as letters are
     letters, however small;
   - every hand, followed along its arm to the shoulder it belongs to: a hand that belongs to no arm is a part too many;
   - every place where two people touch: you must see where one person's hand ends and the other's body begins. When both
     are one shape there, so that one arm seems to run from one person into the other, the answer is no;
   - the clothes and things of the role, piece by piece against the prompt: a costume cut short or swapped (a jersey that
     stops at the ribs, suit trousers for a sports uniform) is "not close";
   - each person whole from head to feet when the prompt asks for it;
   - the pose: take it yourself, in that place. Say where the weight rests and where both feet are. When you would never sit,
     stand, kneel or hold the thing like that there, the answer is no. ❌ A grown man cross-legged on a child's bed in grief. ✅ He sits on
     its edge, both feet on the floor, bent over the toy in his hands.
   ❌ A maker passed eight drawings whose fresh critics then failed six: side profiles, print on pinned pages and neon
   signs, a jersey cut at the ribs over suit trousers, a gloved hand that belonged to no arm.

A picture passes only when `scene` is "very close" or "close enough" and every other answer is yes. Judge "close
enough" by the sentence: a thing the sentence names that is missing or wrong is "not close"; a detail the sentence does
not need that differs (a cloud, the colour of a wall) is "close enough". A picture that fails is drawn again from a
prompt you changed for what failed, before any critic sees it.

## 7. Fresh critics judge every drawn picture, one of them with its prompt

A drawn picture goes into a video only after critics who made none of it accept it (constitution rule 42). Each critic
reads this protocol to its last line first. Its goal is the viewer: would a viewer see the very person, place, thing
and moment the sentence names, in the video's look? The faults below are examples; its main job is to find what nobody
listed.

1. **Name it blind.** A critic that has seen nothing of the video gets the picture alone, without its sentence and
   without its prompt, and says what the picture shows and what a viewer would call it in a few words. Compare that
   name with the sentence's moment yourself: keep the picture only when the critic named the moment, the role or the
   time without being told ("a starship captain on his bridge"), and nothing in it reads as a religion, a culture, a
   country or a time the person did not have. For anybody in uniform or in the clothes of a trade it also says which country's army or
   which trade a viewer takes them for, and by which piece. Another country than the story's fails the picture.
2. **Judge it against its prompt.** The owner: "the critical agent should see the prompt that used to generate the
   images and see if the image are good enough for the prompt." A fresh critic gets the picture, the prompt it was
   drawn from, the reference photo when the picture shows a real person, and the look sentence. It goes through the
   prompt part by part and names each part the picture lacks, changes or adds, then answers: is the scene very close,
   close enough or not close to the prompt; could the person be the one in the reference photo (hair style, hair
   colour, head shape, height, body shape and width); is it in the video's look. Any "not close", any "no", or a person
   who could be someone else fails it. This is the `prompt` check.
3. **Three more checks**, each by a fresh critic that sees the picture and answers one question:
   - `real`: does it look right, with no bent hands, extra fingers, melted faces or broken letters, and no two people
     grown together: where they touch, follow each arm from its shoulder to its own hand, and fail the picture when the
     two arms run into each other as one shape. Say how old each person and each hand looks, and whether a person would sit, stand or
     hold the thing like that in that place: a pose nobody takes fails;
   - `story`: does it show the very thing the sentence names, judged against the whole story (a sentence on plastic
     surgery shows a surgeon marking a face, never a man beside an empty bed)? This critic gets the source's words on the moment too, and
     writes one row for each thing they name: what they say of its place and its holder, and what the picture shows. One row that differs
     fails the picture, however well it carries the mood;
   - `people`: is every real person seen from behind and whole, and does the video's person match the reference
     photo's hair, head, height and build. A character is compared with their written look (part 4), part by part, the age first. For an
     opening, a wound, a scar, a machine part or anything else that is not on every body, this critic writes where it sits on the picture and
     where the source puts it. Another place, or no source for the place, fails the picture.
4. **One critic sees all pictures of a person side by side**, once the last one is drawn, and is told only that they should show the same
   person. It writes one row for each picture: how old the person looks, the hair at the neck, at the sides and on top with its colour, the
   build, and each piece of clothing with its colour. Then it reads each column down and lists every cell that differs in one of these: the
   haircut, the hair's colour, the age, the build, which pieces are worn, and their colour. It never says that such a difference is too small
   to matter, and it leaves out what only a magnifying glass shows (a seam, a cuff, a fold). Each picture it lists is drawn again, until the
   list is empty. A cap, a helmet or a vest that the source gives them keeps a person the same from picture to picture: draw it. ❌ "All ten: yes. The hair is flat in three, but softer in the others."

**A critic's own words decide, never its "passed".** When a critic writes that a hand is "younger than" the person, that the hair is
"darker than asked" or that somebody sits "rather than" as the prompt says, the picture has failed, however well it carries the mood.
❌ "The hand is a small child's, younger than the boy. Passed." Read each critic's words for such a doubt before you accept the picture.

Send each picture to all its critics at the same time, the moment it passes your own check, while the picture model
draws the next one. Draw a picture again at the first check that fails it, with every fault that check named fixed in
the prompt; never wait for its other checks or for the other pictures. When the other checks come back on the old
picture, fix their faults in the prompt too before the next drawing. **Why:** a video's eight drawings were all drawn
first and judged after, and every redraw waited for the slowest of three critics, so one round of faults cost the
whole round's time.

A picture that fails your own check or a critic's is drawn again from a new prompt. Count every drawing of it as one
try. The owner's rule: "Make it six try and if six try failed you ask the critical or you pick the one with the least
critic, the best image. So the critical should give some scores ... at the end you can pick the best images after the
sixth try."

1. **Every critic gives the picture a score** from 0 to 10 beside its words: 10 for a picture that shows the moment
   with no fault, 0 for one that shows something else. Write the scores into the try's record.
2. **At most 6 tries.** After two of them fail with one picture model, draw the next with another picture model that
   can do the job, never a third time with the first. **Why:** one drawing failed five times with one model, about
   four minutes and four critics each time, and the second model passed it at its first try. When the same faults come
   back, make the moment simpler (fewer things, fewer people, no surface that could carry print) or the look rougher
   (a charcoal sketch): a small picture model fails the same crowded moment again and again.
3. **When all 6 fail, the try with the best score goes in.** Add its scores (the lowest check counts first, then the
   sum), pick the best yourself, or ask one fresh critic to pick the best of the six and say why. Take a try whose
   `story` check passed when there is one: a picture that reads as another moment shows the sentence wrong whatever its
   other scores (a mother laughing drawn so she reads as crying). Write in its review, with the critics' words and
   scores as they are:
   - `"accepted": true` and `"best_of_tries"`, 6 or more;
   - `"try_scores"`, one line for each try: `{"file": ..., "score": ...}`, or `{"file": ..., "refused_by_maker": <why>}`
     for a try your own check refused before any critic saw it;
   - `"rule_42"`, one line naming who chose this picture and why.
4. **No best of six keeps these.** A try that failed `people`, one with a face, letters, a wrong body part or two people
   grown together, and one the copyright review rates `MODERATE` or `HIGH` (write that level as `"law_level"`) never
   goes in. When every try has such a fault, the sentence gets a real photo, a picture the scene already shows, or
   leaves the video.

Write each try in the picture's record as it is drawn (its file, its look, the check that failed it and its scores), so
the count is read, never remembered. **Why:** a drawing of the actor's daughter pulling him onto a boat was drawn 6 times in the
video's look and kept being drawn again.

## 8. Write the review into the project

Each drawn picture's entry in the project's `pictures` holds `"drawn": true`, its `prompt`, its `credit` (the model
that drew it), `person` and `reference` when it shows a real person, and its `review`:

```json
{"critic_saw": "<the blind critic's words>", "accepted": true,
 "prompt_passes": ["<pass 1>", "<pass 2>", "<pass 3>"],
 "self_check": [{"question": "shows", "answer": "<your words>", "passed": true},
                {"question": "scene", "answer": "close enough: <what differs>", "passed": true},
                {"question": "person", "answer": "<what you compared>", "passed": true},
                {"question": "look", "answer": "<your words>", "passed": true},
                {"question": "body", "answer": "<your count>", "passed": true}],
 "checks": [{"pass": "prompt", "critic_saw": "<its words>", "passed": true, "score": 8},
            {"pass": "real", "critic_saw": "<its words>", "passed": true, "score": 9},
            {"pass": "story", "critic_saw": "<its words>", "passed": true, "score": 8},
            {"pass": "people", "critic_saw": "<its words>", "passed": true, "score": 7}]}
```

The written look of a character stands once in the project, and each drawn picture names who is seen in it, with the parts of the look
that show, or `[]` for nobody of the story:

```json
"drawnCast": {"<name>": {"look": {"age": "about thirteen years old", "hair": "short curly dark hair", "build": "thin", "clothes": "a plain rough tunic", "marks": "none"},
                         "source": {"age": "<the source's words>", "hair": "<...>", "build": "not told, searched <where>", "clothes": "<...>", "marks": "<...>"},
                         "side_by_side": {"critic_saw": "<its rows>", "same_person": true, "differences": []}}}
"told": "<the source's words on this moment: where, who holds what, where each thing is>"
"cast": [{"who": "<name>", "seen": ["age", "build", "clothes"]}]
```

When the look names marks, each picture of the person has `marks` in `seen`, or says why they do not show there: `"marks_not_seen": "only his
hand shows"`.

For a picture drawn before the look was written, a fresh critic compares it with the look, and its words on each part the prompt does not say
stand in the entry as `"critic_compared": {"age": "<its words>"}`.

A picture kept as the best of six failed tries carries the fields of part 7 and its own checks with `"passed": false`
where they failed; the build takes it as accepted.

The build refuses a drawn picture with no accepted review, fewer than three prompt passes, a self-check question
missing or failed, a check missing or failed, or a real person drawn with no real photo as the reference. In a video about a character
(the design setting `drawn_cast_named`) it also refuses a drawing without its `cast`, a prompt that lacks a seen part of the written look,
a part of a look with no source, a moment with no `told`, a person in two drawings whom no critic saw side by side, and one whose
`differences` are not empty.
