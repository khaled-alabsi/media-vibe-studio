# Cut-out athlete with burning edges

A person cut out of a photo stands in another place, changes the pose on the beat, and gets light on the edges of the body
with every kick.

## Which program makes it

The picture model draws the person in several poses. `scripts/song-videos/pack_sport_pictures.py` cuts the person out with
the background remover of the model server. Our shader in `song_visualizer/kit/sportfilm-athlete.js` of `mvs-sp` puts the
cut-out into the place and lights it.

## How it is made

1. **Draw the same person** in poses that lie one step apart, all from one portrait.
2. **Cut each one out.** Where the person was is kept, and the rest is transparent.
3. **Change the pose on the beat.** The pose before fades out within about a tenth of a second, and both are smeared the way
   the arms and legs went, which hides the change.
4. **Find the edge.** For each point of the body the shader looks at ten points round it. The more of them lie outside the
   body, the closer the point is to the edge.
5. **Light the edge** in the colour of the lamp behind the person.
6. **Lay a shadow** on the ground from the feet towards the viewer, since the light stands behind.

## The code

The edge and its light:

```glsl
float outside = 0.0;
for (int turn = 0; turn < 10; turn++) {
  float angle = float(turn) * 0.62832;
  outside += 1.0 - readHim(p + vec2(cos(angle) / SHAPE, sin(angle)) * 0.007).a;
}
outside = smoothstep(0.05, 0.6, outside / 10.0) * him.a;
float white = smoothstep(0.45, 0.8, bright);
colour += edgeColour * outside * edge * (0.25 + bright * 3.0) * (1.0 - 0.8 * white);
```

The change of the pose, where `since` is the time since the beat:

```js
const fresh = Math.exp(-since * 26);
now.show(pose, {...rest, smear: way.map((one) => one * fresh)});
last.visible = Boolean(before) && fresh > 0.03;
if (last.visible) last.show(before, {...rest, cover: fresh * 0.75, smear: way.map((one) => one * (0.4 + fresh))});
```

The breath widens the chest a little and leaves the rest of the body as it is:

```glsl
q -= (q - chest) * breath * 0.035 * exp(-dot(away, away) * 22.0);
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Beat | the next pose |
| Kick | the edges and the skin light up (`edge: 0.18 + strike * 1.25`) |
| Quiet part | only the breath moves |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `edgeColour` | `[1, 0.5, 0.2]` before fire | colour of the lamp behind |
| `breath` | 0.3 | how far the chest widens |
| `shade` | set for each shot | darkness of the shadow |

## What to look out for

- **A bright line of the old background round the body:** the shader drops the outermost rim with
  `smoothstep(0.3, 0.9, one.a)`.
- **White shoes and shirts glare:** they get less of the light than skin and dark cloth.
- **Feet that jump left and right look stupid:** poses are no walk. Use
  [filmed scenes](filmed-scenes-on-the-beat.md) for every movement of the legs, and a cut-out for somebody who stands.

## Where it is used

- [Sport film of photos](../sport-film-of-photos.md): the athlete of Dead Straight Road
