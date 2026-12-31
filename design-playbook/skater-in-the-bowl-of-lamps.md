# Skater in the bowl of lamps

A woman of about forty learns to ride a skateboard in a huge concrete bowl at night. She falls, gets up and drops in
again, and the rows of lamps in the floor play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a floor that is an equalizer in lanes, and a beginner whose falls are told by how she gets up.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the floor that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the floor](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Fall Down Better | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=4-nS-g4rggw), [Short](https://www.youtube.com/watch?v=R_ik_-nUg3k) |

## Inspiration

- **The words of the song:** "I tried the ramp and I kissed the ground" and "Get up, get up, my elbow said!"
- **The turn of the song:** "Down again. Up again", with drums and voice alone. She kneels beside her board, raises her
  head and stands up.
- **The colours:** black night, grey concrete, warm white lamps, and one cobalt blue, her undershirt.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman, alone and on her board | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the bowl with its lamps off, and her shout | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the bowl twice with the same camera,** once with every lamp in the floor burning and once after a power cut.
   The lamps lie in straight rows from the far wall to us.
2. **Give each row a sound of its own** (`isLanes`), the deep ones in the middle. The louder the sound, the nearer its
   light comes to us.
3. **Draw the view over the edge,** straight down the wall to the floor of lamps, for the moments before she drops in.
4. **Name every piece of her clothes in every picture:** no sleeves, shorts above the knees, grey shoes.
5. **Film the ride from the front, from behind and through a curve,** and the drop from the edge toward us.
6. **Never show the fall itself.** She kneels on the ground beside her board, breathes, looks at us and stands up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the rows of lamps, the deep sounds in the middle and the high ones at the sides |
| Loudness of each sound | how far its light runs toward us |
| Beat | the pictures change |
| "Down again, up again" | she kneels, raises her head and stands up |
| Last chorus | the fastest changes of the film |
| End | first morning light, and she holds her board over her head |

## What to look out for

- **A picture model draws two skateboards or stands her across the road.** Say that the narrow front end of the board
  points at the camera, or away from it, and that both shoes stand on the one same board.
- **A close picture that shows no feet leaves the board out.** Say that it is outside the picture, or it stands
  upright before her body.
- **The light of a row ends in a hard wedge on the floor.** Give the bowl `curtain: 0.22` beside `isLanes: true`:
  neighbouring sounds flow into each other, and the light ends softly.
- **The bowl with its lamps off has another colour than the lit one.** Make it from the lit photo when you pack the
  pictures (`"dark_from": {"bowl-dark": "bowl-lights"}`), and both floors match.
- **Lamps behind her and the morning sky burn out to white.** Set `glow: 0.26` and `glowFrom: 0.9` for the film, and
  `light` between 0.74 and 0.8 with `lamp: 0` for the scenes on her knees and at sunrise.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/skatebowl.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A swimmer in a dark pool whose lanes light up under the water.
