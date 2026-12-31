# Dancer in the garden of embers

A young woman in a long yellow coat dances slowly on a dark pond, in a night garden whose plants open into flowers of clear fire.
Filmed close views of the same garden, such as a bud that opens, stand between the drawn ones.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). The garden itself was built
before, for [garden that grows out of embers](garden-that-grows-out-of-embers.md). How she is filmed, cut out and lit stands in the
effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size |
| --- | --- |
| Slow Fire Garden, danced | a draft of 60 seconds, 1920 x 1080, with which the style was found |

## Inspiration

- **The song:** "Morning wears a yellow coat" gave her the coat, and the garden of embers was there already.
- **Plants that open:** a dance as slow as they are, with long arms and a bend like a stem in the wind.
- **Films about nature:** they go from the whole garden to one drop, and one never doubts that it is the same place.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in her coat and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip, and the close views | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js, with code of our own | draws the garden, the pond and the fire | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Give her the pond as a stage.** The water mirrors her, and her feet stand in the world.
2. **Play her in slow motion,** at about 0.6 of the clip's speed. The coat floats.
3. **Let the garden answer her:** rings of light from her feet, flowers that open round her, sparks behind her hands.
4. **Tie each close view to the drawn picture** by one thing at the same place: a drop on the pond, a bud beside her.
5. **Dissolve the close views like smoke,** from the middle to the edge, in half a second.
6. **Keep the long solo whole:** 13 seconds, while a river of light rises from the pond and winds round her.

## The parts of the draft

| Seconds of the song | What one sees |
| --- | --- |
| 80 to 91 | a violet garden, and she is a dark outline far off on the pond |
| 91 to 95 | nearly dark: a drop falls on the water, a bud opens |
| 95 to 106 | she dances near, sparks follow her hands, and her hand touches a flower |
| **106 to 119** | the long solo with the river of light |
| 119 to 128 | her face, then three of her in different depths of the garden |
| **128 to 140** | seen from above, a great flower of fire opens, and each petal holds one of her |

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every second measured beat, about 1.35 seconds |
| Length of one move | 9 to 20 measured beats |
| Close views | four in 60 seconds, 2.4 to 3.1 seconds each |
| Change into a close view | 0.45 seconds |
| Height of the dancer | three quarters of the flowers round her |

## Faults it had

- **A sleeve was gone** in one turn of the coat. The move now ends before it.
- **A leg was thrown high** in a dress. Those frames were left out before the clip was packed.
- **Her shoes sank below the picture's edge** where the clip's camera looked up. The move got a height of the floor for each half second.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/emberdance.js`
- **Garden:** `mvs-sp`, `song_visualizer/scenes/embergarden.js`, with `kit/embergarden-*.js`
- **Kit for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`

## Ideas for the next video in it

- Rain that puts the fire out in one part of the garden, and flowers of steam.
