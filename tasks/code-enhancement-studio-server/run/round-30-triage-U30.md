# Round 30 triage

Fixed:
- F3: a host told to look at a host that is not in the scene threw an error on every frame; now it looks at the camera.
- F4: a function plot zoom with equal or reversed x values broke the whole view with NaN; now it says the first value must be smaller.
- F7: a formula word such as constructor or toString passed as a function and drew a silent NaN curve; now it is an unknown name.
- F9: a missing pen font file drew an empty chalkboard with no error; now it says the font did not load.

Deferred: F1 (import maps need iOS 16.4: the hosts and 3D scenes stay blank on older iPhones; the three-js addons import "three" by name themselves, so a relative path alone does not fix it), F2 (colour mix on iOS before 16.2), F5, F6, F8.

Tests: 40 failed, the same set as round 29.
