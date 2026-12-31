#!/bin/bash
# Makes the short moving scenes of a sport film on the PC, each starting on one of its pictures, and brings them back beside the pictures.
# Usage: bash make_moving_scenes.sh <list.json> [--card <0 = RTX 5060 Ti, 1 = RTX 3060>] [<scene id> ...]
# The list's `scenes` part holds {"id", "picture", "prompt", "seconds", "seed"}; with no id given, all of them are made. Ends with SCENES MADE or STOPPED.
# A scene with "guide", the name of a clip beside the pictures, lets the person of its picture do what the person of that clip does.
# A "picture" named "<id>-wide" or "<id>-wide-high" is made out of <id>.png when it is not there yet: more wall beside the dancer, and over her head
# (widen_start_picture.py). Give such a scene the size 832x1024.
# A dancer who is cut out later and has no "guide" is always filmed so when the scene says 576x1024: in that clip the edge cuts open arms, raised hands and wide skirts.
set -u
list=${1:?the list of the film}
shift
card=1
if [ "${1:-}" = "--card" ]; then card=${2:?the number of the card}; shift 2; fi
here=$(cd "$(dirname "$0")" && pwd)
widen_python="$here/../../.venv/bin/python"
effect=$(basename "$list" .json)
folder=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["ref_dir"])' "$list") || exit 1
pick='import json,sys; print(json.dumps([s for s in json.load(open(sys.argv[1]))["scenes"] if len(sys.argv) < 3 or s["id"] in sys.argv[2:]]))'
give_room='import json,sys
def is_narrow(s): return s.get("cut_out") and "guide" not in s and s.get("size") == "576x1024"
print(json.dumps([{**s, "picture": s["picture"] + "-wide-high", "size": "832x1024"} if is_narrow(s) else s for s in json.load(sys.stdin)]))'
scenes=$(/usr/bin/python3 -c "$pick" "$list" "$@") || exit 1
scenes=$(printf '%s' "$scenes" | /usr/bin/python3 -c "$give_room") || exit 1
names=$(printf '%s' "$scenes" | /usr/bin/python3 -c 'import json,sys; print(" ".join(s["id"] for s in json.load(sys.stdin)))')
files='import json,sys; scenes = json.load(sys.stdin); pictures = {s[k] + ".png" for s in scenes for k in ("picture", "picture_end") if k in s}; print(" ".join(sorted(pictures | {s["guide"] + ".mp4" for s in scenes if "guide" in s})))'
inputs=$(printf '%s' "$scenes" | /usr/bin/python3 -c "$files")
[ -n "$names" ] || { echo "STOPPED: the list holds no such scene"; exit 1; }

source "$here/again_on_pc.sh"
there="$worker_drive/mvs-moving-scenes/$effect"
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes "$worker" "if not exist ${there//\//\\} mkdir ${there//\//\\}" || { echo "STOPPED: the PC does not answer"; exit 1; }
# Without it the PC falls asleep in the middle of a clip, a day after somebody last touched its mouse
[ "$worker" != pc ] || bash "$here/hold_pc_awake.sh" < /dev/null || echo "WARNING: the PC may fall asleep while it films"    # PC-2 never sleeps
work=$(mktemp -d)
printf '%s' "$scenes" > "$work/scenes.json"
again_on_pc scp -q "$here/make_moving_scenes_pc.py" "$work/scenes.json" "$worker:$there/" || { echo "STOPPED: the PC took no file"; exit 1; }
for name in $inputs; do
  if [ ! -e "$folder/$name" ]; then
    case "$name" in
      *-wide-high.png) "$widen_python" "$here/widen_start_picture.py" "$folder" "${name%-wide-high.png}" --above 0.16 || { echo "STOPPED: $name was not made"; exit 1; } ;;
      *-wide.png) "$widen_python" "$here/widen_start_picture.py" "$folder" "${name%-wide.png}" || { echo "STOPPED: $name was not made"; exit 1; } ;;
    esac
  fi
  again_on_pc scp -q "$folder/$name" "$worker:$there/" || { echo "STOPPED: $name was not copied"; exit 1; }
done
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes "$worker" "ver > nul" || { echo "STOPPED: the PC does not answer"; exit 1; }
start_on_pc "$work/said.txt" ssh -n -o ConnectTimeout=20 -o ServerAliveInterval=30 -o BatchMode=yes "$worker" \
  "cd /d ${there//\//\\} & $worker_python make_moving_scenes_pc.py . $card 2>&1" || { echo "STOPPED: the PC never began to film"; exit 1; }
for name in $names; do
  # A scene the PC says it did not make has no clip to copy: asking for it again and again held the filming up for 20 minutes
  if grep -q "^FAILED $name in " "$work/said.txt"; then echo "STOPPED: the PC did not make $name"; exit 1; fi
  again_on_pc scp -q "$worker:$there/$name.mp4" "$folder/$name.mp4" || { echo "STOPPED: $name did not come back"; exit 1; }
done
echo "SCENES MADE: $names"
