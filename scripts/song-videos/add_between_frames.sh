#!/bin/bash
# Gives a filmed dance two or four times as many frames a second on the PC, for a move that is played slower than about 0.8 of its speed. Run it before cut_out_dancer.sh.
# Four times is for a dance seen from near and played slower than 0.6: with twice, a fast turn of her head shows two faces in 4K.
# Usage: bash add_between_frames.sh <folder of the clip> <id of the clip> [<number of the card: 0 = RTX 5060 Ti, 1 = RTX 3060> [<2 or 4>]]
# Pause the drawings on that card first (pause_drawing.sh card-3060, afterwards card-3060 resume): alone it takes seconds, beside them many minutes.
# The clip as it was filmed stays as <id>-as-filmed.mp4, and <id>.mp4 is the one with the new frames. Ends with FRAMES DONE or STOPPED.
set -u
folder=${1:?the folder of the clip}
id=${2:?the id of the clip}
card=${3:-1}
times=${4:-2}
case "$times" in 2|4) ;; *) echo "STOPPED: $times times as many frames is not known, name 2 or 4"; exit 1 ;; esac
here=$(cd "$(dirname "$0")" && pwd)
[ -s "$folder/$id.mp4" ] || { echo "STOPPED: there is no clip $folder/$id.mp4"; exit 1; }
# A scene filmed a second time has the camera's own number of frames a second again, which the clip made here never has.
rate_of() { ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$1"; }
if [ -s "$folder/$id-as-filmed.mp4" ] && ! cmp -s "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"; then
  rate=$(rate_of "$folder/$id.mp4")
  [ -n "$rate" ] || { echo "STOPPED: the frames a second of $folder/$id.mp4 cannot be read"; exit 1; }
  [ "$rate" != "$(rate_of "$folder/$id-as-filmed.mp4")" ] || { cp "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"; echo "a new take of $id"; }
fi
[ -s "$folder/$id-as-filmed.mp4" ] || cp "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"

source "$here/again_on_pc.sh"
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist D:\\mvs-cut-out mkdir D:\\mvs-cut-out" || { echo "STOPPED: the PC does not answer"; exit 1; }
again_on_pc scp -q "$here/add_between_frames_pc.py" "$folder/$id-as-filmed.mp4" "pc:D:/mvs-cut-out/" || { echo "STOPPED: the PC took no file"; exit 1; }
answer=$(start_on_pc "$(mktemp)" ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d D:\\mvs-cut-out & C:\\Users\\Khale\\Wan2GP\\.venv\\Scripts\\python add_between_frames_pc.py $id-as-filmed.mp4 $id-between.mp4 $card $times 2>&1")
printf '%s\n' "$answer" | tail -3
case "$answer" in *"FRAMES DONE"*) ;; *) echo "STOPPED: the PC made no frames"; exit 1 ;; esac
again_on_pc scp -q "pc:D:/mvs-cut-out/$id-between.mp4" "$folder/$id.mp4" || { echo "STOPPED: the clip did not come back"; exit 1; }
