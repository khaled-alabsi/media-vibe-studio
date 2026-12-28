# Two runners in the quarry of fire

A tall, strong woman finds a thin young man who has given up at the foot of a high wall, pulls him over it,
and from then on they run side by side through a quarry at night. Iron bowls of fire play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
two athletes in one film, and a story in which one helps the other.

Its effects have pages of their own, with their code: [embers, dust and mist](effects/embers-dust-mist-and-wind.md),
[the fires that play the song](effects/lights-that-play-the-song.md),
[the track that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Borrow My Courage | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

## Inspiration

- **The words of the song:** "You're sitting there with your head in your hands" and "Hey, you! Take my hand!"
- **A real thing of the place:** a quarry is cut in terraces, so fires on its steps stand in rows one above the other.
- **The music:** two guitars answer each other in the solo, as the two runners do in the story.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the track, the terraces and the other pictures from the portrait | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and embers | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the track and the terraces with every bowl burning.**
2. **Make the dark twin of each by a script from the lit one** (`dark_from`).
3. **Let the track run away from us,** with the deep sounds near us and the high ones far off (`depth`).
4. **Let the terraces climb** from the deep sounds in the middle, the louder the higher.
5. **Show him alone first.** He sits at the wall with his head in his hands, then he looks up.
6. **Put the hand on "Take my hand!",** and from there on show both of them in every running picture.
7. **End beyond the last wall** in the first sun, with both of them.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | on the track from near to far, on the terraces from the middle outward |
| Loudness | how high the fires climb |
| Beat | the pictures change |
| "Can you stand? I can stand!" | the two of them, with drums and voice |
| Two guitars that answer each other | the fires, no face |
| Last chorus | the fastest changes of the film |
| End | both stand in the sun |

## What to look out for

- **The picture model mixes two people.** Name each one's age, hair and clothes in every prompt, and which of them is
  on the left.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/quarrywall.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- He gives his hand to a third runner at the last wall.
