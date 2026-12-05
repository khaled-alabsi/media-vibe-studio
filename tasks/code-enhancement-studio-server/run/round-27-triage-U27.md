# Round 27 triage

Fixed:
- F1: the scenes with a recording (versus, lineup, screen recording, game cabinet, arcade machine) used a list method that iPhones before iOS 15.4 do not have, so the scene stayed on its first frame; the same method in the chalkboard is replaced too. Checked: a sample with recordings still plays with no error.
- F2: a heat map with one middle colour and all-equal values lost its colour bar (a NaN percent); now the middle colour sits at 50%.

Deferred: F3, F4, F5, F6, F7 (highlight or note events with no targets, stray asterisks in kinetic text).

Tests: 40 failed, the same set as round 26.
