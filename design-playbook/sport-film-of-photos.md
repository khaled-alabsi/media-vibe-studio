# Sport film of photos

A short sport film made of pictures that look like photos: one athlete, one place, night, sweat and hard light from behind. The athlete's steps fall on the beat,
and the light on the horizon plays the song.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Dead Straight Road | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

Nobody Claps is built the same way with moving scenes added, and has a page of its own, [Player in the empty arena](player-in-the-empty-arena.md).

## Inspiration

- **The films shown before a match:** one athlete, few words, quick cuts, light from behind that draws the edge of the body.
- **The words of the song:** each picture is a line of it. Dead Straight Road sings of a white line into the night, a truck like a wall of sound that lifts the
  shirt, and a man at the end of the road who was running back. Those are its shots.
- **Paper theatre:** the place, the athlete and the air are layers one behind the other. When the eye moves, near layers move more than far ones, and a flat picture
  opens like a room.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the athlete and the places | Apache 2.0 |
| BEN3, on the model server | cuts the athlete out of the picture | see the model server's record |
| 4xNomos8kDAT | enlarges each picture four times for the full HD video | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves the pictures, draws dust, fog, sand and light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Read the song.** Its measurements give the beat, the loud and quiet parts and the drops. Write its words beside the times.
2. **Choose the athlete and the place** from the words. Draw three portraits, and keep the one that looks most like a real photo of a strong person.
3. **Draw every other picture with that portrait as the reference,** so that it stays the same person: the face close, the eyes, the body in full movement from the
   front, from behind and from the side, the shout, the rest.
4. **Draw each place with nobody in it.** Give the finished picture back to the picture model and ask for "the same place, nobody in it".
5. **Look at every picture at full size** before it is used: two arms, two legs, five fingers, the same face and skin, no letters, no stranger behind.
6. **Pack the pictures:** cut the athlete out, keep the places whole. `pack_sport_pictures.py` does it from the song's list.
7. **Write the shots.** Each shot names its place, its poses, where the feet stand, where the horizon lies and how the eye moves, once for the wide and once for
   the tall video.
8. **Lay the shots on the song.** Each part of the song gets its shots and a length in beats. A drop always starts a new shot.
9. **Look at stills,** wide and tall, then at a strip of 4 to 10 frames a second of every shot with steps.
10. **Draw a draft** in the small pictures and watch it whole.
11. **Enlarge the pictures** with `enlarge_sport_pictures.sh`, pack them again and draw both videos in full HD.

To put short moving scenes between the photos, follow "Making the moving scenes" in [Player in the empty arena](player-in-the-empty-arena.md).

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Each beat | the athlete takes a step: another pose, or the same one mirrored, hidden in a short smear |
| Kick | the light on the edge of the body flares up, the picture jumps a little |
| Low to high sounds | 24 beams of light on each side of the horizon, each with its own sound |
| Drop | a new shot, a truck, a storm of glowing sand |
| Quiet part | the athlete stands and breathes in the fog, the eye comes slowly closer |

## Values that worked

- **Pictures:** 1344 x 768, about 90 to 160 seconds each on the RTX 3060 beside other work.
- **Two poses make a run:** one strong stride and its mirrored copy, changed twice a beat.
- **Size of a standing athlete:** 0.84 of the picture's height wide, 0.82 tall, so that head, arms and feet stay in the frame.
- **Length of a shot:** 6 to 8 beats in the loud parts, one single shot through a quiet part.
- **The road runs by itself:** the ground of the photo is moved towards the eye from the point where the road ends. No video model is needed.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Shoes close from the side jumped left and right on every beat | the shot is gone; the feet are seen from behind. A pose is mirrored only when it is seen from the front or from behind |
| The runner hung in one pose beside the truck | he takes the same steps there as in the other shots |
| The far man in the fog came nearer without moving his legs | he is mirrored on the beat inside the photo |
| Arms cut by the frame in the tall video | a size of its own for the tall video |
| An orange bar on the horizon of a place | the place was drawn again |

## Where its files are

- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scene of Dead Straight Road:** `mvs-sp`, `song_visualizer/scenes/nightsprint.js`, its pictures `song_visualizer/assets/nightsprint-*.webp`
- **Packing and enlarging:** `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- An equalizer that is a thing of the place, as the lamps on the seats of the arena are in Nobody Claps: the windows of a hall in a thunderstorm, the lamps of a
  stadium, the plates of a rack.
