# Round 22 triage

Fixed:
- F1: the owner's request file was rewritten in place, so a killed run could cut it in half and lose the owner's edits; now it is written beside itself and then replaced.
- F5: when the speech server's log could not be written after the server was ready, nobody emptied its output pipe and the server froze on its own logging; now the output is still read.
- F9: a speed change of 0 or less looped for ever in the announcer's tempo chain; now it says the speed must be above 0.

Deferred: F2 (two FFmpeg processes left behind on a failed write, same as round 21 F1), F3 (a half-extracted model source is taken as complete), F4 (a silent connection on Windows ends the wait for an answer), F6, F7, F8, and about nine small services unread.

Tests: 40 failed, the same set as round 21.
