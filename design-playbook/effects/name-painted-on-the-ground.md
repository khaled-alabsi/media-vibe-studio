# Name painted on the ground

In the last seconds the artist's name lies on the road or the floor like old paint, in the right perspective.

## Which program makes it

Our own shader in `song_visualizer/kit/sportfilm-place.js` of `mvs-sp` paints it into the photo. The picture model draws the
ground without any letters, since a model often spells a name wrong.

## How it is made

1. **Write the name** in white on black into a small picture, with the browser's own drawing tool.
2. **Lay it flat on the ground.** The shader works out how far away each point of the ground is. The closer a point lies to
   the horizon, the farther away it is.
3. **Take the ground's own marks away** under the letters, so that the white line of a road does not run through the name.
4. **Wear it down.** A cloudy pattern takes small pieces out of the paint.
5. **Add it to the photo,** a little brighter where the ground is bright.

## The code

```glsl
float far = 0.5 / (horizon - p.y);
vec2 inPaint = vec2((p.x - vanish) * SHAPE * far / paintAt.z + 0.5, (far - paintAt.x) / paintAt.y);
if (all(greaterThan(inPaint, vec2(0.0))) && all(lessThan(inPaint, vec2(1.0)))) {
  float worn = smoothstep(0.25, 0.6, billow(inPaint * vec2(60.0, 22.0)) + 0.25);
  colour = mix(colour, vec3(0.8, 0.76, 0.7) * (paintGlow + bright * 1.4) * light, texture2D(paint, inPaint).r * worn * paintAt.w);
}
```

A shot that ends a film, from `scenes/anvilhall.js`:

```js
floor: {...AISLE, paintSpot: [2.0, 2.3, 1.4], tallPaintSpot: [2.15, 1.4, 1.05], paintGlow: 0.9}
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Last beat of the song | the name comes in within 0.8 seconds |
| End | the picture goes dark with the last sound |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `paintSpot` | `[distance, length, width]`, such as `[2.0, 2.3, 1.4]` | where the name lies |
| `tallPaintSpot` | narrower, such as `[2.15, 1.4, 1.05]` | keeps the name inside a tall frame |
| `paintGlow` | 0.25 on a lit road, 0.9 on a black floor | brightness of the paint |

## What to look out for

- **Something runs through the name:** put it where the ground is empty, such as between the rails.
- **The name distracts from the picture:** show it once, at the end.

## Where it is used

- Every design of the [sport film](../sport-film-of-photos.md), as its last picture
