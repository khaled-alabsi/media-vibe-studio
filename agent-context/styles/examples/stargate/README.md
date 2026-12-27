# Example and template of the Stargate style

**The example** is the Studio sample "Stargate: Jack O'Neill (part 1 of 2)"
(`studio/samples/stargate-jack-oneill-part-1/`). Open its `project.json` before you plan a video of this style.

| What | Where |
| --- | --- |
| The template: 8 scenes with their tools and events, every picture a grey card, every spoken line a sentence that says what it tells | `template/project.json` |
| The fixed start intro, 3 seconds with its own sound, accepted by the owner | `template/media/series-intro.mp4` |
| The spoiler screen's moving picture, dunes under the night sky (NPS / Patrick Myers, public domain) | `template/media/spoiler-night-dunes-4s.mp4` |

A new video starts as a copy of `template/` in `output/<name>/`: put the pictures into `media/`, name each with its
credit in `pictures`, and write the words. The intro, the spoiler screen and the closing question stay; every other
scene is guidance and can be redesigned to the character's story.

Copy `template/media/series-intro.mp4` into a new video's media as `series-intro.mp4`. Do not render it again: every
video of the style opens on this very clip.

The scene that made it is `scripts/series-intros/desert.py`, with the photos listed in
`scripts/series-intros/assets/README.md`.

## Credits for a video's description

- Start intro: sky, ESO/S. Brunier, CC BY 4.0, https://www.eso.org/public/images/eso0932a/. Sand and stone textures,
  Rob Tuytel, Dario Barresi and Rico Cilliers, Poly Haven, CC0. Ring, marks, letters and sound: our own.
