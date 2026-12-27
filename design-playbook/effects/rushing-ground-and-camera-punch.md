# Rushing ground and camera punch

A still photo opens like a room while the camera moves in it, its ground rushes past, and every kick throws the camera.

## Which program makes it

Our own shaders and the film's program make all of it from one still photo, in `sportfilm-view.js`, `sportfilm-place.js`
and `sportfilm-film.js` in `song_visualizer/kit/` of `mvs-sp`. No model makes any movement here.

## How it is made

1. **Depth:** the place, the athlete and the air are three sheets one before the other. When the camera moves, the near
   sheet moves further than the far one, and the flat photo looks like a room.
2. **Ground that comes towards us:** the shader enlarges the ground of the photo away from the point where the road ends.
   Before it is too large, a second copy that starts small has faded in over it, so the movement never ends.
3. **Ground that passes by:** seen from the side, each row of the ground slides sideways, and the lower rows, which are
   nearer, slide faster.
4. **Smear:** each frame reads the ground at 9 or 12 places along its way and mixes them, like a camera with an open shutter.
5. **Camera:** it jumps closer at every cut and settles, then pushes in slowly until the next cut. A kick pushes it closer
   and shakes it.

## The code

How a point of the frame finds its place in a sheet. `near` is 0.72 for the place, 1.0 for the athlete and 1.45 for the air.

```glsl
vec2 findPlace(vec2 at, float near) {
  vec2 from = vec2(at.x * frameShape, at.y) * 0.5;
  from = mat2(cos(roll), sin(roll), -sin(roll), cos(roll)) * from;
  float seen = min(1.0, SHAPE / frameShape) / (rest.z * (1.0 + drift.z * near));
  return rest.xy + drift.xy * near + from * vec2(1.0 / SHAPE, 1.0) * seen;
}
```

The ground that comes towards us, with its two copies and its smear:

```glsl
vec3 readAlong(vec2 p) {
  vec2 end = vec2(vanish, horizon), away = p - end;
  vec3 sum = vec3(0.0);
  for (int turn = 0; turn < 2; turn++) {
    float share = fract(way + float(turn) * 0.5), much = 1.0 - abs(2.0 * share - 1.0);
    vec3 seen = vec3(0.0);
    for (int i = 0; i < 9; i++) seen += texture2D(place, end + away * pow(STEP_SHARE, -(share + haste * float(i) / 9.0))).rgb;
    sum += seen / 9.0 * much;
  }
  return sum;
}
```

The ground that passes by:

```glsl
vec3 readAcross(vec2 p) {
  float deep = max(0.0, horizon - p.y) * 1.7;
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 12; i++) sum += texture2D(place, vec2(p.x + deep * (way + haste * float(i) / 12.0), p.y)).rgb;
  return sum / 12.0;
}
```

The camera, where `age` is the time since the cut and `strike` the strength of the kick:

```js
const punch = 0.13 * Math.exp(-age * 9), shake = (strike * (shot.shake ?? 0.004) + storm * 0.0035) * (1 - slow);
const closer = (eye.push ?? 0.08) * share + punch + strike * 0.018 + 0.004;
view.drift.value.set((eye.slide ?? 0) * (share - 0.5) + Math.sin(t * 61) * shake + Math.sin(t * 0.7) * 0.003,
                     Math.cos(t * 73) * shake + Math.sin(t * 0.9) * 0.002 + rise, closer);
view.roll.value = (eye.roll ?? 0) * (1 - 0.5 * share) + Math.sin(t * 47) * shake * 1.5;
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Loudness | the ground moves faster and its smear gets longer |
| Kick | the camera jumps closer and shakes |
| Beat | every cut lies on one |
| Breakdown | `slow` takes the shake and the smear away |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `rest` | `[x, y, zoom]`, such as `[0.5, 0.44, 1.12]` | middle of the view and how close it is |
| `push` | 0.05 to 0.25 | how far the camera comes closer during a shot |
| `shake` | 0.003 for a portrait, 0.012 for a crash | strength of the shake |
| `way` | 0.8 | speed of the ground, and a minus sign turns it round |

## What to look out for

- **She runs across the road:** the lanes or the road must go on behind and before the runner to the far point of the photo.
- **A head is cut when the camera comes closer:** set `isTopHeld: true` in a filmed scene, and the upper edge stays where it is.
- **Moving a photo is no running:** for a person who runs, use [filmed scenes](filmed-scenes-on-the-beat.md) and keep this
  effect for empty places.

## Where it is used

- [Sport film of photos](../sport-film-of-photos.md) and every design built on it
