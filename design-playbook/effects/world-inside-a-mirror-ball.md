# World inside a mirror ball

A mirror ball hangs over the dancer, and an endless world moves in its mirrors. In a quiet part the camera flies into the ball, through that
world, and comes out of a round opening onto the stage again.

## Which program makes it

Our own shaders draw all of it. `kit/dancing-dive.js` in `song_visualizer/` of `mvs-sp` joins a dive with a stage and serves every dancing
video. The world of one video stands in a file of its own, here `kit/giantrecord-dive.js`. The dive itself is the
[endless dive into a folded world](endless-dive-into-a-folded-world.md).

## How it is made

1. **The dive runs through the whole song** beside the stage, as a picture of its own. It is worked out only where one can see it: inside the
   ball while the ball is small, and outside the opening on the way back.
2. **The ball is a flat round piece of the picture.** The program works out where the ball hangs on the screen and how large it is, and lays
   the dive there.
3. **From afar it is laid with mirrors.** Each mirror shows a piece of the dive from a little beside its own place, and some flash.
4. **Close by the mirrors melt together,** and the ball becomes a glass ball that bends the world at its edge.
5. **The camera flies up to the ball** until the ball fills the picture. One is then in the very world one saw in it, at the same moment, so
   there is no cut.
6. **For the way back a round opening grows** in the dive. The stage lies behind it, seen from afar, with all dancers on it. On the drop the
   opening is larger than the picture, and one is through.

## The code

How large the ball is on the screen, from `dancing-dive.js`:

```js
const radius = (size / Math.sqrt(Math.max(away * away - size * size, 1e-4))) * camera.projectionMatrix.elements[5];
```

What a mirror of the ball shows. `mirrors` is 1 from afar and 0 close by:

```glsl
vec2 shift = (vec2(name, chance(vec2(row, place))) - 0.5) * 0.9 * ring.z * mirrors;
vec2 seen = ring.xy + off * ring.z * (1.0 - 0.35 * pow(far, 4.0) * (1.0 - mirrors) * (1.0 - smoothstep(0.8, 2.0, ring.z))) + shift;
colour = texture2D(map, (seen * size.y / size + 1.0) * 0.5).rgb * mix(1.0, 1.9, mirrors);
```

The flight up to the ball, and the part of the song that holds the dive, from `scenes/giantrecord.js`:

```js
ball: ({share, isTall}) => ({away: 4.6 * Math.pow(0.62 / 4.6, share), high: mix(1.2, BALL.y, smooth(0, 0.85, share)), look: mix(1.6, BALL.y, smooth(0, 0.5, share)), ...}),
dive: {from: 12, opening: 25, to: 36},      // beats of the part
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Quiet part | she turns to mirrors, and the flight into the ball begins |
| Kick | a push forward in the dive, and the edge of the opening gets brighter |
| 64 bands | one mirror in five of the inner world is a lamp that glows at its own note |
| Drop | one is through the opening, the lights turn gold, and the whole record is full of dancers |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| Way in | 7 beats | shorter looks like a jump |
| Stay in the dive | 24 beats | 12 seconds at 117.5 beats a minute |
| Speed of the dive (`pace`) | 6.5 | one passes a new ball about every 2 seconds; at 2.4 the same ball stood there for 5 seconds, since a quiet part slows the dive |
| Opening | the last 11 beats | it is a small point first, so one wonders what it is |
| Mirrors round half of the ball | 9 | more of them hide the world, fewer look like a football |
| Size of the ball | 0.45 m from its middle to its edge, 3.1 m over the ground | it stands over her in the wide views and is out of the way in the close ones |

## What to look out for

- **Half of the dive is empty:** turn the eye into the body before it (`sideways`), until the body fills the picture to one side.
- **The flight into the ball looks like a cut:** the mirrors must be gone before the ball fills the picture.
- **Nobody longs to go in:** show the ball in the wide views from the first chorus on, with the world moving in it.

## Where it is used

- [Dancer on the giant record](../dancer-on-the-giant-record.md): the ball hangs over the record, and the world is made of mirror balls on
  mirror balls
