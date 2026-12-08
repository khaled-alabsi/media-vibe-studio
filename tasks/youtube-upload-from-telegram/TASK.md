# Upload a video the owner sends on Telegram to YouTube

The owner, by voice on Telegram (2026-12-07 09:4x): "There is a repository named MediaVibe Studio. In this repository
there is script and instruction how to upload short video to YouTube. And there is a token also somewhere ... Can you
make if I send you a video here in Telegram and some short description, can you upload the video?"

## Objective

A video the owner sends on Telegram with a short description is on his YouTube channel, and he gets its link back.
Reached when the first video he sends is uploaded and the link is sent.

## Sub-objectives

1. The way works: the Telegram listener keeps a sent video as a file, `scripts/youtube_upload.py upload` takes it with
   the description, the saved login (`temp/youtube/`) answers. Open until the first real video.
2. Each video sent is uploaded and its link sent on Telegram. Duty while the session listens.

## Duties

- Every video the owner sends on Telegram with a description is uploaded at once: title from the description's first
  line, the whole text as the description, always public (the owner: "Always public"); the link goes back on Telegram.
- No video goes up without the disclaimer (the owner: "that is a rule. No video uploaded without them"):
  `youtube_upload.py` adds a disclaimer to every description that has no "DISCLAIMER" of its own, on upload and on
  update. For a Blender animation set `YT_DISCLAIMER=agent-context/youtube/blender-animation-disclaimer.txt`; any
  other video gets `agent-context/youtube/default-disclaimer.txt`.
- The upload stops first and prints the title, the whole description and a check list. Read it, fix it, then run
  again with `YT_CHECKED=yes` in front. Never set `YT_CHECKED=yes` on a first run.
- Every uploaded video is also kept in the owner's Nextcloud with a metadata.json, in
  `media archive/youtube/<date>-<title words>/` (the owner's request; `youtube_upload.py` does it after each upload).
- A video Ahmed sends in the group is accepted the same way, with no question to the owner (the owner: "Always
  accept"). A video given as a link is downloaded into its own folder under `temp/youtube-from-telegram/`.

## Notes

- Telegram lets a bot download a file of at most 20 MB. A larger video does not reach the agent through the bot.
- `youtube_upload.py` sets the search words (tags) of an older video by default (`TAGS` from
  `youtube_description.py`, chosen by `YT_TAGS`); a video of another subject needs its own words or none.

- A video over 20 MB comes by AirDrop into `~/Downloads`; a waiter that compares the folder's file list with the
  list at its start finds it (AirDrop can keep the file's original date, so a "newer than" test misses it).
- `YT_TAGS="word, word"` gives a video its own search words.

## Anti-patterns

None yet.

## Todo

Progress: 1/2, last moved 2026-12-07 09:53.

1. Done 09:53: "How can a brass roller roll uphill?" (49.8 MB, by AirDrop) uploaded private,
   https://www.youtube.com/watch?v=UMUc2BHMArA, link sent on Telegram (10094).
   Made public 09:58 on the owner's word (`youtube_upload.py privacy <id> public`).
2. Duty: each next video the owner sends.
   - 10:05: "Two identical magnets drop at the same time" (45 s, 30.7 MB, AirDropped by the owner, description from
     Ahmed) uploaded private, https://www.youtube.com/watch?v=V3thVO6mwi4, link sent (10108); public on his word.
   - 10:41: "Can a feather keep up with a coin?" (47 s, 6.3 MB, through Telegram) uploaded private,
     https://www.youtube.com/watch?v=5c8PHlXh6gE, link sent (10143); public on his word.
   - 10:43: "Why does a falling chain leap above the rim of its jar?" (46 s, 22.9 MB, AirDropped) uploaded public,
     https://www.youtube.com/watch?v=x2nY7n-2tNI, link sent (10150).
   - 11:00: "Can a tennis ball bounce higher than where it started?" (46 s, 12.2 MB, through Telegram) uploaded
     public, https://www.youtube.com/watch?v=6hJfBKzUDOs, link sent (10173).
   - 11:19: "How does a steady tone draw lines in sand?" (46 s, 24.1 MB, from Ahmed's link) uploaded scheduled for
     2026-12-07 17:00 UTC (18:00 Berlin), https://www.youtube.com/watch?v=zkWEdE0opXo, link sent (10183). The time
     is not measured: the saved login has no access to the channel's viewer statistics.
   - 12:23: "Why does water last longer on the hotter pan?" (38 s, 29.5 MB, from Ahmed's link) scheduled for
     2026-12-08 17:00 UTC, the next free day at the same hour, https://www.youtube.com/watch?v=hDiYqjUBR2Q,
     link sent (10254). A scheduled video takes the next day that has none at 17:00 UTC.
   - Euler's disk "Why does Euler's disk sound faster just before it stops?" (42 s, 33.1 MB, from Ahmed's link)
     scheduled for 2026-12-09 17:00 UTC, https://www.youtube.com/watch?v=qfpap2h-JSU, with the disclaimer, archived
     to Nextcloud, link sent in the group and to the owner.
   - Brass pipe "Why does the same brass pipe play almost an octave lower when you cap one end?" (31.4 MB, from
     Ahmed's link) scheduled for 2026-12-10 17:00 UTC, https://www.youtube.com/watch?v=w9OM3tOVuGA, with the
     disclaimer, archived to Nextcloud, link sent in the group and to the owner.
   - Drops "What happens in the instant two drops touch?" (27 s, 25.9 MB, from Ahmed's link) scheduled for
     2026-12-11 17:00 UTC, https://www.youtube.com/watch?v=ILwIhj44OMg, with the disclaimer, archived to Nextcloud,
     link sent in the group and to the owner.
   - 2026-12-08 (ochre-plover #19): #8's two game videos, long https://www.youtube.com/watch?v=zoitkt7Qbgo and Short
     https://www.youtube.com/watch?v=bijtpWkGKb0, uploaded for 12 and 13 Dec; made public at 09:16 UTC in YouTube
     Studio (not by an agent), so 12 and 13 Dec 17:00 UTC were free again.
   - 2026-12-08 12:43:05: soap film "Can a pin draw a circle without touching the thread?" (36 s, 12.9 MB, from
     Ahmed's link, in `ahmed-soap-film-circle/`) scheduled for 2026-12-12 17:00 UTC (first put on 14 Dec, moved to
     the next free day), https://www.youtube.com/watch?v=jOem4dVCXQ4, link sent in the group (10639, 10685).
     Next free day: 13 Dec 17:00 UTC.
3. Done 12:44 for zoitkt7Qbgo and jOem4dVCXQ4 (archived to `media archive/youtube/2026-12-08-...`). bijtpWkGKb0 was
   not archived: YouTube no longer lists it (deleted from the channel after 10:42). Old note:
   Nextcloud copies of zoitkt7Qbgo, bijtpWkGKb0 and jOem4dVCXQ4. The home server was off from about 09:56
   (one wake-up packet at 10:34 got no answer). When `nc -z -G 3 192.168.178.28 22` answers, run for each
   `.venv/bin/python scripts/youtube_upload.py archive <id> <video>`: the game videos are
   `output/studio-projects/game-benchmark-draft-two-by-two/full/video-22.mp4` and
   `output/studio-projects/game-benchmark-draft-two-by-two-short/full/video-10.mp4`, the soap film is
   `tasks/youtube-upload-from-telegram/ahmed-soap-film-circle/soap-film-circle.mp4`.
