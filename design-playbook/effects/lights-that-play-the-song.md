# Lights that play the song

The lamps, windows or fires of a real looking place burn as far as each sound is loud, like the display of an equalizer.

## Which program makes it

The picture model MiniMax H3-Image draws the same place twice, once with every light on and once with every light off.
Our shader in `song_visualizer/kit/sportfilm-place.js` of `mvs-sp` decides for every point of the picture which of the
two it shows.

Only these two pictures exist. Every mixture of lit and dark lights is made by the shader, frame by frame.

## How it is made

1. **Draw the lit place** with nobody in it.
2. **Draw the dark one from it.** Give the lit picture to the model as its reference, so that every wall stays where it is.
3. **Measure where the lights lie,** in shares of the picture's width and height, and write them into the shot.
4. **Read 24 sounds** for each frame, from the kick to the hi-hats.
5. **Give each part of the picture its sound.** The shader works out from the place of a point which of the 24 sounds it
   belongs to, and how high that sound reaches now.
6. **Show the lit picture below that height** and the dark one above it, with a soft edge between them.

There are six ways to share the sounds out over a place.

| Kind of place | Where a sound lies | Setting |
| --- | --- | --- |
| Single lamps one can count, such as those in a swimming pool | on a lamp, which burns whole, with its glow round it | `lamps` with `seats` |
| A wall of windows, seats or furnaces | in a column, the deep sounds in the middle, and its light climbs | `seats` |
| Lamps or furnaces along a way | at a distance, the deep sounds near the viewer | `depth` |
| Lanes of a track | in a lane, and its light shoots towards the viewer | `isLanes` |
| Stairs or ropes | on a step, and its light runs out to both sides | `stairs` |
| A sky of northern lights | in a soft hanging curtain that flows into its neighbours and fades out upwards | `seats` with `curtain` |

A seventh kind needs no second picture. `beams` draws rays of light that stand on the horizon like the glow of a far city.

## The code

The height of each sound, from `sportfilm-film.js`. It looks back over the last quarter of a second and takes the largest
value, so a light shoots up at once and sinks slowly.

```js
function readBeams(song, t) {
  return Array.from({length: BARS}, (_, place) => {
    const share = mix(LOW_SHARE, HIGH_SHARE, place / (BARS - 1));
    let height = 0;
    for (let back = 0; back < 6; back += 1) height = Math.max(height, song.bandAt(Math.max(0, t - back * 0.045), share) * (1 - back * 0.13));
    return 1.15 * clamp(height) ** 1.6;
  });
}
```

The wall, shortened to its own case. `place` is the dark photo and `lit` the lit one.

```glsl
float high_ = (p.y - seats.x) / (seats.y - seats.x), aside_ = abs(p.x - vanish);
float place_ = min(aside_ * 2.0, 0.999) * 23.0;
int near_ = int(floor(place_));
float among = mix(bars[near_], bars[near_ + 1], smoothstep(0.35, 0.65, fract(place_)));
float reach = mix(among * 1.1, 1.3, full);
float burning = high_ > 0.0 ? smoothstep(reach + 0.05, reach - 0.05, high_) : min(reach, 1.0);
vec3 other = texture2D(lit, p).rgb;
colour = mix(colour, max(colour, other), burning * seats.z);
colour += max(vec3(0.0), other - 0.45) * burning * seats.z * (0.5 + among);
```

The sky is the wall with three changes. Neighbouring sounds are mixed, so no column stands alone (`hills` holds each
sound mixed with three neighbours on each side). Moving noise in thin upright strips makes the rays, and the upper end
fades over 0.3 of the height instead of 0.05.

```glsl
among = 0.55 * mix(bars[near_], bars[near_ + 1], fract(place_)) + 0.6 * mix(hills[near_], hills[near_ + 1], fract(place_));
float ray_ = (billow(vec2(p.x * 34.0 + now * 0.25, now * 0.4)) - 0.5) * 0.3;
float reach = mix(among * 1.1 + ray_, 1.3 + curtain, full);
float burning = smoothstep(reach + curtain, reach - curtain, high_);
```

The lights along a way. The logarithm gives the far lamps, which stand close together in the photo, as many sounds as
the near ones.

```glsl
float off = max(max(abs(p.x - vanish) * SHAPE, (p.y - horizon) * depth.z), 0.0001);
float place_ = clamp(log(off / depth.x) / log(depth.y / depth.x), 0.0, 0.999) * 23.0;
vec3 other = texture2D(lit, p).rgb, still_ = texture2D(place, p).rgb, gain_ = other - still_;
float lighter_ = max(gain_.r, max(gain_.g, gain_.b)), lamp_ = max(smoothstep(0.2, 0.5, lighter_), smoothstep(0.6, 0.8, max(still_.r, max(still_.g, still_.b))));
float mist_ = smoothstep(0.1, 0.5, mix(hills[near_], hills[near_ + 1], fract(place_)));
float burning = max(mix(mix(smoothstep(0.1, 0.5, loudness), mist_, smoothstep(0.0, 0.05, lighter_)), smoothstep(0.14, 0.55, among), lamp_), full) * seats.z;
colour = mix(colour, other, burning);
```

A sound of its own for each distance would draw square frames into the air, so each point asks how much lighter the lamps
make it (`lighter_`).

- **The lamps and their streaks on the ground** follow their own sound.
- **The mist round them** follows its sound mixed with the neighbouring ones (`hills`), and ends softly.
- **The sky** follows the whole music (`loudness`, the mean of the 24 sounds).

Single lamps, from `kit/sportfilm-lamps.js`. `scripts/song-videos/find_lamps.py` compares the two pictures and writes each lamp
as its middle and half its size. A small picture of 224 x 128 points then says how much light lies on each point. A point on
a lamp takes all its light from that lamp. A point between lamps takes it from the nearest four, more from the nearer ones.

```js
const near = lampList.map(([lampX, lampY, halfWide, halfHigh], number) => ({number, far: Math.max(1, Math.hypot((x - lampX) / halfWide, (y - lampY) / halfHigh))}))
  .sort((one, other) => one.far - other.far).slice(0, NEAREST);
const shareList = near.map(({far}) => (near[0].far / far) ** (near[0].far < 1.6 ? 12 : 3));
```

A shot with a wall and one with an aisle, from `scenes/anvilhall.js`:

```js
wall:  {place: "wall-dark",  lit: "wall-lights",  seats: [0.22, 0.78, 1], vanish: 0.5}
aisle: {place: "aisle-dark", lit: "aisle-lights", seats: [0, 1, 1], depth: [0.85, 0.2], horizon: 0.36, vanish: 0.51}
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| Each of the 24 sounds | its own lights burn as far as it is loud |
| Kick | all bright spots of the photo flare up (`lamp`) |
| Drop | `full` lights everything for about a second, then the song takes over |
| Breakdown | the place is dark, or only a few lights move |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `seats` | `[lowest row, highest row, shine]`, such as `[0.22, 0.78, 1]` | where the lights begin and end |
| `curtain` | `0.3` | how softly each part of a sky ends upwards |
| `depth` | `[nearest, farthest]`, such as `[0.85, 0.2]` | distance of the lights from the far point, times 1.78 to the side |
| `fan` | `1.0`, the height of the point where the rows would meet, measured on the photo | each sound climbs its own rows up a hill |
| `horizon`, `vanish` | measured on the photo | the point where the way ends |

## What to look out for

- **A lamp is cut into a lit and a dark half, or green bars stand in the water:** the parts of `seats` are straight, and the
  lamps are not. Give the shot its `lamps`.
- **Walls jump when a light turns on:** the two pictures do not match. Draw the dark one again from the lit one.
- **A coloured disc stands round every lamp that is off:** the night of the dark picture has another blue than the lit
  one's. Write `"same_night": {"road-dark": "road-lights"}` into the part `pack` of the film's list, and
  `pack_sport_pictures.py` gives the dark picture the lit one's night colour.
- **The dark picture keeps lamps or reflections burning, or a moon hangs in it:** write
  `"dark_from": {"street-dark": "street-lights"}` into `pack`, and `pack_sport_pictures.py` makes the dark picture from
  the lit one, every lamp dim and grey under the same sky. Keep the model's own dark picture where the sky is bright.
- **Upright strips with hard edges stand in the smoke:** only the lit picture has that smoke, and each sound switches on
  its own strip of it. Draw the place in clear air. For many small fires in a blue night, write
  `"fires_out": {"hill-dark": "hill-lights"}` into `pack`, which makes the dark picture from the lit one by taking out the
  fires alone.
- **Upright strips stand on the walls of a house or in the sky over it:** both are brighter in the lit picture than in the
  dark one. For yellow lamps in a blue evening, write `"lamplight_off": {"tower-dark": "tower-lights"}` into `pack`. The
  dark picture then keeps the evening light of the lit one, and only the lamps and what they shine on go out.
- **Fires seen from far off are too dim to play a song:** write `"fires_glow": {"hill-lights": 0.8}` into `pack`. Each
  fire gets a larger flame and lights the ground round it.
- **The tall video shows an empty floor:** it holds only the middle third of a wide photo. Point the camera at one row of
  lights, at about 0.21 or 0.79 of the width.
- **Northern lights that look like a city skyline:** the wall's hard columns are right for windows, not for a sky. Give the
  shot `curtain: 0.3`.
- **White clothes that burn out in the loud parts:** raise the film's `glowFrom` to 0.92, set `lamp` to 0 in the shots of
  the athlete, and keep the flash on a drop at 0.35.
- **Light on the wet ground:** it stands as a streak under each lamp, so only the distance to the side counts there.

## Where it is used

- [Strongman before the furnaces](../strongman-before-the-furnaces.md): a wall and an aisle of furnaces
- [Player in the empty arena](../player-in-the-empty-arena.md): lamps on the seats
- [Pull-ups above the waking city](../pull-ups-above-the-waking-city.md): windows of a city
- [Runner in the green wave](../runner-in-the-green-wave.md): traffic lights that turn green
- [Runner under the northern lights](../runner-under-the-northern-lights.md): a sky
- [Runner from his own shadow](../runner-from-his-own-shadow.md): lamps on the pillars of a bridge
- [Cyclist from lamp to lamp](../cyclist-from-lamp-to-lamp.md): street lamps, and the lamps of a whole mountain road
- [Jumper on the ten metre tower](../jumper-on-the-ten-metre-tower.md): single lamps under water and on a grandstand
- [Last lap on the red track](../last-lap-on-the-red-track.md): lines of the lanes
- [Runner up the moon stairs](../runner-up-the-moon-stairs.md) and
  [boxer between burning ropes](../boxer-between-burning-ropes.md): steps and ropes
