#!/bin/bash
# Enlarges a filmed clip on the PC with the video model FlashVSR, for a 4K video in which the clip fills the frame. Run it before pack_moving_scenes.py.
# Usage: bash enlarge_clip.sh <folder of the clip> <id of the clip> [<times, 1.5 or 2>] [<number of the card: 0 = RTX 5060 Ti, 1 = RTX 3060>]
# The clip as it was filmed stays as <id>-as-filmed.mp4, and <id>.mp4 is the enlarged one. A scene filmed a second time is known by its size and enlarged anew.
# A second call for the same card waits until the first one is done. Ends with CLIP ENLARGED or STOPPED.
set -u
folder=${1:?the folder of the clip}
id=${2:?the id of the clip}
times=${3:-1.5}
card=${4:-1}
here=$(cd "$(dirname "$0")" && pwd)
[ -s "$folder/$id.mp4" ] || { echo "STOPPED: there is no clip $folder/$id.mp4"; exit 1; }
lock=${TMPDIR:-/tmp}/enlarge-clip-card-$card
until /usr/bin/shlock -f "$lock" -p $$; do sleep 5; done
trap 'unlink "$lock"' EXIT

width_of() { ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$1"; }
if [ -s "$folder/$id-as-filmed.mp4" ] && ! cmp -s "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"; then
  width=$(width_of "$folder/$id.mp4")
  [ -n "$width" ] || { echo "STOPPED: ffprobe cannot read $folder/$id.mp4"; exit 1; }
  # as small as the filmed one, but another picture: the scene was filmed again
  [ "$width" != "$(width_of "$folder/$id-as-filmed.mp4")" ] || { cp "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"; echo "a new take of $id"; }
fi
[ -s "$folder/$id-as-filmed.mp4" ] || cp "$folder/$id.mp4" "$folder/$id-as-filmed.mp4"

source "$here/again_on_pc.sh"
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist D:\\mvs-cut-out mkdir D:\\mvs-cut-out" || { echo "STOPPED: the PC does not answer"; exit 1; }
again_on_pc scp -q "$here/enlarge_clip_pc.py" "$folder/$id-as-filmed.mp4" "pc:D:/mvs-cut-out/" || { echo "STOPPED: the PC took no file"; exit 1; }
# While the other card loads a film model, Windows runs out of memory for a few minutes, and this card then refuses too although it is empty: up to three tries
for try in 1 2 3; do
  answer=$(start_on_pc "$(mktemp)" ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d D:\\mvs-cut-out & set CUDA_DEVICE_ORDER=PCI_BUS_ID& set CUDA_VISIBLE_DEVICES=$card&C:\\Users\\Khale\\Wan2GP\\.venv\\Scripts\\python enlarge_clip_pc.py $id-as-filmed.mp4 $id-large.mp4 $times 2>&1")
  printf '%s\n' "$answer" | tail -4
  case "$answer" in *"CLIP ENLARGED"*) break ;; *[Oo]"ut of memory"*|*MemoryAllocation*) [ "$try" = 3 ] || { echo "try $try: no memory on the PC for now, again in 90 seconds"; sleep 90; } ;; *) break ;; esac
done
case "$answer" in *"CLIP ENLARGED"*) ;; *) echo "STOPPED: the PC made no enlarged clip"; exit 1 ;; esac
again_on_pc scp -q "pc:D:/mvs-cut-out/$id-large.mp4" "$folder/$id.mp4" || { echo "STOPPED: the clip did not come back"; exit 1; }
