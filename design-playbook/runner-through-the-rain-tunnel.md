# Runner through the rain tunnel

A woman of about fifty-five is the last one of a long run and will not stop. She runs along a coast road in
the rain and into a long round tunnel, whose rings of lamps play the song. At the end she stands in the
first sun with both arms up.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[strongman before the furnaces](strongman-before-the-furnaces.md). This page holds what is new in it:
a tunnel as the equalizer, a runner seen from behind in real running steps, and a scene in which she nearly gives up.

Its effects have pages of their own, with their code: [rain dust and mist](effects/embers-dust-mist-and-wind.md),
[the rings that play the song](effects/lights-that-play-the-song.md),
[the wet road that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the steps on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the road](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Too Late to Quit | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=1w1fp9HvfXA), [Short](https://www.youtube.com/watch?v=0h0Lyo0ghmw) |

## Inspiration

- **The words of the song:** "My shoes are wet and my knees are blue" and "Don't sit down!"
- **The bridge:** "Left foot, right foot". She hangs over her knees in the rain, raises her head, and on "Go!" she runs again.
- **The colours:** cold blue rain outside, warm orange lamps inside.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the runner, the coast and the tunnel | MiniMax H3-Image Community License |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the tunnel from the middle of the road** with every ring of lamps burning, and once more with all of them dark.
2. **Tell the kit where the nearest and the farthest ring stand** (`depth`). The deep sounds light the near rings, the high ones the far rings.
3. **Draw the coast road** with the mouth of the tunnel glowing at its end.
4. **Draw her moments** from one portrait: running toward us, running away, in the rain, bent over her knees,
   and with both arms up.
5. **Film her scenes from these pictures,** the shout as a second take of the run in the rain, and two moments in
   which her run gets slow and the camera flies round her.
6. **Measure the steps of each run** and lay one step on each beat, two where the song is fast.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the rings of lamps, from the near ones to the far ones |
| Beat | a foot lands |
| Fast parts | she takes two steps on each beat instead of one |
| Drop | every ring burns for a second, then the song plays them again |
| "Left foot, right foot" | she hangs over her knees and breathes |
| "Go!" | she raises her head and stares at us |

## Values that worked

- **The run toward us:** eight steps from second 0.333 to 3.146 of the clip.
- **The run into the tunnel:** ten steps from second 0.662 to 4.12.
- **The camera's circle round her slow run:** second 0.1 to 3.7 of the clip in twelve beats, 3.7 seconds. It goes from her
  back to her face and round to her back.
- **The second slow run, from her face to her back:** second 0.05 to 3.3 of its clip, twelve beats too.
- **Two speeds:** `paces: [1, 2]`. The song has 194 beats a minute, and the film counts every second one.
- **The longest shot of each run in the fast parts:** 3 beats in the rain, 4 toward us and 5 into the tunnel. The clip would start again after that.

## What to look out for

- **A photo of her that stands still looks as if the video had stopped.** Let her run on, or slow her run while the camera
  [flies all the way round her](effects/filmed-scenes-on-the-beat.md).
- **A run from behind comes out in slow motion.** Ask for live television pictures in real time and for
  fifteen short quick steps in five seconds.
- **Arms that come down through a bright sky turn dark blue and double.** Let them stay up.
- **Her fists near the upper edge:** hold the top of the picture (`isTopHeld`) and push the camera very little.
- **Both raised arms in the tall video:** the middle of the wide picture cuts them off, so film this scene once more from a tall picture.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/raintunnel.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another place with rings or rows of light that run to one point: a ski tunnel at night, or an avenue of lanterns.
