#!/bin/bash
# Waits for many videos the PC draws with one login a minute for all of them, fetches the sheets of those that are ready, and
# ends, naming the videos still to come. One fetcher per video logged in twice a minute each: with 30 videos in the row the
# PC's SSH server took it for an attack and refused the whole Mac ("Not allowed at this time").
# Usage: bash wait_for_drawn_videos.sh <hours to wait> <video> [<video> ...]
set -u
hours=$1
shift
waiting=("$@")
pc_dir='C:\Users\Khale\song-visualizer'

end=$(( $(date +%s) + hours * 3600 ))
while [ "$(date +%s)" -lt "$end" ]; do
  logs=$(ssh -n -o ConnectTimeout=30 -o BatchMode=yes pc "cd $pc_dir & findstr /C:\" DONE\" /C:\" FAILED\" queue-*.log" 2>/dev/null | tr -d '\r')
  ready=()
  rest=()
  for video in "${waiting[@]}"; do
    if printf '%s\n' "$logs" | grep -qE "^queue-$video\.log:.*(^|[^a-z0-9-])$video (DONE|FAILED)"; then ready+=("$video"); else rest+=("$video"); fi
  done
  if [ "${#ready[@]}" -gt 0 ]; then
    for video in "${ready[@]}"; do bash "$(dirname "$0")/fetch_drawn_video_sheet.sh" "$video" "$video" 1; done
    echo "STILL TO COME: ${rest[*]:-none}"
    exit 0
  fi
  sleep 60
done
echo "NOTHING NEW IN $hours HOURS, STILL TO COME: ${waiting[*]}"
exit 1
