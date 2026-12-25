#!/bin/bash
# Freezes the drawing of a video on the PC where it is, so that its graphics card is free for a while, and lets it go on later.
# Usage: bash pause_drawing.sh <song>-<effect>[-tall] [resume]
set -u
here="$(cd "$(dirname "$0")" && pwd)"
more=""
[ "${2:-}" = "resume" ] && more="-Resume"
scp -q "$here/pause_drawing_pc.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "NOT DONE: the PC did not take the script"; exit 1; }
ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Users\\Khale\\song-visualizer\\pause_drawing_pc.ps1 -Video $1 $more"
