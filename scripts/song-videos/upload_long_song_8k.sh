#!/bin/bash
# Checks a song's long video that the PC drew in 8K, and uploads it to Media Vibe Studios, planned for the next free day that keeps a week to every
# other long song video, with its thumbnail and in its two playlists, "Music videos" and the one of its music type; then stores the raw 8K video on the home share server.
# Usage: 1. bash upload_long_song_8k.sh check <song> <effect>
#             copies the watermarked video to the Mac, tests size, length and every frame, and makes <name>-check.jpg: look at it.
#             With no room on the SSD, or while uploads wait, check it on the PC instead: check_8k_video_pc.cmd.
#        2. bash upload_long_song_8k.sh upload <song> <effect> "<song title>" "<tags, comma>"      (fetches the video when it is not here)
#             the video is called "<song title> - PJ ABSI" on YouTube, with no words that explain it: give the song's own title alone.
# It needs <song>-<effect>-8k.mp4 and -8k-mvs.mp4 on the PC (render_8k_queue_pc.cmd), and in youtube/ <song>-<effect>.txt and -thumbnail.jpg.
# The PC keeps both videos; the copies on the home server's drive (else on the SSD SSD120, else on the Mac's disk) are deleted at the end. It ends with CHECKED, UPLOAD ENDED, or STOPPED and the reason.
set -u
export PATH="/opt/homebrew/bin:$PATH"
song="$2"
name="$2-$3"
folder="$(cd "$(dirname "$0")" && pwd)"
texts="$folder/../../internal/works/song-visualizer/youtube"
videos="$HOME/projects/mvs-sp/temp/films/8k"
[ -d /Volumes/SSD120/d2v ] && videos="/Volumes/SSD120/d2v/song-videos-8k"      # the Mac's own disk is nearly full
# The home server's drive goes before both. macOS may refuse a program the mounted folder, which only listing it shows
network_videos="/Volumes/drive-1tb/song-videos/8k"
mkdir -p "$network_videos" 2>/dev/null && ls "$network_videos" >/dev/null 2>&1 && videos="$network_videos"
pc_videos="pc:D:/song-videos-8k"
marked_video="$videos/$name-8k-mvs.mp4"
raw_video="$videos/$name-8k.mp4"
mkdir -p "$videos"
cd "$HOME/projects/media-vibe-studio" || exit 1

stop() { echo "STOPPED: $1"; exit 1; }

# Copies one of the PC's videos, about 2.2 GB raw and 3.5 GB with its watermark, and leaves over 1.5 GB of that disk free.
# A half-copied video is named .part, so no later run takes it for a whole one.
copy_from_pc() {
  local free_mb video_mb
  free_mb="$(df -m "$videos" | tail -1 | awk '{print $4}')"
  video_mb="$(ssh -n -o ConnectTimeout=15 pc "for %f in (D:\\song-videos-8k\\$(basename "$1")) do @echo %~zf" | tr -d '\r' | awk '/^[0-9]+$/ {print int($1 / 1048576)}')"
  [ -n "$video_mb" ] || stop "the PC does not say how large $(basename "$1") is"
  [ "$free_mb" -ge $((video_mb + 1500)) ] || stop "the disk of $videos has $free_mb MB free, and $(basename "$1") needs $video_mb MB and 1500 MB to spare"
  scp -q "$pc_videos/$(basename "$1")" "$1.part" || stop "$(basename "$1") was not copied"
  mv "$1.part" "$1"
}

check_video() {
  local size damage
  [ -s "$marked_video" ] || copy_from_pc "$marked_video"
  size="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$marked_video")"
  size="${size%,}"       # a video with side data gets a comma at the end
  [ "$size" = "7680,4320" ] || stop "the picture is $size, not 7680,4320"
  ffprobe -v error -show_entries stream=codec_name,r_frame_rate:format=duration,size -of default=noprint_wrappers=1 "$marked_video"
  # One pass over the video finds damage and black parts and makes the sheet
  damage="$(ffmpeg -hide_banner -nostats -y -hwaccel videotoolbox -i "$marked_video" -an \
    -vf "scale=960:-2,blackdetect=d=0.1:pix_th=0.05,fps=1/4,scale=384:-1,tile=5x10" -frames:v 1 -update 1 "$videos/$name-check.jpg" 2>&1 |
    grep -iE "black_start|error|corrupt|invalid")"
  printf 'black parts and damage: %s\n' "${damage:-none}"
  echo "look at $videos/$name-check.jpg"
  echo "CHECKED"
}

upload_video() {
  local title answer video_id days public_at
  title="$(bash "$folder/build_song_video_title.sh" "$song" "$1")" || stop "$title"
  export YT_TAGS="$2" YT_STYLE=song YT_CHECKED=yes
  for file in "$texts/$name.txt" "$texts/$name-thumbnail.jpg"; do [ -s "$file" ] || stop "$file is missing"; done
  grep -qF "\"$1\":" internal/works/song-library/song-types.json || stop "$1 has no music type: add its line to internal/works/song-library/song-types.json"
  [ -s "$marked_video" ] || copy_from_pc "$marked_video"      # a video checked on the PC is not here yet
  bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
  days="$(.venv/bin/python internal/works/upload-schedule/upload_schedule.py free-day --kind long --song --plan media-vibe-studios:0)"
  printf '%s\n' "$days"
  public_at="$(printf '%s\n' "$days" | grep '^media-vibe-studios' | grep -oE '20[0-9-]+T[0-9:]+Z')"
  [ -n "$public_at" ] || stop "no free day for the long video"

  answer="$(.venv/bin/python scripts/youtube_upload.py upload "$marked_video" "$title" "$texts/$name.txt" private "$public_at" 2>&1)"
  video_id="$(printf '%s\n' "$answer" | grep -oE '(watch\?v=|youtu\.be/|shorts/)[A-Za-z0-9_-]{11}' | tail -1 | tail -c 12)"
  [ -n "$video_id" ] || { printf '%s\n' "$answer" | tail -15; stop "no video id for $name"; }
  echo "LONG https://www.youtube.com/watch?v=$video_id at $public_at $title"
  .venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$texts/$name-thumbnail.jpg"
  .venv/bin/python internal/works/song-library/song_playlists.py place "$video_id" "$1" long
  rm "$marked_video"

  [ -s "$raw_video" ] || copy_from_pc "$raw_video"
  .venv/bin/python internal/works/home-share-copy/store_copy.py "$raw_video"
  rm "$raw_video"
  .venv/bin/python internal/works/upload-schedule/upload_schedule.py refresh
  date
  echo "UPLOAD ENDED"
}

case "$1" in
  check) check_video ;;
  upload) upload_video "$4" "$5" ;;
  *) stop "say check or upload" ;;
esac
