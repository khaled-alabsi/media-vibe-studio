# Bed of flowers round a dancer

Large glowing flowers that look like photos grow out of the ground close round a dancer, one after the other on the slow beat:
low ones before her feet, plants higher than she is at both sides, and more of them behind her.

## Which program makes it

- **Picture model:** Z-Image draws each plant once, whole and alone, in about 70 seconds at 1152 x 2016. It runs on the second card beside the
  filming. MiniMax H3-Image, which drew the first four beds, makes them larger, but they look less like photos and the filming has to wait.
- **Cut-out model:** BEN3 takes the grey wall away behind it.
- **three.js and shader:** `song_visualizer/kit/flower-bed.js` of `mvs-sp` sets the plants on the ground, lets them grow and lean in the wind,
  and mirrors them in the floor.

## How it is made

1. **Choose seven plants that grow in this world,** five high ones and two low ones, each built in another way: a cone of small flowers, a hanging
   bell, a wide star, a flat umbrella. Take their colours from the world, and none from the dancer's dress.
2. **Write each as a job with `"look": "bed"`** in the song's list. Give a high one a tall size (`768x1344`) and a low one a wide size
   (`1344x768`).
3. **Draw them** in the background, `bash scripts/song-videos/try_picture_models.sh <list.json> zimage 1 1152x2016 <folder> <plant> ...`, and place
   each good one in the film's folder as `<plant>.png`. **Look at each at full size.** Keep a plant that is whole, looks like a photo of something that grew by itself, and holds
   nothing like an eye or flesh.
4. **Cut them out and pack them:** `bash scripts/song-videos/cut_out_bed_plants.sh <song>`. It ends with `BED PACKED`.
5. **Set the bed into the scene** and write down when it stands.
6. **Look at a still of every scene that shows her whole,** wide and tall. Seven or more large flowers are seen in each, and none covers her.

## The plants so far

Take none of these again for another world. The last two of each world are the low ones.

| World | Plant | What it looks like |
| --- | --- | --- |
| White paper | Scroll-petal spire | nine flowers up one stalk, petals rolled up at their ends, indigo and violet |
| White paper | Crown | three stems, each with rings of long pointed petals, coral to yellow |
| White paper | Seed lanterns | bent thin stems with hollow papery pods that glow saffron yellow |
| White paper | Pinwheel | round flowers whose twelve narrow petals all turn one way, turquoise and magenta |
| White paper | Plume | slender stalks that end in long soft hair, magenta to pale orange |
| White paper | Silky bowl | five open bowls of ten thin petals, close over the ground |
| White paper | Button cushion | about forty flowers like small wheels over a dome of moss |
| Frozen waterfall | Torch | a long dense cone of narrow tubes, deep orange to yellow |
| Frozen waterfall | Veil | five wide, crumpled petals, magenta with a dark spot at each root |
| Frozen waterfall | Berry twigs | bare twigs full of half transparent berries, turquoise and violet |
| Frozen waterfall | Ring wand | wreaths of small lipped blossoms, one above the other, violet blue |
| Frozen waterfall | Sun disc | one wide flower of about forty long petals that looks at the viewer, golden yellow |
| Frozen waterfall | Heath cushion | hundreds of small bells in one rounded cushion, pink and white |
| Frozen waterfall | Star flower | open stars of eight pointed petals, close over the ground |
| Paper moons | Globe | a loose ball of hundreds of small stars on fine spokes, violet and pink |
| Paper moons | Fringed cup | a cup with torn, waved edges, flamed in orange and yellow |
| Paper moons | Hanging drops | arching stems with a row of drops below each, magenta with a white inner drop |
| Paper moons | Bent-back flame | petals bent all the way back, long threads below, golden and orange red |
| Paper moons | Blue tower | towers of open round blossoms, turquoise blue |
| Paper moons | Primrose cushion | about thirty round flowers over a flat rosette of wrinkled leaves |
| Paper moons | Water cup | four deep cups of about twenty pointed petals, close over the ground |
| Coloured windows | Chequered bell | four large hanging bells with a fine pattern of squares, ruby red and cobalt blue |
| Coloured windows | Fire wreath | wreaths of about thirty curved tubes, scarlet and magenta |
| Coloured windows | Skirted cone | long petals that hang like a skirt round a high orange red dome, emerald to golden yellow |
| Coloured windows | Long trumpet | seven hanging trumpets with curled tips, golden yellow to deep orange |
| Coloured windows | Ringed candle | candles of small plump blossoms in even rings, violet, cobalt blue and turquoise |
| Coloured windows | Sun ray | twelve open flat flowers with a dark stripe down each petal, close over the ground |
| Coloured windows | Flame flower | about twenty flowers with petals swept back, over leaves like marble, magenta and white |
| Two suns | Lemon funnels | wide, waved funnel flowers that look to all sides, lemon yellow |
| Two suns | Speckled bunch | a tall bunch of crumpled flowers with orange speckles, golden yellow, over dark leaves with rose veins |
| Two suns | Red star wheel | a tower of large round flowers, deep red with a white star in the middle |
| Two suns | Orange claw | a dense column of pointed orange flowers that all look down |
| Two suns | Blue umbrella | round bunches of turquoise flowers, one above the other |
| Two suns | Marigold cushion | a round cushion of small golden flowers |
| Two suns | Star rosette | flat pink stars with a blue middle, close over the ground |
| Wheat and whales | Double sunflower | four hairy stems, each with one wide round flower in two rings of petals, golden yellow to deep red orange |
| Wheat and whales | Blue mist star | wide flowers with fine veins and a crown of violet threads and green horns, sky blue and cobalt |
| Wheat and whales | Belted teasel | egg shaped heads of fine spikes with a belt of open blossoms round the middle, violet, magenta and turquoise |
| Wheat and whales | Sword row | three high stems, each with a row of ten waved funnels along one side, coral, magenta and apricot |
| Wheat and whales | Ringed dome | domes of about forty flat blossoms, each with a white eye, a crimson ring and a pink ring |
| Wheat and whales | Clover ball | about fourteen balls of narrow tubes, deep pink with a cream root, two of them golden |
| Wheat and whales | Silk cup | about fifteen crumpled cups that shine like silk, orange, hot pink and lemon yellow |
| Two lighthouses | Tower cone | two slim cones packed from foot to tip with small funnels, violet blue with long pink threads |
| Two lighthouses | Artichoke crown | rings of stiff pointed petals round a dome of ivory threads, turquoise to pale gold |
| Two lighthouses | Pin dome | round domes of bent threads with a pearl at each tip, golden yellow |
| Two lighthouses | Flame arch | thin dark stems in wide arches with a double row of small funnels on top, golden orange |
| Two lighthouses | Ball umbrella | five round umbrellas of small balls on thin rays, lime green and white with a violet edge |
| Two lighthouses | Ice daisy mat | flowers of a hundred fine shining petals like rays, magenta with a white ring and a yellow middle |
| Two lighthouses | Stonecrop cushion | hundreds of small five pointed stars over leaves like beads, lemon yellow and white |
| Glass dial | Spiral ball | round heads of more than a hundred petals rolled like cones in exact spirals, orange, red and golden yellow |
| Glass dial | Swaying disc | seven thin stems, each with one flat flower of eight pleated petals, magenta round a yellow middle |
| Glass dial | Lipped tower | stems packed with puffed flowers of two lips, golden yellow at the foot to rose at the top |
| Glass dial | Barred vine | a woody vine with flat flowers of eight petals, violet with a crimson bar down each petal |
| Glass dial | Bristle ear | bent grass stems with nodding ears of long silky bristles, silver and rose gold |
| Glass dial | Plate flower | open funnels over round leaves like plates, orange, scarlet and golden yellow |
| Glass dial | Paper button | round flowers of stiff shining petals like dry paper, rose, white and lemon yellow |
| Train across the water | Dotted water spike | dense spikes of small ruffled flowers with two yellow dots each, blue violet |
| Train across the water | Cup umbrella | five bare stems, each with a loose umbrella of about twenty five cups, rose pink |
| Train across the water | Bottle brush | cylinders of straight shining threads with a golden grain at each tip, crimson red |
| Train across the water | Overlapping pinwheel | bunches of smooth flowers whose five petals overlap, white with a golden yellow middle |
| Train across the water | Shell chain | hanging chains of round white buds with pink tips, the upper ones open with a yellow throat |
| Train across the water | Ringed button | flat heads of tiny tubes in coloured rings, magenta, violet and golden yellow |
| Train across the water | Lace star | five thin petals torn into long fringes over floating leaves, lemon yellow |
| Giant's hand | Hood tower | towers of flowers shaped like tall rounded hoods, deep violet blue |
| Giant's hand | Steel ball | round balls of hundreds of pointed stars, steel blue and turquoise |
| Giant's hand | Paper ruff | a star of stiff papery leaves round a dome of tiny crimson flowers, rose with white and green tips |
| Giant's hand | Red stemmed tower | long pointed towers of open flowers with four petals, bright magenta |
| Giant's hand | Crowned bells | a ring of six large hanging bells under a tuft of green leaves, orange red |
| Giant's hand | Lilac disc | flat flowers of about forty narrow petals round a golden orange middle, lilac blue |
| Giant's hand | Web rosette | thick pointed leaves in spirals with white threads from tip to tip, ruby red and violet |
| Caravan of stars | Torch fan | seven thorny canes that spread like a fan, each with a bunch of tubes at its end, flame orange |
| Caravan of stars | Pad cactus | flat blue green pads with large silky cups on their edges, lemon yellow |
| Caravan of stars | Paper vine | arching branches with groups of three leaves as thin as paper, golden orange and apricot |
| Caravan of stars | Hairy paw | fans of narrow tubes with fine hair, emerald green with a red foot |
| Caravan of stars | Silk spike | loose spikes of open cups round a yellow column, turquoise blue with a violet ring |
| Caravan of stars | Ribbed mound | short ribbed cactus columns with large funnels on top, scarlet orange |
| Caravan of stars | Thread burst | stars of ten satin petals with more than a hundred long threads, pale gold and white |
| Old carousel | Feather cup | open cups with torn, twisted petal edges, golden yellow with crimson flames and green streaks |
| Old carousel | Tiled disc | flat flowers of stiff petals laid like roof tiles, hot pink with lime tips and violet with white tips |
| Old carousel | Hanging dancer | flowers on long thin stalks with four petals bent up over a full bell, magenta and violet blue |
| Old carousel | Trumpet wheel | vines with wheels of long thin trumpets like spokes, rose outside, cream and golden yellow inside |
| Old carousel | Tissue ball | round flowers of more than a hundred thin petals in a spiral, white with a violet rim and a lime green middle |
| Old carousel | Tent funnel | wide funnels with white and crimson bands and a yellow throat |
| Old carousel | Fringed coin | flat flowers of five fringed petals, turquoise and white with a violet ring |

## The code

The words that all plants have in common, from the list of Two Suns, One River:

```text
Real photo of a living wild plant that no one has ever seen, taken with a macro lens, whole from its highest tip to the ground it stands on,
before a plain even middle grey wall and nothing else, every vein, hair and grain of pollen tack sharp. It is a lush, dense, strong old plant
with very many large open flowers close together, and it fills nearly the whole picture with only a narrow free border round it. It grew by
itself and is not perfect: no two petals and no two leaves are alike. Its flowers are fresh, in their best hour. Strong bright sunlight from
behind the plant passes through every thin petal, so that all its flowers shine brilliantly in vivid, pure, saturated colours, much brighter
than the leaves and the wall, with a fine bright rim of light on every petal. No lamp, no bulb and no source of light is seen. Real petals and
real leaves, no felt, no fabric, no wool, no plush, nothing made by hand, nothing like flesh, no eyes, no face, no animal. No text, no letters,
no logo.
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

## One or two plants that open while she dances

A real bud that opens beside her makes the whole bed look alive. The open plant is already drawn, and the video model finds the way from the
bud to it:

1. **Draw the plant closed,** with the picture of the open one as the reference. Give the job `"look": "bud"`, since every job with the look
   `bed` is packed as a plant of the bed. The words of the closed pinwheel:

   ```text
   The same photo as <Picture 1> taken two days earlier: the same plant with the same four green stems, the same fine dark green leaves and the
   same moss, in the same place and the same size, before the same plain grey wall. Only its four flowers are new: each is still a tightly
   closed slim pointed bud, its narrow turquoise petals with magenta tips folded upright against each other, so that no golden middle is seen.
   ```

2. **Film it in five seconds,** with the closed picture as `picture` and the open one as `picture_end`.
3. **Cut it out** with `bash scripts/song-videos/cut_out_filmed_dances.sh <song> <scene>`, and pack it like a living plant.
4. **Set it beside her at the edge of the bed.** `opens` is how many seconds it takes, and `comes` the second at which it begins. Give the same
   list to `layBed`, so that no other plant grows in its place:

   ```js
   const BUD_LIST = [
     {clip: "h3-open-wheel", aside: [-5.9, -4.5], z: -3.4, high: 9.2, foot: 0.09, opens: 7, comes: AT.chorus1 + 0.6},
     {clip: "h3-open-bowl", aside: [6.8, 4.9], z: 0.8, high: 4.0, foot: 0.10, opens: 6, comes: AT.chorus1 + 2.6},
   ];
   const buds = buildLivingPlants(scene, dances, placeLivingPlants(BUD_LIST, {isTall, groundAt: () => 0}));
   ```

Raise `foot` until the moss at the plant's root, which the clip cuts off at its sides, lies under the ground.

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
- **The plants are thin and small:** ask for a dense old plant that fills nearly the whole picture, and leave out words on free space round it.
- **A lamp stands in a flower:** the words "like the paper of a lantern" bring one. Write sunlight from behind, and that no lamp is seen.
- **The flowers do not glow:** say that they are much brighter than the leaves and the wall.
- **A plant stands before a dancer:** give `show` the place of each dancer in `dancers`. A plant between the camera and one of them then fades.
- **A low plant hides a hand that reaches to the ground:** add `isBent: true` to that dancer's place. Otherwise low plants may stand before the shins.
- **A tiny plant stands lost among large ones:** let it fade near its full size instead of shrinking it.
- **The plants look flat from above:** hide the bed in every view from high above.
- **The bed covers a living plant or a name far behind:** pass the living plants to `layBed`, and give the name a place in `dancers` with `room`
  and `above`. Make the clip of a living plant about 20 high, so that its head stands over the flowers. When a high flower still stands before its
  face in one view, add `...findHeadPlaces(livingSpots, t)` from `kit/living-plants.js` to `dancers`, and the dancer's own place `{x: 0, z: 0}`
  beside it: the list replaces the middle that `show` keeps free by itself.
- **She and her flowers are small in the picture, wide or tall:** let the camera of each dance go through `comeNear(findCamera(t), {isTall})` from
  `kit/dance-distance.js`. It brings the eye and its aim towards her together, so the sky and far things stay where they are.
- **A ring painted on the floor round her looks like a grey bar before her feet:** from low down the flowers hide its back half. Paint a ring
  only in a view from high above, where the bed is hidden.
- **Three dancers stand outside the bed:** set them nearer to each other, about 4.9 to each side in a wide picture.

## Where it is used

- [Dancer on the white paper](../dancer-on-the-white-paper.md), `scenes/inkpaper.js`: a flood of colour brings the flowers
- [Dancer before the frozen waterfall](../dancer-before-the-frozen-waterfall.md), `scenes/icebloom.js`: torches, veils and star flowers on the ice
- [Dancer in the orchard of paper moons](../dancer-in-the-orchard-of-paper-moons.md), `scenes/papermoon.js`: globes, towers and water cups
  round the pond
- [Dancer among the coloured windows](../dancer-among-the-coloured-windows.md), `scenes/windowmeadow.js`: flowers in the colours of the glass
- [Dancer under the whales](../dancer-under-the-whales.md), `scenes/wheatwhales.js`: summer flowers at the edge of the wheat
- [Dancers between two suns](../dancers-between-two-suns.md), `scenes/suncolours.js`: river flowers in full sun colours
- [Dancers between two lighthouses](../dancers-between-two-lighthouses.md), `scenes/cloudlamps.js`: cones, domes and arches over the clouds
- [Dancer on the glass dial](../dancer-on-the-glass-dial.md), `scenes/clockmeadow.js`: meadow flowers and nodding grass on the clock
- [Dancers beside a train across the water](../dancers-beside-a-train-across-the-water.md), `scenes/seawagon.js`: water plants and shrubs of a warm coast
- [Dancer in the giant's hand](../dancer-in-the-giants-hand.md), `scenes/stonesleeper.js`: mountain flowers
- [Dancers and the caravan of stars](../dancers-and-the-caravan-of-stars.md), `scenes/starcaravan.js`: desert flowers and cacti
- [Dancer on the old carousel](../dancer-on-the-old-carousel.md), `scenes/ivyhorses.js`: garden flowers in the colours of a fair
