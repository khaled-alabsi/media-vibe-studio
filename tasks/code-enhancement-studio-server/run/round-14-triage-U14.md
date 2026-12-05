# Round 14 triage (13:23)

Fixed:
- F4: the setup wizard looped for ever when the chosen folder was on a drive that is not there; now it says no part of the folder exists.
- F6: a picture part with no download list crashed with a bare missing-key error; now it gives the part's own message.
- F3: exporting the schemas overwrote some files before a failing schema was found; now every schema is rendered first, then written.

Deferred: F1 (line endings of generated files on Windows, a project-wide choice), F2 (catalogue files written one by one), F5 (field with no title).

Tests: wizard test file 66 passed.
