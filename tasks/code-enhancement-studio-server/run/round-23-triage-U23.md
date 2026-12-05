# Round 23 triage

Fixed:
- F1: a cut-out picture saved straight to its final name, so a killed run left a cut that every later run took as finished; now it is saved beside itself and then replaced (picture cut-out and screen-colour cut-out).
- F2: a Ming voice run that hung blocked the speech phase for ever; now it stops after 900 seconds with a message.
- F3: the icon list was remembered as empty when the Studio started before the icons were installed; now an installed library is seen at once.
- F4: one damaged voice personality file broke the check of every personality; now the check looks at that one file.

Deferred: F5, F6, F7, F8, F9, F10 (the same kinds as earlier rounds: eof inside words, frame count 0, scene audio shorter than its start, FFmpeg broken pipe, non-text entries in the ignore list, two edges between the same nodes).

Tests: 40 failed, the same set as round 22.
