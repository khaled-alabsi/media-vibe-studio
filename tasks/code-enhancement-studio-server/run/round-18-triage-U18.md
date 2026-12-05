# Round 18 triage

Fixed:
- F1: emptying the entries between a matrix's brackets blanked the whole form; now one empty box stays to type in.
- F6: "+ Add" in a list of named entries could replace an existing entry after another was removed; now it picks a free name.
- F9: a drag that the browser took over (a touch scroll, a right-click menu) left the panels in resizing mode, so the live view stopped taking clicks; now the drag ends.
- F11: a tool without a hint matched a search for "und"; now the missing hint is empty text.

Deferred: F2 (a typed space in a matrix box is removed; reading and writing both trim), F3, F4 (accent colour box reverts partial typing), F5, F7, F8, F10, and the rest of F11 (a failed voice list after an upload).

Tests: 41 failed, the same 41 as round 17.
