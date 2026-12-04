# Notices for the old-screen filter in this folder

`crt.js` is a copy of `core/post/crt.js` of **Lemo-Opuscar** by Lemomo (LemoLab), https://github.com/lemomo-ai/lemo-opuscar,
whose code is under the MIT License (`LICENSE` beside this file). The program lays it over a finished scene video as
the "Old screen" filter (`renderer_web/old_screen_filter.mjs`).

**What was changed.** Only the scanline spacing: the original draws a dark line every 3 pixels of a 1080-pixel frame;
the shader now reads the spacing from the uniform `period`, so a smaller preview clip or a tall frame gets lines of
the same look. The change is marked with a comment in the file. Nothing else of Lemo-Opuscar is in this folder; its
Markdown style texts (CC BY-NC) are not copied.
