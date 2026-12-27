# Embers, dust, mist and wind

Small glowing grains, fog and torn streaks of sand fly between the camera and the picture, and light up on every kick.

## Which program makes it

Our own shader draws all of it, in `song_visualizer/kit/sportfilm-air.js` of `mvs-sp`. It is one transparent sheet that
lies over the photo or the filmed scene.

A few sparks can come from the video model as well, when its clip shows something that throws them,
like the open furnaces or the hammer blow of Iron Prayer. These are part of the clip and do not follow the song.

## How it is made

The shader goes through four layers for every point of the picture and adds them up.

1. **Fog:** two cloudy patterns slide past each other in opposite directions. Where both are thick, the fog is thick,
   and it is thickest near the ground.
2. **Wind with sand:** the same cloudy pattern, squeezed flat and moved fast to the side, becomes long torn streaks.
3. **Grains:** the picture is divided into cells like squared paper. A random number per cell decides whether it holds a
   grain, where in the cell the grain lies, and how bright it is. Three such grids of different sizes lie over each other,
   and the finer ones move faster, which gives the air its depth.
4. **Lamp flash:** a soft white spot round the far end of the road covers the picture for a moment.

The grains fly in one of three ways, set by `travel` of the shot.

| `travel` | How the grains fly | Used for |
| --- | --- | --- |
| `none` | drift slowly through the air | portraits, a hall |
| `along` | come out of the far end of the road towards the viewer | running towards us |
| `across` | pass from one side to the other | running seen from the side |

## The code

One grid of grains. `step(least, own)` leaves most cells empty, and `exp` gives the grain its soft edge.

```glsl
float grains(vec2 cell, float least, float seed, vec2 thin) {
  vec2 at = floor(cell), inside = fract(cell);
  float own = chance(at + seed);
  vec2 middle = vec2(0.25) + 0.5 * vec2(chance(at + seed + 3.7), chance(at + seed + 9.1));
  vec2 away = (inside - middle) / thin;
  return step(least, own) * exp(-dot(away, away) * 4.0) * (0.35 + 0.65 * chance(at + seed + 5.3));
}
```

The three layers, for grains that drift or pass by, and their light:

```glsl
for (int layer = 0; layer < 3; layer++) {
  float deep = float(layer);
  float quick = travel == 2 ? way * (3.0 + deep * 2.4) : now * (0.12 + deep * 0.07);
  vec2 cell = vec2(p.x * (9.0 + deep * 5.0) + quick, p.y * (15.0 + deep * 9.0) - now * 0.2 + sin(p.x * 7.0 + now) * 0.15);
  sum += grains(cell, 0.82, deep * 17.0, travel == 2 ? vec2(0.2 + haste * 1.6, 0.08) : vec2(0.07, 0.11));
}
colour += warm * sum * dust * (0.5 + 1.1 * beat);
```

For grains that come towards the viewer, the cells lie in rings round the far end of the road instead of in rows:

```glsl
vec2 away = (p - vec2(vanish, horizon)) * vec2(SHAPE, 1.0);
float far = length(away);
vec2 cell = vec2(atan(away.y, away.x) / 6.28318 * (70.0 + deep * 46.0),
                 log(max(far, 0.001)) * (5.0 + deep * 2.0) - way * (3.0 + deep));
```

The fog:

```glsl
float veil = billow(vec2(p.x * 2.6 - now * 0.05, p.y * 3.4)) * 0.6
           + billow(vec2(p.x * 1.3 + now * 0.08, p.y * 2.1 + 7.0)) * 0.6;
float thick = clamp(fog * smoothstep(0.32, 0.85, veil) * (0.75 + 0.5 * smoothstep(0.7, 0.1, p.y)), 0.0, 0.9);
```

`chance` turns a place into a random number that is always the same for that place, and `billow` adds four layers of
smoothed random numbers into a cloud. Both stand in `sportfilm-view.js`.

## How it follows the sound

`sportfilm-film.js` hands the shader its values for every frame:

```js
air.show({t, ...going, dust: (shot.dust ?? 0.5) * (0.25 + 0.75 * loud) + storm * 0.7, fog: shot.fog ?? 0,
          sand: (shot.sand ?? 0) + storm * 0.6, beat: strike, flash: flash + (shot.lampFlash ?? 0) * strike * 0.2});
```

| Sound | What changes |
| --- | --- |
| Loudness | the grains are four times as bright in the loudest part as in silence |
| Kick | the grains flare up and fade again |
| Drop | the lamp flash whitens the picture for about half a second |
| Last chorus | `storm` adds more grains and lets the wind blow |

## Values that worked

A shot sets these values, and `airColour` sets the colour for the whole film.

| Setting | Value | What it does |
| --- | --- | --- |
| `dust` | 0.3 for a portrait, 0.8 for a crash | brightness of the grains |
| `fog` | 0.15 to 0.25 | thickness of the mist |
| `lampFlash` | 0.5 to 0.6 | flash on each kick, for a blow or a shout |
| `airColour` | `[1, 0.55, 0.2]` for fire | turns the same grains into embers, snow or drops of light |

## What to look out for

- **Steam before the mouth:** the fog reads as cold breath in a warm place. Keep it low in a close portrait.
- **A person's clothes vanish in the mist:** lower `fog` in the shots where somebody stands small in the picture.

## Where it is used

- [Strongman before the furnaces](../strongman-before-the-furnaces.md): embers of the furnaces
- [Sport film of photos](../sport-film-of-photos.md) and every design built on it: dust in the light behind the athlete
