# Laser beams, a sheet of light and mirror water

Two banks of thin laser beams play the song like an equalizer, a flat sheet of laser light lies in the air like oil on
water, and black water on the ground mirrors all of it.

## Which program makes it

Shaders run by three.js, in `song_visualizer/scenes/laserflood.js` of `mvs-sp`. No model makes any part of the light.

## How it is made

1. **Give each beam one sound.** The 26 beams of the left bank get the low sounds, those of the right bank the high ones.
2. **Measure each beam against the loudest one of its bank.** The louder it is, the brighter it burns and the higher it aims.
3. **Draw a beam as a thin strip that always turns to the camera,** with a sharp middle and a soft edge.
4. **Let it be seen only where smoke hangs.** Slow noise along the beam breaks its light.
5. **Lay the sheet as one level plane,** and pull smoke through it by bending the place at which the noise is read.
6. **Mark where the sheet meets things.** A bright line runs round each column and each dancer at the sheet's height.
7. **Draw the room a second time from below the water,** and show that picture on the water, bent by the waves.
8. **Send a ring over the water with each kick.**

## The code

The brightness of a beam. The third power keeps most beams dark while some burn:

```js
look.setXY(number, strength * (0.03 + Math.pow(level / loudest, 3) * Math.min(1, level * 1.3) * 1.25), bank);
```

The smoke in the sheet. `bend` moves the place of the second reading, which turns soft clouds into threads:

```glsl
vec2 bend = vec2(cloud(p * 0.55 + now * 0.10), cloud(p * 0.55 + 9.0 - now * 0.08)) - 0.5;
float smoke = cloud(p * 0.8 + bend * 3.4 + vec2(0.0, now * 0.28));
float vein = 1.0 - abs(2.0 * cloud(p * 1.5 + bend * 5.0 - vec2(now * 0.16, 0.0)) - 1.0);
float light = (pow(smoke, 4.0) * 1.5 + pow(vein, 9.0) * 0.62) * rays;
```

The line where the sheet cuts a surface, for a point `p` of it:

```glsl
float off = abs(p.y - sheetHigh);
sum += sheet * sheetPower * (exp(-off * 2.2) * 0.24 + exp(-off * 34.0) * 1.7);
```

The mirror image is drawn by a camera as far below the water as the real one is above it:

```js
mirrorCamera.position.y *= -1;
mirrorCamera.lookAt(aim.set(aimList[0], -aimList[1], aimList[2]));
```

### A body of laser lines

`slices` in `kit/dancing-dancer.js` cuts the dancer into level lines of light that climb. The folds of her clothes bend each
line a little, so the body stays round:

```glsl
float line = p.y / step_.y / 15.0 - seed * 0.8 + grey.r * 0.9;
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Low and high sounds | the beams of the left and of the right bank |
| Kick | a ring on the water, and the sheet flares |
| Snare | a white flash in the smoke |
| Drop | the sheet rises from the water |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Half width of a beam's middle | 2 to 7 mm | wider beams look like light tubes |
| `glow` | 0.20 | more of it turns the loud parts pale |
| Bend of the mirror image | 0.05 sideways, 0.13 upwards | waves draw a mirror image out in height |

## What to look out for

- **The picture turns pale in the loud parts:** the beams, the smoke and the sheet add up. Lower the light in the smoke first.
- **The sheet is one bright line when the camera is at its height:** make it weaker at a flat angle.
- **A dancer's own mirror image is drawn twice:** set `mirror` to 0 in a place that draws its mirror image itself.

## Where it is used

- [Dancer in the laser basement](../dancer-in-the-laser-basement.md), `scenes/laserflood.js`
