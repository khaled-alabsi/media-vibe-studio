#!/bin/bash
# Brings a finished effect to the PC's drawing folder (its scene and every file that imports, its own pictures `assets/<effect>*`, the program that draws, and the page that names it), compares each
# file on both sides, and then brings the list of videos to draw.
# The page names every effect, and no video starts while one named scene is missing: a scene the PC lacks, of an effect still in work too, is brought with its files.
# Usage: bash bring_effect_to_pc.sh <effect> [--draw-again]
# --draw-again also frees the effect's videos in the list, so that they are drawn anew. It does so only when every file is equal on both sides: a video freed
# before its new files are there is taken by a drawing row at once, and an hour later it shows the old scene.
set -u
effect=$1
again=${2:-}
[ -z "$again" ] || [ "$again" = --draw-again ] || { echo "STOPPED: $again is not known"; exit 1; }
list=~/projects/media-vibe-studio/internal/works/song-visualizer/videos-to-draw.txt
cd ~/projects/mvs-sp/song_visualizer || exit 1
[ -f "scenes/$effect.js" ] || { echo "STOPPED: there is no scene $effect"; exit 1; }
grep -q "scenes/$effect.js" visualizer_page.html || { echo "STOPPED: the page does not name $effect"; exit 1; }

# 1. The effect, and every other one the page names whose scene is not on the PC
on_pc=$(ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "dir /b C:\\Users\\Khale\\song-visualizer\\song_visualizer\\scenes\\*.js" | tr -d '\r')
printf '%s\n' "$on_pc" | grep -q '\.js$' || { echo "STOPPED: the PC did not name its scenes"; exit 1; }
effects=("$effect")
while IFS= read -r named; do
  [ "$named" = "$effect" ] || printf '%s\n' "$on_pc" | grep -qxF "$named.js" || { effects+=("$named"); echo "ALSO BROUGHT: $named, the page names it and the PC lacks it"; }
done < <(grep -oE 'scenes/[A-Za-z0-9_-]+\.js' visualizer_page.html | sed 's|scenes/||; s|\.js$||' | sort -u)

# 2. Their files, and the page last: a video that starts now must find what the page names
files=()
source ~/projects/media-vibe-studio/scripts/song-videos/imported_files.sh
for name in "${effects[@]}"; do imported_files "scenes/$name.js" > /dev/null || exit 1; done
while IFS= read -r file; do files+=("$file"); done < <(for name in "${effects[@]}"; do find assets -maxdepth 1 -type f -name "$name*"; imported_files "scenes/$name.js"; done | sort -u)
files+=(held_pictures.mjs loaded_files.mjs render_visualizer.mjs visualizer_page.html)
# A copy of them as they are now is what is sent and compared, so that work on another film never stops this one
snapshot=$(mktemp -d) || exit 1
trap 'rm -r "$snapshot"' EXIT
mkdir "$snapshot/kit" "$snapshot/assets" "$snapshot/scenes" || exit 1
for file in "${files[@]}"; do
  # `-c` shares the file's blocks on a Mac's disk, so several hundred pictures take no space on a full one
  cp -c "$file" "$snapshot/$file" 2> /dev/null || cp "$file" "$snapshot/$file" || { echo "STOPPED: $file could not be copied"; exit 1; }
done
cd "$snapshot" || exit 1
# The PC's queues (render_loved_queue_pc.cmd, render_8k_queue_pc.cmd) start the drawing program under a second name
cp render_visualizer.mjs render_visualizer_8k.mjs || exit 1
files+=(render_visualizer_8k.mjs)
source ~/projects/media-vibe-studio/scripts/song-videos/send_changed_files.sh
for part in things page; do
  part_files=()
  for file in "${files[@]}"; do
    if [ "$file" = visualizer_page.html ]; then of=page; else of=things; fi
    [ "$of" = "$part" ] && part_files+=("$file")
  done
  send_changed_files 'C:\Users\Khale\song-visualizer\song_visualizer' "${part_files[@]}" || { echo "STOPPED: not every file reached the PC; start it again, it goes on with the missing ones"; exit 1; }
done
echo "EFFECT ON THE PC: ${effects[*]}, ${#files[@]} files equal"
if grep -q ":$effect:" "$list"; then
  scp -q "$list" pc:C:/Users/Khale/song-visualizer/videos-to-draw.txt || { echo "STOPPED: the PC did not take the list"; exit 1; }
  echo "LIST ON THE PC: $(grep -c ":$effect:" "$list") videos of $effect in it"
  if [ "$again" = --draw-again ]; then
    while IFS=: read -r song named shape _; do
      [ "$named" = "$effect" ] || continue
      video="$song-$effect"
      [ "$shape" = tall ] && video="$video-tall"
      bash ~/projects/media-vibe-studio/scripts/song-videos/stop_drawing.sh "$video" < /dev/null
    done < "$list"
  fi
else
  echo "The list holds no video of $effect yet"
fi
