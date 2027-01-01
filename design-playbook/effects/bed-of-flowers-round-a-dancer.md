# Bed of flowers round a dancer

Large glowing flowers that look like photos grow out of the ground close round a dancer, one after the other on the slow beat:
low ones before her feet, plants higher than she is at both sides, and more of them behind her.

## Which program makes it

- **Picture model:** MiniMax H3-Image draws each plant once, whole and alone.
- **Cut-out model:** BEN3 takes the grey wall away behind it.
- **three.js and shader:** `song_visualizer/kit/flower-bed.js` of `mvs-sp` sets the plants on the ground, lets them grow and lean in the wind,
  and mirrors them in the floor.

## How it is made

1. **Choose seven plants that grow in this world,** five high ones and two low ones, each built in another way: a cone of small flowers, a hanging
   bell, a wide star, a flat umbrella. Take their colours from the world, and none from the dancer's dress.
2. **Write each as a job with `"look": "bed"`** in the song's list. Give a high one a tall size (`768x1344`) and a low one a wide size
   (`1344x768`).
3. **Draw them, and look at each at full size.** Keep a plant that is whole, looks like a photo of something that grew by itself, and holds
   nothing like an eye or flesh.
4. **Cut them out and pack them:** `bash scripts/song-videos/cut_out_bed_plants.sh <song>`. It ends with `BED PACKED`.
5. **Set the bed into the scene** and write down when it stands.
6. **Look at a still of every scene that shows her whole,** wide and tall. Seven or more large flowers are seen in each, and none covers her.

## The code

The words that all plants have in common, from the list of Two Suns, One River:

```text
Real photo of a living wild plant that no one has ever seen, taken with a macro lens, whole from its highest tip to the ground it stands on,
free space above it and at both sides, before a plain even middle grey wall and nothing else, every vein, hair and grain of pollen tack
sharp. It grew by itself and is not perfect: no two petals and no two leaves are alike. Its flowers glow in full saturated colours because
warm light shines through the thin petals from behind, like the paper of a lantern. Real petals and real leaves, no felt, no fabric, no
wool, no plush, nothing made by hand, nothing like flesh, no eyes, no face, no animal. No text, no letters, no logo.
```

The bed in a scene, from `scenes/icebloom.js`. `BED_TIMES` holds the seconds in which the bed stands:

```js
const BED_TIMES = [[5, AT.breath - 1.2], [AT.feathers - 3, AT.wheel + 0.6], [AT.last - 6, 999]];
const bed = buildFlowerBed(scene, await loadBed("icebloom", BED_DICT), layBed({bedDict: BED_DICT, isTall, seed: 8, livingList: LIVING_LIST}), {time: air.time, mirror: 0.3});
bed.show(t, {eye: camera.position, ...findLights(beatAt(t)), grownAt: findBedGrowth(t, BED_TIMES, countAt), body: 0.9, glow: 0.35 + 0.25 * beatAt(t), dancers: places});
```

Each plant waits for a slow beat of its own, then grows for four of them. The whole bed sinks together:

```js
return (_, wait) => stands ? smooth(0, 4, countAt(t) - countAt(stands[0]) - wait * 4.5) * (1 - smooth(stands[1], stands[1] + 1.6, t + wait * 0.5)) : 0;
```

A petal shines by itself, while moss and stalks stay as the light of the world leaves them. The shader knows a petal by its strong colour that
is not green:

```glsl
float petal = smoothstep(0.25, 0.70, (most - least) / max(most, 0.02)) * smoothstep(0.10, 0.45, most) * (1.0 - smoothstep(0.02, 0.14, seen.g - max(seen.r, seen.b)));
lit += seen.rgb * petal * glow;
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Slow beat | the petals shine brighter, and the next plants begin to grow |
| First bars of a new part | the bed grows, plant by plant, 3 to 5 seconds before she dances |
| Quietest part | the bed sinks into the ground |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Rings | 11 low plants at 5.0 to 6.6 from her, 11 high ones at 6.4 to 8.0, 13 at 9.0 to 11.5 | nearer ones cover her feet, farther ones look like a border |
| Height | 1.9 to 2.9 for low ones, 5.0 to 9.5 for high ones, while she is 7.5 | higher ones at the sides close the picture like a garden |
| `aside` in a tall picture | 0.74 | presses the rings together, so that flowers stand at both sides of her there too |
| `glow` | 0.25 to 0.60 | more of it burns light petals to white |
| `mirror` | 0.25 to 0.35 | how strong the plants are seen in a wet floor |

## What to look out for

- **A plant looks like a toy of felt:** write "real photo of a living wild plant", and name felt, fabric and plush as things it is not.
- **A plant stands before a dancer:** give `show` the place of each dancer in `dancers`. A plant between the camera and one of them then fades.
- **A tiny plant stands lost among large ones:** let it fade near its full size instead of shrinking it.
- **The plants look flat from above:** hide the bed in every view from high above.
- **The bed covers a living plant or a name far behind:** pass the living plants to `layBed`, and give the name a place in `dancers` with `room`
  and `above`.
- **She and her flowers are small in a wide picture:** let the camera of each dance go through `comeNear(findCamera(t), {isTall})` from
  `kit/dance-distance.js`. It brings the eye and its aim towards her together, so the sky and far things stay where they are.
- **A ring painted on the floor round her looks like a grey bar before her feet:** from low down the flowers hide its back half. Paint a ring
  only in a view from high above, where the bed is hidden.
- **Three dancers stand outside the bed:** set them nearer to each other, about 4.9 to each side in a wide picture.

## Where it is used

- [Dancer on the white paper](../dancer-on-the-white-paper.md), `scenes/inkpaper.js`: a flood of colour brings the flowers
- [Dancer before the frozen waterfall](../dancer-before-the-frozen-waterfall.md), `scenes/icebloom.js`: torches, veils and star flowers on the ice
- [Dancer in the orchard of paper moons](../dancer-in-the-orchard-of-paper-moons.md), `scenes/papermoon.js`: globes, towers and water cups
  round the pond
