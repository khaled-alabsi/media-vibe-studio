# Style: fractal dive

Fits: techno and psychedelic techno, as a long video and a Short: one flight that never stops and is never cut, into a world in which the
same form opens again and again inside itself. Light, colour and form move with the song. Leave it for songs whose words tell a story, since
a fractal shows no people and no events of a life.

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template, since each song gets a fractal of its own. Its example is `design-playbook/endless-fractal-dive.md`: read it to
its last line before the first step. It lists every dive that exists, and holds the steps for a fractal with a formula of its own.

**The goal:** the viewer never gets bored and always wants to see more: new colours, a new design, a new world.

## What the viewer sees

1. **One unbroken dive** from the first to the last second.
2. **Several worlds, each with a design of its own:** another matter, another form and other colours, as if each were another video. Each is a place
   nobody can name, mostly in deep shadow and coloured mist.
3. **Something half seen at the side,** to which the camera swings over and into which it dives. It is new when it comes.
4. **The next world inside a thing of this world:** behind the lit window of one house, in a drop of honey, in the pupil of a small creature. Each
   dive goes into another kind of thing.
5. **Colours that slide into each other** as on oil or on the wing of a beetle.
6. **Two or three great moments on the way:** the world changes its matter, while the flight goes on.
7. **The artist's name once,** small, in the last seconds.

## What works

- The flight travels: it leaves the middle, swings in one slow curve to a place far to the left, the right, above or below, and dives into that place.
- Between two such dives the eye is calm and turns at most about 0.35 to a side, so the viewer can sink in and discover.
- A form takes 24 beats to grow into the next one.
- Light comes from inside the forms, and pulses of it run through them on the beat.
- One thing of known size is met again and again, so one feels how large the world is.

## What to avoid

| Never | Because |
| --- | --- |
| A cut, a jump to another view, a stop or a look back | the viewer is torn out of the dive |
| The artist's name during the dive, or more than once | it distracts |
| Things of home: a flower, a rope, a jewel | the world shall stay alien |
| The same view for three minutes | nobody waits for what comes next |
| One design for the whole video, in which only the colours change | the next world is no surprise |
| A camera that only falls straight ahead into the middle | it stands almost still from left to right, and one place is all one ever sees |
| A round gate that opens in the middle and is flown through, or one same way into every new world | the viewer knows the pattern after the second time, and it gets boring |
| Fine sand, flicker or brown mud far away | the detail must end at the size of a pixel, and far forms get glowing veins |
| Fourfold forms seen straight from the front | they read as a cross |
| A fractal an earlier video used | each song has a kind of its own |

## How it is drawn

One program for the graphics card, a fragment shader, works out the colour of every pixel from a formula. No picture model and no video
model takes part. Your file is `song_visualizer/scenes/<effect>.js` in `mvs-sp`. The shared kit `song_visualizer/kit/foldworld-*.js` flies
the dive, and your file brings the matter, the light and the great moments.

## Song idea

1. Take a matter from the words of the song: skin, bone, glass, metal, cloth, stone, water. Write it down in one sentence ("rings of black
   magnetic liquid that stands up in spikes").
2. Look for it in the lists of `design-playbook/endless-fractal-dive.md`, "Videos in this design". Choose another one when a dive has it.
3. Make it alien. When the first word for it is a flower, a rope or a jewel, change its surface and its light.
4. Choose five sets of colours, one for each part of the song, and one light that comes from inside the forms.
5. Choose three great moments in which the whole world changes: the liquid turns to copper, all lids open, the walls catch fire.
6. Choose the thing of known size that comes again and again.
7. Give the video several worlds, at least four for a song of three minutes, and do the points 1 to 4 for each of them: its own matter, form, colours and
   light. ❌ One town in five colours. ✅ A town of houses at night, then a world of glass, then one of living skin.
8. Choose the place through which the camera goes into each next world, one about every 25 seconds. Write for each: the thing of this very world that holds the
   next one, where it stands (left, right, above, below), and what one sees in it from afar. Take each kind of thing once. In a world of
   towns: the lit window of one house, the mouth of a chimney, a puddle that mirrors another sky, the glow of one street lamp.

**Go on when** nobody could take a sentence for a dive that exists, a stranger would take the worlds for different videos, no thing stands twice in the list
of places, and none of them is a gate that belongs to nothing.

## Fractal world

1. Search 40 worlds, and look at one picture of each. Both commands run from the folder of `mvs-sp`:

   ```bash
   node song_visualizer/search/fold-search.mjs worlds 7 400000 40 temp/foldworld/worlds.js
   bash ~/projects/media-vibe-studio/scripts/song-videos/draw_stills_on_pc.sh foldworld <song> stills.mjs --study worlds
   ```

2. Choose one with large forms and open room between them. Search the four worlds that go with it:

   ```bash
   node song_visualizer/search/fold-search.mjs circle temp/foldworld/worlds.js <number> 1 4000
   ```

   A "least unlike" of 0.6 or more keeps the view changing through the whole song.
3. Copy the scene of a finished dive, such as `scenes/ferroskin.js`, to `scenes/<effect>.js`, and give it your circle of worlds.
4. Read `narrowest` in the stills' `--facts`. Under 0.05 the eye flies into a form, and the picture is empty there: choose another circle.

A song that needs a formula of its own gets `kit/<effect>-forms.js` and `kit/<effect>-render.js`, built as `kit/fractal-forms.js` and
`kit/fractal-render.js` are, by the steps in `design-playbook/endless-fractal-dive.md`.

5. Fill the picture with the world from edge to edge. When the form you fly to hangs in the mist like a ball, or a third of the picture is empty,
   bring the eye closer (`lens` smaller) and turn it into the form (`lift`, `sideways`), in both shapes.
6. Let the flight move from the first second, in a quiet intro too (`pace`): draw a still every 2 seconds of the first 20, and make it faster until
   the form ahead has grown to twice its size within 10 seconds.

**Go on when** the way is free from the first to the last second, no still leaves a third of the picture empty, and two stills 0.04 seconds apart look the same at three places where the
world begins again.

## Fractal matter

1. Write the surface in `relief` (how deep or high it is) and `matter` (its colour and light). Keep the relief under 0.06 of the form's size.
2. Leave most of the picture in deep shadow and coloured mist. Let the light come from inside the forms.
3. End every detail at the size of a pixel, and let far forms sink into the colour of the mist. Otherwise they turn to sand and flicker.
4. Look at single stills at 1920 x 1080. A sheet of small pictures hides sand.

**Go on when** a stranger cannot name what the stills show, sees no sand, no brown mud and no cross, and thinks of no part of a body.

## Sound and light

1. Lay 64 lights, threads, spikes or lids into the forms. Each one follows its own pitch, from low to high.
2. Let the kick push the flight on and send a pulse of light down to the smallest form.
3. Let bass, middle and high change the angle, the size and the place of the folds, slowly.
4. Take every number of the camera from a smooth function of the time.

**Go on when** a still just before a beat and one just after it differ at first sight, and three stills 0.2 seconds apart show one movement.

## Great moments

1. Start each one on the first beat of a drop. `song.findLiftBeats()` names the drops, and `song.findExtremeSpans(0.9)` the loudest parts.
2. Change the whole world for 8 seconds or longer while the dive goes on: no cut, no stop, no look back.
3. Close it as softly as it opens.
4. Show the artist's name once, small, in the last seconds.
5. Lead the camera into each place of the list from "Song idea": `design-playbook/endless-fractal-dive.md`, "Worlds inside things", says how.

**Go on when** a still from the middle of each moment stands out beside five calm stills at the size of a thumbnail, and a stranger who sees six stills of one
dive into a place names the thing the camera goes into ("a window").

## Song draft

- Before the draft, measure one picture with the stills' `--time`: under 90 milliseconds at 1920 x 1080 on the RTX 3060.
- Lay two frames a second of the whole draft on sheets, about 240 pixels wide each. Send the draft back when a third of the picture stays empty for more
  than 5 seconds, or when ten frames beside each other look the same.
- Write beside each dive into a place: its second, the side it lay on, the thing, and the design of the world behind it. Send the draft back when the camera goes
  to the same side three times in a row, a thing comes twice, two worlds share a design, a new world comes through a round gate in the middle, or
  more than 35 seconds pass with no dive to a new place. Watch it once as a viewer, and send it back at the first moment you would switch off.
- Look at 10 frames a second of every change. Look for a cut, a jump, an empty picture, and a view that stays the same for longer than half a
  minute.

## Song video

- **Texts:** write the three upload texts by hand, in the shape of another dive's.
- **Label:** a dive gets no label for AI-generated pictures, since a formula draws it.
- **Playbook:** add a row to the lists in `design-playbook/endless-fractal-dive.md`. Only a new way of building a fractal gets a page of its
  own.
