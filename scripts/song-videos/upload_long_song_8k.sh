#!/bin/bash
# Uploads a song's long video that the PC drew in 8K to Media Vibe Studios, planned for the next day that has no song yet,
# with its thumbnail and in its two playlists, "Music videos" and the one of its music type; then stores the raw 8K video on
# the home share server. Both videos are read from the PC over SSH while they go up: nothing is saved on this machine, and the PC keeps them.
# Check the video on the PC first, and look at its pictures: fetch_8k_check_pictures.sh.
# Usage: bash upload_long_song_8k.sh upload <song> <effect> "<song title>" "<tags, comma>"
#   the video is called "<song title> - PJ ABSI (8K)" on YouTube and gets the tag 8K, with no words that explain it: give the song's own title alone.
# It needs <song>-<effect>-8k.mp4 on the PC (render_8k_queue_pc.cmd), and in youtube/ <song>-<effect>.txt and -thumbnail.jpg.
# The copy with the text MVS is made on the PC right before the upload and deleted there once the video is up: about 3 GB, made from the plain video in 5 to 10 minutes.
# It ends with UPLOAD ENDED, or STOPPED and the reason.
set -u
export PATH="/opt/homebrew/bin:$PATH"

stop() { echo "STOPPED: $1"; exit 1; }

[ "$#" -eq 5 ] && [ "$1" = upload ] || stop "say: upload <song> <effect> \"<song title>\" \"<tags, comma>\""
song="$2"
name="$2-$3"
song_title="$4"
export YT_TAGS="$5, 8K" YT_STYLE=song YT_CHECKED=yes
folder="$(cd "$(dirname "$0")" && pwd)"
texts="$folder/../../internal/works/song-visualizer/youtube"
marked_video="D:/song-videos-8k/$name-8k-mvs.mp4"
raw_video="D:/song-videos-8k/$name-8k.mp4"
cd "$HOME/projects/media-vibe-studio" || exit 1
. "$folder/use_pc_videos.sh"

# 1. Everything it needs is there before anything goes out
title="$(bash "$folder/build_song_video_title.sh" "$song" "$song_title")" || stop "$title"
title="$title (8K)"      # people search for 8K videos, and youtube_upload.py refuses an 8K video that does not say it
for file in "$texts/$name.txt" "$texts/$name-thumbnail.jpg"; do [ -s "$file" ] || stop "$file is missing"; done
grep -qF "\"$song_title\":" internal/works/song-library/song-types.json || stop "$song_title has no music type: add its line to internal/works/song-library/song-types.json"
prepare_pc_reader || stop "the PC does not answer"
is_on_pc "$raw_video" || stop "$raw_video is not on the PC"
bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
scp -q -o BatchMode=yes -o ConnectTimeout=15 "$folder/mark_8k_video_pc.cmd" "pc:C:/Users/Khale/song-visualizer/" || stop "the marking script did not reach the PC"
marking="$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "C:\\Users\\Khale\\song-visualizer\\mark_8k_video_pc.cmd $name" 2>&1 | tr -d '\r')"
printf '%s\n' "$marking" | grep -qx "MARKED $name" || { printf '%s\n' "$marking" | tail -5; stop "the PC did not mark $name"; }
is_on_pc "$marked_video" || stop "$marked_video is not on the PC"

# 2. The video, on the next free day for a long song video
days="$(.venv/bin/python internal/works/upload-schedule/upload_schedule.py free-day --kind long --song --plan media-vibe-studios:0)"
printf '%s\n' "$days"
public_at="$(printf '%s\n' "$days" | grep '^media-vibe-studios' | grep -oE '20[0-9-]+T[0-9:]+Z')"
[ -n "$public_at" ] || stop "no free day for the long video"
answer="$(.venv/bin/python scripts/youtube_upload.py upload "pc:$marked_video" "$title" "$texts/$name.txt" private "$public_at" 2>&1)"
video_id="$(printf '%s\n' "$answer" | grep -oE '(watch\?v=|youtu\.be/|shorts/)[A-Za-z0-9_-]{11}' | tail -1 | tail -c 12)"
[ -n "$video_id" ] || { printf '%s\n' "$answer" | tail -15; stop "no video id for $name"; }
echo "LONG https://www.youtube.com/watch?v=$video_id at $public_at $title"
marked_on_pc="D:\\song-videos-8k\\$name-8k-mvs"
ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "del $marked_on_pc.mp4 $marked_on_pc.txt" || echo "WARNING: $marked_on_pc.mp4 is still on the PC"
.venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$texts/$name-thumbnail.jpg"
.venv/bin/python internal/works/song-library/song_playlists.py place "$video_id" "$song_title" long

# 3. The raw copy and the calendar
.venv/bin/python internal/works/home-share-copy/store_copy.py "pc:$raw_video"
.venv/bin/python internal/works/upload-schedule/upload_schedule.py refresh
date
echo "UPLOAD ENDED"
