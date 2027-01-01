#!/bin/bash
# Stops the drawing of a video on the PC and frees the video, so that a drawing row draws it again from the files that lie there then.
# Usage: bash stop_drawing.sh <song>-<effect>[-tall]
# For a changed scene use `bring_effect_to_pc.sh <effect> --draw-again`, which frees its videos only when the new files are there: a row takes a freed video at once.
# It ends the drawing row too; start that row again afterwards: ssh pc 'schtasks /run /tn draw-row-one' (or draw-row-two).
set -u
here="$(cd "$(dirname "$0")" && pwd)"
scp -q "$here/stop_drawing_pc.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "STOPPED: the PC did not take the script"; exit 1; }
ssh -n -o ConnectTimeout=10 pc "powershell -NoProfile -ExecutionPolicy Bypass -File C:\\Users\\Khale\\song-visualizer\\stop_drawing_pc.ps1 -Video $1"
