#!/bin/bash
# Runs an effect's own still script on the PC and brings its pictures back, so nothing is drawn on the Mac.
# It copies the effect's scene, kit files, own pictures (assets/<effect>*), page and scripts, the song's measurements when the PC lacks them, runs
# `node temp/<effect>/<script> <arguments>` there and fetches every picture the run wrote into temp/<effect>/ on the Mac.
# Usage: bash draw_stills_on_pc.sh <effect> <song> <script, such as stills.mjs> [the script's arguments ...]
set -u
effect=$1
song=$2
script=$3
shift 3
repo=~/projects/mvs-sp
pc_dir='C:\Users\Khale\song-studies'
pc_copy="pc:C:/Users/Khale/song-studies"
node='C:\Users\Khale\song-visualizer\node\node.exe'
cd "$repo" || exit 1

# 1. Copy what the effect's page loads; a kit file of its own starts with the effect's name, and the kits `foldworld`, `sportfilm` and `dancing` serve many effects
ssh -n pc "if not exist $pc_dir\\temp\\$effect mkdir $pc_dir\\temp\\$effect" >/dev/null
shared=~/projects/media-vibe-studio/scripts/song-videos/effect-stills      # the still page most effects use: an effect with none of its own gets it
mkdir -p "temp/$effect"
for file in stills.mjs page.html; do [ -f "temp/$effect/$file" ] || cp "$shared/$file" "temp/$effect/" || exit 1; done
own_files=()
while IFS= read -r file; do own_files+=("$file"); done < <(find "temp/$effect" -maxdepth 1 -type f \( -name '*.mjs' -o -name '*.js' -o -name '*.html' \) ! -name '*.built.html')
scp -q "${own_files[@]}" "$pc_copy/temp/$effect/" || exit 1
kit_files=()
while IFS= read -r file; do kit_files+=("$file"); done < <(find song_visualizer/kit -maxdepth 1 -type f \( -name "$effect*.js" -o -name 'foldworld-*.js' -o -name 'sportfilm-*.js' -o -name 'dancing-*.js' -o -name song.js -o -name stage.js \))
[ "${#kit_files[@]}" -gt 0 ] && { scp -q "${kit_files[@]}" "$pc_copy/song_visualizer/kit/" || exit 1; }
[ -f "song_visualizer/scenes/$effect.js" ] && { scp -q "song_visualizer/scenes/$effect.js" "$pc_copy/song_visualizer/scenes/" || exit 1; }
asset_files=()      # pictures of the effect's own, such as a cut-out figure
while IFS= read -r file; do asset_files+=("$file"); done < <(find song_visualizer/assets -maxdepth 1 -type f -name "$effect*")
if [ "${#asset_files[@]}" -gt 0 ]; then
  ssh -n pc "if not exist $pc_dir\\song_visualizer\\assets mkdir $pc_dir\\song_visualizer\\assets" >/dev/null
  scp -q "${asset_files[@]}" "$pc_copy/song_visualizer/assets/" || exit 1
fi
ssh -n pc "if not exist $pc_dir\\temp\\loved mkdir $pc_dir\\temp\\loved" >/dev/null
# A song the PC measured for its videos has its measurements in the drawing folder already
measured="C:\\Users\\Khale\\song-visualizer\\input\\$song.json"
ssh -n pc "if not exist $pc_dir\\temp\\loved\\$song.json if exist $measured copy $measured $pc_dir\\temp\\loved\\$song.json" >/dev/null
has_song=$(ssh -n pc "if exist $pc_dir\\temp\\loved\\$song.json echo yes" | tr -d '\r ')
[ "$has_song" = "yes" ] || scp -q "temp/loved/$song.json" "$pc_copy/temp/loved/" || exit 1

# 2. Draw; the pictures of earlier runs go first, so only this run's come back
ssh -n pc "cd $pc_dir & del /q temp\\$effect\\*.jpg temp\\$effect\\*.png 2>nul & set PATH=%PATH%;C:\\Users\\Khale\\AppData\\Local\\Microsoft\\WinGet\\Links& $node temp\\$effect\\$script $*" | tr -d '\r'
drawn=${PIPESTATUS[0]}

# 3. Fetch the pictures
count=$(ssh -n pc "dir /b $pc_dir\\temp\\$effect\\*.jpg $pc_dir\\temp\\$effect\\*.png 2>nul" | tr -d '\r' | grep -c .)
[ "$count" -gt 0 ] && scp -q "$pc_copy/temp/$effect/*.*g" "temp/$effect/"
echo "$count pictures from the PC in temp/$effect/ (the script ended with $drawn)"
exit "$drawn"
