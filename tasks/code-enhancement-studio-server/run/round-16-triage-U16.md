# Round 16 triage

Fixed:
- F1: a round node with a long wrapped label crashed the diagram build (square root of a negative number); now it keeps the smallest label room.
- F2: a dot on a curve over an x range with no sampled point crashed with a bare index error; now it names the function and the range.
- F3: a bar chart where every bar is 0 crashed with a division by zero; now every bar gets the minimum height.
- F7: choosing the Power or Index piece in the formula box put the cursor after the piece instead of on the letter to replace; now it selects the letter.

Deferred: F4 and F5 (no free area left beside the presenter, empty list), F6 (two edges between the same two nodes share one id), F8 (the fit does not wait for a seek). Also unread: the small files of studio/web/src listed in the critique.

Tests: 31 failed, 27 in the baseline. Four new failures come from other work pulled in, not from these edits: three prompts at about 48,100 tokens against the 48,000 ceiling, and one banned word in the sound effect service.
