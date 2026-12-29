# Ring of fire and ribbon of smoke

Flames stand in a ring, each as high as its own sound is loud, light the ground and the stones around them, and change their
colour with the song. A thin ribbon of smoke winds up around the person in the middle.

## Which program makes it

Shaders run by three.js, in `song_visualizer/scenes/firering.js` of `mvs-sp`. No filmed fire is used.

## How it is made

1. **Give each of 32 flames one sound,** the low ones behind the dancer and the high ones at both sides.
2. **Write the heights into one list** that every shader reads. The flames one sees and the light they throw are then the same.
3. **Draw the fire on a round wall.** Noise that moves upwards cuts tongues out of it, and three walls behind each other
   give it depth.
4. **Colour each point by its heat:** `core` in the hottest part, `body` in most of it, `tip` at its ends, and blue where the
   gas comes out.
5. **Light the ground and the stones** with every flame as a lamp of its own height, which flickers.
6. **Let the ring stay open** where the camera looks in, or the flames hide the dancer.
7. **Wind the ribbon of smoke** along a spiral. The half behind her is drawn before her, the half in front after her.

## The code

The height of a flame, measured against the loudest one:

```js
burns * fire * (0.14 + Math.pow(level / loudest, 2.4) * Math.min(1, loudest * 1.3) * 2.5 + kick * 0.24)
```

A tongue of fire. `part` is how far up the flame a point lies:

```glsl
float lick = cloud(vec2((along + sway) * 4.2, vHigh * 1.9 / (0.5 + high * 0.5) - now * 3.6 + own)), part = vHigh / reach;
float hot = lick * 1.15 + 0.42 - part * 1.12;
float seen = smoothstep(0.12, 0.62, hot) * smoothstep(0.0, 0.03, vHigh);
```

The colours of a flame in `COLOUR_DICT`, here copper:

```js
copper: {core: [0.75, 1.6, 1.25], body: [0.06, 1.05, 0.55], tip: [0.02, 0.35, 0.62], ...}
```

The ribbon gets narrow where it runs straight at the camera:

```glsl
vec3 across = cross(way, normalize(here - cameraPosition)); float open = length(across);
vec3 place = here + across / max(open, 0.05) * position.y * (0.03 + age * 0.26) * smoothstep(0.05, 0.6, open);
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Low to high sounds | the height of each flame |
| Kick | all flames jump, and the ash under them glows |
| Snare | the far fire flares up |
| Loud part | more embers fly |
| Quiet part | the fire falls, and the ribbon gets stronger |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Layers | 3 near, 2 far | more of them turn the fire white |
| Strength of a layer | 0.52, then 0.13 less for each one behind | keeps the colour in the fire |
| Embers | 1,500 | sparks that rise 2 to 6 m and go out |

## What to look out for

- **The fire is white and has no colour:** the layers add up. Make each one weaker.
- **A seam stands behind the dancer:** count the angle of the noise from behind her, so that its end lies behind the camera.
- **The flames are an even band:** measure them against the loudest one.

## Where it is used

- [Dancer in the ring of fire](../dancer-in-the-ring-of-fire.md), `scenes/firering.js`
