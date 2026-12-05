# Round 24 triage

Fixed:
- F1: one music file that was missing or damaged stopped the tempo tagging and lost the tags of every track before it; now only that track is left untagged.
- F2: the sound index was overwritten in place, so a crash could leave a cut file that breaks every video's music lookup; now it is written beside itself and then replaced.
- F4: the frame audit crashed when a scene video was shorter than the second it probed; now it says the video is shorter.
- F7: the voice pace measurement stopped on a division by zero when a stand-in line had no speech; now it prints "nan".

Deferred: F3 (music loop scripts overwrite a good track on a failed encode), F5 (scene folders paired by sort order), F6 (npx missing in the setup script).

Tests: 40 failed, the same set as round 23.
