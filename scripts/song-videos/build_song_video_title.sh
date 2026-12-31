#!/bin/bash
# Prints the YouTube title of a song's video, long or short: "<song title> - PJ ABSI", with no words that explain the video.
# Usage: bash build_song_video_title.sh <song> "<song title>"      (dead-or-free "Dead or Free" prints: Dead or Free - PJ ABSI)
# Only a style whose songs people search for by their use gets search words behind it: "Rain Remembers Me - PJ ABSI | Working Music, ..."
# (style_search_words.py, from style-playlists.json).
# It refuses, with the reason and exit status 1, a title that holds any word the song's folder name does not have. The folder name may say
# more than the title in one way only: the version of a song made again (gasoline-summer-woman "Gasoline Summer").
set -u
song="$1"
song_title="$2"
title_as_folder_name="$(printf '%s' "$song_title" | sed 's/Ä/ae/g; s/ä/ae/g; s/Ö/oe/g; s/ö/oe/g; s/Ü/ue/g; s/ü/ue/g; s/ß/ss/g' | sed "s/['.]//g" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-//; s/-$//')"
song_without_version="$(printf '%s' "$song" | sed -E 's/-(techno|woman|rock|few-words|short-intro)$//')"
[ "$song" = "heartbeat-few-words" ] && song_without_version="heartbeat-one-eighty"   # its files hold only a part of the title, as SHORT_FILE_NAME_DICT of count_waiting_videos.py says

if [ -z "$song_title" ] || { [ "$title_as_folder_name" != "$song" ] && [ "$title_as_folder_name" != "$song_without_version" ]; }; then
  echo "\"$song_title\" is not the title of the song $song alone: give the song's title, with no artist and no text about the video"
  exit 1
fi
program="$(cd "$(dirname "$0")/../.." && pwd)"
search_words="$program/internal/works/song-library/style_search_words.py"
[ -f "$search_words" ] || { echo "$song_title - PJ ABSI"; exit 0; }
"$program/.venv/bin/python" "$search_words" title "$song_title - PJ ABSI" "$song_title"
