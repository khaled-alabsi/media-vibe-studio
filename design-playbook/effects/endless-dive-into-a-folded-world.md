# Endless dive into a folded world

The camera flies into a world of folded forms without a cut, and in its depth the same world opens again and again.

## Which program makes it

Our own shader works out every point of the picture from a formula. There are no 3D models, no photos and no AI model in it.
The code stands in the files `foldworld-*.js` in `song_visualizer/kit/` of `mvs-sp`.

## How it is made

1. **One rule makes the whole world.** It folds the space at a box, turns it inside out in a ball, makes it larger, turns it
   and moves it. Up to 26 rounds of this rule give large forms with smaller and smaller ones on them.
2. **One place stays where it is** under this rule. The program finds it before the video starts and calls it the goal.
   Round the goal, the world looks the same after every round, only smaller and turned.
3. **The camera flies to the goal and never arrives.** After each round it stands where it stood before, one size smaller.
   The program then sets it back by one round, and nobody can see it.
4. **For each point of the picture a ray goes out.** The formula tells how far the next form is, the ray goes that far and
   asks again, up to 130 times, until it meets something.
5. **Light and shadow** come from the same formula, asked again in the direction of the lamp.
6. **The worlds change while the camera flies.** Five sets of numbers stand in a circle, and the program goes from one to the
   next over 24 beats, so that one world grows out of the other.

## The code

One round of the rule, from `foldworld-forms.js`:

```glsl
vec3 p = clamp(z, -box_, box_) * 2.0 - z;
if (flat_ > 0.5) p.z = z.z;
float two = dot(p, p), k = two < inner ? outer / inner : two < outer ? outer / two : 1.0;
z = turned_ * p * k * grow + move_;
unit_ /= k * abs(grow);
```

The ray that asks for the distance:

```glsl
float march(vec3 ro, vec3 rd, float pixel, float far) {
  float t = 0.01;
  for (int i = 0; i < 130; i++) {
    float d = map(ro + rd * t, t * pixel);
    if (d < t * pixel * 0.5) return t;
    t += d;
    if (t > far) return -1.0;
  }
  return t;
}
```

The fall that never ends, from `foldworld-scene.js`. `onward` is how far the camera is within the present round, and `small`
the size of its world.

```js
const fallen = fallAt(t);
const onward = fallen - Math.floor(fallen);
const deep = stepsIn + onward;
const small = w.turn.grow ** -deep;
```

The speed of the fall, where each kick adds a push:

```js
const speed = (mix(0.055, 0.07 + 0.045 * loud, woken) * fast + 0.085 * pushList[step]) * slow * pace;
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Loudness | the flight gets faster |
| Kick | a push forward, and a wave of light that runs from the large forms to the small ones |
| Loudest parts | up to three great moments of about 13 seconds |
| Next part of the song | other colours |
| 64 bands | light on the forms, in the way each design uses them |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Beats from one world to the next | 24 | shorter looks restless |
| `pace` | 1 | speed of the whole dive |
| Strips for a large picture | 172,800 points each | keeps the graphics card from stopping on one long piece of work |

## What to look out for

- **The picture is empty for a moment:** the camera flew into a form. The scene's facts name the narrowest place of the
  flight, and a value under 0.05 is too narrow.
- **Tiny forms flicker:** forms smaller than one point of the picture melt into dull grain with glowing veins (`veined`).
- **A cut in the dive disturbs it:** let the camera fly through without any, and change the world instead.
- **The name distracts:** show the small plate with the name once, in the last seconds.

## Where it is used

- [Endless fractal dive](../endless-fractal-dive.md), which lists every video of this kind
