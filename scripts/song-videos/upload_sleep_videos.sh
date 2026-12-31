#!/bin/bash
# Uploads several sleep videos to one channel, one after the other: each takes the next day of that channel with no sleep video (upload_long_song.sh).
# Usage: bash upload_sleep_videos.sh media-vibe-studios|pj-absi "<tags, comma>" <pid of an upload to wait for, or 0> "<name>|<Piece's title>" ["<name>|<Piece's title>" ...]
# It ends with ALL UPLOADED, or with STOPPED and the video it stopped at: YouTube then takes no more, and the ones after it would fail too.
set -u
[ "$#" -ge 4 ] || { echo "STOPPED: say the channel, the tags, the pid to wait for, and one video or more"; exit 1; }
export CHANNEL="$1" RAW_COPY=later
tags="$2"
before="$3"
shift 3
folder="$(cd "$(dirname "$0")" && pwd)"
echo "waits for the upload $before"
while [ "$before" != 0 ] && kill -0 "$before" 2>/dev/null; do sleep 5; done
for video in "$@"; do
  bash "$folder/upload_long_song.sh" upload "${video%%|*}" sleeploop "${video#*|}" "$tags" || { echo "STOPPED at ${video%%|*} on $CHANNEL"; exit 1; }
done
echo "ALL UPLOADED to $CHANNEL"
