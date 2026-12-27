# Filmed scenes on the beat

A step, a lift or a hammer blow lands exactly on the beat, and the movement gets faster where the song does.

## Which program makes it

The video model MiniMax H3 makes a clip of about five seconds from one still photo. It knows nothing of the song.

Our program then plays the clip in time with the music, in `song_visualizer/kit/sportfilm-scene.js` of `mvs-sp`. It chooses
for every frame of the video which moment of the clip is shown. The song itself is never changed.

## How it is made

1. **Film the movement** with `scripts/song-videos/make_moving_scenes.sh`, from a photo that shows its first moment.
2. **Look at the clip frame by frame** and write down the second of each hit, such as a foot on the ground.
3. **Pack the clip** with `scripts/song-videos/pack_moving_scenes.py`. It lays the frames side by side on large sheets,
   so that the graphics card can jump to any frame at once.
4. **Write a `path`:** a list that says at which beat which second is seen. Between two entries the program plays the clip
   evenly, faster or slower as needed.
5. **Give a repeating clip two speeds** with `paces`, one for the quiet and one for the loud parts of the song.
6. **Change the picture before the clip starts again.** A path of 6 beats at a pace of 2 is over after 3 beats of the
   song, and its shot is at most that long. `scripts/song-videos/check_film_plan.mjs` names every longer one.

A path can also run backwards. A weight that sinks under control looks like a clean lift that way.

### The run gets slow, and the camera flies round the runner

The runner runs on in slow motion while the camera flies once all the way round. The runner never stands still: a frozen
step looks as if the video had stopped. The video model makes this whole move, since a photo has no back side that a
program could show.

1. Start from the photo that shows the athlete from behind. The camera then meets the face in the middle of the turn and
   ends at the back, where it began.
2. Tell the model that the athlete "never stops running, but everything is very slow", and that the camera "flies fast and
   smoothly in one full circle of 360 degrees round her".
3. Say what stands behind the athlete at each quarter of the turn.
4. Look at every frame of the last quarter. One clip that started from the front broke there: the back turned into the
   front within one frame. Use such a clip only up to that point.
5. Spread the good seconds over about four seconds with `isWhole`.

```js
swing: {scene: "h3-circle-far", play: {path: [[0, 0.1], [1, 3.7]], isWhole: true}, isTopHeld: true}
```

## The code

The second of the clip that is seen a number of beats after the cut, from `sportfilm-scene.js`:

```js
const long = path.at(-1)[0], place = isWhole ? clamp(beats / shotBeats, 0, 0.9999) * long : Math.max(0, beats) % long;
const next = path.findIndex(([beat]) => beat > place), [fromBeat, start] = path[next - 1], [toBeat, end] = path[next];
return mix(start, end, (place - fromBeat) / (toBeat - fromBeat));
```

The two speeds, from `song.js`. The speed changes only when a step is finished, so every step still lands on a beat.

```js
export function countPacedBeats(fastList, fromBeat, beats, [quiet, loud]) {
  let count = 0, pace = fastList[fromBeat] ? loud : quiet;
  for (let beat = 0; beat < beats; beat += 1) {
    if (Math.abs(count - Math.round(count)) < 1e-6) pace = fastList[Math.min(fromBeat + beat, fastList.length - 1)] ? loud : quiet;
    count += pace * Math.min(1, beats - beat);
  }

  return {count, pace};
}
```

In a slow shot each frame fades into the next one, which keeps it from stuttering:

```glsl
return mix(texture2D(film, findInSheet(cell, p)).rgb, texture2D(nextFilm, findInSheet(nextCell, p)).rgb, between);
```

Fast camera moves are smeared by drawing several moments into one frame of the video. The clip must show the same picture in
all of them, taken by the time at which the frame begins, or the runner has two faces laid over each other:

```js
const filmTime = Math.max(now.frameTime ?? t, cut.from), passed = findBeatShare(beatList, filmTime) - fromBeat;
```

The length of a shot in beats stands behind its name in the scene plan. This line of `scenes/raintunnel.js` gives most shots
6 beats, but the run in the rain only 3, since its clip is over by then:

```js
fill(at.full, at.verse1, 6, ["rain/3", "tunnel", "front/4", "coast", "away/5"]);
```

Two shots from `scenes/anvilhall.js`. The hammer hits on the second beat, and the lift is the sinking bar played backwards.

```js
forge: {scene: "h3-tire", play: {path: [[0, 0.4], [1, 0.81], [1.5, 1.15], [4, 3.23]], paces: [0.5, 1]}}
pull:  {scene: "h3-pull", play: {path: [[0, 4.1], [2, 0.4], [2.6, 0.2], [4, 4.1]], paces: [0.5, 1]}}
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Beat | the hit of the movement lands on it |
| Quiet part to loud part | the movement goes from the first to the second speed of `paces`, also inside a shot |
| Kick | the bright spots of the clip flare up |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `path` for a run | whole strides, from a foot on the ground to the same foot again | the shot can begin at any step and still land on the beat |
| `paces` | `[0.5, 1]` at 140 beats a minute | beats of the path for each beat of the song |
| Length of one step | 0.25 to 0.8 seconds | outside of this it looks hurried or like slow motion |
| `isWhole` | `true` for a single movement | spreads it over the shot, so that its end lies on the cut |

## What to look out for

- **The run looks like slow motion:** the model filmed it too slowly. Film it again and ask for many short, quick steps in
  real time.
- **A viewer sees the same few steps twice in one shot:** make the shot shorter, or show another picture in between.
- **The end of a repeating clip jumps:** measure a whole stride. The right length is the one after which the body looks
  most like it did before.
- **The clip changes its brightness by itself:** `scripts/song-videos/find_light_jumps.py` finds it before you look.

## Where it is used

- [Player in the empty arena](../player-in-the-empty-arena.md): the ball hits the floor
- [Lifter in the thunderstorm](../lifter-in-the-thunderstorm.md): the barbell crashes
- [Strongman before the furnaces](../strongman-before-the-furnaces.md): the lift and the hammer
- [Last lap on the red track](../last-lap-on-the-red-track.md),
  [runner beside the night train](../runner-beside-the-night-train.md) and
  [runner through the rain tunnel](../runner-through-the-rain-tunnel.md): the steps
