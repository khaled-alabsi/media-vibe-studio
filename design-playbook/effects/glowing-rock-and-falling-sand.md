# Glowing rock and falling sand

The grooves between the thin layers of a canyon glow from inside and play the song. Sand falls from the edge in shining
curtains, jumps up round the shoes with each kick, and can take the shape of the dancer.

## Which program makes it

A picture model draws two photos, one of layered sandstone and one of rippled sand. Shaders run by three.js do everything
else, in `song_visualizer/scenes/echocanyon.js` and `song_visualizer/kit/dancing-dancer.js` of `mvs-sp`.

## How it is made

1. **Draw the rock as a flat photo** in soft, even light, with dark grooves between its layers. The grooves are where the glow
   will come from.
2. **Bend two walls** in long waves, as water does with a real canyon, and let them lean towards each other at the top. Let the
   canyon turn aside behind the dancers, so that nobody sees where it ends.
3. **Bend the photo with the same waves,** so that the layers run along the walls.
4. **Give each of 40 bands of rock one sound,** the deepest at the foot. The right wall gets the same list one beat later.
5. **Let only the dark parts of the photo glow,** and make the glow uneven along the groove with slow noise. An even line looks
   like a neon tube, an uneven one like embers.
6. **Light the rock a little from the sky** with cold blue, and from the glow of its neighbours. The cold light keeps the colour
   of the rock apart from the glow.
7. **Send a ring through the sand** from every dancer's shoes on each beat: a wave in the ground, and grains that jump over it.
8. **Hang the curtains behind the dancers.** Each one falls from 12 m high, a moment after the one beside it.
9. **Make a body of sand** out of grains that run down inside the outline of the filmed dancer. Bright parts of the clip get
   brighter grains, so the face and the folds stay readable. Thin threads fall from the arms.

## The code

The glow of a groove. `light` is how bright the photo is at a point, `here` how loud the sound of its layer is:

```glsl
float groove = smoothstep(0.34, 0.06, light), ember = 0.30 + 1.1 * smoothstep(0.30, 0.78, cloud(vec2(along * 0.75 + float(id) * 3.7, float(id) * 1.9 + now * 0.16)));
colour += glow * here * ember * belly * (groove * 1.8 + own.r * own.r * 0.12) + glow * glow * here * here * groove * ember * 1.0;
```

How loud a layer glows, measured against the loudest one:

```js
awake * glow * (0.05 + Math.pow(level / loudest, 2.6) * Math.min(1, loudest * 1.4) * 1.5)
```

The grains of a body of sand, in lanes that fall at speeds of their own:

```glsl
vec2 field = p / step_ / vec2(2.6, 3.4); float lane = floor(field.x), speed = 9.0 + 9.0 * chance(vec2(lane, 4.0));
field.y += seed * speed; float one = chance(vec2(lane, floor(field.y)));
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Low to high sounds | the glow of each layer, from the foot to the sky |
| The same sounds a beat ago | the right wall |
| First beats of the song | one more part of the rock wakes up with each beat |
| Beat | a ring runs through the sand |
| Drop | curtains of sand fall |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Height of a band of rock | 0.24 m | higher ones look like stripes painted on the wall |
| Size of the photo on the wall | 5.6 x 3.2 m | a larger one shows its pixels near the camera |
| Light of the rock on itself | 0.16 to 0.18 of the glow | more of it fills the dark between the layers, and the picture turns milky |
| Grains thrown up | 2,600 for all dancers together | |

## What to look out for

- **The picture is milky in loud parts:** too much light lies on the rock itself. Take it down, and leave the glow as it is.
- **The jumping sand looks like a bowl:** the height of a grain hangs on its distance. Give each grain a height of its own.

## Where it is used

- [Dancer in the glowing canyon](../dancer-in-the-glowing-canyon.md), `scenes/echocanyon.js`
