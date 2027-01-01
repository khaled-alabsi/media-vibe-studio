#!/bin/bash
# Makes a video of hours from a short picture loop and a sound that both repeat with no seam. The PC does it, since the Mac's disk is too small.
# The picture is only copied again and again, never drawn twice; the sound fades in over 8 seconds and out over the last 90.
# Usage, from the program folder:
#   bash scripts/song-videos/make_hours_on_pc.sh <loop.mp4> <sound.wav> <name> [hours, 5 when left out]
# The video is made in D:\sleep-videos and moved to the large video drive, E:\media-vibe-studio\waiting-for-upload\sleep-videos\<name>.mp4, where it waits
# for its upload: one goes up a day, so a row of them would fill D:. With that drive not in the PC it stays on D:. Loop and sound stay on D: in any case.
# It ends with HOURS MADE, the length and the size.
set -u
loop="${1:?name the picture loop}"
sound="${2:?name the sound}"
name="${3:?name the video}"
hours="${4:-5}"
seconds="$(awk -v hours="$hours" 'BEGIN { printf "%d", hours * 3600 }')"
folder='D:\sleep-videos'
tools='C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links'
. "$(dirname "$0")/ask_pc.sh"
. "$(dirname "$0")/use_pc_videos.sh"

for file in "$loop" "$sound"; do [ -s "$file" ] || { echo "STOPPED: there is no $file"; exit 1; }; done
ask_pc "if not exist $folder mkdir $folder"
free_gb="$(ask_pc 'powershell -NoProfile -Command "[math]::Floor((Get-PSDrive D).Free / 1GB)"')"
[ "${free_gb:-0}" -ge 60 ] || { echo "STOPPED: drive D: has only ${free_gb:-an unknown number of} GB free"; exit 1; }
send_to_pc "$loop" "pc:D:/sleep-videos/$name-loop.mp4" && send_to_pc "$sound" "pc:D:/sleep-videos/$name-sound.wav" || { echo "STOPPED: loop and sound were not copied"; exit 1; }

echo "makes $hours hours of $name since $(date +%H:%M)"
ask_pc "$tools\\ffmpeg.exe -nostdin -v error -y -stream_loop -1 -i $folder\\$name-loop.mp4 -stream_loop -1 -i $folder\\$name-sound.wav -map 0:v -map 1:a -t $seconds -c:v copy -af afade=t=in:d=8,afade=t=out:st=$((seconds - 90)):d=90 -c:a aac -b:a 192k $folder\\$name.mp4"
length="$(ask_pc "$tools\\ffprobe.exe -v error -show_entries format=duration,size -of csv=p=0 $folder\\$name.mp4")"
if ! awk -F, -v seconds="$seconds" 'BEGIN { is_right = 0 } { if ($1 > seconds - 2 && $1 < seconds + 2) is_right = 1 } END { exit !is_right }' <<< "$length"; then
  echo "FAILED: $name should last $seconds s, the PC says: ${length:-nothing}"; exit 1
fi

# The one on D: goes only after every byte of the copy is the same
waiting="${SLEEP_VIDEO_WAITING_FOLDER//\//\\}"
made="$folder\\$name.mp4"
part="$waiting\\$name.mp4.part"
moved="$(ask_pc "if exist E:\\MVS-VIDEO-DRIVE.txt if exist $made ((if not exist $waiting mkdir $waiting) & copy /y /b $made $part >nul && fc /b $made $part >nul && move /y $part $waiting\\$name.mp4 >nul && del $made && echo MOVED)")"
if printf '%s\n' "$moved" | grep -q "^MOVED"; then echo "$name.mp4 waits on E: for its upload"; else echo "$name.mp4 stays on D:, since it was not moved to E:"; fi
echo "HOURS MADE $name $(date +%H:%M): $(awk -F, '{ printf "%.2f hours, %.2f GB", $1 / 3600, $2 / 1e9 }' <<< "$length")"
