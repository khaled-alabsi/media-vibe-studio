# Effects

These pages show how each effect in the music videos is made, with its code, so that you can use it again or build
a new one from it.

A [design](../index.md) is the whole picture of a video, and an effect is one thing that moves or shines in it.
The same effect can stand in many designs.

## Which program makes what

Every effect is made by one of three programs, and each page names its own.

- **Shader:** a small program that runs on the graphics card and works out the colour of every point of the picture.
  Ours are written in GLSL, are run by three.js, and stand in `song_visualizer/kit/` of the repository `mvs-sp`.
- **Picture model:** MiniMax H3-Image draws the still photos.
- **Video model:** MiniMax H3 makes a clip of about five seconds from one of these photos.

The song visualizer of `mvs-sp` reads the song first. It gives each effect the loudness, the drums, the beats and
64 bands from the deepest to the highest sound, for every frame of the video.

## The effects

### In the sport films

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Embers, dust, mist and wind](embers-dust-mist-and-wind.md) | Glowing grains, fog and torn streaks of sand fly before the picture and light up on the beat | Shader |
| [Lights that play the song](lights-that-play-the-song.md) | The furnaces, windows or lamps of a photo burn as far as each sound is loud | Picture model and shader |
| [Rushing ground and camera punch](rushing-ground-and-camera-punch.md) | A still photo opens like a room, its ground rushes past, and every kick throws the camera | Shader |
| [Filmed scenes on the beat](filmed-scenes-on-the-beat.md) | A step, a lift or a hammer blow lands on the beat, and gets faster with the song | Video model and shader |
| [Cut-out athlete with burning edges](cut-out-athlete-with-burning-edges.md) | A person cut out of a photo changes the pose on the beat, with light on the edges of the body | Picture model and shader |
| [Name painted on the ground](name-painted-on-the-ground.md) | The artist's name lies on the road or the floor like worn paint | Shader |

### In the fractal dives

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Endless dive into a folded world](endless-dive-into-a-folded-world.md) | One flight that goes deeper and deeper, and the same world opens again and again | Shader |

### In the dancing videos

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Dancer cut out of a clip](dancer-cut-out-of-a-clip.md) | A real-looking dancer dances on the beat in a 3D hall, alone, as a crowd, or as a giant of light | Video model and shader |
| [Laser beams, a sheet of light and mirror water](laser-beams-sheet-and-mirror-water.md) | Two banks of lasers play the song, a flat sheet of light lies in the air, and black water mirrors it all | Shader |
| [Ring of fire and ribbon of smoke](ring-of-fire-and-ribbon-of-smoke.md) | Flames as high as their sounds are loud stand round a dancer, and smoke winds up around her | Shader |
| [Glowing rock and falling sand](glowing-rock-and-falling-sand.md) | The grooves of a canyon glow and play the song, sand falls in curtains, and a dancer is made of it | Picture model and shader |
| [Standing grooves and a body of mirrors](standing-grooves-and-a-body-of-mirrors.md) | The grooves of a record rise as rings that play the song, and a dancer turns into small mirrors that come off | Shader |
| [World inside a mirror ball](world-inside-a-mirror-ball.md) | The camera flies into the mirror ball over the dancer, through an endless world, and out onto the stage on the drop | Shader |
| [World inside a soap bubble](world-inside-a-soap-bubble.md) | The dancer breathes out a bubble that takes the camera in, one flies through bubbles without end, and it bursts on the beat | Shader |
| [Silk that leans with the sound](silk-that-leans-with-the-sound.md) | Long hanging lengths of silk lean like flags as far as their sounds are loud, and a dancer is made of silk threads | Shader |

### In the 3D worlds, and in every other style

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Glow, split colours and grain](glow-split-colours-and-grain.md) | Bright things shine into their surroundings, and hard hits pull the colours apart | Shader |
| [Bars, sparks, stars and beams](bars-sparks-stars-and-beams.md) | Towers of light rise with the sound, sparks fly from each hit, stars pass by | three.js and shaders |

### In the dream dances

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Flowers and trees](flowers-and-trees.md) | Water lilies with a light in their heart, feather flowers under water and a tree of hanging blossoms open with the song | Shader |
| [Bed of flowers round a dancer](bed-of-flowers-round-a-dancer.md) | Large glowing flowers that look like photos grow close round the dancer on the slow beat | Picture model, three.js and shader |
| [Lens of a macro photo](lens-of-a-macro-photo.md) | One flower is sharp down to its fibres, and everything before and behind it melts into soft discs of light | Shader |
| [Living plants](living-plants.md) | Small plants of felt, moss and lichen with calm eyes turn their heads and blink beside the dancer | Picture model, video model and three.js |

A 3D world also has things of its own, such as a sea or a fire that stands in one design only.
The page of that design describes them.

### In videos that tell a story

| Effect | What the viewer sees | Program |
| --- | --- | --- |
| [Something that grows slowly](something-that-grows-slowly.md) | A mushroom grows, lifts a heavy stone and opens, each step at its word | Blender and a web page |

## Add an effect

1. Look through the pages above for one that is made in a similar way. When there is one, add the new effect to it as
   a section of its own.
2. When there is none, copy [template.md](template.md) to `<name-of-the-effect>.md`, and name it after what the viewer sees.
3. Copy the code out of the kit file as it is when the effect works, and name the file it comes from.
4. Add its row to the table above, and link the page from the design that uses it.
