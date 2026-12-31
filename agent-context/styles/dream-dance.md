# Style: dream dance

Fits: slow, dreaming songs such as psychedelic rock and soul, as a long video and a Short. One world grows in 3D, one dancer moves through it as
slowly as the plants open, and a few filmed close views show the same world from very near, so that one no longer sees where the drawn world ends
and the filmed one begins. Take `dancing-music` for techno, and `3d-world` for a song with no place for a dancer.

Concept: `music-video` (`agent-context/concepts/music-video.md`). Tastes: none yet.

This style has no template, since each song gets a world of its own. Its example is `design-playbook/dancer-in-the-garden-of-embers.md` with its
scene `emberdance.js`: read the page before you plan a video, for how the three kinds of picture meet, and never copy its garden.

## What the viewer sees

1. **A world that grows.** A garden, a lake, a wood or a hill from the song's words. Something in it opens, rises or lights up with every slow
   beat, and the world is larger at the end than at the start.
2. **One dancer,** the project's own singer, `assets/presenters/young-woman-nova.png`, in long thin cloth that floats behind her moves.
3. **A world that answers her.** Light spreads from her feet, things open round her, and something of the place trails behind her hands.
4. **Filmed close views,** 3 to 4 seconds each: an opening bud, a hand at a leaf, a face, a drop.
5. **One colour of the air for each part of the song.**
6. **The artist's name once,** small, on a thing of the world.

## What every video of this style keeps

1. **One long solo of 12 seconds or more,** one filmed dance in slow motion without a cut, in the song's instrumental solo.
2. **The breath:** in the quietest part the picture goes nearly dark, and one or two close views stand there.
3. **Three of her at different depths of the world,** each one slow beat later than the one before.
4. **One great moment seen from above,** in which the world itself becomes a flower, a ring or a wheel and holds her many times.
5. **Changes as soft as smoke:** a close view dissolves in and out from its middle to its edge. Nothing is cut on every beat.
6. **A mirror under her feet:** water, wet ground or ice, so that she stands in the world and not before it.

## What to avoid

| Never | Because |
| --- | --- |
| A techno move, a jump on each kick, a loop of two beats | it breaks the dream |
| A cut on every beat | a slow song needs a picture one can stay in |
| A close view of a thing the drawn world does not have | the viewer then sees two videos |
| More than five close views in a minute | the filmed clips then carry the video instead of the world |
| A leg thrown high towards the camera in a dress | one looks under it |
| A soft, wet thing in red or pink | it looks like flesh |
| The world, the dance or the clothes of an earlier video | each song gets its own |

## The video's list

`internal/works/song-visualizer/sport-style/<song>.json`, below called `<list>`, holds the dancer's standing picture (`jobs`) and every dance and
close view (`scenes`) with its words. Copy `slow-fire-garden.json` in the same folder, whose scenes show the form.

## Song idea

1. Take the place from the song's words, and write in one sentence what grows in it and what its light is.
2. Look for the place in `design-playbook/index.md`. Change it when a video has it already.
3. Find the slow beat. The measured beat can be twice the one a listener feels, and everything large follows the slow one.
4. Write down for each part of the song the colour of the air, where she is, how near the camera comes, and what grows.
5. Choose the place of the long solo (the instrumental solo), of the breath (the quietest part) and of two or three great moments (the song's own
   loudest places, since a gentle song has no very loud ones).
6. Choose the clothes: thin cloth with long sleeves or a wide hem, in the one colour the world does not have.

**Go on when** each part has its colour, its view and something that grows, and no two parts next to each other share all three.

## World

1. Build the one thing that grows first, alone, in five stages from closed to open, in grey light. Go on when it looks like a real one, with
   veins, bark, frost or dew.
2. Give it its light, then build the world round it: a near, a middle and a far distance, each with things worth looking at.
3. Close the place with hills, trees or mist. Let one see the ground in every view.
4. Leave a flat, mirroring stage of about ten steps free for her, with the thing that grows all round it.
5. Let the camera flow. It takes at least 8 seconds for one way, and never turns round on it.

**Go on when** stills of all parts look like different hours of one world, and a strip of 12 stills over 6 seconds shows growth in every still.

## Dances

1. Draw her standing in the new clothes, seen from the front, whole from the hair to the shoes, on plain light grey, with flat shoes or bare feet.
2. Choose guides of slow dances from a free library: long arms, slow turns, a bend like a stem in the wind. For a whole song film at least six of
   about five seconds and one solo of 12 to 14 seconds without a cut. Use none that an earlier video had. The guide's dancer wears loose or long
   clothes too.
   Give at least three of the six her whole body down to the shoes: a dance filmed down to the hips fits only a near shot.
   Film one or two as a gesture from the song's words (she kneels and touches the water, warms her hands with her breath), with no guide clip.
3. Film them, and check them, as `agent-context/styles/dancing-music.md`, "Dances", says.
4. Look at both sleeves in every frame of a turn: the video model can lose the far one. Leave out frames in which one looks under the dress, with
   `keep` in the list, before the clip is packed.

**Go on when** each dance has at least 3 seconds without a fault, and the solo has 8 seconds or more.

## Filmed close views

1. Choose ten to fourteen for a whole song, and tie each one to the drawn picture before or after it by the same thing in the same place of the
   picture: a drawn bud opens at the right, and the filmed bud opens at the right.
2. Draw each start picture in the colours of the drawn world at that second: lay a still of the drawn world beside it before you film.
3. Film one slow deed in each: a bud opens, her hand touches a leaf and its light runs into her sleeve, a drop falls, she opens her eyes.
4. Show at least two with her face and two with her hands, in the clothes she dances in.

   ```bash
   .venv/bin/python -u scripts/song-videos/film_listed_scenes.py --card 0
   ```

**Go on when** a still of the drawn world and the close view beside it have the same colours and the same kind of thing.

## Loops

1. Cut her out of every clip, so that the world shows through between arm and body.
2. Play each clip once, or once forward and once back, at 0.5 to 0.8 of its own speed. The cloth floats, and one clip fills a longer part of
   the song. Draw frames in between for it (`scripts/song-videos/add_between_frames.sh`), and draw them a second time for a move under 0.6 of its
   speed: a fast hand shows double there.
3. Lay the strongest point of each move on a slow beat. A move lasts 8 to 20 slow beats, and comes in at most three parts of the song.
4. Begin and end a move played forward and back at frames that show her face.
5. Place her on the mirroring ground, with her picture in it, and let the light of the world lie on the edge of her body.
6. Show a dance filmed down to the hips only in a shot whose lower edge cuts her above the clip's own end (`findNearView` and `NEAR_BODY` in
   `kit/dream-stage.js`), never in a wide view, from above, or with a mirror image: half a body would stand in the world. Take the seconds in which her face is free
   and her hands stay inside the clip.

**Go on when** nobody sees where a move begins again, and her feet stand on the ground in every view.

## Sound and light

1. Let a ring of light run from her feet over the ground on each slow beat.
2. Give the 64 pitches a thing of the world each: reeds, lamps, blossoms, icicles.
3. Let one kind of light trail behind her hands, and fade with the song.
4. Let the world breathe in the quiet part: all lights sink, then rise with the first drum.

**Go on when** a still on a slow beat and one just before it differ at first sight.

## Great moments

1. Let each one grow for a bar before it opens. It lasts 8 seconds or longer, is large and gentle, and has no flash.
2. Take one from above, one in which something winds round her, and one in which the whole world changes its light.
3. After each, go back to her alone.

**Go on when** each great moment stands out beside five calm stills at the size of a thumbnail.

## Song draft

- Look at every close view with the second before and after it: the colours fit, and the same thing is at the same place.
- Look at 10 frames a second of each end of a move.
- Time the long solo: one dance of 12 seconds or more, with no cut and no second dancer.
- Look for a thing that a stranger takes for flesh, an eye or an animal nobody meant.
- Go through "What every video of this style keeps" and write the second of the draft beside each part.

## Song video

- **Texts:** write the three upload texts by hand, in the shape of another song's. The credits say "an AI picture model" and "an AI video model",
  and hold no line on how the dancer was cut out of her clips.
- **Label:** the video goes up with the label for AI-generated content on every channel, since the dancer looks real.
- **Playbook:** give the world a page in `design-playbook/`, and each new effect a page or a section in `design-playbook/effects/`.

## How long it takes

| Work | Time |
| --- | --- |
| One dance of five seconds with a guide clip, 576 x 1024 | about 17 minutes on the RTX 5060 Ti |
| The solo of 12 seconds | about 57 minutes on the RTX 5060 Ti |
| One close view | about 7 minutes on the RTX 5060 Ti |
