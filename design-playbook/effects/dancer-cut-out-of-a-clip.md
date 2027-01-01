# Dancer cut out of a clip

A real-looking dancer stands in a 3D hall, dances on the beat of the song, and is copied into rows, circles and crowds.

## Which program makes it

- **Video model:** MiniMax H3 films the dancer. It takes a still photo of her and a short clip of somebody else's dance,
  the guide, and lets her dance the moves of the guide.
- **Cut-out model:** BEN3 finds the dancer in each frame, and everything behind her disappears.
- **Shader:** `song_visualizer/kit/dancing-dancer.js` of `mvs-sp` puts her into the hall. It lights her edges, mirrors her
  in the floor, and turns her into a copy of light or a body of sparks.

## How it is made

1. **Choose a guide.** It shows one dancer in even light before a camera that stands still, and the main move ends at
   least one second before the clip does.
2. **Film the dance** as a scene with a `guide` in the song's list, with `scripts/song-videos/film_listed_scenes.py`.
   Start from a photo of the dancer on a plain light grey ground.
3. **Lay the clip beside its guide**, and look at the face enlarged in every sixth frame.
4. **Cut the dancer out** with `scripts/song-videos/cut_out_dancer.sh <folder> <clip>`.
5. **Pack the clip** with `scripts/song-videos/pack_moving_scenes.py`. Name all clips of the song in one call.
6. **Find the moves.** Compare the frames with each other, and take a part whose last frame looks like its first.
   A part that never comes back to its first pose runs there and back with `isBack`.
7. **Give each move its beats**, and write for each shot which move is danced, by how many dancers, and from where the
   camera looks.

## The code

A move is a part of a clip and the number of beats it lasts, here from `scenes/clapcrowd.js`:

```js
groove: {clip: "eva-arms", from: 3.083, to: 3.875, beats: 2, foot: 0.084},
kick: {clip: "eva-kicks", from: 3.5, to: 5.1, beats: 8, isBack: true, foot: 0.095},
```

The second of the clip that is seen a number of beats after the move began, from `kit/dancing-dancer.js`:

```js
export function findMoveTime({from, to, beats: long, isBack = false}, beats) {
  const share = (((beats % long) + long) % long) / long;

  return from + (to - from) * (isBack ? 1 - Math.abs(2 * share - 1) : share);
}
```

The light on her edges. A side of the body shines where the picture is empty just beside it:

```glsl
float left = 0.6 * (1.0 - cover(p - near_)) + 0.4 * (1.0 - cover(p - far_));
```

### A trail of light

Older pictures of her stay in the air as light, the oldest the weakest. Each one is the same dancer some beats late:

```js
return {x: 0, z: -0.02 * age, late: age * step, body: 0, rim: 0, ghost: 0.5 * (1 - (age - 1) / count), ghostColour: colour};
```

### A giant of light

One copy stands far behind the crowd, more than three times as tall as the others, and dances the same move:

```js
({x: 0, z: -11, high: 7.4, lift: 0.1, body: 1.3, rim: 0.8, ghost: 1.3, ghostColour: colours.high})
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Beat | each move begins and ends on it |
| Kick | the dancer gets brighter, and the camera comes a little closer |
| Loud part | the shots change every four beats, and trails, crowds and the giant appear |
| Quiet part | one dancer is left, in slow motion or as a body of sparks |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `beats` of a move | 2 to 8 at 130 beats a minute | fewer beats make the same move faster |
| `high` | 2.2 for a clip of the whole body, 1.5 for one that ends at the shins | how tall the clip's frame stands in the hall |
| `foot` | 0.055 to 0.11, measured for each move, and -0.13 for the clip that ends at the shins | the share of the frame below the shoes, which puts them on the floor |
| `late` in a trail | 0.13 to 0.35 beats from copy to copy | more of it spreads the trail wider |
| Dancers at once | up to 46 | one picture still takes 3 to 9 thousandths of a second |

## What to look out for

- **The face looks smeared from near:** film a clip that shows the dancer from the hair to the shins, and use only that
  one for near views. Ask for open eyes and a small smile.
- **The whole clip flashes:** the guide holds a camera flash, and the dancer copies it. Take another part of the guide.
- **The last move of the guide is missing:** the dancer runs about 0.75 seconds behind her guide. End the guide later.
- **A pale line of one width runs round her in a large picture:** give her `isRimMild`. The light on her edges then falls off step by step towards
  her middle and takes the colour of her clothes. In a hall of laser light the hard line may stay.
- **Light hair burns to plain white:** a strong light from the side adds up on it. With `isRimMild` the shader presses that light together and the
  strands stay. Look at her hair at full size in the brightest shot, since a small sheet hides it.
- **A thin black cord hangs at her back:** the dancer of the guide wore one, and the model copied it. Lay her cut out on
  plain green once, look at her back and her waist, and give the scene `"no_cord": true` before you pack it.
- **Stripes show in the light on her clothes:** read the outline from its small, soft copy, as `softCover` does.
- **The giant loses her head or hides behind a dancer:** show her only in views from far away and slightly above.

## Where it is used

- [Dancer in the hall of light tubes](../dancer-in-the-hall-of-light-tubes.md), `scenes/clapcrowd.js`: one dancer, then
  rows, circles and a crowd
