# Music video style: sport film

A short sport film cut on the beat: one athlete, one place, hard light from behind, sweat and will. It is made of generated
pictures that look like photos, with short filmed scenes between them.

## When to take it

Take it for workout music and other songs that shall make the listener train. Leave it for songs about love, loss or a joke, whose
feeling an athlete does not carry.

## What the viewer sees

1. **One athlete, the same from the first to the last second.** Each song gets an athlete of its own: women and men, young and old.
2. **One place at one time of day,** taken from the words of the song: a night road, an empty arena, a factory hall in a storm.
3. **Movement on the beat:** a step, a ball or a barbell lands on the kick.
4. **An equalizer that is a thing of the place:** lamps on the seats, the lines of the lanes, the windows of the city. Never bars laid over
   the picture.
5. **A new picture on every drop,** with the strongest one on its first beat.
6. **The artist's name once,** in the last seconds, on a thing of the place.

## What works

- Hard warm light from behind that draws the edge of the body.
- The eyes and the face close, then the whole body in full movement, then the athlete small in a wide place.
- Four to eight filmed scenes of 2 to 4 seconds: a deed with a start and an end, laid on the beat.
- The shout inside a training scene: a second take of the boxing, the run or the lift, in which the athlete shouts while going on.
- A story in few turns: the start alone, the pain, the moment where it nearly ends, the win.

## What to avoid

| Never | Because |
| --- | --- |
| A 3D figure or a 3D place as the main thing | it reads as a game and motivates nobody |
| Animals, jokes, cute or sad pictures | the video shall make one want to train |
| Skin that is smooth and evenly shiny | it reads as plastic: pores, sweat and uneven skin must show |
| A bar, a ball or a rope that goes through the body | one single frame of it breaks the film |
| An exercise no coach would show | a pull-up has the bar before the face and the chin over it, a lift passes before the throat and ends over the head |
| Steps that repeat one leg, jump back or swap sides | left and right come in turn, a step lasts 0.25 to 0.8 seconds |
| A portrait that stands still for longer than 2 seconds | film the face: it breathes and stares |
| A shout as a scene of its own in every film | it repeats from film to film and stands apart from the training |
| Letters, brand marks or numbers on clothes | the picture models like to add them |

## How it is made

Follow the steps in [Sport film of photos](../sport-film-of-photos.md) for the pictures and their layers, and "Making the moving
scenes" in [Player in the empty arena](../player-in-the-empty-arena.md) for the filmed scenes.

| Work | Tool |
| --- | --- |
| Drawing the athlete and the places | `mvs draw` with the song's list of pictures |
| Trying another picture model on the same pictures | `scripts/song-videos/try_picture_models.sh` |
| Cutting out, enlarging, packing | `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` |
| Filming the short scenes | `make_moving_scenes.sh` (MiniMax H3), then `pack_moving_scenes.py` |
| Drawing the video | the song visualizer of `mvs-sp`, kit `song_visualizer/kit/sportfilm-*.js` |

Before the video goes out, lay 10 frames a second of every run, lift and pull side by side, and look at the highest and the lowest
point of each exercise at full size.

Upload it with the label for AI-generated content on every channel, since its people look real. The upload scripts switch the label on
by themselves.

## Its designs

| Design | Song |
| --- | --- |
| [Sport film of photos](../sport-film-of-photos.md), the example of this style | Dead Straight Road |
| [Player in the empty arena](../player-in-the-empty-arena.md), the example with filmed scenes | Nobody Claps |
| [Lifter in the thunderstorm](../lifter-in-the-thunderstorm.md) | Chalk and Thunder |
| [Last lap on the red track](../last-lap-on-the-red-track.md) | Last Lap |
| [Runner up the moon stairs](../runner-up-the-moon-stairs.md) | Wolf on the Stairs |
| [Pull-ups above the waking city](../pull-ups-above-the-waking-city.md) | One More Rep |
| [Runner in the green wave](../runner-in-the-green-wave.md) | Four A.M. Animal |
| [Boxer between burning ropes](../boxer-between-burning-ropes.md) | Round Twelve |
| [Rope waves in the hall of light](../rope-waves-in-the-hall-of-light.md) | Heartbeat One Eighty |
| [Runner beside the night train](../runner-beside-the-night-train.md) | Last Train Gone |
| [Giant athlete before fire](../giant-athlete-before-fire.md), a giant who fills the picture before an equalizer of flames | Ghost in the Gym |
