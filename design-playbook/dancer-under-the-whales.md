# Dancer under the whales

Whales as large as hills swim slowly through the summer sky over a field of wheat, and where their shadow lies the wheat turns into a sea. Two
young women dance in a flooded cart track between the ears, one in a long blue dress and later in a red tunic over wide trousers, the other in an
emerald green jumpsuit. In the end the whole field is water, the poppies shut, and one whale
covered with stars swims home.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Whales Over the Wheat | 3:00, 3840 x 2160, and a Short 2160 x 3840 | [long video](https://www.youtube.com/watch?v=r7HP_119sB0), [Short](https://www.youtube.com/watch?v=eYavt_2qzSk) |

## Inspiration

- **Wind in a wheat field:** seen from a hill, its waves run like those of the sea.
- **The shadow of a cloud:** it glides over the land without a sound and changes every colour it touches.
- **A humpback whale from below:** long arms, a pleated throat and one calm eye.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the wheat, the whales, the water and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Build one stalk of wheat, then sow 50,000.** Near the camera each ear has two rows of grains, 16 long hairs and two leaves, and far away five
   hairs do. A closed cover under the ears fills the field up to the horizon.
2. **Run the wind over the field as a slow pattern of light and dark,** and let each stalk bend by the value at its foot.
3. **Draw a whale's outline from above as one formula,** and lay it on the ground where the sun behind the whale throws it.
4. **Let that shadow decide what the wheat is.** In it the ears take the blue of the water, roll with its waves and wear foam, and a wake stays
   behind the tail for a while.
5. **Build the whale from sheets,** with a finer one round the eye, and bend the whole body in one wave from head to tail.
6. **Give each whale a calm way of its own.** One passes close to the camera, one is a calf that circles her, and one dives into the field while the
   ears splash up like a crown of drops.
7. **Flood a cart track for her to dance in,** so that the sky and the whales stand under her feet a second time.
8. **Sow the artist's name in green wheat,** and look down on it from high up before a shadow swims over it.
9. **Take the wind away once.** In the quiet place of the song all ears stand still, and the first whale passes over the camera.

### The code

From `kit/wheatwhales-land.js`, how much of the wheat is water at a place, with the wake behind the tail:

```glsl
// `onWhale` turns a place into the whale's own measure: q.x runs from its nose (0) to its tail (1), q.y across
float seaAt(vec2 p) {
  float most = seaAll;
  for (int n = 0; n < 8; n++) if (dark[n] > 0.0) {
    vec2 q = onWhale(p, whales[n]);
    float wake = smoothstep(0.45, 0.75, q.x) * smoothstep(2.3, 0.9, q.x) * smoothstep(0.10 + 0.10 * q.x, 0.02, abs(q.y) + 0.03 * sin(q.x * 14.0 - time));
    most = max(most, dark[n] * max(whaleAt(q, 0.055), wake * 0.85));
  }
  return most;
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 11** | ears of wheat out of white mist at a rose dawn, along the flooded track |
| 11 to 24 | the woman in blue dances in the track, and a tall ear with two eyes and a wreath of golden rays stands in the wheat |
| 24 to 34 | near: she turns in the sun; at 30 two ears of wheat lean together as if they told a secret |
| **34 to 41** | from high up: the name in green wheat, and the shadow of a whale that swims over it; then five straw bells stop swinging and look up |
| **41 to 45** | the wind stops, and the first whale passes over the camera |
| 45 to 58 | she dances under three whales |
| **58 to 68** | cornflowers and vetch |
| 68 to 80 | the woman in green dances, and a calf circles her |
| 80 to 90 | near: the woman in blue looks up |
| **90 to 101** | the great head comes close, its eye looks back, and a blue thistle with one eye like a moon answers it |
| 101 to 112 | the woman in green lifts the air with both arms under the whales |
| **112 to 123** | the old oak before a thunder sky, with a whale behind it |
| 123 to 133 | the long solo in red, in which a whale dives into the field |
| 133 to 145 | from above: seven whales turn round the woman in green as a wheel |
| 145 to 154 | both women side by side, and the whole field is a sea |
| **154 to 161** | the school swims into the evening |
| **161 to 170** | golden poppies shut at dusk |
| 170 to 179 | the last whale carries the stars home |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every measured beat, 0.70 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Close views | nine in three minutes, 3.2 to 4.2 seconds each |
| Length of a whale | 24 to 74 units, where she is 7.5 high; the calf 9.5 |
| Speed of a whale | 1 to 6 units a second, and 11.5 for the shadow over the name |
| Camera over the name | 34 units high, with letters 13 deep |

## What to look out for

- **Whales under one blue sky for two minutes look alike.** Give each part its own light: rose dawn, noon, deep blue, amber, indigo over golden wheat,
  thunder, evening.
- **A name mown into the field cannot be read.** Sow it in green, in two rows of tall letters, and look at it steeply from above.
- **A low camera stands inside the wheat.** Let the stalks part within six units of it.
- **A whale that comes tail first is not understood.** Let the head enter the picture first.
- **A regular pattern of foam looks like cloth.** Bend the waves with a slow noise.
- **The stalks at the water seem to end in the air.** Give the bank dark wet earth with straw in it and a low fringe of grass.
- **A diving whale shines through the water of the track.** Leave out every part of it that lies under the ground.
- **Whales look wet and glassy at once.** Keep the skin dull and grey blue, and give only the eye a gloss.
- **The great eye has a small ring in its middle, or the skin round it breaks into steps.** All lines of a ball meet in one point there, so take its
  light from a little beside it, and let the finer patch of skin lie a hair's breadth over the coarse one.
- **An arm crosses the picture of the eye like a blade.** Lower both arms while the camera is close to the head.
- **An orange evening makes the wheat look burnt.** Use a rosy sun and a violet haze.
