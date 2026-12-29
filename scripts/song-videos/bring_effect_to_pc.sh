#!/bin/bash
# Brings a finished effect to the PC's drawing folder (its kit files, its own pictures `assets/<effect>*`, the shared kits of folded worlds, sport films and dancing videos, its scene, the program that draws, and the page that names it), compares each
# file on both sides, and then brings the list of videos to draw.
# The page names every effect, and no video starts while one named scene is missing: a scene the PC lacks, of an effect still in work too, is brought with its files.
# Usage: bash bring_effect_to_pc.sh <effect>
set -u
effect=$1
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
while IFS= read -r file; do files+=("$file"); done < <(find kit -maxdepth 1 -type f \( -name 'foldworld-*.js' -o -name 'sportfilm-*.js' -o -name 'dancing-*.js' -o -name song.js -o -name stage.js \))
for name in "${effects[@]}"; do
  while IFS= read -r file; do files+=("$file"); done < <(find kit -maxdepth 1 -type f -name "$name*.js"; find assets -maxdepth 1 -type f -name "$name*")
  files+=("scenes/$name.js")
done
files+=(held_pictures.mjs render_visualizer.mjs visualizer_page.html)
# A copy of them as they are now is what is sent and compared, so that work on another film never stops this one
snapshot=$(mktemp -d) || exit 1
trap 'rm -r "$snapshot"' EXIT
mkdir "$snapshot/kit" "$snapshot/assets" "$snapshot/scenes" || exit 1
for file in "${files[@]}"; do
  cp "$file" "$snapshot/$file" || { echo "STOPPED: $file could not be read"; exit 1; }
done
cd "$snapshot" || exit 1
# The PC's queues (render_loved_queue_pc.cmd, render_8k_queue_pc.cmd) start the drawing program under a second name
cp render_visualizer.mjs render_visualizer_8k.mjs || exit 1
files+=(render_visualizer_8k.mjs)
for file in "${files[@]}"; do
  scp -q "$file" "pc:C:/Users/Khale/song-visualizer/song_visualizer/$file" || { echo "STOPPED: $file was not copied"; exit 1; }
done
for file in "${files[@]}"; do
  here=$(shasum "$file" | cut -d' ' -f1)
  # a busy PC now and then refuses one of these many calls, and no answer says nothing about the file: ask again
  for _ in 1 2 3; do
    there=$(ssh -n pc "certutil -hashfile C:\\Users\\Khale\\song-visualizer\\song_visualizer\\${file//\//\\} SHA1" | tr -d '\r ' | grep -iE '^[0-9a-f]{40}$')
    [ -n "$there" ] && break
    sleep 2
  done
  [ -n "$there" ] || { echo "STOPPED: the PC did not answer for $file"; exit 1; }
  [ "$here" = "$there" ] || { echo "STOPPED: $file differs on the PC"; exit 1; }
done
echo "EFFECT ON THE PC: ${effects[*]}, ${#files[@]} files equal"
if grep -q ":$effect:" "$list"; then
  scp -q "$list" pc:C:/Users/Khale/song-visualizer/videos-to-draw.txt && echo "LIST ON THE PC: $(grep -c ":$effect:" "$list") videos of $effect in it"
else
  echo "The list holds no video of $effect yet"
fi
