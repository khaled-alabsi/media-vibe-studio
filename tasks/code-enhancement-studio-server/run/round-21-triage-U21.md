# Round 21 triage

Fixed:
- F3: a silent or flat music track made the tempo check divide by zero and stop the whole tagging run; now it counts every beat the same, and beats on one second give the "too few beats" answer.
- F4: an announcer opening whose cache file was cut in the middle of writing was never rebuilt; the file is now written beside itself and then replaced.
- F7: a damaged speech file or a script missing a key crashed the end of a finished run in the pace step; now the step logs a warning.
- F10: a diagram node whose id starts with cluster_ was taken for a group and stopped the layout; now only real groups are.
- F11: a text with no speech made the Qwen voice answer with an unexplained error; now it says it produced no sound.

Deferred: F1, F2, F5, F6, F8, F9 (half-written pictures, ffmpeg broken pipes, 24-bit voice files, scene audio longer than its start).

Tests: 40 failed, the same set as round 20.
