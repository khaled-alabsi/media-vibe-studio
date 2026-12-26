# Sport film of photos

A short sport film made of pictures that look like photos: one athlete, one place, night, sweat and hard light from behind. The athlete's steps fall on the beat,
and the light on the horizon plays the song.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Dead Straight Road | long video 1920 x 1080 and a Short 1080 x 1920 | in work |
| Nobody Claps | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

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
| Wan 2.2 TI2V 5B with the FastWan LoRA | makes short moving scenes from the athlete's pictures | Apache 2.0 |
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

## Short moving scenes

Since a video model needs minutes for each second of film, it makes four to six scenes of 2 to 4 seconds, and the pictures carry the rest.

1. **Start from the picture that holds the most energy.** A ball held up gives a hard bounce, and a ball on the floor only trembles.
2. **Name a deed with a start and an end,** like "he slams the ball to the floor, it bounces up to his hand". A state like "he hangs in the air" comes out as a still
   picture.
3. **Make the scenes** with `make_moving_scenes.sh`, and look at every fourth frame on one sheet. Leave out the frames in which a ball floats.
4. **Leave out the first four frames,** which are darker than the rest, and paint out the marks and numbers the model likes to put on clothes. `pack_moving_scenes.py`
   does both from the values `keep` and `clean` of the song's list.
5. **Lay the hit on the beat.** Read the second in which the ball touches the floor and the second in which it is highest. The film then plays between these two, so
   that every beat of the song is a bounce.
6. **End a throw on the cut.** The ball that flies at the viewer fills the picture at the very moment the next shot begins.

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
- **A moving scene:** 1248 x 704 at 24 frames a second in 3 steps, 1.5 to 5 minutes for 3 to 5 seconds on an RTX 3060.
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
| A brand's mark and a number grew on the shirt in a moving scene | the spot is painted out in every frame, and the frames where an arm crosses it are left out |
| A scene changed the collar of the shirt halfway | the scene is not used, a photo takes its place |

## Where its files are

- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scene of Dead Straight Road:** `mvs-sp`, `song_visualizer/scenes/nightsprint.js`, its pictures `song_visualizer/assets/nightsprint-*.webp`
- **Scene of Nobody Claps:** `mvs-sp`, `song_visualizer/scenes/nightcourt.js`, its pictures and moving scenes `song_visualizer/assets/nightcourt-*.webp`
- **Packing, enlarging and moving scenes:** `pack_sport_pictures.py`, `enlarge_sport_pictures.sh`, `make_moving_scenes.sh` and `pack_moving_scenes.py` in
  `scripts/song-videos/` of this repository

## Ideas for the next video in it

- An equalizer that is a thing of the place, as the lamps on the seats of the arena are in Nobody Claps: the windows of a hall in a thunderstorm, the lamps of a
  stadium, the plates of a rack.
