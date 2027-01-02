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
   least one second before the clip does. Look at the guide's clothes too: the filmed dancer takes over their shape,
   whatever her own picture shows. When the guide wears a long skirt, draw your dancer in a long skirt, in every picture
   of her and in the dances without a guide, or she changes her clothes in the middle of the film. Name every piece of
   her clothes with its colour in the summary of the scene's words, the skirt and the belt too, also for a dance filmed
   down to the hips: a piece you leave out comes back in the guide's own colour.
2. **Film the dance** as a scene with a `guide` in the song's list, with `scripts/song-videos/film_listed_scenes.py`.
   Start from a photo of the dancer on a plain light grey ground.
3. **Lay the clip beside its guide**, and look at the face enlarged in every sixth frame.
4. **Cut the dancer out** with `scripts/song-videos/cut_out_dancer.sh <folder> <clip>`.
5. **Pack the clip** with `scripts/song-videos/pack_moving_scenes.py`. Name all clips of the song in one call.
6. **Find the moves.** Take the seconds of each clip in which her face, her hands and her clothes have no fault.
7. **Give each move its scene**, the seconds of the song in which it plays once, forwards. Never let it start again or run backwards in the
   same scene. Write for each shot which move is danced, by how many dancers, and from where the camera looks.

## The code

A move is a part of a clip. It gets the seconds of the song in which it plays once, here from `scenes/inkpaper.js`:

```js
near: {clip: "eva-near", from: 0.1, to: 4.9, ...NEAR_BODY},
dance("near", [AT.near, 25.5]);
```

`showDancer` in `kit/dream-stage.js` spreads the clip over these seconds with the slow beats. It plays well at 0.35 to 0.8 of its own speed.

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
| Beat | the strong points of a move lie on it |
| Kick | the dancer gets brighter, and the camera comes a little closer |
| Loud part | the shots change every four beats, and trails, crowds and the giant appear |
| Quiet part | one dancer is left, in slow motion or as a body of sparks |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Seconds of the song for a clip of 4.8 seconds | 6 to 13.7 in a slow song | more seconds make the same move slower |
| `high` | 2.2 for a clip of the whole body, 1.5 for one that ends at the shins | how tall the clip's frame stands in the hall |
| `foot` | 0.055 to 0.11, measured for each move, and -0.13 for the clip that ends at the shins | the share of the frame below the shoes, which puts them on the floor |
| `late` in a trail | 0.13 to 0.35 beats from copy to copy | more of it spreads the trail wider |
| Dancers at once | up to 46 | one picture still takes 3 to 9 thousandths of a second |

## What to look out for

- **The face looks smeared from near:** film a clip that shows the dancer from the hair to the shins, and use only that
  one for near views. Ask for open eyes and a small smile.
- **The eyes are milky or closed in turn in a 4K picture of the whole dancer:** the head is only about 90 pixels high in a clip filmed after a guide at 576 x 1024, and
  the model smears small eyes. Cut the head out of 20 pictures of each such clip, enlarge it three times and look at the eyes. Film a bad one again without a guide, at 832 x 1024.
- **Two pairs of eyes or double hands in a slow dance:** the pictures between two frames are mixed. Name the dance in `"slow_dances"` at the top of the film's list when its scene
  plays it at less than about 0.46 of its speed: `cut_out_filmed_dances.sh` then gives it four times as many pictures.
- **The whole clip flashes:** the guide holds a camera flash, and the dancer copies it. Take another part of the guide.
- **The last move of the guide is missing:** the dancer runs about 0.75 seconds behind her guide. End the guide later.
- **A pale line of one width runs round her in a large picture:** give her `isRimMild`. The light on her edges then falls off step by step towards
  her middle and takes the colour of her clothes. In a hall of laser light the hard line may stay.
- **Light hair burns to plain white:** a strong light from the side adds up on it. With `isRimMild` the shader presses that light together and the
  strands stay. Look at her hair at full size in the brightest shot, since a small sheet hides it.
- **A thin black cord hangs at her back:** the dancer of the guide wore one, and the model copied it. Lay her cut out on
  plain green once, look at her back and her waist, and give the scene `"no_cord": true` before you pack it.
- **A flying black ribbon turns half see-through for a moment:** the cut-out model loses black cloth that moves fast. Look at a sheet of her on
  plain green, and give the scene `"keep_black": true` before you pack it. Everything black before the grey wall then stays whole.
- **Stripes show in the light on her clothes:** read the outline from its small, soft copy, as `softCover` does.
- **The giant loses her head or hides behind a dancer:** show her only in views from far away and slightly above.

## Where it is used

- [Dancer in the hall of light tubes](../dancer-in-the-hall-of-light-tubes.md), `scenes/clapcrowd.js`: one dancer, then
  rows, circles and a crowd
