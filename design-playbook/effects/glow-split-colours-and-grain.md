# Glow, split colours and grain

Bright things shine into their surroundings, a hard hit pulls the colours apart at the edges, and a fine grain lies over the
picture like on film.

## Which program makes it

three.js makes the glow with its own `UnrealBloomPass`. Our shader `LENS` in `song_visualizer/kit/stage.js` of `mvs-sp` makes
the split colours, the darker corners, the contrast and the grain.

## How it is made

The finished picture goes through these steps, one after the other, before it becomes a frame of the video.

1. **Draw the scene** in a format that keeps light brighter than white.
2. **Shade the corners** where solid parts meet, in the 3D scenes that ask for it (`contactShade`).
3. **Repair broken points.** A sum in a shader can fail on one graphics card, and the glow would spread such a point over
   the whole picture. Each one takes the colour of its neighbours.
4. **Glow:** everything brighter than `glowFrom` is blurred and added to the picture.
5. **Lens:** the red and the blue part of the picture are moved apart, more towards the edges. The corners get darker, and
   each frame gets a new grain.

## The code

The lens, without its contrast:

```glsl
vec2 away = vUv - 0.5;
vec2 shift = away * min(split, 1.0) * 0.011;
vec3 colour = vec3(texture2D(tDiffuse, vUv + shift).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv - shift).b);
colour *= 1.0 - corner * dot(away, away);
float grain = fract(sin(dot(gl_FragCoord.xy + seed, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
gl_FragColor = vec4(colour + grain * 0.018, 1.0);
```

How a sport film drives it, from `sportfilm-film.js`:

```js
stage.bloom.strength = glow * (0.7 + 0.6 * strike) + flash * 0.4 + storm * 0.08;
stage.render(t, now.snare * 0.3 * loud + Math.exp(-age * 12) * 0.7 + flash * 0.4);
```

The second value of `stage.render` is the split of the colours.

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Kick | the glow gets stronger |
| Snare | the colours split a little |
| Cut and drop | the colours split hard and close again at once |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `glow` | 0.5 to 0.7 | strength of the glow |
| `glowFrom` | 0.55, and 0.8 in the fractal dives | how bright a thing must be to glow |
| `corner` | 0.9 | how dark the corners get |

## What to look out for

- **The whole picture turns black for a moment:** a shader made a broken point. The repair step catches it, and it must stand
  before the glow.
- **Everything looks milky:** raise `glowFrom`, so that only lamps and fire glow.

## Where it is used

- Every video of the song visualizer
