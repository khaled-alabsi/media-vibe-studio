# Style: dancing music

Fits: techno and other music one dances to, as a long video and a Short: one dancer whose moves are looped on the beat, on a stage of light
and effects that the song plays. Leave it for workout music, which `sport-film` carries, and for a song whose words tell a story.

Concept: `music-video` (`agent-context/concepts/music-video.md`). Tastes: none yet.

This style has no template, since each song gets a stage and effects of its own. Its example is the design
`design-playbook/dancer-in-the-hall-of-light-tubes.md` with its scene `clapcrowd.js`: read the page before you plan a video, for how its parts
grow, and never copy its hall.

## What the viewer sees

1. **One dancer, the same from the first to the last second,** whole from the hair to the shoes. It is the project's own singer and never an
   athlete of a sport film: `assets/presenters/young-woman-nova.png`, a grown woman with straight platinum blond hair, a full fringe and a
   black turtleneck.
2. **Moves that repeat with the music:** a move of 2, 4 or 8 beats comes back as a techno pattern does, and its strongest point lands on
   the kick.
3. **A stage made of light,** built by the program for this song. The dancer is cut out of the clip and stands in it.
4. **Effects that dance too:** copies of the dancer, trails behind the arms, light that jumps with the drums.
5. **A new move, view or number of dancers with each part of the song,** and the greatest change on the first beat of a drop.
6. **The artist's name once,** small, in the last seconds.

## What every video of this style keeps

The user accepted the first video with these parts. Build each of them anew for the next song's stage:

1. **The picture grows with the song:** her dark outline first, then one dancer in the light, a row, a circle, and the crowd at the last drop.
   Between the loud parts she is alone again.
2. **A row in which each dancer is one beat later** than the one beside her, on a drop.
3. **Copies of light that trail behind her** when she dances alone in a loud part.
4. **One quiet part in slow time,** in which her body is made of sparks.
5. **One more dancer with every four beats** before the last drop.
6. **A stage that is the equalizer,** and a floor that answers each kick and mirrors the dancers.
7. **Shots of 8 beats, and of 4 beats for near views in the loud parts.**
8. **At least one long solo:** she alone dances one filmed dance of 12 seconds or more from its first to its last second. It has no loop, no cut
   and no other view in between. Only the camera moves round her, slowly, and the stage plays on.

## An idea for some videos: a fractal dive inside the dance

The dancer holds a small thing with a fractal world inside, such as a glass ball. The camera flies into it, stays in the dive for a while, and
comes out in another way. Use the idea in several videos, each time with another thing, another way in and another way out. Leave it out of a
video whose song has no part for it.

1. **Choose one way in and one way out,** and never the same pair in two videos:

   | Way in | Way out |
   | --- | --- |
   | She holds a glass ball in which the dive already moves, and the camera flies through the glass | The dive ends in a round light, which is the glass ball in her hand again, with her in other clothes |
   | She throws the ball at the camera on the kick | The deepest opening of the dive shows the stage, with her on it, small, and the camera flies out to her |
   | The ball falls and breaks on the drop, and each piece holds the same world | The walls of the dive break into pieces that fly together and form her body |
   | The camera flies into her pupil | A ring of dancers opens in the dive like a flower, and the camera rises out of it |
   | Her dark outline fills with the dive, and the camera flies into her chest | The dive shrinks until it is the pattern of her clothes |

2. **Show the thing early.** She dances with it before the camera flies in, and one sees the dive move in it, so that the viewer wants to go there.
3. **Fly in and out without a cut:** the dive seen in the thing is the very dive the camera then reaches, in the same colours and at the same
   moment.
4. **Stay for 16 to 32 beats,** in a part without her long solo. Start the way in on the last beats before a drop or a break, and come out on
   the first beat of the next part.
5. **Build the dive by the style** `fractal-dive`: one flight that never turns back, with something half seen ahead.

Example, for a song with a quiet part in the middle: she turns a glass ball in her raised hand while a dark world with small lights falls inward
inside it. On the last four beats before the quiet part the camera comes closer, and the glass bends her fingers at the edge of the picture. For
24 beats one flies through the world. Far ahead stands a tiny stage in a round opening, and she dances on it. It grows with each kick,
and on the drop the camera is back in front of her, and the ball is gone from her hand.

## What to avoid

| Never | Because |
| --- | --- |
| A move that runs beside the beat | the dance and the song then have nothing to do with each other |
| A loop with a jump where it starts again | the viewer sees a clip that begins again, not a dance that goes on |
| The same loop with the same view and the same effect for more than 16 beats | it becomes a picture that hangs |
| One move in more than three parts of the song | the video gets boring: the viewer has seen it and waits for a new one |
| A dancer pushed from one place to another with the feet in the picture | nobody walks there, so it looks as if somebody picked the dancer up and moved them |
| A clip shown plainly, with no stage and no effect | a video model's clip may only be a part of a video, never the whole of it |
| All effects at once | the great moments then have nothing left to add |
| An effect over the whole face for long, or a dancer cut off at the head or the feet | one wants to see who dances and how |
| The picture or the sound of a guide clip in the video | only the moves come from it; the dancer, the stage and the song are yours |

## The video's list

`internal/works/song-visualizer/sport-style/<song>.json`, below called `<list>`, holds the dancer's standing picture (`jobs`) and every
dance (`scenes`) with its words. Copy `motion-transfer.json` in the same folder, whose scenes show the form.

## Song idea

1. Take the stage from the words and the sound of the song: what is it made of, where does its light come from, which part of it is the
   equalizer.
2. Listen for the patterns. Write down for each part of the song how strong it is, and which dance fits: a sway in the intro, small steps in
   the groove, wide arms and kicks after the drop, slow motion in the break.
3. Choose at least eight dances of about five seconds for a song of three minutes, each with moves that differ at first sight. Write down
   which move comes in which part: a move loops inside its part, and comes back in two other parts at most.
   Plan the long solo with the most care, since no loop hides a dance that does not fit the music. Choose the dance and its place together, before
   anything is filmed: take three guides or more, and measure each one against the song:

   ```bash
   .venv/bin/python scripts/song-videos/match_dance_to_song.py <folder> <guide id> ~/projects/mvs-sp/temp/loved/<song>.json --zero <second of beat 0>
   .venv/bin/python scripts/song-videos/match_dance_to_song.py <folder> <guide id> ~/projects/mvs-sp/temp/loved/<song>.json --zero <second of beat 0> --beats <beats of the solo's part>
   ```

   The first call names the parts of the song that are as lively as the dance. Of these, take one with room for her alone, such as an
   instrumental solo or the time after a drop. The second call lays the dance on the beats of that part: a dance of this length seldom keeps one
   beat, so the clip runs a little faster or slower from one strong point to the next, between 0.8 and 1.25 times its own speed. Compare the
   guides by their share `on beat` and look at each one: take the one with the highest share whose moves also differ from each other. The match
   does not have to be perfect.
4. Choose one effect for each part of the song and two or three great moments, each with a reason in the song.
5. Compare the stage with the designs in `design-playbook/index.md`, and change what a viewer has seen in another one.

**Go on when** each part of the song has its dance, its number of dancers, its view and its effect, and no two parts next to each other share
all four.

## Dances

1. Choose outfits no earlier dancing video had, two or three that differ from far away, and let the dancer change them on the beat.
   Refuse one that shows a brand's mark, such as three stripes, or that a viewer knows from a film. Clothes that fly, such as a wide
   skirt, need a guide who wears the same kind. Draw the dancer standing, seen from the front, arms hanging, whole from the hair to the shoes, on a plain light grey ground with free
   space on every side. Draw two and keep the better one:

   ```bash
   bash scripts/song-videos/try_picture_models.sh <list> h3-image 1 768x1344 <folder> <picture ids>
   ```

2. Find the dancer of a longer clip with `scripts/song-videos/cut_out_dancer.sh`, and lay that dancer alone on plain grey with
   `scripts/song-videos/lay_guide_on_grey.py`; `--near` gives the view for her face. When the guide's
   dancer wears dark clothes or has long dark hair and yours does not, add `--light`, whatever colour your dancer wears, or the guide's clothes and
   hair come back over hers. Neighbours who touch the dancer come along: take another
   part of the clip then. Choose a guide clip for each dance: about five seconds of one person who dances whole in the picture, filmed by a camera that stands
   still. Write down its page and the licence that page names. For a video that goes public, take a dance you filmed yourselves or one from
   a free video library first; the user decides about a clip whose page names no licence.
3. Write each dance into the list's `scenes` with its `guide`, its `picture` and `"size": "576x1024"`. The words begin with
   `motion_transfer:`, describe the dancer, and tell the moves in their order. Add one line for each to
   `internal/works/song-visualizer/scenes-to-film.txt`, and film:

   ```bash
   .venv/bin/python -u scripts/song-videos/film_listed_scenes.py --card 0
   ```

   Film the long solo in one take: a guide of 12 to 14 seconds without a cut, in which one person dances whole in the picture and faces the
   camera most of the time, and `"seconds"` as long as the guide. The video model films 15 seconds at most. Never join the solo from shorter
   clips. Parts of it may be looped elsewhere in the video. Run `match_dance_to_song.py` with `--beats` again on the filmed clip, and
   put its start, its end and its `onBeat` list into the solo's move: the filmed dancer can move a little earlier or later than the guide.
4. Lay every third frame of the clip under the same frame of its guide. The dancer wears the clothes of the standing picture in all of them:
   film the dance again when the clothes of the guide's dancer come through. Look at six frames at full size: the same face, two arms, two legs,
   whole hands where they are slow, the feet on the floor. Then cut the face out of every frame of each move you want to play, and lay them
   side by side: a fast turn of the head can break the face for three to twelve frames, or the hair can hide the whole head like a flat hat,
   which six frames do not show. Let the move begin or end beside those frames. Leave out a move seen from behind with raised arms or a raised
   leg: her head goes under in it, and small, in a row or made of sparks she looks like a body with limbs and no head.
5. Write down the moves of each clip that can be looped: the second where a move starts, the second where the body is back in the same pose,
   and the second of its strongest point. After you cut the dancer out, this prints the loops with the jump at their seam, the seconds in
   which the dancer moves least, those in which the picture's edge cuts a hand or a shoe off, the height of the floor and of the dancer.
   Take a loop whose seam is 40% or less. Where a clip has none, play a move forward and backward between two seconds of least movement.
   Give each clip its own size from the dancer's height, so that the dancer stays as tall when the move changes:

   ```bash
   .venv/bin/python scripts/song-videos/find_dance_loops.py <folder> <clip ids>
   ```

**Go on when** each dance has at least one move that ends in the pose it began with, and no fault in it that a viewer would see.

## Loops

1. Cut the dancer out of every clip, so that the stage shows behind the body, between the arms and between the legs.
2. Lay each move on 2, 4 or 8 beats of the song, with its strongest point on a kick. Play it faster or slower for this, between 0.7 and 1.4
   times its own speed. Never change the song.
3. Close each loop. When the last pose is not the first one, play the move forward and then backward, or turn the dancer round (left becomes
   right) at the pose in the middle. Begin and end such a move at frames that show her face: it stands still for a moment at both ends, so a
   back or a hidden head there is seen twice as long.
4. Change something at the end of every 8 or 16 beats: the move, the view, the side, or how many dancers there are.
5. Let the dancer move faster when the song does, and slowly where it calms down.
6. In the wide video, fill the width with the stage and with a row of dancers. In the tall video, one dancer fills the height.
7. Test the plan: `node scripts/song-videos/check_dance_plan.mjs ~/projects/mvs-sp <effect> --beat=<seconds between two beats> --moves`. It
   names each move that comes in more than three parts of the song, too few dances, a move nobody dances, and a video without its long solo.
8. Let the dancer stand where the dancer dances. A looped clip shows no steps that carry the body on, so a dancer you push from one place to another
   looks as if somebody picked them up and moved them. To bring the dancer to another place, use one of these, or two together:
   - hide the feet: a near shot that ends above the knees, or smoke or a part of the stage in front of them;
   - let the dancer appear there on a beat: out in one place, in at the other, or a cut to another view;
   - lay an effect over the change: a body of light, sparks or laser lines that breaks up here and forms again there, a flash, a wave of light.

   Move the camera when only the view shall change. The same holds for the copies in a row, a ring or a crowd: a new one appears in its place and
   never slides into it, and the camera turns round a ring, never the ring itself.
9. Test it: `node scripts/song-videos/check_dancer_places.mjs ~/projects/mvs-sp <effect> <song>` draws the whole song small, wide and tall, and names
   each part in which a dancer is pushed over the ground with the feet in the picture.

**Go on when** both checks say `RIGHT`, 10 frames a second across each end of a loop show one movement that goes on, and each strongest point lies on a kick.

## Sound and light

1. Let a part of the stage play the song: each light or bar goes as high as its own sound is loud.
2. Give the kick, the hi-hat and the bass a thing each that one sees: the floor jumps, thin beams flicker, the dark breathes.
3. Let light of the stage fall on the edges of the dancer's body, and put a shadow or a reflection under the shoes. Otherwise the dancer
   looks pasted on.
4. Draw stills of every part, wide and tall:

   ```bash
   bash scripts/song-videos/draw_stills_on_pc.sh <effect> <song> stills.mjs --features <song> --stills 5,20,40 --size 1920x1080 --card 3060
   ```

**Go on when** no still cuts off the dancer's head or shoes by accident, and a still on a kick differs at first sight from one just before it.

## Great moments

1. Start each one on the first beat of a drop. `song.findLiftBeats()` names the drops.
2. Change how one sees the dancer: a crowd of copies that dance in a wave, a body made of light or sparks, time that nearly stands still while
   the camera flies on, a ring of dancers seen from above.
3. Take two or three for the whole song, each one only once, and go back to one dancer after it.

**Go on when** each great moment stands out beside five calm stills at the size of a thumbnail.

## Song draft

- Listen with the picture and count: the strongest points of the dance lie on the kicks from the first to the last loop.
- Lay 10 frames a second of every loop's end side by side. Send the draft back when the body jumps.
- Run `check_dancer_places.mjs` ("Loops", step 9) on the scene as it was drawn. Send the draft back for each part it names, and for each place where
  a dancer slides, floats or is carried without a step, also one the check did not name.
- Lay two frames a second of the whole draft on sheets, about 240 pixels wide each. Send the draft back when you cannot tell at once in one of
  them where a dancer's head is.
- Look at the edge of the cut-out dancer at full size in the darkest and in the brightest part: no grey rim, no missing hand, no missing shoe.
- Send the draft back when the same loop, view and effect stay for more than 16 beats, or when one move comes in more than three parts of the
  song: film new dances for the others.
- Time the long solo on the draft. Send the draft back when she dances less than 12 seconds without a loop, a cut or another view, or when a
  second dancer stands in it. Then watch it with the music, and compare the seconds of its strongest points with the kicks: send the draft back
  when the dance runs beside the beat, or when she jumps in a calm moment and stands still in a loud one.
- Go through "What every video of this style keeps" and write the second of the draft beside each part. Send the draft back when one is
  missing.

## Song video

- **Texts:** write the three upload texts by hand, in the shape of another song's. Each chapter lasts at least 10 seconds, or the upload is
  refused: join a shorter one with the next. Name the maker of the dance when the guide clip is
  somebody else's and its use is allowed. The credits say "an AI picture model" and "an AI video model", and hold no line on how the dancer was
  cut out of her clips.
- **Label:** the video goes up with the label for AI-generated content on every channel, since the dancer looks real.
- **Playbook:** give the stage a page in `design-playbook/`, and each new effect a page or a section in `design-playbook/effects/`.

## How long it takes

| Work | Time |
| --- | --- |
| One dance of five seconds with a guide clip, 576 x 1024 | about 17 minutes on the RTX 5060 Ti |
