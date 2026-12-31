#!/bin/bash
# Makes the version of a finished video that goes to the music channel PJ ABSI: a song's video a little faster, a sleep video a little slower, picture and
# sound, in other colours, with a soft glow (music_channel_version.py says how). The PC does it, and the finished video itself stays as it is.
# Usage, from anywhere:
#   bash make_music_channel_version.sh song <the video's path on the PC, D:/...mp4>
#       The version comes to D:/music-channel-versions/<name>.mp4. fill_music_channel.py makes it right before the upload and deletes it after it.
#   bash make_music_channel_version.sh sleep <name> [hours, 5 when left out]
#       The version of a sleep video, from the loop and the sound that make_hours_on_pc.sh left there, comes to D:/sleep-videos/<name>-pj-absi.mp4.
# A version that is there and whole is not made again. The last line is VERSION READY <path on the PC>, or STOPPED and the reason.
set -u
stop() { echo "STOPPED: $1"; exit 1; }
[ "$#" -ge 2 ] || stop "say: song <path on the PC> | sleep <name> [hours]"
here="$(cd "$(dirname "$0")" && pwd)"
tool='C:/Users/Khale/song-visualizer/music_channel_version.py'
python='C:\Users\Khale\AppData\Local\Programs\Python\Python312\python.exe'
on_pc() { ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "set PATH=%PATH%;C:\\Users\\Khale\\AppData\\Local\\Microsoft\\WinGet\\Links& $1" 2>&1 | tr -d '\r'; }
# make <what the tool shall do, its last word the finished path>: the version gets its name only once it is whole, so a broken one is never taken for ready
make() {
  local answer
  answer="$(on_pc "$python $tool $1")"
  printf '%s\n' "$answer" | grep -q '^VERSION MADE' || { printf '%s\n' "$answer" | tail -5; stop "the PC made no version"; }
  printf '%s\n' "$answer"
}

bash "$here/wait_for_pc.sh" || exit 1
scp -q -o BatchMode=yes -o ConnectTimeout=20 "$here/music_channel_version.py" "pc:$tool" || stop "the PC does not answer"
case "$1" in
  song)
    name="$(basename "$2" .mp4)"
    folder='D:\music-channel-versions'
    on_pc "if not exist $folder mkdir $folder" > /dev/null
    ready="$folder\\$name.mp4"
    begun="$folder\\$name-begun.mp4"
    work="song $2 $begun" ;;
  sleep)
    folder='D:\sleep-videos'
    ready="$folder\\$2-pj-absi.mp4"
    begun="$folder\\$2-pj-absi-begun.mp4"
    work="hours $folder\\$2-pj-absi-loop.mp4 $folder\\$2-sound.wav $begun ${3:-5}" ;;
  *) stop "say song or sleep, not $1" ;;
esac
if [ "$(on_pc "if exist $ready echo THERE" | tail -1 | tr -d ' ')" != THERE ]; then
  free_gb="$(on_pc 'powershell -NoProfile -Command "[math]::Floor((Get-PSDrive D).Free / 1GB)"' | tail -1)"
  [ "${free_gb:-0}" -ge 60 ] 2>/dev/null || stop "drive D: has only ${free_gb:-an unknown number of} GB free"
  [ "$1" = song ] || make "loop $folder\\$2-loop.mp4 $folder\\$2-pj-absi-loop.mp4"
  make "$work"
  on_pc "move /y $begun $ready" | grep -q "1 file" || stop "the finished version did not get its name"
fi
echo "VERSION READY ${ready//\\//}"
