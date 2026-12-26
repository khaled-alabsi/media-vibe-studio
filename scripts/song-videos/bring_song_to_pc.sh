#!/bin/bash
# Measures a song of the library on the Mac (a light job of a few seconds) and brings its numbers and its sound file to the PC, for the stills and for the video.
# Usage: bash bring_song_to_pc.sh <song folder in internal/works/song-library>
set -u
song=$1
studio=~/projects/media-vibe-studio
sound="$studio/internal/works/song-library/$song/$song.flac"
numbers="temp/loved/$song.json"
[ -f "$sound" ] || { echo "STOPPED: there is no $sound"; exit 1; }
cd ~/projects/mvs-sp || exit 1

# The score the music model wrote names the tempo ("Q:1/4=176"); a fast song is easily heard a third too slow
score="${sound%.flac}.abc"
tempo=""
[ -f "$score" ] && tempo=$(sed -n 's/^Q:.*=\([0-9][0-9]*\).*/\1/p' "$score" | head -1)
nice -n 15 "$studio/.venv/bin/python" song_visualizer/analyze_song.py "$sound" "$numbers" ${tempo:+--tempo "$tempo"} | grep -v "^{" || exit 1
[ -s "$numbers" ] || { echo "STOPPED: $song was not measured"; exit 1; }
scp -q "$numbers" pc:C:/Users/Khale/song-visualizer/input/ && scp -q "$numbers" pc:C:/Users/Khale/song-studies/temp/loved/ \
  && scp -q "$sound" pc:C:/Users/Khale/song-visualizer/ || { echo "STOPPED: $song was not copied"; exit 1; }
# About 21 MB a song, and only the PC reads it from now on
rm "$numbers"
echo "SONG ON THE PC: $song"
