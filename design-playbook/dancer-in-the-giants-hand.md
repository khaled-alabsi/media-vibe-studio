# Dancer in the giant's hand

A mountain is the shoulder of a giant who sleeps on his side, and it rises and sinks with his breath. Two women dance on a shallow
round lake, one in marigold yellow and later in azure blue, the other in vermilion red. Only from high above does one see that the lake lies in his open hand. At the end he rolls over, his shoulder sinks, and the sun comes
out behind it.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| The Mountain Turns in Its Sleep | 2:59, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Ridges that look like somebody lying down:** many regions have a hill called the sleeping man or the sleeping woman.
- **Mist in a valley at dawn:** it rises and sinks by itself, as if the ground breathed.
- **Larch woods in October:** a whole slope turns golden within some days.
- **The first sun on a high peak:** the tip is red while the valley still lies in blue shadow.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the giant, the lake, the woods, the birds and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Build the giant from thick lines.** Each part of him (shoulder, waist, hip, knee, head, arm) goes from one point to another and has a height
   and a half width at both ends. The ground takes the highest of them, with soft joints between them.
2. **Lay rock over him last.** Crags and gullies grow with the height, so that his outline stays a body from afar and becomes a mountain from near.
   Never give him a face.
3. **Work out his shape twice before the video starts,** once lying on his side and once rolled over, and keep both in one texture. The graphics
   card mixes them, so that he can turn over within ten seconds.
4. **Keep a third number for each place: how much it moves with his breath.** His chest moves most and his hand not at all, so the dancer stands still
   while the mountain behind her rises.
5. **Stand every tree on the moving ground.** The 8,600 spruces read their height from the same texture as the rock. Let them grow in groves that
   end at one height below the snow, and keep them away from the letters of the name.
6. **Make the hand of its own shapes:** four fingers with narrow joints and round tips that curl up, and a thumb in two parts. Cover its sides with grass.
7. **Hide the hand from the start.** From the shore the fingers look like low hills. Show the whole hand once, late, from straight above.
8. **Let mist fill the valley** with a soft upper edge that rises and sinks with the breath, and keep it lower round the hand.
9. **Put the sun behind his shoulder** and let his own shadow lie over the valley up to one height. That height sinks when he rolls over.
10. **Write the name in snow on his hip,** where the rest of the snow has melted.

### The code

From `kit/stonesleeper-land.js`, how high one part of him stands over a place, shortened:

```js
// from and to: [x, z, height, half width]
const share = clamp(((x - from[0]) * dx + (z - from[1]) * dz) / (dx * dx + dz * dz));               // how far along the part
const off = Math.hypot(x - from[0] - dx * share, z - from[1] - dz * share) / mix(from[3], to[3], share);   // 0 on its middle line, 1 at its edge
return mix(from[2], to[2], share) * (0.46 * Math.exp(-1.7 * off * off) + 0.54 * Math.max(0, 1 - off * off) ** 0.8);
```

The height of the ground at each moment:

```glsl
float high = mix(lying, rolled, turned) + breathes * breath;
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 8** | the ridge in blue snow light, only the highest peak is red |
| **8 to 16** | he holds his breath, and snow slides from a larch |
| **16 to 26** | edelweiss opens |
| **26 to 35** | the shoulder rises and sinks over the mist |
| 35 to 42 | she dances on the lake, and a living ball of wool in a hood of snow grows on his palm |
| **42 to 48** | the woods on his arm |
| 48 to 62 | she dances, and he turns a little; behind her a living plant with a crown of golden lichen looks round |
| **62 to 73** | gentians open |
| **73 to 80** | the name in snow on his hip |
| 80 to 93 | near: she dances; a cushion of golden lichen beats like a drum on the stone |
| **93 to 104** | the larches turn golden from the lake outwards |
| 104 to 114 | near: she dances; three woolly heads draw their collars up to their eyes |
| **114 to 124** | pasque flowers, and birds over the arm |
| 124 to 135 | the long solo in the red dusk |
| 135 to 146 | from above: the lake lies in an open hand |
| 146 to 158 | he rolls over, and both women turn with him; near: five furry balls roll to the other side together |
| **158 to 168** | the sun stands over his back, birds fly up |
| 168 to 179 | she dances alone in the morning, and the camera rises |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every second measured beat, 0.83 seconds |
| Close views | eleven in three minutes, 3.2 to 3.6 seconds each |
| One breath of the giant | 13.3 seconds, 16 slow beats |
| How far his chest rises | 4.2 units, where the dancer is 7.5 high |
| Height of the shoulder | 75 units lying on his side, 40 rolled over |
| Texture with his shape | 1280 x 880 points over 640 x 440 units |
| Length of the turn | 11 seconds |
| Height of the view from above | 78 units, 92 in the tall shape |

## What to look out for

- **Thin fingers with sloping sides look like the rays of a sun.** Give a finger a flat round back and steep sides.
- **Mist that begins at the hand drowns the fingers.** Let it begin a finger's length further out.
- **The mirror image shows the bare side of the bank,** which one does not see from above. Cover it with grass, or a pale plate lies on the water.
- **The shore shows through the lake as a pale slab.** Leave out the ground below the water level in the mirror image and behind the rim alike.
- **Rock that looks rough in a small picture is a blurred stain in 4K.** Give it relief down to the size of one point of the picture, and fade each
  size out where the camera is too far to see it.
- **Snow on a steep slope is drawn out into long streaks.** Break its edge up with the roughness of the rock, and take height and depth against each
  other when you measure a slope that looks at the camera, since added up they cancel out there.
- **Snow near the eye looks like blue paper.** Let it lie in small drifts with crumbs on them, and let the turf look out where it is thin.
- **Cracks drawn from soft noise turn into curly loops.** Let them follow the layers of the rock.
- **Stone of one grey looks like a model without paint.** Give its beds two colours, blue slate and rose, let grass grow on the ledges, and lay
  drifts of violet heather over the slopes once the snow has gone.
- **Drifts of flowers on steep rock run down in red streaks like wounds.** Measure their pattern along the slope and up it, never on the flat map, and
  choose a violet and no red.
- **The larch needs its snow,** or nothing can slide from it in the quiet part.
- **A flock that keeps close together looks like one dark thing.** Give the birds very different distances from their middle.
