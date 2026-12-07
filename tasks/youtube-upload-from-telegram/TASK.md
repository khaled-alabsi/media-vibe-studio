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
  line, the whole text as the description, private unless he says public or unlisted; the link goes back on Telegram.

## Notes

- Telegram lets a bot download a file of at most 20 MB. A larger video does not reach the agent through the bot.
- `youtube_upload.py` sets the search words (tags) of an older video by default (`TAGS` from
  `youtube_description.py`, chosen by `YT_TAGS`); a video of another subject needs its own words or none.

## Anti-patterns

None yet.

## Todo

Progress: 0/2, last moved 2026-12-07 09:47.

1. Waiting since 09:47 for the first video from the owner.
