#!/bin/bash
# Brings a finished effect to the PC's drawing folder (its kit files, its own pictures `assets/<effect>*`, the shared kit of folded worlds, its scene, and last the page that names it), compares each
# file on both sides, and then brings the list of videos to draw.
# Usage: bash bring_effect_to_pc.sh <effect>
set -u
effect=$1
list=~/projects/media-vibe-studio/internal/works/song-visualizer/videos-to-draw.txt
cd ~/projects/mvs-sp/song_visualizer || exit 1
[ -f "scenes/$effect.js" ] || { echo "STOPPED: there is no scene $effect"; exit 1; }
grep -q "scenes/$effect.js" visualizer_page.html || { echo "STOPPED: the page does not name $effect"; exit 1; }

files=()
while IFS= read -r file; do files+=("$file"); done < <(find kit -maxdepth 1 -type f \( -name "$effect*.js" -o -name 'foldworld-*.js' -o -name song.js -o -name stage.js \); find assets -maxdepth 1 -type f -name "$effect*")
files+=("scenes/$effect.js" visualizer_page.html)      # the page last: a video that starts now must find what the page names
for file in "${files[@]}"; do
  scp -q "$file" "pc:C:/Users/Khale/song-visualizer/song_visualizer/$file" || { echo "STOPPED: $file was not copied"; exit 1; }
done
for file in "${files[@]}"; do
  here=$(shasum "$file" | cut -d' ' -f1)
  there=$(ssh -n pc "certutil -hashfile C:\\Users\\Khale\\song-visualizer\\song_visualizer\\${file//\//\\} SHA1" | tr -d '\r ' | grep -iE '^[0-9a-f]{40}$')
  [ "$here" = "$there" ] || { echo "STOPPED: $file differs on the PC"; exit 1; }
done
echo "EFFECT ON THE PC: $effect, ${#files[@]} files equal"
if grep -q ":$effect:" "$list"; then
  scp -q "$list" pc:C:/Users/Khale/song-visualizer/videos-to-draw.txt && echo "LIST ON THE PC: $(grep -c ":$effect:" "$list") videos of $effect in it"
else
  echo "The list holds no video of $effect yet"
fi
