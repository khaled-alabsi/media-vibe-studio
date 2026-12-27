# Bars, sparks, stars and beams

Towers of light rise with the sound, sparks fly from each hit, stars pass by, and beams of light join two places.

## Which program makes it

three.js draws all of them as real 3D parts, and our own shaders give them their light. Bars, sparks and stars stand in
`song_visualizer/kit/stage.js` of `mvs-sp`, and the beam in `beam.js`.

## How it is made

- **Bars:** one box is drawn many times in a single call, each with its own place and height. The shader cuts it into small
  lights, one above the other, and colours them from low to high. With `windows` it becomes a tower whose windows are lit.
- **Sparks:** the program knows every hit of the song before the video starts. Each spark gets its moment, its direction and
  its life then. While the video is drawn, a formula tells where it is now, and any second can be drawn by itself.
- **Stars:** they lie in a box before the camera. A star that has passed the camera comes back at the far end.
- **Beam:** a tube without ends that is bright where its side faces the viewer, with a pattern that runs along it.

## The code

The lights of a bar:

```glsl
float share = clamp(vHigh / full, 0.0, 1.0);
vec3 colour = share < 0.5 ? mix(low, mid, share * 2.0) : mix(mid, high, share * 2.0 - 1.0);
float at = fract(vHigh / step_);
float lit = smoothstep(gap - soft, gap + soft, at) * (1.0 - smoothstep(1.0 - soft, 1.0, at));
```

The place of a spark at any moment. `drag` slows it down and `fall` pulls it to the ground.

```glsl
float age = now - aTime.x; float share = age / aTime.y;
vec3 place = position + aSpeed * (1.0 - exp(-drag * age)) / drag + drift * age - vec3(0.0, fall * age * age * 0.5, 0.0);
bool alive = age >= 0.0 && share < 1.0;
vShine = alive ? pow(1.0 - share, 1.5) : 0.0;
```

The stars that come back:

```glsl
vec3 place = position; place.z = -mod(-place.z - way, depth);
```

The light inside a beam:

```glsl
float body = pow(abs(dot(normalize(vSide), vEye)) + 0.00001, power);
float run = 0.75 + 0.25 * sin(vUv.y * 60.0 + now * 55.0 + sin(vUv.x * 12.566) * 3.0);
gl_FragColor = vec4(colour * body * run * shine, 1.0);
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Bands from low to high | the height of each bar |
| Kick and snare | a burst of sparks at the place of the hit |
| Loudness | the speed of the stars |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `step` | 0.6 | height of one light of a bar |
| `gap` | 0.22 | dark space between two lights |
| `drag` | 2.2 | how soon a spark slows down |
| `depth` | 400 | how far away the stars begin |

## What to look out for

- **Far bars flicker:** their lights are smaller than a point of the picture. The shader melts them into one even colour there.
- **Sparks appear beside the thing that was hit:** their place is fixed before the video starts. Work it out with the same
  formula that moves the thing, for the moment of the hit.

## Where it is used

- **Bars:** the scenes `fighter`, `marbles`, `reactor`, `robot`, `ship` and `tunnel` of `mvs-sp`
- **Sparks:** [burning motorcycle race](../burning-motorcycle-race.md), [pinball city](../pinball-city.md),
  [scrap queen on the chessboard](../scrap-queen-on-the-chessboard.md) and
  [giant athlete before fire](../giant-athlete-before-fire.md)
- **Stars:** the scenes `reactor`, `ship` and `juliastar` of `mvs-sp`
- **Beams:** the scenes `hero`, `kraken` and `lighthouse` of `mvs-sp`
