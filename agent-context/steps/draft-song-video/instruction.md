# Draw the draft

1. Add the video to the song visualizer, when it is not there yet: its import and its name in `BUILDERS` of `visualizer_page.html`, and its
   line in `EFFECT_LIST` of `src/services/song_visualizer_service.py`.
2. Draw the whole video small. The other drawings on that card wait until it is done:

   ```bash
   bash scripts/song-videos/draw_draft_on_pc.sh <effect> <song> 3060
   ```

3. Look at the two sheets with one picture for each second, then do the checks your style names for this step.
4. Look for what a stranger could read into it: a religious or political sign, a letter nobody meant, a part of a body, a rat.
5. Compare the picture with the song: the hits land on the beat, and a drop changes the picture on its first beat. Lay the second of each part's
   change beside the seconds of the sung lines (`find_sung_lines.py`, "Measure the song"): send the draft back when one lies more than a second off.
6. Mend what you found and draw the draft again. Then send it, with its music, to the user.

**Go on when** the user accepts the draft. Write each remark into the style as a rule for every later video. Unless the remark asks for a
change of this video, leave it as it is.
