# Player in the empty arena

One basketball player trains alone in an empty arena at night. The ball hits the floor on the beat, a small lamp burns on every seat the sound reaches, and short moving scenes from a video model stand between the photos.

It is built as the [sport film of photos](sport-film-of-photos.md). This page holds what is new in it: the moving scenes, the seats that play the song, and the living face.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Nobody Claps | 3:00, 1920 x 1080, and a Short 1080 x 1920 | in work |

## Inspiration

- **The song's words:** "Empty seats and a buzzing light", "Nobody claps, do it again". They gave the place, the one lamp and the training that starts over and over.
- **The turn in the song:** a whisper says "Do you hear that? That's my heart, clapping". So the empty seats light up for him one row after the other, and on the
  last drop the whole arena burns.
- **The sound of a ball in an empty hall:** one hard hit and its echo. It is the kick of the song.
- **Films shown before a match,** in which photo, close face and hard movement change quickly.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the player and the arena | Apache 2.0 |
| Wan 2.2 TI2V 5B with the FastWan LoRA | makes the moving scenes from these pictures | Apache 2.0 |
| BEN3, on the model server | cuts the player out of his pictures | see the model server's record |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light, dust and seats | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Find the song's turns** in its measurements, and write the words beside the times.
2. **Draw three portraits** and keep one. He became a player with long braids, since they swing with every move.
3. **Draw him in the moves of the sport** with the portrait as the reference: ball down, sprint from the side, jump shot, dunk from below, hand on the heart, shout.
4. **Draw each place empty, then once more with a lamp on every seat.** The film shows the second picture only where the sound reaches, so the seats become the
   equalizer.
5. **Write one deed for each moving scene** and make it from the picture that holds the most energy.
6. **Look at every fourth frame** of a scene on one sheet, and keep the seconds that are right.
7. **Lay each scene on the beat** (next part).
8. **Lay the shots on the song:** short ones in the loud parts, long ones where he listens to his heart.
9. **Draw the whole draft** and look at one frame of every second, then at 8 frames a second of the parts with the most movement.
10. **Enlarge the pictures,** pack them again and draw both videos in full HD.

## Making the moving scenes

A video model needs minutes for each second of film. It makes scenes of 3 to 5 seconds, the film uses the best part of each, and the photos carry the rest.

1. **Start from the picture with the most energy.** A ball held up gives a hard bounce, and a ball on the floor only trembles.
2. **Name a deed with a start and an end,** like "he slams the ball to the floor, it bounces up to his hand". A state like "he hangs in the air" comes out as a
   still picture.
3. **Make them** with `make_moving_scenes.sh` from the `scenes` part of the song's list.
4. **Leave out the first four frames,** which are darker than the rest, with `keep`.
5. **Paint out marks.** The model likes to draw a sign or a number on clothes. Name each such part in `clean`, a list of boxes, and look at the clothes in several
   frames of every scene at full size.
6. **Darken strangers.** The model also puts people into an empty hall. Name their place in `darken`.
7. **Pack them** with `pack_moving_scenes.py`.

## Laying a scene on the beat

The film may play a scene faster, slower or backwards. Read two or three seconds off the scene and give them to the shot.

| Kind of scene | What you read off it | What the film does |
| --- | --- | --- |
| A ball that bounces | when it touches the floor, and when it is highest | plays up and back down between the two, so every beat is a hit |
| A deed with one hit | when it hits | runs to that second exactly on the beat |
| A throw at the viewer | when the ball fills the picture | ends on the cut, so the ball becomes the change of the picture |
| A face | from when to when it is right | plays slowly, and each frame melts into the next |

A scene played backwards is a scene of its own: he bows his head, and backwards he raises it and looks at us.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | the ball hits the floor |
| Low to high sounds | the lamps on the seats, from the first row up |
| Drop | the lamp blows out the picture for a moment, then a new shot |
| Quiet part | his chest rises and falls, dust floats, only the eye comes closer |
| Whisper of the heart | one row of seats after the other lights up |
| Last drops | every seat burns, he shouts, wind and dust cross the picture |

## Values that worked

- **Eight moving scenes** in a song of three minutes: dribble, sprint, throw, jump shot, heart, shout, and two living portraits.
- **A scene:** 1248 x 704 at 24 frames a second in 3 steps. One of 5 seconds took about 160 seconds with the RTX 3060 free, and 589 seconds beside other work.
- **Words for a living face:** "teeth clenched, lips pressed together, he lowers his forehead and stares". "Breathes hard" opened his mouth.
- **Longest look at a face that does not move:** two seconds. Every longer one is a living portrait.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| His portrait stood still for up to 5 seconds | two living portraits, filmed from the same pictures |
| He hung in the air for 2 seconds | the jump shot became a moving scene, and he lands on the beat |
| He opened his mouth, and sweat became a thread on his chin | other words for the face, and no running sweat |
| People sat in the empty arena | their seats sink into the dark |
| A number and small signs grew on his shirt and shorts | painted out in every frame, and the part where an arm crosses the number is left out |
| The dunk came out as a still picture | he hurls the ball at the viewer instead |
| The collar of his shirt changed in the jump shot | the scene ends before it changes |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/nightcourt.js`
- **Pictures and moving scenes:** `mvs-sp`, `song_visualizer/assets/nightcourt-*.webp`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`, the moving scenes in `sportfilm-scene.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- More than one deed in a row from the same scene, such as a bar that is lifted, held and dropped on three beats.
- An equalizer that belongs to the sport: the windows of a hall in a thunderstorm, or the burning lanes of a running track.
