# Standing grooves and a body of mirrors

The grooves of a record rise as low walls of vinyl whose glowing upper edge is the wave of the song. In a quiet part the
dancer turns into small mirrors, which come off, hang in the air and fly back.

## Which program makes it

Shaders run by three.js do all of it, in `song_visualizer/scenes/giantrecord.js` and
`song_visualizer/kit/dancing-dancer.js` of `mvs-sp`.

## How it is made

1. **Draw the vinyl black, and let only light show it.** The grooves run round the middle, so a lamp shines back in a bright
   wedge from the middle to the edge. One wedge is warm and one is blue, for the lamp and the window.
2. **Add uneven, fine circles** to the wedges, and a smooth gap where one piece of music ends.
3. **Stand 22 rings on the record,** each a wall without thickness. Give each ring one sound, the deepest next to the label.
4. **Make the upper edge a wave** that turns with the record. Outer rings get more waves than inner ones.
5. **Let the edge glow and the wall stay nearly black.** A little light falls down the wall from the edge.
6. **Sink the rings in front of the dancer** and beside the needle, so that they hide neither.
7. **Lay a grid of small squares on the dancer** for the body of mirrors. Each square takes one brightness of its own, and a
   few flash as if they met the lamp.
8. **Take squares away while mirrors appear in the air.** Each mirror in the air turns slowly and shines when it throws the
   lamp or the window at the camera.

## The code

The wedge of light on the vinyl. `along` is the way the groove runs at a point:

```glsl
vec3 along = normalize(vec3(-p.z, 0.0, p.x)), to = normalize(lampAt - p), middle = normalize(to - eye); float across = dot(along, middle);
return pow(max(0.0, 1.0 - across * across), sharp) * max(0.0, middle.y);
```

## Values that worked

| Setting | Value |
| --- | --- |
| Highest rings in a chorus | about 1.2 to 2 m beside a dancer of 1.75 m |
| Share of mirrors that come off her | 40 %; with 75 % one no longer sees a person |
| Mirrors in the air | 520, each 5 cm wide |

## What to look out for

- **Dashes where a ring lies flat:** fade the glow of the edge out below 14 cm of height.
- **An edge of the room at a wide turn of the camera:** bend the photo 200 degrees round the record and mirror its sides.
