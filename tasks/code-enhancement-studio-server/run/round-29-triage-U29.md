# Round 29 triage

Fixed:
- F1: a robot host scene drew its eyes and mouth with a canvas method that iPhones before iOS 16 do not have, so the scene failed there; now the same shape is drawn from four arcs.
- F2: a state machine with a blank-named transition broke the layout check; now a move with no label is skipped there.
- F7: a host model that failed to load once stayed failed until the page was reloaded; now the next try loads it again.

Deferred: F3 (two transitions between the same two states share one arrow id), F4 (colour mix on iOS before 16.2), F5, F6.

Tests: 40 failed, the same set as round 28.
