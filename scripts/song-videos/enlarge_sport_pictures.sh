#!/bin/bash
# Enlarges the pictures of a sport film four times on the PC's graphics card and brings them back beside the pictures, as pack_sport_pictures.py reads them.
# Usage: bash enlarge_sport_pictures.sh <list.json> ["RTX 3060"]
# The list's `pack` part names the pictures; those with a newer <id>-4x.png are left out. Ends with ENLARGED or STOPPED.
# The videos drawn on the same card stand still meanwhile, since a picture got no turn beside four of them in 8 minutes; they go on at the end, also after a failure.
set -u
list=${1:?the list of the film}
card=${2:-RTX 3060}
pc_folder='C:\Users\Khale\mvs-server\enlarge'
here=$(cd "$(dirname "$0")" && pwd)
effect=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["pack"]["effect"])' "$list") || exit 1
folder=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["ref_dir"])' "$list") || exit 1
names=()
while IFS= read -r name; do
  [ "$folder/$name-4x.png" -nt "$folder/$name.png" ] || names+=("$name")
done < <(/usr/bin/python3 -c 'import json,sys; p=json.load(open(sys.argv[1]))["pack"]; print("\n".join(p["places"]+p["athletes"]))' "$list")
[ "${#names[@]}" -gt 0 ] || { echo "ENLARGED: every picture of $effect was there already"; exit 0; }

ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist $pc_folder\\$effect mkdir $pc_folder\\$effect"
scp -q "$here/enlarge_pictures_pc.py" "pc:C:/Users/Khale/mvs-server/enlarge/" || { echo "STOPPED: the PC took no file"; exit 1; }
for name in "${names[@]}"; do
  scp -q "$folder/$name.png" "pc:C:/Users/Khale/mvs-server/enlarge/$effect/" || { echo "STOPPED: $name was not copied"; exit 1; }
done

card_number=$(printf '%s' "$card" | tr -cd '0-9')
paused=$(bash "$here/pause_drawing.sh" "card-$card_number" < /dev/null)
printf '%s\n' "$paused"
# Drawings that stood still before belong to another job, which lets them go on itself
case "$paused" in *PAUSED:*) trap 'bash "$here/pause_drawing.sh" "card-$card_number" resume < /dev/null' EXIT ;; esac

ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d $pc_folder & ..\\.venv\\Scripts\\python enlarge_pictures_pc.py $effect 4xNomos8kDAT.safetensors \"$card\" 2>&1" | tr -d '\r'
for name in "${names[@]}"; do
  scp -q "pc:C:/Users/Khale/mvs-server/enlarge/$effect/$name-4x.png" "$folder/" || { echo "STOPPED: $name-4x.png did not come back"; exit 1; }
done
echo "ENLARGED: ${#names[@]} pictures of $effect"
