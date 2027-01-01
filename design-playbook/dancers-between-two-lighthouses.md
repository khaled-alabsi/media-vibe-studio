# Dancers between two lighthouses

Two lighthouses stand on two cliffs above a sea of clouds and speak in light, one gold and one silver. A woman in a long coral dress dances on her
side, a man in a white shirt on his, each on a round rock that holds rainwater. In the dark one lamp blinks, the other answers, and a bridge of lit
clouds brings the two together.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancers are filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Two Lighthouses | 3:00, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Mountain tops in the morning:** they stand out of the fog like islands out of a sea.
- **A lighthouse from near:** its lens is a tower of cut glass rings that bends one small flame into a long beam.
- **Two people who call to each other from far away:** the answer comes late, and that is why one waits for it.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws both dancers and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films their dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts them out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the clouds, the beams, the cliffs, the towers and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Make the clouds a real body.** The camera looks along each line of sight step by step and asks how deep the place lies in a cloud. Three sizes
   of heaps from one small block of noise give large hills, balls and fine edges.
2. **Light a cloud by looking a little towards the sun.** When the place ahead is thinner, the edge shines, and when it is thicker, it stays dark.
3. **Write each beam as one formula,** which says how much light reaches any place. The clouds, the grass, the flowers and the dancers all ask it, so
   that a passing beam really lights whatever it touches.
4. **Draw the beam itself as a long bright sheet in the air,** soft at its edges and weaker far away, with a second one behind the lamp.
5. **Build one cliff as a height,** with a rough outline, five broken ledges in its steep wall and grass combed by the wind. His is the same one
   turned round, in dark stone. For each point of the wall, look through the clouds before it the same way as for the sky, so that its foot sinks
   into them softly.
6. **Give both towers a lamp room of 64 panes,** one for each pitch of the song, round a lens of glass rings. Hers is round and white with a red
   band, his has eight sides and is built of dark stone.
7. **Lay rainwater on a round flat rock for the dance.** It mirrors the sky, the towers and the dancers, and its stone shines through.
8. **Use three stages from the same parts:** her side, his side, and both cliffs far apart with the rock between them. Change only with a cut.
9. **Write the artist's name as light inside the clouds,** and look down on it.
10. **Take all light away once.** At "Are you there?" both lamps are dark, and at "I am there" the silver one comes on.
11. **Let the clouds open as a flower from above,** one half in gold and one in silver, with the rock as its middle.

### The code

From `kit/cloudlamps-air.js`, how much light of a lamp reaches a place, shortened:

```glsl
// `aim` is the way the lamp looks now; `far` is measured from the lamp along the ground
float fanAt(vec3 p, vec3 lamp, vec2 aim, float power) {
  vec2 d = p.xz - lamp.xz;
  float far = length(d);
  vec2 way = d / far;
  float off = abs(way.x * aim.y - way.y * aim.x);          // 0 in the middle of the beam, before the lamp and behind it
  float wide = 0.045 + 0.30 / (far + 5.0);
  float drop = (p.y - lamp.y) / (far + 7.0) + 0.16;        // the beam looks down a little
  return power * exp(-off * off / (wide * wide)) * exp(-drop * drop / 0.16) / (1.0 + far * 0.0065);
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 12** | her lamp from near, which starts to turn above the clouds |
| **12 to 24** | sea holly at the water's edge, in the passing beam |
| 24 to 35 | she dances before her tower, and behind her a living plant like a small golden lighthouse turns its head |
| **35 to 47** | the gold beam runs over the clouds to the other cliff |
| 47 to 59 | near: she dances |
| **59 to 70** | both cliffs at night, and the two beams cross |
| 70 to 76 | he dances before his tower, with a silver plant behind him; near: a golden and a silver bud blink at each other |
| **76 to 86** | the old pine beside his tower |
| **86 to 93** | from above: the name shines out of the clouds |
| 93 to 104 | near: he dances; a plant with a wick of felt lights up |
| **104 to 117** | foxgloves light up from inside whenever the beam passes |
| **117 to 127** | all is dark; the silver lamp comes on and the golden one answers; near: nine eyes open in white cotton grass |
| 127 to 140 | the long solo of both, while the beams weave a ring round the rock |
| 140 to 150 | from above: the clouds open as a flower, half gold and half silver |
| 150 to 161 | both dance as the morning comes |
| **161 to 168** | sea pinks in the first sun |
| 168 to 180 | both dance, and the camera rises until the two cliffs are small |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every second measured beat, 0.72 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Close views | eleven in three minutes, 3.0 to 3.6 seconds each |
| Height of a tower | 25 units, where the dancers are 7.5 high |
| Tops of the clouds | 13 units under the water of the rock |
| Distance of the two cliffs | 68 units in the shared stage, about 220 when one is far away |
| Size of the letters | seen from 60 units up, 1.4 times as far in the tall shape |

## What to look out for

- **A lit window at a tower's foot looks like a door.** Start the windows 5 units above the ground.
- **A cliff with a smooth outline and a flat top looks like a cake.** Break its outline with a large slow noise, and let its top rise and sink.
- **The end of the cliff looks like torn cloth in the clouds.** This comes from leaving out the wall's points that lie deep in a cloud. Draw all of
  the wall and let the clouds before it cover it.
- **A wall that falls in one soft curve looks like a cloth over a table.** Let it fall steeply from ledge to ledge, with cracks and broken corners.
- **Sea holly in a strong blue looks like plastic.** Use a greyed steel blue, and let only the small flowers have more colour.
- **Letters in the clouds reach the edge of a tall screen.** Raise the camera there until a tenth of the width stays free on both sides.
- **Flowers fill the whole picture when the camera stands among them.** Stay five units away from the nearest one.
