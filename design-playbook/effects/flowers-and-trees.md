# Flowers and trees

Plants that open slowly with the song, look real when one of them fills the screen, and are made anew for each video.

## Which program makes it

Shaders of our own, run by three.js. No model and no bought 3D object is used. Each kind stands in a file of its own in
`song_visualizer/kit/` of the repository `mvs-sp`.

## The kinds so far

| Kind | How it is built | Where |
| --- | --- | --- |
| [Lamp lily](#lamp-lily) | a cup of 39 pointed petals in five layers, on a round pad | Lanterns Under the Lake |
| [Feather flower](#feather-flower) | a goblet of 20 feathered arms on a jointed stalk | Lanterns Under the Lake |
| [Tree of hanging blossoms](#tree-of-hanging-blossoms) | an old trunk whose twigs carry about 1,000 long clusters | Lanterns Under the Lake |
| [Glass bell](#glass-bell) | nine bells that hang on threads from an arching stem | The Forest Learned My Name |
| [Orchid with a dotted lip](#orchid-with-a-dotted-lip) | three narrow petals, two wide ones and a frilled lip | The Forest Learned My Name |
| [Ball of stars](#ball-of-stars) | 110 small six-pointed stars on thin rays | The Forest Learned My Name |
| [Tree of light](#tree-of-light) | a young tree with a trunk of wound strands and boughs that leave it in a curve | The Forest Learned My Name |
| [Moonflower on a vine](#moonflower-on-a-vine) | one round sheet that untwists from a bud like an umbrella | Orchard of Paper Moons |
| [Spider lily](#spider-lily) | a wheel of seven flowers with narrow petals and long threads | Orchard of Paper Moons |
| [Iris](#iris) | three domed petals, three hanging ones and a golden beard | Orchard of Paper Moons |
| [Magnolia tree](#magnolia-tree) | five bare silver stems with a large cup on the tip of each twig | Orchard of Paper Moons |
| [Snowdrop](#snowdrop) | three glass petals that part round a cup with golden marks | Warm Hands, White Winter |
| [Winter rose](#winter-rose) | five broad petals round a crown of 46 threads | Warm Hands, White Winter |
| [Frost thistle](#frost-thistle) | a blue cone of 124 spikes in a collar of barbed leaves | Warm Hands, White Winter |
| [Witch hazel](#witch-hazel) | bare snowy stems with golden ribbons that unroll at each knot | Warm Hands, White Winter |
| [Flowers of ink](#flowers-of-ink) | a chrysanthemum of 150 curled petals, a peony of 46 torn sheets, a narcissus and a plum tree, all in black lines on white | Ink River |
| [Columbine](#columbine) | a hanging lamp of five cups, each drawn out backwards into a hooked spur | Glass Butterflies |
| [Hibiscus](#hibiscus) | five wide sheets, each over the next, round a long column of pollen | Glass Butterflies |
| [Scabious](#scabious) | a cushion with 70 pins in a ring of ruffled lace | Glass Butterflies |
| [Ginkgo](#ginkgo) | a slender tree whose fan leaves come loose and fly | Glass Butterflies |
| [Cornflower](#cornflower) | a wheel of ten ragged funnels round a dark middle | Whales Over the Wheat |
| [Golden poppy](#golden-poppy) | four silk sheets that unroll by day and shut at dusk | Whales Over the Wheat |
| [Vetch](#vetch) | a vine with curled leaf tips and spikes of small keeled blossoms | Whales Over the Wheat |
| [Oak](#oak) | a short mighty trunk, crooked boughs, lobed leaves and acorns | Whales Over the Wheat |
| [Papyrus](#papyrus) | five three-edged stalks, each with a ball of 96 long threads | Two Suns, One River |
| [Water hyacinth](#water-hyacinth) | a spike of 13 blossoms with a yellow eye, over leaves on swollen floats | Two Suns, One River |
| [Bird of paradise](#bird-of-paradise) | a long green beak that lets out orange sheets and a blue tongue | Two Suns, One River |
| [Baobab](#baobab) | a trunk like a jar, boughs like roots, and white blossoms on long cords | Two Suns, One River |
| [Sea holly](#sea-holly) | cones of 110 tiny flowers in stars of thorned steel blue leaves | Two Lighthouses |
| [Foxglove](#foxglove) | three spikes with 24 hanging bells each, pale and dotted inside | Two Lighthouses |
| [Sea pink](#sea-pink) | a cushion of 130 thin leaves with papery round heads on bare stalks | Two Lighthouses |
| [Pine in the wind](#pine-in-the-wind) | a bent trunk with flat layers of boughs, needles in tufts and cones | Two Lighthouses |
| [Dandelion](#dandelion) | a wheel of 120 yellow rays that shuts and opens again as a ball of 110 seeds | Grass in the Clocks |
| [Passion flower](#passion-flower) | ten petals under 150 banded threads, with three dark hands that turn | Grass in the Clocks |
| [Bindweed](#bindweed) | a striped funnel that turns open like a screw, on a climbing vine | Grass in the Clocks |
| [Apple tree](#apple-tree) | a crooked trunk that grows through a wheel, with blossoms pink outside and white inside | Grass in the Clocks |
| [Hydrangea](#hydrangea) | a ball of 90 flowers with four round petals, from green to blue or rose | Slow Train Across the Water |
| [Sweet pea](#sweet-pea) | a climbing vine whose flowers have a wavy sail, two pale wings and a keel | Slow Train Across the Water |
| [Sea lavender](#sea-lavender) | flat sprays of forked twigs with 336 tiny paper cups | Slow Train Across the Water |
| [Mangrove](#mangrove) | a tree that stands in the sea on slanting, forked roots, with long hanging seedlings | Slow Train Across the Water |
| [Gentian](#gentian) | a deep blue trumpet that turns open like a screw, pale and dotted with green inside | The Mountain Turns in Its Sleep |
| [Edelweiss](#edelweiss) | a star of 15 woolly rays round seven small yellow heads | The Mountain Turns in Its Sleep |
| [Pasque flower](#pasque-flower) | a furry violet bell that becomes a ball of 96 silver plumes | The Mountain Turns in Its Sleep |
| [Larch](#larch) | a straight trunk with hanging twigs, whose soft tufts turn from green to gold | The Mountain Turns in Its Sleep |
| [Queen of the night](#queen-of-the-night) | 30 white petals before 30 golden rays, with a brush of 110 threads, on a scaled bent tube | Caravan of Stars |
| [Desert rose](#desert-rose) | a grey swollen foot with short boughs and flowers of five petals, white with a rose edge | Caravan of Stars |
| [Aloe](#aloe) | a wheel of toothed leaves and a torch of 190 hanging tubes, yellow below and red above | Caravan of Stars |
| [Date palm](#date-palm) | a scaled trunk with 34 feathered leaves and four hanging bunches of fruit | Caravan of Stars |
| [Climbing rose](#climbing-rose) | a roll of 34 petals that comes loose from outside and turns as it opens, on a winding shoot | Old Carousel, Slow Stars |
| [Hollyhock](#hollyhock) | a straight stem with 20 saucers of five crumpled petals, open below and in bud above | Old Carousel, Slow Stars |
| [Ivy](#ivy) | strands that climb or hang, with leaves of five points and balls of 46 tiny green flowers | Old Carousel, Slow Stars |
| [Horse chestnut](#horse-chestnut) | a broad tree with leaves like hands and candles of 64 white flowers | Old Carousel, Slow Stars |
| Desert cup, daisy and tower of bells | five wide petals, 26 narrow rays, 38 bells on one stem | Rain Remembers Me, `desertbloom-flowers.js` |

Take none of them for a new video. Read how they are made, and build a kind with another shape.

## How a flower is made

1. **Describe a petal as a bent strip.** `u` runs from its root to its tip and `v` from its left to its right edge. An arc that starts with a
   lean and bends on the way gives its middle line.
2. **Write two shapes, the bud and the open flower,** and mix between them. In a bud the bend is twice the lean backwards, so that the tips meet.
3. **Open layer after layer,** the outer petals first. They lie nearly flat in the end, and the inner ones stay a cup.
4. **Make each petal hollow like a boat,** with a groove along its middle and a small wave, and give each one its own chance number for lean,
   length and tone.
5. **Find the direction of its surface by measuring:** work out the place of two points right beside it and take the cross product. The light is
   then right for any shape.
6. **Light it from four sides:** the moon or sun, the sky, the light that shines through a thin petal, and the light in its own heart.
7. **Add what one sees from near:** veins, a green back on the outer petals, stamens, and drops of water that catch the light.
8. **Lay the rows of points closer towards the tip,** `u = 1 - (1 - row / rows) ** 1.7`. With even steps a round petal shows corners in 4K.

### The code

From `kit/lampwater-lilies.js`, a petal of the lamp lily:

```glsl
// a place on a bent arc of length one that starts with the lean a: x along the axis, y away from it
vec2 arc(float a, float k, float u) { k = abs(k) < 0.01 ? 0.01 : k; return vec2(sin(a + k * u) - sin(a), cos(a) - cos(a + k * u)) / k; }

float open = smoothstep(layer * 0.42, layer * 0.42 + 0.58, open_ + (own - 0.5) * 0.12 * open_);
float lean = mix(0.56 - layer * 0.16, mix(1.38, 0.62, layer) + (own - 0.5) * 0.16, open), bend = mix(-1.02 + layer * 0.26, mix(-0.62, -0.30, layer) + (own - 0.5) * 0.22, open);
float long_ = mix(1.0, 0.60, layer) * (0.95 + 0.10 * own), across = 0.205 * mix(1.0, 0.72, layer) * mix(0.86, 1.0, open) * 2.05 * pow(u + 0.004, 0.62) * pow(max(1.0 - u, 0.0), 0.60);
vec3 out_ = vec3(cos(turn), 0.0, sin(turn)), side = vec3(-out_.z, 0.0, out_.x);
vec2 at = arc(lean, bend, u) * long_; float a = lean + bend * u; vec3 inner = vec3(0.0, sin(a), 0.0) - out_ * cos(a);
vec3 place = out_ * (at.y + 0.055 * (1.0 - layer * 0.6)) + vec3(0.0, at.x + 0.02 + layer * 0.03, 0.0) + side * v * across;
place += inner * (v * v * across * mix(0.85, 0.42, open) - 0.018 * exp(-v * v * 26.0) * (1.0 - u));      // hollow like a boat, with a groove along its middle
```

The direction of the surface, for every kind:

```glsl
vec3 one = (findPlace(u + up, v) - local) / up, two = (findPlace(u, v + across) - local) / across; normal_ = cross(two, one);
```

## Lamp lily

A white, pale blue or honey-coloured water lily opens on a dark green pad and holds a small golden light in its heart. The light shines through the
petals and falls on the pad, whose veins fork towards a red, raised rim. Beads of water stand on it.

A winding stem goes down to the ground, so that a diving camera sees where the lily comes from. Its image in the water is the same flower upside
down, laid over the water and clearer the flatter one looks.

**File:** `kit/lampwater-lilies.js`

## Feather flower

It grows between the roofs of a drowned town. The stalk is a row of little beads, and a crown of 20 coral or sand-coloured arms unrolls on it like a
fern. Each arm carries 46 fine barbs on either side, and one looks through between them. A turquoise light runs up the stalk and out to the tips.

The barbs are no shapes of their own. The shader leaves out the parts of the strip that lie between them:

```glsl
float barbs = 46.0, lean = u * barbs - abs(v) * 2.6, one = abs(fract(lean) - 0.5), fine = fwidth(lean), rib = smoothstep(0.10, 0.05, abs(v));
float cover = max(rib, smoothstep(thick + fine, thick - fine, one) * step(abs(v), end));
if (cover < 0.5) discard;
```

**File:** `kit/lampwater-feathers.js`

## Tree of hanging blossoms

An old tree stands on the ground of the lake and spreads over the water. Its trunk looks like twisted strands, its bark has long plates with cracks
and moss, and its roots grip the paving far below. White clusters up to three metres long hang from the twigs and swing, the lower part further than
the upper one.

1. **Grow the wood once, before the video starts:** a trunk, seven boughs, seven branches on each bough and five twigs on each branch. Every one is a
   line of points that wanders a little, climbs first and then bends under its own weight.
2. **Write beside each point when it is born,** from 0 at the root to 1 at the last twig. The tree then grows by itself when one number rises.
3. **Hang a cluster on every twig,** with 44 blossoms each. One blossom is a round banner that folds back over two wings.
4. **Open them from the top down.** The tip of a cluster stays in bud.
5. **Put pairs of leaflets between them,** or the tree looks like a white cloud.

```js
// a bough first climbs, then its own weight bends it down
if (level === 1) heading.y += 0.13 * (0.62 - share) - 0.045 * Math.max(0, at.y - crown);
if (level === 2) heading.y += 0.02 - 0.09 * share;
if (level === 3) heading.y -= 0.07;
```

**File:** `kit/lampwater-tree.js`

## Glass bell

A stem as high as the dancer goes straight up and then bends over. Nine blue and violet bells swing on it, each on a thread of its own, turned a
little to the left and the right. The lowest is open first. Inside one sees plum dots, and a small lamp whose light comes through the skin.

A bell is one sheet rolled into a tube. Its width changes from the crown to the rim, and the rim rolls outward in five lobes:

```glsl
float a = v * 3.14159, lobe = 0.5 + 0.5 * cos(a * 5.0), rim = smoothstep(0.66, 1.0, u);
float wide = 0.36 * pow(smoothstep(-0.02, 0.34, u), 0.6) + 0.05 * u + rim * rim * mix(-0.10, 0.34, ripe) * (0.65 + 0.35 * lobe) + 0.012 * cos(a * 5.0) * u;
```

**File:** `kit/mosslight-flowers.js`, the kind `bell`

## Orchid with a dotted lip

Pink and violet orchids sit on a fallen trunk, up to six on one bent stem. Three narrow petals stand behind two wide ones, and below them hangs a
round, frilled lip with a golden throat and rows of plum dots. The heart glows, and its light runs out along the veins. All blossoms of a stem look the same way, towards the camera.

They open in the darkest part of the song, where they shine a little by themselves and nothing else is lit.

**File:** `kit/mosslight-flowers.js`, the kind `orchid`

## Ball of stars

A round head as large as a football stands on a straight stem. Its 110 rays go out to all sides like the seeds of a sunflower, and each carries a
star of six petals. The upper stars open first.

```glsl
float high = 1.0 - 2.0 * (number + 0.5) / 110.0, round_ = number * 2.39996, flat_ = sqrt(1.0 - high * high);
vec3 way = vec3(cos(round_) * flat_, high, sin(round_) * flat_);      // evenly spread over a ball
```

**File:** `kit/mosslight-flowers.js`, the kind `star`

## Tree of light

A seedling becomes a tree beside the dancer, with a faint light running up in the furrows of its bark.

1. **Let every bough leave the trunk in a curve.** It leans out over its first part, climbs, and sinks a little at its end. A straight bough set at
   an angle looks like a rod.
2. **Wind the trunk out of strands,** with 44 steps along it and 32 sides round it, so that no flat side shows when it stands near. It carries 10
   boughs, each with 8 branches and 6 twigs on each branch.
3. **Begin each shoot as a fine point that thickens as it grows,** and keep the leaves small, darker in one clump and lighter in the next.
4. **Write beside each point how far round and how far along its branch it lies,** and draw the bark from these two numbers: plates with dark
   furrows between them that run along the wood, fork and close, finer cracks inside a plate, and moss on what looks up. Let the noise repeat
   after a whole number of furrows, so that no seam runs down the branch.
5. **Let the roots leave the trunk downwards, wander and dive into the water,** each thinner towards its end.

**File:** `kit/mosslight-plants.js`, the function `buildShadowTree`

## Moonflower on a vine

A vine winds up a crooked old stick, higher than the dancer. Heart-shaped leaves hang from it, and seven buds stand on it in two rows, twisted like
a shut umbrella. Each one untwists into a round disc of felt with a pale star of five rays, a golden heart, fine dots in rings and a rim of violet or
magenta. In the quiet part of the song they are the only things that shine.

Let each flower look another way and give it a size and a stage of its own, and leave more than one in four half shut. White discs of one size that
all face the camera look like a heap of plastic balls from afar.

The whole flower is one sheet: its first part is the tube, the rest the disc. The twist is a turn round the axis that goes back to nothing as it opens:

```glsl
float turn = a + (1.0 - ripe) * w * 3.2;      // w runs from 0 at the tube to 1 at the rim, ripe from bud to open flower
```

**File:** `kit/papermoon-flowers.js`, the kind `moonflower`

## Spider lily

A bare stem carries a wheel of seven golden flowers. Six narrow petals of each one curl back, and six threads with a grain at the end reach far out
and up. A patch of 34 in front of dark trees looks like small fireworks that stand still.

Let the petals curl by a different amount each, and never until their tips touch the stem. When all of them close to a ring, a flower looks like a
cage of wire.

**File:** `kit/papermoon-flowers.js`, the kind `spider`

## Iris

Sword-shaped leaves stand in a fan, and three flowers open on each stem from the top down. Three pale violet petals stand up and close to a dome, three
deep violet ones hang and carry a golden beard, and veins fork from the middle of every petal to its waved edge.

**File:** `kit/papermoon-flowers.js`, the kind `iris`

## Magnolia tree

Five silver stems come out of one root, lean out and turn upright again. The tree has no leaf at all, so that one sees every twig, and a pink and cream
cup as large as two hands stands on each of its 205 tips. The cups open from the crown down.

1. **Pull each twig upright on its way.** One number says how strongly, and it is largest for the thin ones:
   `heading.lerp(V(0, 1, 0), lift * share)`.
2. **Set a flower on the last point of every stem, bough and twig,** and give it a moment of its own to open, later the lower it stands.
3. **Light the wood from one side.** With the same light all round it, the tree looks cut out of paper.
4. **Let the fine lines on the petals fade with the distance.** From afar they read as stripes.

**Files:** `kit/papermoon-magnolia.js`, and the kind `magnolia` in `kit/papermoon-flowers.js`

## Snowdrop

Five drops hang in a clump, each from a stem that goes up and bends over at its end. Shut, three long petals close to a drop of glass. Open, they
stand off like wings and show a short cup with a golden mark on each of its three lobes, and a warm light between them.

The axis of a flower points down, with a slow swing, and everything on it is built along that axis:

```glsl
vec3 axis = normalize(vec3(0.0, -1.0, 0.0) + d * (0.22 + swing));      // d points away from the middle of the clump
```

**File:** `kit/icebloom-plants.js`, the kind `snowdrop`

## Winter rose

Dark leaves like hands with seven fingers lie over the snow, and three cool white flowers with a breath of violet at the rim look at the camera.
A ring of small green cups and a crown of 46 golden threads stand in the middle, and fine dots run out from there over the petals.

A broad petal shows corners near its root, where it widens fast. Give that part more points by bending `u` before you use it:

```glsl
u = 1.0 - pow(1.0 - u, 1.8);
```

Keep the petals cool. In salmon or cream with red veins they look like flesh.

**File:** `kit/icebloom-plants.js`, the kind `winterrose`

## Frost thistle

A blue cone sits in a collar of eleven long blue and violet leaves with barbs, white with frost along the middle and at each tooth. The cone is a ball
drawn out upwards, with 124 small spikes set by the golden angle, and a warm light glows between them. The collar opens like a hand. Its leaves shine a
little in their own blue: lit from outside alone, they turn grey in a warm light.

The barbs come from the width of the leaf, which grows like the teeth of a saw and only at the edge:

```glsl
float saw = fract(u * many); return leafWidth(u, 0.30, 0.75) * (0.62 + 1.55 * saw * saw * saw * pow(abs(v), 4.0) * smoothstep(0.04, 0.16, u));
```

**File:** `kit/icebloom-plants.js`, the kind `thistle`

## Witch hazel

Crooked stems rise from one root and spread like an open fan, bare and with snow on their backs. On the knots of the twigs sit 616 tufts of three
flowers, each with four golden ribbons that lie rolled up like a watch spring and unroll in the cold, from the foot of the tree to its crown.

1. **Turn the wood at every knot** by a chance amount, and more the thinner it is. The magnolia's twigs all strive upwards, these go where they like.
2. **Unroll a ribbon by its bend alone.** The arc is the same strip in both states, with a bend of 11 when it is rolled up and about 1 when it is open:
   `bend = mix(11.0, 0.9 * sin(own * 40.0) + 0.4, sqrt(ripe))`.
3. **Crinkle it** with a fast small wave, which grows as the ribbon opens.
4. **Lay snow on each part of the wood that looks up,** and leave enough bare twigs between the tufts, or the tree becomes one golden cloud.

**Files:** `kit/icebloom-hazel.js`, and the kind `hazel` in `kit/icebloom-plants.js`

## Flowers of ink

Four plants that look drawn with a brush on white paper, and still stand in the room and open. The chrysanthemum has one large head of 150 narrow
petals and two smaller ones, and the inner petals bend over the middle while the outer ones hang and turn their tips up. The peony is a bowl of 46
petals in three rings, whose edges are torn. The narcissus carries six petals behind a small cup. The plum tree has black, broken boughs and round
blossoms on bare wood.

1. **Leave the petal white,** the white of the paper, with a trace of grey at its root.
2. **Draw a line along its edge** whose thickness changes with a slow noise, as a hand presses more or less:

   ```glsl
   float edge_ = smoothstep(0.98 - 0.26 * (0.35 + 0.65 * noise2(vec2(u * 3.0 + own_ * 9.0, own_ * 31.0))), 0.99, max(abs(v), smoothstep(0.80, 1.0, u) * 0.99));
   ```

3. **Give a narrow petal a pointed tip** by moving its points towards the tip, `u = 1.0 - pow(1.0 - u, 1.7)`. With even steps the tips are cut square.
4. **Taper the trunk to a point at its broken ends.** A blunt end looks like a sawn pipe.

**Files:** `kit/inkpaper-flowers.js` and `kit/inkpaper-plum.js`

## Columbine

A thin stem forks four times, and on each fork hangs a lamp: five pointed petals like a star, inside them five pale cups, and behind each cup a long
spur with a hook at its end. A bundle of golden threads hangs out of the middle.

1. **Make cup and spur one tube,** wide at the mouth and thin at the back. `u` runs from the mouth to the hooked tip, so that the light colour of the
   lip passes into the dark one of the spur without a seam.
2. **Let the fork arch over before the lamp hangs,** and turn the lamp a little to the eye, or one sees only its back.
3. **Keep the cups darker than cream.** Under a high sun they burn out to white paper.
4. **Build the bundle in the middle from twelve single threads.** One sheet for all of them turns into a trumpet in a close view.

## Hibiscus

A shrub with broad, toothed leaves and three flowers. Each bud is rolled up like an umbrella, and five sheets as wide as a hand unroll from it round
a column that carries 51 grains of pollen on fine hairs and five red dots at its tip.

1. **Wind the bud round its column** by turning each sheet further the nearer a point lies to its tip, `wind = (1.0 - ripe) * (0.6 + 2.6 * u)`.
2. **Tilt each sheet across its width,** so that one side lies over the next sheet and the other under the last one. Sheets that all lie flat cut
   through each other.
3. **Let the ruffle grow towards the edge** from two waves of different length, and leave the middle smooth.

## Scabious

Three bare stalks, and on each a cushion of small buds with 70 pins in it, inside a ring of 26 ruffled petals like lace.

1. **Build the lace in two rings,** every second petal shorter and standing up more.
2. **Give each petal three soft lobes.** Deep ones turn the lace into spikes.
3. **Set the pins by the golden angle** over the cushion, and let them grow last.

## Ginkgo

A straight, slender tree with boughs that rise at a steep angle. Tufts of four fan leaves sit on short knots along all of them, green at first and
yellow later, and in the song's last part of the tree they come loose one after the other and beat their two halves like wings.

1. **Split the fan in its middle,** and run fine ribs out from the stalk like rays.
2. **Let one number carry the flight:** how long ago the first leaf came loose. Each leaf subtracts its own chance number, and flies once the rest is
   over zero.
3. **Bend the fan at its split** to beat, so that a leaf and a butterfly move the same way.

**File of all four:** `kit/windowmeadow-plants.js`

## Cornflower

Three grey green stems with narrow leaves. Each head is an egg of dark scales, out of which come ten blue funnels in an outer ring, nine smaller ones
inside it, and 30 thin violet tubes with pale tips.

1. **Roll a sheet into a funnel** that is narrow at its foot and wide at its mouth, and tear the mouth into six long teeth by shortening the sheet
   between them: `run_ = u * (1.0 - 0.36 * pow(1.0 - tooth, 0.8) * smoothstep(0.50, 1.0, u))`.
2. **Let the outer ring lie nearly flat** and the inner one stand up, or the flower looks like a brush.
3. **Give each kind of part both ends of its number** when you choose its colour. With only the upper one, the blue ring takes the violet of the
   middle.

## Golden poppy

Blue green leaves cut into fine fingers, and cups of four sheets on bare stalks. A pointed cap slips off the bud, and the sheets unroll one round the
other until they lie open like a bowl. At the end of the song all of them roll up again.

1. **Wind the sheets round each other as a bud,** each further the nearer a point lies to its tip, `wind = (1.0 - ripe) * (0.5 + 2.2 * u)`.
2. **Let one number shut them,** a little earlier for one flower than for the next: `ripe = came * (1.0 - shut * (0.90 + 0.10 * chance))`.
3. **Make the silk thin,** so that the low sun shines through it, with fine rays from the root to the edge.

## Vetch

A thin stem winds up a dry stalk of wheat. Its leaves carry 18 leaflets and end in a curl that looks for a hold, and on each of three spikes hang 16
narrow violet blossoms, all to one side.

1. **Build a blossom from three parts:** a sail that stands up, two wings laid together like hands, and the green cup that holds them.
2. **Open the spike from below,** and keep its tip in bud.
3. **Give it a stalk to climb.** Without one, the vine seems to stand in the air.

## Oak

A short trunk with roots that grip the ground, eleven boughs, and a wide round crown of lobed leaves with acorns under it.

1. **Let a bough turn and then turn back.** Each step adds a little chance to its turn and keeps 72% of the turn before, which gives the crooked
   growth of an oak.
2. **Keep the lowest boughs off the ground:** below a third of the height, a bough climbs.
3. **Give the leaf round lobes** by letting its width swell and shrink along the way, widest beyond the middle.
4. **Hang the acorns in cups of scales** on a tenth of the twigs, and let them swing.

**Files:** `kit/wheatwhales-plants.js` for the three flowers, and `kit/wheatwhales-oak.js`

## Papyrus

Stalks with three edges stand up out of the water. Each carries a closed tuft that opens into a ball of long green threads.

1. **Let each thread hang by its place:** the outer ones fall over, the inner ones stand up.
2. **Put a brown grain near the end of each thread,** and let it light up with the pitch of the plant.
3. **Open the stalks one after the other,** the tallest first.

## Water hyacinth

Nine round glossy leaves float on swollen stalks. From their middle comes a spike of lavender blossoms.

1. **Swell each stalk like a small float** a third of the way up.
2. **Build a blossom from six sheets round a short tube.** The upper one stands up, is the broadest, and has the yellow eye.
3. **Open the spike from below.**

## Bird of paradise

Leaves like oars stand in one plane as a fan. Between them stalks bend at their end into a long beak.

1. **Shape the beak as a keel** that runs out into a point and is open along its upper edge.
2. **Let the orange sheets rise out of it one by one,** the first ones farthest back, and lay the blue tongue between them.

## Baobab

A smooth trunk, widest at a third of its height, carries short boughs that look like roots. Great white blossoms hang under the crown.

1. **Draw the trunk in under the crown** like the neck of a jar, and run long straight folds down it. Folds that turn round it look like a rope.
2. **Hang each blossom on a long cord under its bough.** Its bud splits into five green tongues that roll back, and five crumpled white sheets turn
   up over them.
3. **Let a ball of fine threads hang out below** the open sheets.

**Files:** `kit/suncolours-plants.js` for the three flowers, and `kit/suncolours-baobab.js`

## Sea holly

One stem forks into six. On each end a cone of tiny flowers sits in a star of ten stiff leaves, and the whole plant turns from green to steel blue
as it opens.

1. **Cut thorns into a leaf by its width alone.** Let the width jump up three times along the leaf with a steep curve, and fold it along the middle.
2. **Set the 110 flowers in a spiral on the cone,** each a short spike that grows longer from below upward.
3. **Paint pale veins and a pale edge,** which make the leaf look hard.

## Foxglove

Tall spikes stand over a rosette of soft leaves. The bells hang to one side, and the lowest ones open first.

1. **Shape a bell as a tube** that is narrow at its foot, wide in its middle and rolled out at its lip, longest below.
2. **Look inside:** the inner side is pale, with dark dots that each have a light ring.
3. **Let a passing beam shine through the petals,** so that each bell glows like a lamp for a moment.

## Sea pink

A round cushion of leaves as thin as grass. Nine bare stalks stand out of it, and each carries half a ball of 30 papery flowers.

1. **Give each flower five notched lobes,** and set the flowers on half a ball in a spiral. Paint each one dark magenta or red in its depth and nearly
   white at its rim: in one even pink the whole head looks like a plastic ball.
2. **Put a brown paper collar under the head.**
3. **Let the stalks sway more than the cushion.** The wind then shows even from far away.

## Pine in the wind

An old tree that the wind has combed to one side for a hundred years.

1. **Bend the trunk away from the wind,** and let every bough follow it in flat layers with free air between them.
2. **Set needles in tufts of 26** at the ends of the twigs, bent up at their tips.
3. **Hang cones between the tufts,** in a brown that is warmer than the bark.

**Files:** `kit/cloudlamps-plants.js` for the three flowers, and `kit/cloudlamps-pine.js`

## Dandelion

One plant shows a flower's whole life: a yellow wheel, a shut green bud, and a ball of seeds.

1. **Lay out the rays in a spiral of growing width.** The outer ones lie flat, the inner ones still stand.
2. **Draw the rays back into the green cup,** and only then let the ball open from the same place.
3. **Set the seeds on a ball in even steps,** each a thin thread with a small umbrella at its end.
4. **Give every umbrella nine fine rays with air between them,** wider apart from far away, or the ball turns into a white blob.
5. **Keep two of five plants yellow,** so that a field shows both ages.

## Passion flower

Seen from the front it is the face of a clock: a ring of threads as the minutes and three dark tips as the hands.

1. **Lay ten pale petals flat** and set three rings of threads over them, two long ones and a short one that stands.
2. **Paint each thread in bands:** dark violet at its root, then white, then blue. The bands of all threads together make the rings.
3. **Raise a column in the middle** with five yellow bars, and above them three dark hands that go round slowly.
4. **Give the plant leaves like hands with five fingers,** and thin curls that hold on.

## Bindweed

A funnel striped in white that opens by turning.

1. **Build the funnel as one round sheet.** Shut, it is a narrow screw of five folds. As it opens, the twist goes out of it and its edge lies down.
2. **Paint a white star with five arms from the throat to the edge.**
3. **Wind the vine round the thing it climbs,** let it grow from its root to its tip, and open each flower when the tip has passed it.

## Apple tree

It comes up behind a brass wheel, goes through between two spokes and spreads before it.

1. **Give the trunk its way as a line of points,** so that it really passes through the wheel, and let nine boughs start in its upper third.
2. **Paint the petals pink on their backs and white inside.** The tree then changes its colour as the camera moves round it.
3. **Let the blossoms follow the wood:** each opens a moment after its own twig has arrived.

**Files:** `kit/clockmeadow-plants.js` for the three flowers and the vine, and `kit/clockmeadow-tree.js`

## Hydrangea

Five stiff stalks with broad sawed leaves, each with a round head as large as a football. The heads begin green and take their colour from the edge
upward.

1. **Set 90 flowers in a spiral on a ball** that is a little flat on top and leaves its lowest fifth bare.
2. **Give each flower four round petals** and turn it by a chance of its own, so that the petals of neighbours lie into each other.
3. **Let the colour run through the whole garden:** one roof is blue, the next violet, the next rose, with a little chance in each plant.
4. **Draw the far ones with 64 flowers and fewer corners,** but never with fewer than twelve corners round a flower, or it turns into a thin ring.

## Sweet pea

Three twining stems climb a post, with leaves in pairs and curls that hold on. Two or three flowers sit on each stalk.

1. **Shape the sail wide and not high:** narrow at its foot, broad in its upper half, with a notch in the middle and a wavy edge.
2. **Stand it upright and let only its top lean back.** A sail that closes over the flower makes a tulip of it.
3. **Put two wings before it, almost white,** and a small pale keel between them. The two tones make the flower.
4. **Shut, fold the sail forward over the wings.** It then opens like a shell.

## Sea lavender

A rosette of spoon-shaped leaves lies on the sand. Three stalks fork into flat sprays, and from far away the plant is a violet mist.

1. **Let seven twigs leave each stalk to both sides,** the lowest ones longest, each bent up at its end.
2. **Set 16 cups on the upper side of each twig in two rows,** pale at the heart and violet at the rim.
3. **Keep the cups small and many.** The mist comes from the air between them.

## Mangrove

The tree stands above the water on its roots, and it is the only tree here whose foot is the most beautiful part.

1. **Let 17 roots leave the trunk at different heights,** the higher ones reaching farther. Each gets its own slant, thickness and turn.
2. **Let most of them fork once or twice,** each time to another side.
3. **Paint the lower part of the roots dark and wet,** with green growth and small pale shells where the tide reaches.
4. **Give the leaves a strong shine** and set them in rosettes of nine at the ends of the twigs.
5. **Hang a long green seedling from every third rosette.** Their mirror images reach up to meet them.

**Files:** `kit/seawagon-plants.js`

## Gentian

A flat cushion of 14 pointed leaves, and three trumpets on short stems that look at the sky.

1. **Build the trumpet as one round sheet** that widens slowly, with five pointed lobes at its edge and a small tooth between each two.
2. **Twist it shut from the edge down,** `twist = a + (1.0 - ripe) * 2.6 * u * u`, and draw the edge together to a point.
3. **Paint five green stripes on the outside,** and inside a pale throat with rows of green dots.

## Edelweiss

Three stems full of felt, each with a star that looks a little to the side.

1. **Lay the rays in two rows,** nine long ones below and six short ones above, each with a length of its own. Even rays make a daisy.
2. **Give the rays thick round edges** and a felt of two fine noises.
3. **Set seven small heads in the middle,** one inside and six round it, yellow with brown grains.

## Pasque flower

Furry stems over feathered leaves, and on each a violet bell round a golden middle. Half of the plants go on to a silver head of seeds.

1. **Let the flower nod while it blooms** and stand up when it has faded.
2. **Draw the petals back to nothing,** and only then let the plumes grow out from the same place over a whole ball.
3. **Cut each plume into fine hairs** along its length, with air between them.
4. **Add 70 short hairs along each stem.** Against the light they make the flower.

## Larch

A straight trunk, level boughs that lift at their ends, and thin twigs that hang from them.

1. **Set soft needles in small round tufts** along the twigs, with free air between the boughs.
2. **Let the gold run through all larches as one wave:** each tuft subtracts its distance from the stage from the time since the wave began.
3. **Let snow lie on some tufts and not on others,** by a chance number in each, so that the tree frees itself bit by bit.

**File of all four:** `kit/stonesleeper-plants.js`. The larches far away are cones in nine layers, from `kit/stonesleeper-land.js`.

## Queen of the night

Flat stems with notched edges arch over the ground. From one of them a scaled tube bends out and holds a white flower as large as a head.

1. **Bend the tube up and then forward,** and build the whole flower along its last direction, so that it looks at the viewer.
2. **Open the golden rays first** and fold them back behind the flower. The white petals follow layer after layer and stay a bowl.
3. **Fill the bowl with 110 threads** that lean to its lower side, each with a grain at its end, and set a pale star before them.
4. **Let it open within seven seconds** in the part that belongs to it. In life it takes one night and is over by morning.

## Desert rose

It keeps its water in a foot like a flask, and seems far too thick for its flowers.

1. **Swell the foot at the ground and let it rise into six short boughs.** Start each bough deep inside the foot and flare it there, since
   boughs that begin at its top sit on it like flowers in a vase. Give foot and boughs one smooth grey bark with fine creases across.
2. **Give the boughs very different lengths.** With even ones the flowers lie in one flat plate.
3. **Turn each petal a little like the wing of a wheel** and let its edge run in waves.
4. **Paint the petal white at its root and deep rose at its edge,** with a golden throat.

## Aloe

Thick leaves with red teeth stand in a wheel, and a stem rises out of their middle.

1. **Set the tubes round the upper half of the stem in a spiral.** The lowest hang down and are open, the ones above stand out, the buds at the top
   still look up.
2. **Keep the tubes slim and many.** Thick ones look like the scales of a cone.
3. **Colour them by age:** yellow where they are open, red where they are not.
4. **Let the pitch climb through the torch like a flame.**

## Date palm

1. **Cover the trunk with the feet of its fallen leaves:** broad scales in crossing rows, each with a dark lower edge.
2. **Build a leaf from a bowed rib and 96 narrow leaflets,** which hang a little and are longest in the middle.
3. **Let the leaves age downward:** the upper ones stand, the lower ones hang along the trunk, and the last are dry and brown.
4. **Hang four bunches of dates under the crown,** 26 golden threads with seven fruits each.

**File of all four:** `kit/starcaravan-plants.js`

## Climbing rose

A shoot winds round a post, and on short stalks sit flowers as full as a cabbage.

1. **Give each petal a rank from the middle outward** and set the next one 137.5 degrees further round.
2. **Roll the shut petals round the bud like a scroll.** Each lets go when its turn comes, the outer ones first.
3. **Turn the inner petals round the axis while the flower opens.** This is what makes the bud unwind in a spiral.
4. **Roll the outer edge back** and make the petal darker at its root, so that the layers are seen.

## Hollyhock

1. **Set 20 flowers round one straight stem in a spiral,** each smaller than the one below it.
2. **Let them open from below.** The highest stay green buds.
3. **Crumple the petals at the edge with two waves of different length,** a wide one and a narrow one.
4. **Paint a dark eye and fine veins** that run from it to the edge, and set a pale column into the middle.

## Ivy

1. **Draw the leaf from its middle:** its reach grows and shrinks five times in one round, with a notch where the stalk begins.
2. **Let the tip hang down and the face look outward,** and paint pale veins into the five points.
3. **Make young leaves lighter and smaller** than the old ones at the foot of the strand.
4. **Use one plant for both ways:** a number in it says whether the strand climbs a post or hangs from the edge of a roof.

## Horse chestnut

1. **Let the boughs sink first and rise again at their ends.**
2. **Build the leaf from seven long leaflets** that spread from one point, widest near their tips.
3. **Set the candles only on the ends of the twigs,** upright, 64 flowers round a stem, the lowest open first.
   Make the candle widest a third of the way up, for a straight cone of white flowers looks like a paper triangle from afar. Shade each flower
   towards its throat, and make some cream and some rose.
4. **Give each flower a yellow or a pink spot** and long bent threads.

**File of all four:** `kit/ivyhorses-plants.js`

## How they follow the sound

| Sound | What changes |
| --- | --- |
| the 64 pitches | each lily, cluster and feather flower has one pitch, opens a little further with it and shines |
| the slow beat | the light in the heart of a lily swells |
| the parts of the song | the first lily opens in the first bars, the tree grows before the first verse, the feather flowers open in the dive |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Seconds a lily takes to open | 6.5 | a shorter time looks like a trick film |
| Pieces of a petal | 16 along, 8 across | fewer show corners in a close view |
| Lilies on the lake | 150 pads, about 90 with a flower | they lie in six patches with open water between them |
| Blossoms on a cluster | 44 | |

## What to look out for

- **A field looks like a pattern:** leave open water or ground between patches, and let a third of the pads carry no flower.
- **Drops on a pad show up in the mirror image as bubbles:** draw none there.
- **The bark has patches with hard edges:** count its ridges once for each bough, and not anew from its thickness at every point.
- **The bark shines like poured metal, with dotted seams:** its pattern follows the direction of the surface, which hardly changes on a flat side.
  Let it follow the place on the branch.
- **A cut stem hangs in the mirror image:** the plant stands on a bank above the water. Let its mirrored stem run on to the waterline.
- **White petals or bark look woven in 4K:** the fine fibres that make a dark petal velvet are too coarse and too dark there. Draw them thinner
  and fainter on pale petals, and leave them out on bark.
- **Grass ends in hard dark steps on the ground:** sink the foot of each blade into the ground, let its lowest part take the colour of the
  ground, and darken the ground between the tufts. Set the tufts so close that no pale ground shows between them.
- **Stalks that stand in water end like cut pipes:** let them grow out of a low mat of dark wet roots, with brown scales round the foot of each. On a
  painted or misty ground let the lowest part run out into the colour of the ground instead.
- **Tufts at the water have a pale ragged edge:** the foot takes the colour of dry sand. Make it dark and wet near the water and in the mirror image.
- **Feathery leaves look like a torn web:** build them from a rib and many narrow fingers, never from one sheet with notches.
- **Shadows on the ground have saw teeth:** blur them more the farther they lie from what throws them.
- **A flower on a long stalk looks like a palm tree:** let its arms stand up like a goblet, with only the tips rolled outward.
- **A stem or a pad stands before the dancer's face:** keep the camera's way free of plants, and look at the picture every second there.
- **White blossoms burn out:** give them two thirds of their brightness, and make them darker where they sit on the cluster. In a morning scene
  they need a third, and under a white winter sky a little less than half.
- **Too many large flowers crowd the picture:** 17 plants of the winter rose fill a view in which 30 looked like a hedge.

## Where it is used

- [Dancer over the sunken town](../dancer-over-the-sunken-town.md): the lilies open the video and carry a part of the first verse, the feather
  flowers belong to the dive, and the tree to the flight of the lanterns.
- [Dancer in the wood of green lamps](../dancer-in-the-wood-of-green-lamps.md): the bells have the golden hour, the orchids the dark one, and the
  balls of stars the return of the light.
- [Dancer in the orchard of paper moons](../dancer-in-the-orchard-of-paper-moons.md): the spider lilies, the magnolia, the irises and the moonflowers
  have a part each, about seven seconds long, in which nobody dances.
- [Dancer before the frozen waterfall](../dancer-before-the-frozen-waterfall.md): the snowdrops, the winter roses, the witch hazel and the silver
  thistles have a part each, 7 to 11 seconds long, in which nobody dances.
- [Dancer on the white paper](../dancer-on-the-white-paper.md): the plum tree, the narcissus, the peonies and the chrysanthemums have a part each, 6
  to 11 seconds long, in which nobody dances.
- [Dancer among the coloured windows](../dancer-among-the-coloured-windows.md): the columbines, the scabious, the ginkgo and the hibiscus have a part
  each, about 10 seconds long, in which nobody dances.
- [Dancer under the whales](../dancer-under-the-whales.md): the cornflowers with the vetch, the oak and the golden poppies have a part each, 9 to 11
  seconds long, in which nobody dances.
- [Dancers between two suns](../dancers-between-two-suns.md): the papyrus, the water hyacinths, the baobab and the birds of paradise have a part each,
  5 to 14 seconds long, in which nobody dances.
- [Dancers between two lighthouses](../dancers-between-two-lighthouses.md): the sea holly, the pine, the foxgloves and the sea pinks have a part each,
  7 to 12 seconds long, in which nobody dances.
- [Dancer on the glass dial](../dancer-on-the-glass-dial.md): the dandelions, the passion flowers, the bindweed and the apple tree have a part each,
  7 to 11 seconds long, in which nobody dances.
- [Dancers beside a train across the water](../dancers-beside-a-train-across-the-water.md): the hydrangeas, the sweet peas, the mangroves and the sea
  lavender have a part each, 9 to 11 seconds long, in which nobody dances.
- [Dancer in the giant's hand](../dancer-in-the-giants-hand.md): the edelweiss, the gentians, the larches and the pasque flowers have a part each, 10
  to 11 seconds long, in which nobody dances.
- [Dancers and the caravan of stars](../dancers-and-the-caravan-of-stars.md): the date palms, the desert roses, the aloes and the queens of the night
  have a part each, 5 to 11 seconds long, in which nobody dances.
- [Dancer on the old carousel](../dancer-on-the-old-carousel.md): the ivy, the hollyhocks, the climbing roses and the horse chestnut have a part each, 9
  to 12 seconds long, in which nobody dances.
- [Dancer in the desert after rain](../dancer-in-the-desert-after-rain.md): its three desert flowers.
