# The 3D fight of a What If video

These scripts draw the clips that the Studio's `duel_fight` tool plays: two invented fighters standing ready in a loop,
and one clip for each blow of a fight list, with its camera, slow motion, rain water and sparks. A changed blow is drawn
again alone.

## Once on a machine

```bash
.venv/bin/python scripts/what-if-fight/fetch_assets.py
```

It puts the MakeHuman add-on, the used files of MakeHuman's asset pack and three surfaces of Poly Haven into
`.cache/what-if-fight/` (about 115 MB; the pack is 280 MB and only the used files are downloaded). Blender 5 is needed
(`--blender` names it when it is not in `~/Applications`), and ffmpeg.

## Draw

```bash
BLENDER_USER_RESOURCES="$PWD/.cache/what-if-fight/blender-user" blender --background \
    --python scripts/what-if-fight/draw_fight.py -- scripts/what-if-fight/example-fight.json <out folder>
```

- `--stills stance@0,<blow>@hit` draws single pictures to judge a pose before a whole clip.
- `--percent 35` draws small.
- `--only stance,<blow>` draws those clips alone.
- `--only <blow> --from-second 4.5` draws a clip again from that second on, when only its later pictures changed. The
  pictures before it must still lie in the out folder.

The out folder gets one `.mp4` for each clip and `clips.json` with each clip's `hit_at` and `done_at`, which the
project's `duel_fight` data takes. The clips go into the video's `media/` folder.

A blow of the list with `"hurts": true` leaves the one it hits with a hurt front leg. The clips after it start and end on
that way of standing, and `stance_hurt.mp4` is drawn beside `stance.mp4`: give it to that blow in the `duel_fight` data
(`moves[].stance`).

A blow with `"replay": true` is drawn with a long slow motion, for the sentence that says why it works: give it another
camera than the blow itself. The attack and answer `bow` draw the two bowing after the end. `clips.json` also holds each
clip's `sounds`, which go into the move's `sounds` of the `duel_fight` data. `--stills portrait_sparrow@0,portrait_tower@0,faceoff@0`
draws the still pictures of the poster.

The fight list, the attacks, the answers and the cameras are described at the top of `draw_fight.py` and in `moves.py`.

## Where the parts come from

| Part | Source | Licence |
| --- | --- | --- |
| Bodies, skins, eyes, brows, hair, shoes | MakeHuman system assets, makehumancommunity.org | CC0 |
| MPFB add-on that builds the bodies (a tool, never shipped) | extensions.blender.org | GPL-3.0-or-later |
| `motions.json`, two arm moves | Quaternius, Universal Animation Library | CC0 |
| Cobblestone, brick and planks | polyhaven.com | CC0 |

`export_motions.py` writes `motions.json` from the library's `UAL1_Standard.glb`; it is needed only to take another move.
