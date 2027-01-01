# Living plants

Small plants with calm eyes, which look like close-up photos of felt, moss and lichen, turn their heads and blink beside a dancer in a
3D world.

## Which program makes it

- **Picture model:** MiniMax H3-Image draws each plant.
- **Video model:** MiniMax H3 lets it sway, turn and blink for five seconds.
- **Cut-out model:** BEN3 takes the grey wall away behind a plant that shall stand in the 3D world.
- **three.js:** `song_visualizer/kit/living-plants.js` of `mvs-sp` sets it on the ground and lets it turn to and fro.

## How it is made

1. **Invent the plant from a line of the song.** A fern that says "hush" has two leaves which it can hold before its stalk.
2. **Write its material, its colours and its pattern.** Dry felt, velvet, moss, lichen or fur in two or three full colours, with dots,
   rays or rings.
3. **Draw it twice.** Once from near, wide, before cold blurred mist with the lights of the world far behind. Once whole and alone, tall, on its
   cushion of moss before a plain grey wall. Draw the tall one second, with the finished near picture as its reference (`"ref": "beads.png"`), and
   write "with exactly the same eyes as in <Picture 1>, no white in the eyes". Drawn from words alone, a plant gets white toy eyes. The near
   picture needs such a reference too: an earlier plant whose eyes came out right, with the words "Only the eyes come from <Picture 1>, the plant
   and the place are new". Keep one with two dark eyes and one with a single eye of glowing rays.
4. **Film one slow deed in each.** The near one does what the line says. The tall one tilts its head a hand's width to
   the left and to the right and blinks, while its face stays towards us and its foot stays in its place.
5. **Show the near one as a close view** at its line of the song.
6. **Cut the tall one out** and set it on the ground behind the dancer, larger than she is.

## The code

The words that every near picture has in common, from the list of The Forest Learned My Name:

```text
Real macro photo of a tiny plant that no one has ever seen, taken with a macro lens, every fibre, hair and pore tack sharp in one thin
layer, everything before and behind it melted into soft blur. The plant glows in rich saturated colours before cold blue green mist. Dry
velvet, felt, moss and lichen, nothing wet, nothing like flesh.
```

Three plants of a scene, from `scenes/mosslight.js`. `aside` is the distance from the middle, first in a wide picture, then in a tall one:

```js
const LIVING_LIST = [
  {clip: "h3-alone-fern", aside: [-11.2, -6.8], z: -11.5, high: 14.5, long: 8, phase: 0.1, comes: 25.5},
  {clip: "h3-alone-lamps", aside: [12.0, 7.2], z: -11.0, high: 13.0, long: 7, phase: 0.45, comes: 34.0},
  {clip: "h3-alone-cup", aside: [-19.0, -12.0], z: -8.0, high: 11.0, long: 9, phase: 0.7, comes: 76.0},
];
```

The second of the clip that is seen. The plant rests at each end before it turns back, so nobody sees the clip begin again:

```js
const way = ((t / long + phase * 2) % 2 + 2) % 2, share = way < 1 ? way : 2 - way;
return mix(from, to, smooth(REST, 1 - REST, share));
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| a line that speaks of a plant | that plant fills the screen and does what the line says |
| the first word of a new part | the next plant comes out of the ground |
| the quietest part | the light on the plants sinks to less than half, and they are still seen |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Size of the tall picture | 768 x 1344, filmed in 704 x 1280 | the whole plant with its moss fits in |
| Height of the clip's frame | 11 to 14.5 units, beside a dancer of 7.5; about 20 behind a bed of flowers | smaller ones are lost behind the flowers |
| One turn of the head | 7 to 9 seconds | faster looks nervous |
| Rest at each end | 0.18 of a turn | hides where the clip goes back |

## What to look out for

- **A plant looks flat from above:** show none while the camera looks down.
- **The head of a tall plant comes out ragged and small, or its eyes look like a toy's:** it was drawn without its near picture ("How it is made",
  step 3). Draw it again with it.
- **The plant turns right round and comes back with other eyes:** write that its face stays towards us all the time, and film it again.
- **It stands right behind the dancer's head, like feelers:** the camera looks past her at it from the side. Give it another place for that one
  shot, `moved: [{from: 33.1, to: 45.2, aside: [12.0, 0]}]`. Both seconds lie on a change of picture, so nobody sees it jump. Look at every shot
  in both shapes, since a tall picture brings the two closer together.
- **Flowers stand before its face:** keep a circle of 4 units round it free of them.
- **It looks like an animal in a costume:** stalk, petals and moss take most of the picture, and it has no mouth.
- **It stands blurred behind a flower seen from near, as a pale shape with eyes:** give it a place outside the picture for that shot with `moved`.
- **Something looks like flesh:** ask for dry material, and for no wet red or pink.

## Where it is used

- [Dancer in the wood of green lamps](../dancer-in-the-wood-of-green-lamps.md): a red fern, buds with one eye, a stone of lichen, three
  buds of felt and a velvet cup.
- [Dancer in the orchard of paper moons](../dancer-in-the-orchard-of-paper-moons.md): a flower with one eye, a parasol of lace, a choir of
  five buds and a meadow of tiny stalks.
- [Dancer before the frozen waterfall](../dancer-before-the-frozen-waterfall.md): cups of lichen, a tiny old tree, a flower that opens like a
  hand and two flowers in hoods of fur.
- [Dancer among the coloured windows](../dancer-among-the-coloured-windows.md): five beads of felt with one eye each, an ivory flower with a
  golden eye, and a blue plant that lifts two patterned leaves like wings.
