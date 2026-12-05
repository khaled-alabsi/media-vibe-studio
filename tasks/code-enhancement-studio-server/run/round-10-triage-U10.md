# Round 10 triage, U10 (run state, assembly, render, sound effects)
- F2 fixed: a render that timed out writes its output as readable text into render.log.
- F5 fixed: a failed ffmpeg run no longer leaves a half video at the final name or the 240 MB caption overlay (the video is written to a .part file and moved on success).
- F1, F3, F4 and the rest deferred (Windows process handling and the live layout need real-machine checks). Renames: none.
