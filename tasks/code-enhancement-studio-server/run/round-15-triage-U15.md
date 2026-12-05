# Round 15 triage

Fixed (all in the plot expression check):
- F1: a plot such as sqrt(x) over negative x, a constant like 2j, or sin(1, 2) crashed the scene build; now each is a plot finding the model can fix.
- F2: a bare `sin` or `2*cos` passed the check and was then reported as a wrong name; now it is refused as an expression.
- F3: an x_range or y_range with other than two numbers crashed; now it says each must hold [min, max].

Deferred: F4 (numpy file functions pass the custom code check, needs an owner choice of ban list), F5 (a participant named Box or Group is dropped from a sequence diagram), F6 (plain-string parts in a message log).

Tests: 27 failed, none outside the baseline list.
