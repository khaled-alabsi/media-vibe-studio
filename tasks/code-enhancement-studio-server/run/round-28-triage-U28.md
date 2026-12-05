# Round 28 triage

Fixed:
- F1: dragging a node in a tree on an iPhone before iOS 15.4 threw an error and the drop did nothing (the same fault as the mind map); now the copy uses a form every browser reads.
- F2: the hosts scene, the 3D scene, the host characters and two Studio lists used "find the last matching one" methods that iPhones before iOS 15.4 do not have, so those scenes stayed on their first frame; now a plain loop does the same job. Checked: a sample still plays with no error.

Deferred: F3 (a hologram move or off with no open hologram), F4 (unknown studio look names), F5 (colour mix backgrounds on iOS before 16.2).

Tests: 40 failed, the same set as round 27.
