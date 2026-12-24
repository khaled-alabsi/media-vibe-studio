#!/bin/bash
# Prints the YouTube title of a song's video, long or short: "<song title> - PJ ABSI", with no words that explain the video.
# Usage: bash build_song_video_title.sh <song> "<song title>"      (dead-or-free "Dead or Free" prints: Dead or Free - PJ ABSI)
# It refuses, with the reason and exit status 1, a title that holds any word the song's folder name does not have.
set -u
song="$1"
song_title="$2"
title_as_folder_name="$(printf '%s' "$song_title" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//')"

if [ -z "$song_title" ] || [ "$title_as_folder_name" != "$song" ]; then
  echo "\"$song_title\" is not the title of the song $song alone: give the song's title, with no artist and no text about the video"
  exit 1
fi
echo "$song_title - PJ ABSI"
