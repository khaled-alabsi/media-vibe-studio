# Notices for the pixel-art effects in this folder

This folder holds a copy of part of **pixelfx** (https://github.com/patch-gg/pixelfx), version 0.3.1, which is under the
MIT License (`LICENSE` beside this file). The `pixel_fx` web template draws these effects.

**What was copied.** The whole engine (`core/`, no browser calls), the effects `fx/ui/` countdown, level up, combo counter,
achievement, coin collect and confetti with their helper `_lib.js`, and the transitions `fx/transitions/` CRT off and glitch
wipe with their helper `_lib.js`. No picture, no sound and no font of pixelfx is copied: the letters are the engine's own
3 x 5 and 5 x 7 pixel fonts drawn from code. The font in pixelfx's `gallery/fonts` is not covered by its MIT license and is
not here.

**What was changed.** Only `fx/transitions/_lib.js`, `fx/transitions/crt-off.js` and `fx/transitions/glitch-wipe.js`: the
screen's size (320 x 180 in the original) is set by `setScreenSize`, so a transition covers a tall frame too, and a few
constants of the two transitions are exported. Each change is marked with a comment in the file.

## Credits kept from pixelfx's own NOTICE.md

**Hugo Duprez.** `core/sim.js` and the effects that say so at the top of their file adapt Sprite Fusion's open-source pixel
art VFX (https://www.spritefusion.com/pixel-art-vfx), Copyright (c) 2026 Hugo Duprez, MIT License.

**Hollow Crown.** `core/act.js` adapts how Hollow Crown plays its skills (poses on 12 fps steps, hit-stops, the springy
straw target), from https://github.com/rehan-remade/hollow-crown, Copyright (c) 2026 rehan-remade, MIT License.

**Patch.** Copyright (c) 2026 Patch, MIT License (`LICENSE`).

Keep this file and `LICENSE` with the code when you copy or publish it.
