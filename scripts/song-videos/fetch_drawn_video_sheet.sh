#!/bin/bash
# Waits until the PC has drawn a song's whole video, prints its length, black parts, white parts and loudness, and fetches a
# sheet of one picture every 3 seconds (sheet picture n, counted from 0, stands at 3n + 1.5 s), one of 2 seconds of motion, and a
# large one of a picture every 8 seconds (at 8n + 4 s): small pictures hide far forms that look like sand, gravel or mud.
# Usage: bash fetch_drawn_video_sheet.sh <queue> <video name, such as burn-the-map-burningmap-tall> [hours to wait, 12]
set -u
queue=$1
video=$2
rounds=$(( ${3:-12} * 120 ))
pc_dir='C:\Users\Khale\song-visualizer'
ffmpeg='C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
sheet_dir=~/projects/mvs-sp/temp/five

# A tall picture is narrower, so more of them stand in one row.
case "$video" in
  *-tall) sheet_layout="scale=216:-1,tile=10x6"; motion_layout="scale=270:-1,tile=7x3"; large_layout="scale=360:-1,tile=8x4" ;;
  *) sheet_layout="scale=384:-1,tile=6x10"; motion_layout="scale=480:-1,tile=4x5"; large_layout="scale=640:-1,tile=4x8" ;;
esac

# 1. Wait for the video's own line in the queue's log. A queue that ended without that line never draws the video, so
# a name that belongs to another queue ends the wait at once.
line=""
for _ in $(seq 1 "$rounds"); do
  line=$(ssh -n -o ConnectTimeout=15 pc "if exist $pc_dir\\queue-$queue.log findstr /C:\"$video DONE\" /C:\"$video FAILED\" /C:\"ALL DONE\" $pc_dir\\queue-$queue.log" 2>/dev/null | tr -d '\r')
  [ -n "$line" ] && break
  sleep 30
done
printf '%s\n' "${line:-$video was not drawn in time}"
case "$line" in
  *"$video DONE"*) ;;
  *"$video FAILED"*) exit 1 ;;
  *"ALL DONE"*) echo "NO SHEET: the queue $queue ended and holds no video $video"; exit 1 ;;
  *) exit 1 ;;
esac

# 2. Measure it and cut the three sheets on the PC. The sheets of an earlier drawing go first, and the length must come
# back: a connection that failed here once handed over the sheet of the video before its mend.
measured=""
for _ in $(seq 1 10); do
  measured=$(ssh -n -o ConnectTimeout=30 pc "cd $pc_dir & del out\\$video-sheet.jpg out\\$video-motion.jpg out\\$video-large.jpg 2>nul & $ffmpeg -nostdin -y -v error -i out\\$video.mp4 -vf fps=1/8,$large_layout -frames:v 1 -q:v 3 out\\$video-large.jpg &$ffmpeg -nostdin -y -v error -i out\\$video.mp4 -vf fps=1/3,$sheet_layout -frames:v 1 -q:v 3 out\\$video-sheet.jpg & $ffmpeg -nostdin -y -v error -ss 60 -i out\\$video.mp4 -vf fps=10,$motion_layout -frames:v 1 -q:v 3 out\\$video-motion.jpg & $ffmpeg -nostdin -i out\\$video.mp4 -vf blackdetect=d=0.1:pix_th=0.1 -af volumedetect -f null - 2>&1 | findstr \"Duration black_start mean_volume max_volume\"" | tr -d '\r')
  case "$measured" in *Duration*mean_volume*) break ;; esac
  measured=""
  sleep 30
done
[ -n "$measured" ] || { echo "NO SHEET: the PC did not cut the sheets of $video"; exit 1; }
printf '%s\n' "$measured"

# 3. White pictures: a graphics card out of memory hands over white ones, less than half a second long, which a sheet of
# one picture every 3 seconds can miss. A picture turned to its negative is black where it was white.
white=$(ssh -n -o ConnectTimeout=30 pc "cd $pc_dir & $ffmpeg -nostdin -hide_banner -i out\\$video.mp4 -vf scale=108:-2,negate,blackdetect=d=0.01:pic_th=0.97:pix_th=0.06 -an -f null - 2>&1 | findstr \"Duration black_start\"" | tr -d '\r')
case "$white" in
  *black_start*) printf '%s\n' "$white" | grep -o 'black_start.*' | sed 's/black_/white_/g; s/^/WHITE PICTURES, draw it again: /' ;;
  *Duration*) echo "no white pictures" ;;
  *) echo "WHITE PICTURES NOT LOOKED FOR: the PC did not answer" ;;
esac

# 4. Fetch them
mkdir -p "$sheet_dir"
scp -q "pc:C:/Users/Khale/song-visualizer/out/$video-sheet.jpg" "pc:C:/Users/Khale/song-visualizer/out/$video-motion.jpg" "pc:C:/Users/Khale/song-visualizer/out/$video-large.jpg" "$sheet_dir/" && echo "SHEET HERE $sheet_dir/$video-sheet.jpg, look for grain in $sheet_dir/$video-large.jpg"
