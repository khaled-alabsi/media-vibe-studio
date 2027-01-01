#!/bin/bash
# Draws pictures of a sport film's list on the PC with another picture model, to lay them beside those of the model in use.
# Usage: bash try_picture_models.sh <list.json> <zimage|qwen|h3-image> <0 = RTX 5060 Ti, 1 = RTX 3060> <WIDTHxHEIGHT> <folder for the pictures> <picture id> ...
# Words, seed and reference picture are the list's own, as `mvs draw` sends them. A picture whose job asks for another shape (wide, tall or square) than the
# size named here keeps the shape of its job. It writes <id>-<model>.png and ends with PICTURES DRAWN or STOPPED.
set -u
list=${1:?the list of the film}
model=${2:?the picture model}
card=${3:?the number of the card}
size=${4:?the size, such as 1344x768}
out=${5:?the folder for the pictures}
shift 5
[ "$#" -gt 0 ] || { echo "STOPPED: name at least one picture"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
work=$(mktemp -d)
folder=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["ref_dir"])' "$list") || exit 1
# A dancer's last picture is drawn from her standing picture with more wall round her, <id>-wide-high.png: made here out of <id>.png, and anew when that one was replaced
roomy=$(/usr/bin/python3 -c 'import json,sys; print(" ".join(sorted({j.get("ref", "") for j in json.load(open(sys.argv[1]))["jobs"] if j["id"] in sys.argv[2:] and j.get("ref", "").endswith("-wide-high.png")})))' "$list" "$@")
for name in $roomy; do
  standing="${name%-wide-high.png}"
  [ -e "$folder/$standing.png" ] || continue    # the list's reader below names the picture that is missing
  if [ ! -e "$folder/$name" ] || [ "$folder/$standing.png" -nt "$folder/$name" ]; then
    "$root/.venv/bin/python" "$here/widen_start_picture.py" "$folder" "$standing" --above 0.16 || { echo "STOPPED: $name was not made"; exit 1; }
  fi
done
build='import json, sys
sys.path.insert(0, sys.argv[1] + "/src")
from pathlib import Path
from services import drawing_list_service
job_list = drawing_list_service.load_drawing_jobs(list_path=Path(sys.argv[2]), asked_id_list=sys.argv[4:])
own_size_dict = {job["id"]: job.get("size", "") for job in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["jobs"]}
width, height = (int(side) for side in sys.argv[3].split("x"))
def choose_size(job_id):
    own_width, own_height = (int(side) for side in (own_size_dict[job_id] or sys.argv[3]).split("x"))
    if (own_width > own_height) == (width > height) and (own_width < own_height) == (width < height):
        return sys.argv[3]
    return own_size_dict[job_id] if width == height or own_width == own_height else f"{height}x{width}"
print(json.dumps([{"id": job.job_id, "prompt": job.build_full_prompt(), "seed": job.seed, "size": choose_size(job.job_id),
                   "reference": job.reference_path.name if job.reference_path else ""} for job in job_list]))'
"$root/.venv/bin/python" -c "$build" "$root" "$list" "$size" "$@" > "$work/pictures.json" || { echo "STOPPED: the list was not read"; exit 1; }
references=$(/usr/bin/python3 -c 'import json,sys; print(" ".join(sorted({p["reference"] for p in json.load(open(sys.argv[1])) if p["reference"]})))' "$work/pictures.json")

source "$here/again_on_pc.sh"
there="$worker_drive/mvs-picture-models/$(basename "$list" .json)-$model"
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes "$worker" "if not exist ${there//\//\\} mkdir ${there//\//\\}" || { echo "STOPPED: the PC does not answer"; exit 1; }
# Without it the PC falls asleep in the middle of a picture, a day after somebody last touched its mouse
[ "$worker" != pc ] || bash "$here/hold_pc_awake.sh" < /dev/null || echo "WARNING: the PC may fall asleep while it draws"    # PC-2 never sleeps
again_on_pc scp -q "$here/make_moving_scenes_pc.py" "$here/try_picture_models_pc.py" "$work/pictures.json" "$worker:$there/" || { echo "STOPPED: the PC took no file"; exit 1; }
for name in $references; do
  again_on_pc scp -q "$folder/$name" "$worker:$there/" || { echo "STOPPED: $name was not copied"; exit 1; }
done
# A 4K film and a picture model do not fit on the RTX 3060 together: its memory overflows, and neither of them gets a picture done
if [ "$worker" = pc ] && [ "$card" = 1 ]; then
  said_waiting=""
  while :; do
    used=$(again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes "$worker" "nvidia-smi -i 1 --query-gpu=memory.used --format=csv,noheader,nounits" | tr -dc '0-9')
    [ -n "$used" ] || { echo "STOPPED: the PC did not say how full the card is"; exit 1; }
    [ "$used" -ge 3000 ] || break
    [ -n "$said_waiting" ] || echo "waits: other work holds $used MiB of the RTX 3060"
    said_waiting=yes
    sleep 30
  done
fi
start_on_pc "$work/said.txt" ssh -n -o ConnectTimeout=20 -o ServerAliveInterval=30 -o BatchMode=yes "$worker" \
  "cd /d ${there//\//\\} & $worker_python try_picture_models_pc.py . $model $card 2>&1" | grep -v "SDNQ:"
[ -s "$work/said.txt" ] || { echo "STOPPED: the PC never began to draw"; exit 1; }
mkdir -p "$out"
missing=""
for name in "$@"; do
  # A picture the PC says it did not draw is not there to be copied
  if grep -q "^FAILED $name in " "$work/said.txt"; then missing="$missing $name"; continue; fi
  again_on_pc scp -q "$worker:$there/$name-$model.png" "$out/" || missing="$missing $name"
done
# One picture that failed keeps none of the others on the PC
[ -z "$missing" ] || { echo "STOPPED: not drawn, the others are in $out:$missing"; exit 1; }
echo "PICTURES DRAWN: $* with $model"
