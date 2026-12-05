# Round 20 triage

Fixed:
- F1: a model server request with a negative or non-number Content-Length hung a handler or dropped the connection; now it gets a 400 answer.
- F3: two quick fetches of one video clip made the second crash with a 500; now the second gets a 404 saying it was already fetched.
- F4: a run killed while writing its session file lost the last good copy; now the file is written beside itself and then replaced.
- F6: a run killed in the middle of a performance line fused the next row into it and could break reading; now the next row starts on its own line and unreadable bytes are replaced.
- F9: a speech server log that cannot be written left the start waiting 300 seconds; now the start is settled at once.

Deferred: F2 (jobs never fetched keep their folders), F5 (a half-answered parallel tool call on resume), F7, F8 (the word eof matches inside other words), F10, F11, F12.

Tests: 40 failed, the same set as round 19.
