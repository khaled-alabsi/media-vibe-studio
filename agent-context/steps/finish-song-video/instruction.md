# Finish the long video and the Short

1. Do what your style names for this step before the drawing, then bring the video's scene to the PC, one at a time:

   ```bash
   bash scripts/song-videos/bring_effect_to_pc.sh <effect>
   ```

2. Write `<song>:<effect>:wide:3060` and `<song>:<effect>:tall:3060` into `internal/works/song-visualizer/videos-to-draw.txt`, copy that
   file to `C:/Users/Khale/song-visualizer/` on the PC, and wait in the background:

   ```bash
   bash scripts/song-videos/wait_for_drawn_videos.sh 4 <song>-<effect> <song>-<effect>-tall
   ```

3. Check both videos as you checked the draft. The Short is a video of its own: look for heads and hands at its edges.
4. Save the thumbnail (1280 x 720) and the Short's cover (1080 x 1920) from the strongest frame, into
   `internal/works/song-visualizer/youtube/` as `<song>-<effect>-thumbnail.jpg` and `<song>-<effect>-tall-cover.png`.
5. Write the three upload texts into the same folder: `<song>-<effect>.txt`, `-short.txt` and `-tiktok.txt`. Compare every sentence and
   chapter with the finished video. Each chapter lasts at least 10 seconds, and the credits name every model that made a part.
6. Add `<song> <effect>` to `accepted-songs-8k.txt` in `internal/works/song-visualizer/`, and look at the frame that shows the artist's
   name. A video that shows it goes up with no watermark. Only when `.venv/bin/python scripts/song-videos/song_watermark.py needed <effect>`
   answers `yes`, add the same line to `songs-to-watermark.txt` there, copy that file to the PC beside the list of step 2, and start the
   watermarks: `ssh pc "schtasks /run /tn watermark-row"`.
7. Upload both:

   ```bash
   .venv/bin/python scripts/song-videos/upload_songs_to_studio.py upload --songs <song>
   ```

8. Write the design down in `design-playbook/`: how it was made, the faults it had, and what mended them.

**The video is done when** the long video and the Short are up with their day and thumbnail, and the design is in the playbook.
