# Example and template of the Star Trek style

**The example** is the Studio sample "Star Trek: Jean-Luc Picard (part 1 of 2)"
(`studio/samples/star-trek-jean-luc-picard-part-1-new/`). The owner, of this version: "That is the best version / Save it". Open its
`project.json` before you plan a video of this style: take its introduction, its discussion, its picture book drawings and its pace. Do not
take over where it shows photos of the actor at words about the character ("Scene plan" of the concept).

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

The scene that made it is in `scripts/series-intros/` (`intros.html`, `parts.py`, `ship_photo.py`, `assets/`), run as
`node scripts/series-intros/render_intros.mjs --name "STAR TREK" --out <folder>`.

## Credits for a video's description

- Start intro: Saturn, NASA/JPL/Space Science Institute (public domain). Stars, NASA/Goddard Space Flight Center
  Scientific Visualization Studio, Deep Star Maps 2020; Gaia DR2: ESA/Gaia/DPAC. Ship: the filming model of the USS Enterprise,
  Henry Ford Museum, 2019, photo by Joe Ross (Joetography LLC), CC BY-SA 2.0 (https://creativecommons.org/licenses/by-sa/2.0/),
  https://commons.wikimedia.org/wiki/File:USS_Enterprise_star_ship_filming_model_-Star_Trek_-_The_Next_Generation_-_Star_Trek-_Exploring_New_Worlds_Exhibit_at_the_Henry_Ford_Museum,_Dearborn,_Michigan_-_49785945062.jpg .
  Cut out, lit anew and moved; the changed picture of the ship is under CC BY-SA 2.0. Letters and sound: our own.
