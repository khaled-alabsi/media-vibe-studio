# Dancers between two suns

A red sun rises over the clay bank of a wide river and a golden one over the grass bank. Their colours run into the water like ink and meet in its
middle. A man in sand white linen dances on the red side, a woman in turquoise on the golden side, then both dance together. When the suns have
set, the river shines by itself.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How a dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Two Suns, One River | 3:00, 3840 x 2160, and a Short 2160 x 3840 | [long video](https://www.youtube.com/watch?v=1RlXh12-BWg), [Short](https://www.youtube.com/watch?v=dwHgqRIHKIU) |

## Inspiration

- **Ink in a glass of water:** it sinks in folds and threads, and two inks keep their own colour for a while before they mix.
- **The place where two rivers meet:** two colours of water run side by side in one bed.
- **Light from two sides:** each half of a face has its own colour, and the shadow between them is narrow.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws both dancers and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films the dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts the dancers out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the river, its colours, the banks and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Give each sun its own half of the world.** The left bank is steps of red clay and the right one round hills of grass, and every surface is
   lit by both suns, each from its own side.
2. **Lay flat plates of stone under shallow clear water,** so that one can stand and dance on it.
3. **Let each colour run out from its own bank,** in folds and threads, and let one number say how far both have come.
4. **Put a stone in the river for each of the 64 pitches.** The water round a stone lights up while its pitch sounds.
5. **Film each dancer alone,** in clothes that differ in colour and shape, and set both side by side in the picture. Film them together only for the
   near view.
6. **Let the rings in the water answer both.** They start at his feet on one beat and at hers on the next.
7. **Write the artist's name in gold into the red water,** and look down on it from high up.
8. **Take all light away once.** In the quiet place of the song both suns sink, one drop falls, and where it hits the river begins to shine.
9. **Let the suns pass before each other in the long solo,** and raise two ribbons of coloured water that wind round both dancers. They
   climb side by side, and their turn follows the camera, so that they cross in front of the dancers only at the height of the feet and above the heads, and behind them
   at the height of the faces.
10. **Rise until the river is one flower,** whose petals are red and golden in turn.

### The code

From `kit/suncolours-land.js`, how much red and how much gold the water holds at a place, shortened:

```glsl
// `mid` and `half_`: the middle of the river there, and half its width. `tide` 0: the colours keep to their banks, 1: they have met
vec2 dyeAt(vec2 p, float mid, float half_) {
  vec2 run = p + vec2(0.0, -time * 0.85);
  vec2 fold = vec2(fbm2(run * 0.060 + 3.0), fbm2(run * 0.060 + 21.0)) - 0.5;
  vec2 q = run + fold * 17.0;
  float curl = fbm2(q * vec2(0.17, 0.10) + 7.0) - 0.5;
  float thread = pow(1.0 - abs(2.0 * noise2(q * vec2(0.55, 0.16)) - 1.0), 3.0);
  float s = (p.x - mid) / half_ + curl * 0.95 + (thread - 0.3) * 0.20;
  float reach = mix(-0.75, 0.16, tide);
  return vec2(smoothstep(0.16, -0.16, s - reach), smoothstep(-0.16, 0.16, s + reach));
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 12** | the red sun comes up behind the river |
| **12 to 22** | papyrus opens its balls of threads against the red sun; near: two inks meet in water |
| 22 to 32 | he dances in the red light, beside a living plant like a small red sun |
| **32 to 43** | the golden sun rises on the other side; near: a red and a golden felt flower see each other |
| 43 to 54 | near: she dances in the gold, and a plant like a golden sun with one eye comes out of the water |
| **54 to 60** | from high up: the name in golden water between the red |
| **60 to 65** | water hyacinths on their floats |
| 65 to 81 | both dance side by side |
| 81 to 92 | near: the two of them |
| **92 to 102** | the old baobab, whose white blossoms open |
| 102 to 113 | both, closer to each other; near: colours wander up a velvet reed to its eyes |
| **113 to 119** | the suns sink, one drop falls, the river begins to shine |
| 119 to 132 | the long solo of both, while the suns pass before each other |
| 132 to 145 | ribbons of water wind round them; from above the river is a flower |
| **145 to 155** | birds of paradise lift their orange crests |
| 155 to 168 | both dance on the shining river; near: seven seeds light up one after the other, then their hands in the water |
| 168 to 180 | the eye rises and leaves them |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | 0.67 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Way between the two dancers | 5 to 7 units, where each is 7.5 high, and a fifth less in the tall picture |
| Close views | nine in three minutes, 3.0 to 4.0 seconds each |
| Half width of the river | 24 units where they dance |
| Camera over the name | 31 to 35 units high |

## What to look out for

- **A glowing orange river with black between its colours looks like lava.** Let the clear water between them shine turquoise.
- **Red water can look like blood.** Keep it a brick orange.
- **By night the gold turns to yellow sand.** Deepen both colours as their own light grows.
- **Rings that start between the dancers belong to nobody.** Start them at the feet.
- **A round drop that falls looks like a moon.** Give it a pointed upper end.
- **A thick ribbon of water with a blunt end looks like a bone.** Make it slim (a quarter of a unit), let its last third run out into a point, and draw its light as long
  threads along it, since a net of light on it reads as the skin of an animal.
