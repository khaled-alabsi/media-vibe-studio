# Example and template of the Star Trek style

**The example** is the Studio sample "Star Trek: Jean-Luc Picard (part 1 of 2)"
(`studio/samples/star-trek-jean-luc-picard-part-1/`). Open its `project.json` before you plan a video of this style.

| What | Where |
| --- | --- |
| The template: 8 scenes with their tools and events, every picture a grey card that names what goes there, every spoken line a sentence that says what it tells | `template/project.json` |
| The fixed start intro, 3 seconds with its own sound, accepted by the owner | `template/media/series-intro.mp4` |

A new video starts as a copy of `template/` in `output/<name>/`: put the pictures into `media/`, name each with its
credit in `pictures`, and write the words. The intro, the spoiler screen and the closing question stay; every other
scene is guidance and can be redesigned to the character's story. A scene never cuts through a word of a backdrop
(constitution rule 12).

Copy `template/media/series-intro.mp4` into a new video's media as `series-intro.mp4`. Do not render it again: every
video of the style opens on this very clip.

The scene that made it is in `scripts/series-intros/` (`intros.html`, `parts.py`, `assets/`), run as
`node scripts/series-intros/render_intros.mjs --name "STAR TREK" --out <folder>`.

## Credits for a video's description

- Start intro: Saturn, NASA/JPL/Space Science Institute (public domain). Stars, NASA/Goddard Space Flight Center
  Scientific Visualization Studio, Deep Star Maps 2020; Gaia DR2: ESA/Gaia/DPAC. Ship, letters and sound: our own.
