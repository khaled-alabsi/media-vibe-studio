# Round 17 triage

Fixed:
- F1: when the browser could not start the recorder, the microphone light stayed on and the talk button did nothing for good; now the microphone is given back and the problem is shown.
- F3: pressing Create twice made two projects with one name; now a second press while the first runs is ignored.
- F4: a failed preview had no way to try again without closing the dialog; now it has a "Try again" button.
- F6: clearing the project name box and pressing Enter saved an empty name; now an empty entry keeps the old name.
- F7: a scene card without its number would have made Delete remove scene 1; now it gives no scene.

Deferred: F2 (two quick ticks in the share list), F5 (one failed poll freezes the progress bar); 28 jsx files still unread.

Tests: 41 failed, 27 of them in the baseline; the other 14 (prompt ceiling, parameter counts of the speech services, a banned word, request size) come from another session's voice work in the services, not from these edits.
