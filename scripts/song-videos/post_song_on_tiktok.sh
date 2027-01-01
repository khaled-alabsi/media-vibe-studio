#!/bin/bash
# Plans a song's Short on TikTok for the first day that has no song yet: TikTok gets two videos a day, one of them a song, and one dancing video on top.
# A dancing video, whose scene uses the dancer's kit, takes the first day that has no dancing video yet. Its caption opens "<Song> by PJ ABSI: a young woman dances"
# (or "two young women dance", "three young women dance"), by which the calendar knows it again.
# Usage: bash post_song_on_tiktok.sh try|post <song> <effect> [now]
#   try   fills in TikTok's page and posts nothing; look at the picture of the page it names
#   post  plans the Short; TikTok makes it public by itself
#   now   takes no free day: the Short is public at once, for a video that must be out as fast as possible
# It posts <song>-<effect>-tall.mp4 from the PC as it is when its picture shows PJ ABSI (song_watermark.py says which), and else the copy with the text MVS,
# <song>-<effect>-tall-tiktok.mp4, which watermark_loved_song_pc.cmd makes. It needs in youtube/ the caption <song>-<effect>-tiktok.txt and the cover <song>-<effect>-tall-cover.png.
# The caption sends the viewer to the description on YouTube for the credits: plan a song only for a day on which its YouTube video is public.
# It ends with PLANNED, PUBLIC or TRIED, or with STOPPED and the reason. The video's copy on this machine is deleted at the end.
set -u
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mode="${1:-}"
name="${2:-}-${3:-}"
folder="$(cd "$(dirname "$0")" && pwd)"
texts="$folder/../../internal/works/song-visualizer/youtube"
copy="temp/tiktok-songs/$name-tall-tiktok.mp4"
cd "$folder/../.." || exit 1

stop() { echo "STOPPED: $1"; exit 1; }

[ "$mode" = try ] || [ "$mode" = post ] || stop "say try or post first"
[ -z "${4:-}" ] || [ "$4" = now ] || stop "the fourth word is now or nothing"
for file in "$name-tiktok.txt" "$name-tall-cover.png"; do [ -s "$texts/$file" ] || stop "youtube/$file is missing"; done
scene="$HOME/projects/mvs-sp/song_visualizer/scenes/${3:-}.js"
[ -s "$scene" ] || stop "the scene $scene is missing"
kind=--song
if grep -q "dancing-dancer.js" "$scene"; then
  kind=--dancing
  grep -qE "PJ ABSI: (a young woman dances|(two|three) young women dance)" "$texts/$name-tiktok.txt" || stop "the caption of a dancing video opens with '<Song> by PJ ABSI: a young woman dances', or 'two young women dance', or 'three young women dance'"
fi
watermark="$(.venv/bin/python scripts/song-videos/song_watermark.py needed "$3")" || stop "it is not clear whether $3 needs a watermark"
echo "WATERMARK: $watermark"
video="$name-tall.mp4"
[ "$watermark" = no ] || video="$name-tall-tiktok.mp4"
mkdir -p temp/tiktok-songs
trap 'rm -f "$copy"' EXIT
scp -q -o BatchMode=yes -o ConnectTimeout=20 "pc:C:/Users/Khale/song-visualizer/out/$video" "$copy" || stop "$video did not come from the PC"

if [ "${4:-}" = now ]; then
  public_at=now
  when=()
else
  day="$(.venv/bin/python internal/works/upload-schedule/upload_schedule.py free-day --kind short "$kind" --plan tiktok:0 --tiktok-only | grep '^tiktok:')"
  echo "$day"
  case "$day" in *WARNING*) stop "the first day with no song is more than 30 days ahead" ;; esac
  public_at="$(printf '%s\n' "$day" | grep -oE '20[0-9-]+T[0-9:]+Z')"
  [ -n "$public_at" ] || stop "no free day was found"
  when=(--at "$public_at")
fi
# a sport film's pictures look like photos: it goes up with TikTok's label for AI-generated content
is_sport_film="$(.venv/bin/python scripts/youtube_upload.py is-sport-film "$name-tall-tiktok.mp4")"
ai_label=()
case "$is_sport_film" in yes) ai_label=(--ai-label) ;; no) ;; *) stop "it is not clear whether $name is a sport film" ;; esac
echo "AI LABEL: $is_sport_film"
nice -n 15 node scripts/tiktok_post.mjs "$mode" "$copy" "$texts/$name-tiktok.txt" "$texts/$name-tall-cover.png" ${ai_label[@]+"${ai_label[@]}"} ${when[@]+"${when[@]}"} || stop "TikTok's page did not take $name"
if [ "$mode" = try ]; then echo "TRIED $name for $public_at"
elif [ "$public_at" = now ]; then echo "PUBLIC $name"
else echo "PLANNED $name for $public_at"
fi
