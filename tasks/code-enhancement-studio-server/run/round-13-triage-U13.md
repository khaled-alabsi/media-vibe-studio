# Round 13 triage (13:21)

Fixed:
- A picture prompt saved for other words or another number of drawings was reused; now it is used only when its words and drawings match the request.
- A subtitle cue that ended before the previous one was drawn twice; now it is skipped and the cursor never moves back.

Deferred: U13-F2 (a critic with no answer is stored as accept) and the rest, listed in the critique file.

Tests: 27 failed, all in the baseline list (one flaky network test differs between runs).
