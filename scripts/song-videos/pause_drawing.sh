#!/bin/bash
# Freezes the drawing of a video on the PC where it is, so that its graphics card is free for a while, and lets it go on later.
# Usage: bash pause_drawing.sh <song>-<effect>[-tall] [resume]
#        bash pause_drawing.sh card-5060 [resume]     every drawing on the RTX 5060 Ti (card-3060: on the RTX 3060)
set -u
here="$(cd "$(dirname "$0")" && pwd)"
what="-Video ${1:?name a video, card-5060 or card-3060}"
case "$1" in card-*) what="-Card ${1#card-}" ;; esac
more=""
[ "${2:-}" = "resume" ] && more="-Resume"
scp -q "$here/pause_drawing_pc.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "NOT DONE: the PC did not take the script"; exit 1; }
ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Users\\Khale\\song-visualizer\\pause_drawing_pc.ps1 $what $more"
