#!/bin/bash
# Uploads an accepted song's short video to Media Vibe Studios, planned for the next free day that keeps a week to every other song short, with its
# tall cover and in its two playlists, "Music shorts" and the one of its music type; then stores both raw 1080p videos on the home share server. The long one goes up in 8K: upload_long_song_8k.sh.
# Usage: bash upload_loved_song.sh <song> <effect> "<song title>" short "<tags, comma>"
#   the video is called "<song title> - PJ ABSI" on YouTube, with no words that explain it: give the song's own title alone.
#   Start several at once if you like: each waits until the one before it has ended.
# It needs the watermarked copies on the PC (watermark_loved_song_pc.cmd), and in youtube/ the texts <song>-<effect>.txt and -short.txt, read by you
# before, with <song>-<effect>-thumbnail.jpg and -tall-cover.png. The watermarked copies leave the Mac afterwards; the PC keeps them.
# It ends with UPLOADS ENDED, or with STOPPED and the reason. TikTok is posted apart, since it plans at most 30 days ahead.
set -u
export PATH="/opt/homebrew/bin:$PATH"
song="$1"
name="$1-$2"
song_title="$3"
which_videos="$4"
export YT_TAGS="$5" YT_STYLE=song YT_CHECKED=yes
lock="${TMPDIR:-/tmp}/upload-loved-song.lock"
folder="$(cd "$(dirname "$0")" && pwd)"
texts="$folder/../../internal/works/song-visualizer/youtube"
videos="$HOME/projects/mvs-sp/temp/films/pc"
[ -d /Volumes/SSD120/d2v ] && videos="/Volumes/SSD120/d2v/song-videos-1080p"      # the Mac's own disk is nearly full
# The home server's drive goes before both. macOS may refuse a program the mounted folder, which only listing it shows
network_videos="/Volumes/drive-1tb/song-videos/1080p"
mkdir -p "$network_videos" 2>/dev/null && ls "$network_videos" >/dev/null 2>&1 && videos="$network_videos"
mkdir -p "$videos"
pc_videos="pc:C:/Users/Khale/song-visualizer/out"
schedule="internal/works/upload-schedule/upload_schedule.py"
cd "$HOME/projects/media-vibe-studio" || exit 1

stop() { echo "STOPPED: $1"; exit 1; }

# Uploads one video and leaves its id in `video_id`: upload <file> <title> <text file> private <time>
upload() {
  local answer
  answer="$(.venv/bin/python scripts/youtube_upload.py upload "$@" 2>&1)"
  video_id="$(printf '%s\n' "$answer" | grep -oE '(watch\?v=|youtu\.be/|shorts/)[A-Za-z0-9_-]{11}' | tail -1 | tail -c 12)"
  [ -n "$video_id" ] || { printf '%s\n' "$answer" | tail -15; stop "no video id for $1"; }
}

# 1. Everything it needs is there before anything goes out
title="$(bash "$folder/build_song_video_title.sh" "$song" "$song_title")" || stop "$title"
[ "$which_videos" = short ] || stop "say short, not \"$which_videos\": the long video goes up in 8K with upload_long_song_8k.sh"
for file in "$name.txt" "$name-short.txt" "$name-thumbnail.jpg" "$name-tall-cover.png"; do
  [ -s "$texts/$file" ] || stop "youtube/$file is missing"
done
grep -qF "\"$song_title\":" internal/works/song-library/song-types.json || stop "$song_title has no music type: add its line to internal/works/song-library/song-types.json"
# Only one upload runs at a time, or two short videos could take the same free day. The folder names the upload that runs by its process number;
# one left by an upload that died is taken over.
until mkdir "$lock" 2>/dev/null; do
  running="$(cat "$lock/pid" 2>/dev/null)"
  if [ -n "$running" ] && ! kill -0 "$running" 2>/dev/null; then echo "$$" > "$lock/pid"; break; fi
  [ "$SECONDS" -gt 14400 ] && stop "the upload before it did not end within 4 hours"
  sleep 5
done
echo "$$" > "$lock/pid"
trap 'rm -f "$lock/pid"; rmdir "$lock"' EXIT
bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
# A half-copied video is named .part, so no later run takes it for a whole one.
for file in "$name.mp4" "$name-tall.mp4"; do
  [ -s "$videos/$file" ] && continue
  { scp -q "$pc_videos/$file" "$videos/$file.part" && mv "$videos/$file.part" "$videos/$file"; } || stop "$file was not copied"
done
scp -q "$pc_videos/$name-tall-mvs.mp4" "$videos/" || stop "$name-tall-mvs.mp4 was not copied"

# 2. The short video, on the next free song day
days="$(.venv/bin/python "$schedule" free-day --kind short --song --plan media-vibe-studios:0,tiktok:0)"
printf '%s\n' "$days"
public_at="$(printf '%s\n' "$days" | grep '^media-vibe-studios' | grep -oE '20[0-9-]+T[0-9:]+Z')"
[ -n "$public_at" ] || stop "no free day for the short video"
upload "$videos/$name-tall-mvs.mp4" "$title" "$texts/$name-short.txt" private "$public_at"
echo "SHORT https://www.youtube.com/watch?v=$video_id at $public_at $title"
.venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$texts/$name-tall-cover.png"
.venv/bin/python internal/works/song-library/song_playlists.py place "$video_id" "$song_title" short

# 3. The raw copies and the calendar
.venv/bin/python internal/works/home-share-copy/store_copy.py "$videos/$name.mp4" "$videos/$name-tall.mp4"
.venv/bin/python "$schedule" refresh
rm "$videos/$name-tall-mvs.mp4" "$videos/$name.mp4" "$videos/$name-tall.mp4"      # the PC keeps every one of them
date
echo "UPLOADS ENDED"
