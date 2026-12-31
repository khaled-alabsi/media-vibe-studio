#!/bin/bash
# Uploads an accepted song's short video to Media Vibe Studios, planned for the next day that has no song yet, with its
# tall cover and in its two playlists, "Music shorts" and the one of its music type; then stores the raw video on the video drive. The long one goes up with upload_long_song.sh.
# Usage: bash upload_loved_song.sh <song> <effect> "<song title>" short "<tags, comma>"
#   the video is called "<song title> - PJ ABSI" on YouTube, with no words that explain it: give the song's own title alone.
#   Start several at once if you like: each waits until the one before it has ended.
# A video whose picture shows PJ ABSI goes up as it is, with no watermark (song_watermark.py says which). Only for a video that shows the name nowhere, a
# copy with the text MVS is made on the PC right before the upload when it is not there yet, and deleted there once the video is up.
# RAW_COPY=later leaves the raw copy out: upload_songs_to_studio.py stores those after its uploads.
# PUBLIC_AT=now makes the video public at once, PUBLIC_AT=2026-12-28T15:00:00Z at that time; without it the video takes the next free day.
# It needs in youtube/ the texts <song>-<effect>.txt and -short.txt, read by you
# before, with <song>-<effect>-thumbnail.jpg and -tall-cover.png. The PC keeps every video.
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
videos="C:/Users/Khale/song-visualizer/out"      # on the PC: read over SSH while they go up, nothing is saved on this machine
schedule="internal/works/upload-schedule/upload_schedule.py"
cd "$HOME/projects/media-vibe-studio" || exit 1
. "$folder/use_pc_videos.sh"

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
search_tags="$(.venv/bin/python internal/works/song-library/style_search_words.py tags "$song_title")" || stop "the search words of $song_title were not read"
YT_TAGS="$YT_TAGS$search_tags"
[ "$which_videos" = short ] || stop "say short, not \"$which_videos\": the long video goes up with upload_long_song.sh"
for file in "$name.txt" "$name-short.txt" "$name-thumbnail.jpg" "$name-tall-cover.png"; do
  [ -s "$texts/$file" ] || stop "youtube/$file is missing"
done
grep -qF "\"$song_title\":" internal/works/song-library/song-types.json || stop "$song_title has no music type: add its line to internal/works/song-library/song-types.json"
watermark="$(.venv/bin/python scripts/song-videos/song_watermark.py needed "$2")" || stop "it is not clear whether $2 needs a watermark"
echo "WATERMARK: $watermark"
# Only one upload runs at a time, or two short videos could take the same free day. The folder names the upload that runs by its process number;
# one left by an upload that died is taken over.
until mkdir "$lock" 2>/dev/null; do
  running="$(cat "$lock/pid" 2>/dev/null)"
  if [ -n "$running" ] && ! kill -0 "$running" 2>/dev/null; then echo "$$" > "$lock/pid"; break; fi
  [ "$SECONDS" -gt 14400 ] && stop "the upload before it did not end within 4 hours"
  sleep 5
done
echo "$$" > "$lock/pid"
text_folder="$(mktemp -d "${TMPDIR:-/tmp}/song-text.XXXXXX")" || { rm -f "$lock/pid"; rmdir "$lock"; stop "no folder for the text"; }
text_file="$text_folder/$name-short.txt"      # youtube_upload.py opens only a name that ends in .txt, and takes any other as the description itself
trap 'rm -f "$lock/pid" "$text_file"; rmdir "$lock" "$text_folder"' EXIT
.venv/bin/python scripts/song-videos/song_watermark.py text "$2" "$texts/$name-short.txt" | .venv/bin/python internal/works/song-library/style_search_words.py text "$song_title" > "$text_file" || stop "the text of $name was not read"
bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
prepare_pc_reader || stop "the PC does not answer"
is_on_pc "$videos/$name-tall.mp4" || stop "$name-tall.mp4 is not on the PC"
tall_video="D:\\song-visualizer-out\\$name-tall"      # the folder `out` leads there
upload_video="$videos/$name-tall.mp4"
[ "$watermark" = no ] || upload_video="$videos/$name-tall-mvs.mp4"
if ! is_on_pc "$upload_video"; then
  scp -q -o BatchMode=yes -o ConnectTimeout=15 "$folder/mark_long_video_pc.cmd" "pc:C:/Users/Khale/song-visualizer/" || stop "the marking script did not reach the PC"
  marking="$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "C:\\Users\\Khale\\song-visualizer\\mark_long_video_pc.cmd $tall_video" 2>&1 | tr -d '\r')"
  printf '%s\n' "$marking" | grep -qxF "MARKED $tall_video" || { printf '%s\n' "$marking" | tail -5; stop "the PC did not mark $name-tall"; }
fi

# 2. The short video, at the time it was given, else on the next free song day
public_at="${PUBLIC_AT:-}"
if [ -z "$public_at" ]; then
  days="$(.venv/bin/python "$schedule" free-day --kind short --song --plan media-vibe-studios:0)"
  printf '%s\n' "$days"
  public_at="$(printf '%s\n' "$days" | grep '^media-vibe-studios' | grep -oE '20[0-9-]+T[0-9:]+Z')"
  [ -n "$public_at" ] || stop "no free day for the short video"
fi
if [ "$public_at" = now ]; then when=(public); else when=(private "$public_at"); fi
upload "pc:$upload_video" "$title" "$text_file" "${when[@]}"
echo "SHORT https://www.youtube.com/watch?v=$video_id at $public_at $title"
[ "$watermark" = no ] || ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "del $tall_video-mvs.mp4 & if exist $tall_video-mvs.txt del $tall_video-mvs.txt" || echo "WARNING: $name-tall-mvs.mp4 is still on the PC"
.venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$texts/$name-tall-cover.png"
.venv/bin/python internal/works/song-library/song_playlists.py place "$video_id" "$song_title" short

# 3. The raw copy and the calendar
[ "${RAW_COPY:-now}" = later ] || .venv/bin/python internal/works/home-share-copy/store_copy.py "pc:$videos/$name-tall.mp4"
.venv/bin/python "$schedule" refresh
date
echo "UPLOADS ENDED"
