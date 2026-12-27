# Star Trek style: template

| What | Where |
| --- | --- |
| The fixed start intro, 3 seconds with its own sound, accepted by the owner | `template/media/series-intro.mp4` |

Copy `template/media/series-intro.mp4` into a new video's media as `series-intro.mp4`. Do not render it again: every
video of the style opens on this very clip.

The scene that made it is in `scripts/series-intros/` (`intros.html`, `parts.py`, `assets/`), run as
`node scripts/series-intros/render_intros.mjs --name "STAR TREK" --out <folder>`.

## Credits for a video's description

- Start intro: Saturn, NASA/JPL/Space Science Institute (public domain). Stars, NASA/Goddard Space Flight Center
  Scientific Visualization Studio, Deep Star Maps 2020; Gaia DR2: ESA/Gaia/DPAC. Ship, letters and sound: our own.
