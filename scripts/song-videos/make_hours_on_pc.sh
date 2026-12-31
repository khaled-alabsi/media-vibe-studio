#!/bin/bash
# Makes a video of hours from a short picture loop and a sound that both repeat with no seam. The PC does it, since the Mac's disk is too small.
# The picture is only copied again and again, never drawn twice; the sound fades in over 8 seconds and out over the last 90.
# Usage, from the program folder:
#   bash scripts/song-videos/make_hours_on_pc.sh <loop.mp4> <sound.wav> <name> [hours, 5 when left out]
# It ends with HOURS MADE, the length and the size, and leaves the video on the PC as D:\sleep-videos\<name>.mp4.
set -u
loop="${1:?name the picture loop}"
sound="${2:?name the sound}"
name="${3:?name the video}"
hours="${4:-5}"
seconds="$(awk -v hours="$hours" 'BEGIN { printf "%d", hours * 3600 }')"
folder='D:\sleep-videos'
tools='C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links'
on_pc() { ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "$1" | tr -d '\r'; }

for file in "$loop" "$sound"; do [ -s "$file" ] || { echo "STOPPED: there is no $file"; exit 1; }; done
on_pc "if not exist $folder mkdir $folder" || { echo "STOPPED: the PC does not answer"; exit 1; }
free_gb="$(on_pc 'powershell -NoProfile -Command "[math]::Floor((Get-PSDrive D).Free / 1GB)"')"
[ "${free_gb:-0}" -ge 60 ] || { echo "STOPPED: drive D: has only ${free_gb:-an unknown number of} GB free"; exit 1; }
scp -q "$loop" "pc:D:/sleep-videos/$name-loop.mp4" && scp -q "$sound" "pc:D:/sleep-videos/$name-sound.wav" || { echo "STOPPED: loop and sound were not copied"; exit 1; }

echo "makes $hours hours of $name since $(date +%H:%M)"
on_pc "$tools\\ffmpeg.exe -nostdin -v error -y -stream_loop -1 -i $folder\\$name-loop.mp4 -stream_loop -1 -i $folder\\$name-sound.wav -map 0:v -map 1:a -t $seconds -c:v copy -af afade=t=in:d=8,afade=t=out:st=$((seconds - 90)):d=90 -c:a aac -b:a 192k -movflags +faststart $folder\\$name.mp4"
length="$(on_pc "$tools\\ffprobe.exe -v error -show_entries format=duration,size -of csv=p=0 $folder\\$name.mp4")"
if ! awk -F, -v seconds="$seconds" 'BEGIN { is_right = 0 } { if ($1 > seconds - 2 && $1 < seconds + 2) is_right = 1 } END { exit !is_right }' <<< "$length"; then
  echo "FAILED: $name should last $seconds s, the PC says: ${length:-nothing}"; exit 1
fi
echo "HOURS MADE $name $(date +%H:%M): $(awk -F, '{ printf "%.2f hours, %.2f GB", $1 / 3600, $2 / 1e9 }' <<< "$length")"
