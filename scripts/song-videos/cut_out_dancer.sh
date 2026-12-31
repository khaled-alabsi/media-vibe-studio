#!/bin/bash
# Finds the dancer in every frame of a clip on the PC's graphics card, and brings the masks back as pack_moving_scenes.py reads them for a scene with `cut_out`.
# Usage: bash cut_out_dancer.sh <folder of the clip> <id of the clip> ["RTX 3060"]
# It reads <folder>/<id>.mp4 and writes <folder>/<id>-masks/0000.png, one picture for each frame. Ends with CUT OUT or STOPPED.
# The PC needs BEN3 (PramaLLC/BEN3 on Hugging Face, ben3.py and ben3.pth) in D:\models\cut-out\ben3.
set -u
folder=${1:?the folder of the clip}
id=${2:?the id of the clip}
card=${3:-RTX 3060}
here=$(cd "$(dirname "$0")" && pwd)
[ -s "$folder/$id.mp4" ] || { echo "STOPPED: there is no clip $folder/$id.mp4"; exit 1; }

source "$here/again_on_pc.sh"
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist D:\\mvs-cut-out\\$id mkdir D:\\mvs-cut-out\\$id" || { echo "STOPPED: the PC does not answer"; exit 1; }
again_on_pc scp -q "$here/cut_out_dancer_pc.py" "$folder/$id.mp4" "pc:D:/mvs-cut-out/" || { echo "STOPPED: the PC took no file"; exit 1; }
answer=$(start_on_pc "$(mktemp)" ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d D:\\mvs-cut-out & del /q $id\\*.png 2>nul & C:\\Users\\Khale\\mvs-server\\.venv\\Scripts\\python cut_out_dancer_pc.py $id.mp4 $id \"$card\" 2>&1 & tar -cf $id.tar -C $id .")
printf '%s\n' "$answer" | tail -4
case "$answer" in *"MASKS DONE"*) ;; *) echo "STOPPED: the PC made no masks"; exit 1 ;; esac

mkdir -p "$folder/$id-masks"
again_on_pc scp -q "pc:D:/mvs-cut-out/$id.tar" "$folder/$id-masks.tar" && tar -xf "$folder/$id-masks.tar" -C "$folder/$id-masks" && rm "$folder/$id-masks.tar" || { echo "STOPPED: the masks did not come back"; exit 1; }
echo "CUT OUT: $(find "$folder/$id-masks" -name '*.png' | wc -l | tr -d ' ') masks in $folder/$id-masks"
