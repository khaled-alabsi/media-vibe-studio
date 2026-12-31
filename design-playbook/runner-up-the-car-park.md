# Runner up the car park

A small, sturdy woman of about fifty has had a bad day, ties her shoes and runs up through an empty car park in the rain.
The light tubes on its ten decks play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a whole building as the equalizer, and a run that begins with the laces of a shoe.

Its effects have pages of their own, with their code: [dust, mist and rain](effects/embers-dust-mist-and-wind.md),
[the tubes that play the song](effects/lights-that-play-the-song.md),
[the ground that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Bad Day Good Legs | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=1VX-z9Dr71I), [Short](https://www.youtube.com/watch?v=_w5M1Ecu7nc) |

## Inspiration

- **The words of the song:** "I spilled my coffee, I missed my bus" and "Get out! Get out! Out of the chair!"
- **A real thing of the place:** a car park at night is a stack of lit floors, and each floor is a line of light.
- **The mood:** an ordinary evening in an ordinary place, which gets better with each deck she climbs.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the car park from inside and outside, and her other pictures from the portrait | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the car park twice,** one deck from inside and the whole building with its ten decks from outside.
2. **Make the dark twin of each by a script from the lit one.** Inside, every tube goes dim and grey (`dark_from`).
   Outside, only the light of the tubes goes and the evening light stays on the concrete and in the sky (`lamplight_off`).
3. **Let the building climb with the song.** Its tubes light up from the deep sounds in the middle, the louder the higher.
4. **Let the deck run away from us,** with the deep sounds near us and the high ones far off (`depth`).
5. **Start with the shoe.** She squats, pulls the laces tight and gets up with her hands on her knees, and the same scene comes
   back after the quiet part, before "Run!".
6. **Give the roof its own light.** The rain is over, the sun comes out under the clouds, and she lifts both arms.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | on the building from its middle outward, on the deck from near to far |
| Loudness | how many decks are lit |
| Beat | the pictures change |
| "Breathe in, breathe out" | her face, then the laces, without the drums |
| Guitar solo | the tubes and the run, no face |
| Last chorus | the fastest changes of the film |
| End | she stands on the roof in the sun |

## What to look out for

- **Her trousers change their length from picture to picture.** Name every piece of clothing in every prompt, with the
  place where it ends ("to the middle of her thighs").
- **Lamps hang in the open sky of the roof** when the words for the look of the film name the tubes. Give the roof words
  of its own for its look, without them.
- **Her face gets younger and thinner in the pictures of her whole body.** Describe the face in every prompt, and lay all
  faces side by side before the first scene is filmed.
- **The building's walls switch on in upright strips** when its dark picture is darker all over. Take only the lamplight
  off.
- **A woman who kneels to tie a shoe gets a third leg.** Let her squat with both feet side by side.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/parkdecks.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Two runners on the two ramps of the building, who meet on the roof.
