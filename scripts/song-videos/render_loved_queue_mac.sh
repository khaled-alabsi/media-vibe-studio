#!/bin/bash
# Draws loved songs' videos on the Mac one after the other: render_loved_queue_mac.sh <song>:<effect>:<wide|tall> ...
# The songs' analyses are temp/loved/<song>.json in mvs-sp, the videos go to temp/films/<song>-<effect>[-tall].mp4 there.
# Reserve the Mac's graphics chip in ~/.agents/resources.md first. A video that exists and has its .json record is skipped.
set -u
PATH=/opt/homebrew/bin:$PATH
LEAST_FREE_MB=3000
SONG_LIBRARY="$HOME/projects/media-vibe-studio/internal/works/song-library"
cd "$HOME/projects/mvs-sp" || exit 1
mkdir -p temp/films

for item in "$@"; do
  IFS=: read -r song effect shape <<< "$item"
  name="$song-$effect"
  size=1920x1080
  if [ "$shape" = tall ]; then name="$name-tall"; size=1080x1920; fi
  if [ -f "temp/films/$name.json" ]; then echo "$name SKIPPED, it is made"; continue; fi
  free_mb=$(df -m /System/Volumes/Data | tail -1 | awk '{print $4}')
  if [ "$free_mb" -lt "$LEAST_FREE_MB" ]; then echo "STOPPED before $name: only $free_mb MB free"; exit 1; fi

  # the page imports every effect, so one that a helper is just writing can stop its start: try again a little later
  for try in 1 2 3 4 5; do
    echo "$(date +%H:%M:%S) $name starts, try $try"
    if node song_visualizer/render_visualizer.mjs --song "$SONG_LIBRARY/$song/$song.flac" --features "temp/loved/$song.json" \
        --scenes "$effect" --seed 1 --smear 4 --size "$size" --output "temp/films/$name.mp4"; then break; fi
    sleep 45
  done
  if [ -f "temp/films/$name.json" ]; then echo "$(date +%H:%M:%S) $name DONE"; else echo "$(date +%H:%M:%S) $name FAILED"; fi
done
echo "ALL DONE"
