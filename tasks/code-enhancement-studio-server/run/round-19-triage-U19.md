# Round 19 triage

Fixed:
- F2: the voice menu code added the same folder to the search path on every call, so the list grew for as long as the Studio ran; now it is added once.
- F3/F4: a voice server answer with a missing label or no id crashed the voice menu or the sound upload; now a missing label falls back to the id and a missing id gives a message that says to reload the voice list.
- F5: `answer` with a mistyped file name showed a traceback; now it says the file cannot be read and exits 2.
- F1: `serve-nano` with a missing Python showed a traceback; now it names the Python it could not start and exits 1.

Tests: 40 failed, the same set as before, plus the prompt ceiling from another session's work.
