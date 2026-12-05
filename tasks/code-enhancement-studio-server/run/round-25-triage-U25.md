# Round 25 triage

Fixed:
- F1: a board path with one stop drew nothing (a division by zero gave NaN positions); now the single stop stands in the middle.
- F2: the fourth piece of a board path without a colour had no background and white text on a light page; now the colours repeat.
- F4: a pie chart whose slices were all 0 showed "NaN%"; now every share is 0.
- F5: a funnel whose first level was 0 was not drawn; now it divides by 1.
- F6: a gauge with equal minimum and maximum, or an unknown sweep name, drew nothing; now it draws with a safe span and the default sweep.
- F7: the slash-fraction rule (1/2 drawn as a fraction) used a regular expression form that iPhones before iOS 16.4 cannot read, which would blank the whole chalkboard scene and the Studio formula preview; now both use a form every browser reads. Checked on 10 sample texts: the same output as before.

Deferred: F3, F8 (findLast and at on iOS before 15.4), F9, F10.

Tests: 40 failed, the same set as round 24.
