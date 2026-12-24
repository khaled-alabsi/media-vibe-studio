#!/bin/bash
# Waits for each song's watermarked 8K video on the PC, checks it there and fetches the two pictures to look at.
# Usage: bash fetch_8k_check_pictures.sh <song>:<effect>:<second of the full-size picture> [more songs, in drawing order]
set -u
check_folder=~/projects/mvs-sp/temp
rounds_per_song=1680   # 14 hours, one look every 30 seconds

for entry in "$@"; do
  IFS=: read -r song effect second <<< "$entry"

  # 1. Wait for the line the PC writes once the watermark is on the video
  marked=""
  for round in $(seq 1 "$rounds_per_song"); do
    marked=$(ssh -n -o ConnectTimeout=15 pc "if exist C:\\Users\\Khale\\song-visualizer\\queue8k-$song.log findstr /C:\"$song-$effect-8k MARKED\" C:\\Users\\Khale\\song-visualizer\\queue8k-$song.log" 2>/dev/null | tr -d '\r')
    [ "$round" = 1 ] && printf 'waiting for %s, now: [%s]\n' "$song-$effect" "$marked"
    [ -n "$marked" ] && break
    sleep 30
  done
  if [ -z "$marked" ]; then
    echo "NOT READY in 14 hours: $song-$effect"
    continue
  fi
  printf '%s\n' "$marked"

  # 2. Check it on the PC, then fetch the two pictures
  ssh -n pc "C:\\Users\\Khale\\song-visualizer\\check_8k_video_pc.cmd $song-$effect $second" | tr -d '\r'
  scp -q "pc:D:/song-videos-8k/$song-$effect-check.jpg" "pc:D:/song-videos-8k/$song-$effect-frame.jpg" "$check_folder/" \
    && echo "PICTURES HERE $song-$effect"
done
