# Giant athlete before fire

A giant hooded athlete stands behind a small night gym and fills the picture. Behind him burns a wall of fire that is an equalizer. On the drop the fire bursts
out and his eyes turn red.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Ghost in the Gym | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

## Inspiration

- **The song:** dark phonk for training at night, a hood up, nobody there, a mirror. The athlete is the ghost in the gym.
- **Statues seen from below:** he is drawn from far below and the gym stands small at his feet, so one sees his size at once.
- **Fire as sound:** a flame rises and falls by itself, so it can be an equalizer without looking like one.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the athlete and his two fighting poses | Apache 2.0 |
| FlashHead | makes his face live: it breathes, blinks and turns a little | see the model server's record |
| a cut-out model of the model server | takes the athlete out of his black background | see the model server's record |
| three.js and shaders of our own | fire, sparks, breath, gym, red eyes | MIT |

## Steps

1. **Draw candidates of the athlete** from the waist up, facing us, on a plain black background, with orange light on both edges. Choose one that looks like no
   real person, and mend what is wrong in it.
2. **Draw the poses with that picture as the reference:** fists up, and the roar. Ask for the same clothes, camera and light.
3. **Cut all three out,** and note where the eyes are in each and below which height the picture's sides cut his arms.
4. **Make the face live:** give FlashHead his head and a silent voice.
5. **Pack the living face** with `pack_living_face.py`. It lays the closed mouth of the still picture over every frame, so the lips stay still.
6. **Build the fire** from 28 flames side by side. The bass stands in the middle and the high sounds at both sides, so the highest flames frame his shoulders.
7. **Build the gym** at his feet: racks, plates and dumbbells that hop on the kick.
8. **Plan the song:** the drops, the quiet part and three great moments are found in the measurements, and chance picks the order of the moments.
9. **Check** a strip of the mouth, 10 frames a second across the drop, and the arms at full size. Then draw a draft and watch it whole.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Each note of the intro | one flame lights up |
| Low to high sounds | the height of each flame |
| Bar before a drop | the fire and his chest draw in |
| First beat of a drop | the fire bursts out and his eyes turn red for 8 beats |
| Every second time his eyes turn red | he takes a fighting pose or roars for 6 beats |
| Quiet part | the fire goes out, only his hot breath and his eyes are left |
| Three loudest places | the fire burns white, it beats blood red like a heart, or all iron leaves the floor |

## Values that worked

- **Red eyes** come at least 16 beats apart, so each time stays an event.
- **One view** stays for 8 beats between two events.
- **Great moments** stand at least 24 seconds apart.
- **His breath** goes in for five beats and out for three.
- **His face** is a loop of 200 frames at 25 frames a second.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The strongest effect came later than the drop | it starts on the drop's first beat, taken from the song's measurements |
| His arms melted into the flames | the wide frame ends above the height where his picture's sides cut the arms, and the fire's glow no longer lies over him |
| His lips moved though he does not sing | the closed mouth of the still picture lies over every frame |
| A laser from his eyes was too much | his eyes only turn red |
| His breath looked cold before a wall of fire | glowing orange smoke with embers |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/sportgiant.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/sportgiant-*.js`, its pictures `song_visualizer/assets/sportgiant*`
- **Living face:** `scripts/song-videos/make_living_face_pc.cmd` and `pack_living_face.py` in this repository

## Ideas for the next video in it

- Another athlete, another place and another thing than fire as the equalizer, so that no two songs share a picture.
- A pose as a short moving scene from a video model instead of a still picture.
