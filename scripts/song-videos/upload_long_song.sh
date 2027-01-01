#!/bin/bash
# Uploads a song's finished long video to Media Vibe Studios, planned for the next day that has no song yet, with its thumbnail
# and in its two playlists, "Music videos" and the one of its music type; then stores the raw video on the video drive.
# It takes the 8K file when the PC has a finished one, and the full HD file otherwise: new videos are drawn in full HD only.
# Both videos are read from the PC over SSH while they go up: nothing is saved on this machine, and the PC keeps the raw one.
# Look at the video's pictures before you run this. For an 8K file: fetch_8k_check_pictures.sh.
# Usage: bash upload_long_song.sh upload <song> <effect> "<song title>" "<tags, comma>"
#   the video is called "<song title> - PJ ABSI" on YouTube, with no words that explain it: give the song's own title alone.
#   An 8K file gets "(8K)" behind the title and the tag 8K by itself.
# It needs in youtube/ <song>-<effect>.txt and -thumbnail.jpg, and for a full HD file the line "<song> <effect>" in accepted-songs-8k.txt, the list of finished songs.
# A video whose picture shows PJ ABSI goes up as it is, with no watermark (song_watermark.py says which). Only for a video that shows the name nowhere, a
# copy with the text MVS is made on the PC right before the upload and deleted there once the video is up (8K: about 3 GB, 5 to 10 minutes).
#   `mark` in place of `upload` only makes that copy, so that the next video of a row is ready when its turn comes; it ends with MARKED.
# A sleep video of hours has the effect `sleeploop`: it lies on the PC where find_sleep_video looks (use_pc_videos.sh), holds the letters MVS already, and needs the line
# "<song> sleeploop" in accepted-sleep-videos.txt, the list of those that may go up. Only its raw copy goes to the video drive, since both files are the same.
# It takes the next day with no sleep video, whatever else goes public that day. CHANNEL=pj-absi uploads it to the music channel PJ ABSI in place of Media Vibe
# Studios: sleep videos alone go there by this script, fill_music_channel.py uploads the songs. That channel gets its own version, a little slower and in
# other colours, which make_music_channel_version.sh makes: D:\sleep-videos\<song>-pj-absi.mp4, with its thumbnail and text to match.
# RAW_COPY=later leaves the raw copy out, which takes longer than the upload: upload_songs_to_studio.py stores those after its uploads.
# PUBLIC_AT=now makes the video public at once, PUBLIC_AT=2026-12-28T15:00:00Z at that time; without it the video takes the next free day.
# It ends with UPLOAD ENDED, or STOPPED and the reason.
set -u
export PATH="/opt/homebrew/bin:$PATH"

stop() { echo "STOPPED: $1"; exit 1; }

[ "$#" -eq 5 ] && { [ "$1" = upload ] || [ "$1" = mark ]; } || stop "say: upload <song> <effect> \"<song title>\" \"<tags, comma>\""
song="$2"
name="$2-$3"
song_title="$4"
export YT_TAGS="$5" YT_STYLE=song YT_CHECKED=yes
channel="${CHANNEL:-media-vibe-studios}"
place=(--song)
[ "$3" = sleeploop ] && place=(--sleep)
case "$channel" in
  media-vibe-studios) ;;
  pj-absi) [ "$3" = sleeploop ] || stop "only a sleep video goes to $channel by this script: fill_music_channel.py uploads the songs"; export YT_CHANNEL="$channel" ;;
  *) stop "there is no channel $channel for a song" ;;
esac
folder="$(cd "$(dirname "$0")" && pwd)"
visualizer="$folder/../../internal/works/song-visualizer"
texts="$visualizer/youtube"
cd "$HOME/projects/media-vibe-studio" || exit 1
. "$folder/use_pc_videos.sh"

# 1. Everything it needs is there before anything goes out
title="$(bash "$folder/build_song_video_title.sh" "$song" "$song_title")" || stop "$title"
search_tags="$(.venv/bin/python internal/works/song-library/style_search_words.py tags "$song_title")" || stop "the search words of $song_title were not read"
YT_TAGS="$YT_TAGS$search_tags"
YT_MADE_FOR_KIDS="$(.venv/bin/python internal/works/song-library/style_search_words.py kids "$song_title")" || stop "it is not clear whether $song_title is made for children"
export YT_MADE_FOR_KIDS
for file in "$texts/$name.txt" "$texts/$name-thumbnail.jpg"; do [ -s "$file" ] || stop "$file is missing"; done
grep -qF "\"$song_title\":" internal/works/song-library/song-types.json || stop "$song_title has no music type: add its line to internal/works/song-library/song-types.json"
accepted="$visualizer/accepted-songs-8k.txt"
if [ "$3" = sleeploop ]; then
  accepted="$visualizer/accepted-sleep-videos.txt"
  watermark=no
  export YT_ARCHIVE=no
else
  watermark="$(.venv/bin/python scripts/song-videos/song_watermark.py needed "$3")" || stop "it is not clear whether $3 needs a watermark"
fi
echo "WATERMARK: $watermark"
[ "$1" = mark ] && [ "$watermark" = no ] && { echo "MARKED $name (it needs no watermark)"; exit 0; }
prepare_pc_reader || stop "the PC does not answer"

# The best finished file of the video, its path without .mp4. ASKED says that the PC answered: a login that broke off must never read as "no 8K file".
if [ "$3" = sleeploop ]; then
  video="$(find_sleep_video "$song")" || stop "$song.mp4 is not on the PC, or the PC broke off while it looked for it"
  video="${video%.mp4}"
else
  found="$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "(for %f in (E:\\media-vibe-studio\\waiting-for-upload\\song-videos-8k\\$name-8k D:\\song-videos-8k\\$name-8k D:\\song-visualizer-out\\$name D:\\song-visualizer-films\\$name) do @if exist %f.mp4 echo FOUND %f) & echo ASKED" 2>/dev/null | tr -d '\r')"
  printf '%s\n' "$found" | grep -q "^ASKED" || stop "the PC broke off while it looked for $name"
  video="$(printf '%s\n' "$found" | grep '^FOUND ' | head -1 | sed 's/^FOUND //; s/ *$//')"
  [ -n "$video" ] || stop "$name.mp4 is not on the PC"
fi
raw_video="${video//\\//}.mp4"
marked_video="${video//\\//}-mvs.mp4"
case "$video" in
  *-8k) title="$title (8K)"; YT_TAGS="$YT_TAGS, 8K" ;;      # people search for 8K videos, and youtube_upload.py refuses an 8K video that does not say it
  *) grep -qx "$song $3" "$accepted" || stop "\"$song $3\" is not in $(basename "$accepted"): its videos are not finished" ;;
esac
echo "FILE $raw_video"

[ "$1" = mark ] || bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
if [ "$watermark" = yes ]; then
  scp -q -o BatchMode=yes -o ConnectTimeout=15 "$folder/mark_long_video_pc.cmd" "pc:C:/Users/Khale/song-visualizer/" || stop "the marking script did not reach the PC"
  marking="$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "C:\\Users\\Khale\\song-visualizer\\mark_long_video_pc.cmd $video" 2>&1 | tr -d '\r')"
  printf '%s\n' "$marking" | grep -qxF "MARKED $video" || { printf '%s\n' "$marking" | tail -5; stop "the PC did not mark $name"; }
  upload_video="$marked_video"
else
  upload_video="$raw_video"
fi
if [ "$channel" = pj-absi ]; then
  version="$(bash "$folder/make_music_channel_version.sh" sleep "$song")"
  upload_video="$(printf '%s\n' "$version" | sed -n 's/^VERSION READY //p')"
  [ -n "$upload_video" ] || { printf '%s\n' "$version" | tail -5; stop "$song has no version for $channel"; }
fi
is_on_pc "$upload_video" || stop "$upload_video is not on the PC"
[ "$1" = mark ] && { echo "MARKED $name"; exit 0; }
text_folder="$(mktemp -d "${TMPDIR:-/tmp}/song-text.XXXXXX")" || stop "no folder for the text"
text_file="$text_folder/$name.txt"      # youtube_upload.py opens only a name that ends in .txt, and takes any other as the description itself
thumbnail="$texts/$name-thumbnail.jpg"
trap 'rm -f "$text_file" "$text_folder/thumbnail.jpg"; rmdir "$text_folder"' EXIT
if [ "$channel" = pj-absi ]; then
  thumbnail="$text_folder/thumbnail.jpg"
  .venv/bin/python scripts/song-videos/music_channel_version.py picture "$texts/$name-thumbnail.jpg" "$thumbnail" || stop "$name has no thumbnail for $channel"
fi
adapt_text() { if [ "$channel" = pj-absi ]; then .venv/bin/python scripts/song-videos/music_channel_version.py text --sleep; else cat; fi; }
read_text() { if [ "$3" = sleeploop ]; then cat "$texts/$name.txt"; else .venv/bin/python scripts/song-videos/song_watermark.py text "$3" "$texts/$name.txt"; fi; }
read_text "$@" | .venv/bin/python internal/works/song-library/style_search_words.py text "$song_title" | adapt_text > "$text_file" || stop "the text of $name was not read"

# 2. The video, at the time it was given, else on the next free day for a long song video
wait_for_allowance() { .venv/bin/python scripts/song-videos/wait_for_youtube_allowance.py "$@"; }
find_day() {
  public_at="${PUBLIC_AT:-}"
  [ -z "$public_at" ] || return 0
  days="$(.venv/bin/python internal/works/upload-schedule/upload_schedule.py free-day --kind long "${place[@]}" --plan "$channel:0")"
  printf '%s\n' "$days"
  public_at="$(printf '%s\n' "$days" | grep "^$channel" | grep -oE '20[0-9-]+T[0-9:]+Z')"
  [ -n "$public_at" ] || stop "no free day for the long video"
}
# Sends the video for that day: `answer` holds what YouTube said, `video_id` is empty when it refused
send_video() {
  if [ "$public_at" = now ]; then when=(public); else when=(private "$public_at"); fi
  answer="$(.venv/bin/python scripts/youtube_upload.py upload "pc:$upload_video" "$title" "$text_file" "${when[@]}" 2>&1)"
  video_id="$(printf '%s\n' "$answer" | grep -oE '(watch\?v=|youtu\.be/|shorts/)[A-Za-z0-9_-]{11}' | tail -1 | tail -c 12)"
}
wait_for_allowance || stop "YouTube does not answer"
find_day
send_video
if [ -z "$video_id" ] && printf '%s\n' "$answer" | grep -q quotaExceeded; then
  wait_for_allowance --refused && find_day && send_video
fi
[ -n "$video_id" ] || { printf '%s\n' "$answer" | tail -15; stop "no video id for $name"; }
echo "LONG https://www.youtube.com/watch?v=$video_id at $public_at $title"
[ "$watermark" = no ] || ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "del $video-mvs.mp4 $video-mvs.txt" || echo "WARNING: $marked_video is still on the PC"
bash "$folder/when_youtube_allows.sh" .venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$thumbnail"
bash "$folder/when_youtube_allows.sh" .venv/bin/python internal/works/song-library/song_playlists.py place "$video_id" "$song_title" long --channel "$channel"

# 3. The raw copy and the calendar
[ "${RAW_COPY:-now}" = later ] || .venv/bin/python internal/works/home-share-copy/store_copy.py "pc:$raw_video"
bash "$folder/when_youtube_allows.sh" .venv/bin/python internal/works/upload-schedule/upload_schedule.py refresh
date
echo "UPLOAD ENDED"
