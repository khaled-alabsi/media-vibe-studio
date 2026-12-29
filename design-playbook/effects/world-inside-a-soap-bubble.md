# World inside a soap bubble

In a quiet part the dancer breathes out a soap bubble. It floats to the camera, one sees her through it, and then one is inside, in an
endless world of bubbles. On the first beat of the next part the bubble bursts, and she dances behind the hole.

## Which program makes it

Our own shaders draw all of it. `kit/dancing-dive.js` in `song_visualizer/` of `mvs-sp` joins the dive with the stage, as in the
[world inside a mirror ball](world-inside-a-mirror-ball.md). The world stands in `kit/silkhall-dive.js`, and the dive itself is the
[endless dive into a folded world](endless-dive-into-a-folded-world.md).

## How it is made

1. **The bubble swells before her lips,** then comes loose and floats to the camera, faster the nearer it is. It sways a little on its way.
2. **It is clear in its middle,** so that she is seen through it. Its colours stand in bands at the rim, and a window shines on it.
3. **On the last steps the middle fills with the world,** and the rim leaves the picture on all sides. There is no cut.
4. **Inside, each body is a bubble too.** Its skin is thin in the middle and bright at the rim, colours run down it, and the two windows of
   the hall stand bent in it.
5. **In the heart of each bubble floats something pale** with folds, which opens and glows at its own note.
6. **The bubble bursts from one point.** The edge of the hole runs outwards in tongues with drops before it, and the stage stands behind it.

## The code

The colours of a soap skin, thin to thick, from `kit/silkhall-dive.js`:

```glsl
vec3 waves = 0.5 + 0.5 * cos(TURN * (thick_ * vec3(0.90, 1.02, 1.18) + vec3(0.02, 0.24, 0.52)));
return mix(vec3(dot(waves, vec3(0.33))), waves, 0.72) * 0.95 + 0.05;
```

Where the look passes the middle of a bubble. What floats in its heart is drawn at this place, so it moves behind the skin as one flies by:

```glsl
vec3 deep = on - s.rd * dot(on, s.rd);
```

When the bubble is born, when one is inside, when it bursts and when the last of it is gone, in beats of the song, from `scenes/silkhall.js`:

```js
const BUBBLE = {born: 185.5, inside: 190, burst: 208, gone: 209.2};
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| A breath in the quiet part | the bubble swells before her lips |
| 64 bands | the pale thing in each bubble opens and glows at its own note |
| Kick | the skins tremble, and the windows in them get brighter |
| First beat of the next part | the bubble bursts |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Way of the bubble | 4.5 beats at 106 beats a minute | long enough to see her through it |
| Stay inside | 18 beats, 10 seconds | the part before the solo stays a surprise |
| Burst | 1.2 beats | quick, and one still sees the edge run outwards |

## What to look out for

- **The colours look like a rainbow flag:** mix a third of grey into them, and let them stand at the rim and not in the middle.
- **A step in the torn edge:** the values round the rim must meet themselves again after one turn.
- **The bubble comes out of her chin:** set the place of her mouth again for each new clip.

## Where it is used

- Velvet Breath, a dancer in a hall of silk: the way in and the way out of its fractal dive
