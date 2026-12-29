#!/bin/bash
# Draws a whole video of an effect that is still in work on the PC, in the folder for studies, and brings back a copy small enough for a phone and two sheets
# with one picture for each second. The full drawings on that card wait meanwhile and go on afterwards, also when the draft fails.
# Usage: bash draw_draft_on_pc.sh <effect> <song> [5060|3060] [<stretches>]
# Stretches in seconds of the song, such as 0-111,126-175, are drawn side by side while a clip for the rest is still being filmed; each stays on the PC as
# song-studies\temp\<effect>\part-<stretch>.mp4 with a line PART DRAWN, and nothing is brought back. The last 1.2 seconds of a stretch fade out: draw it that much longer than you use it.
# Ends with DRAFT HERE or STOPPED. Before that it names every stretch of the video that is almost black ("black_start:112.6"): there the band is silent, and
# lamps that play the song have nothing to play, so the shot has to show somebody instead. The song must be measured (song-visualizer\input\<song>.json) and the page must name the effect.
set -u
effect=${1:?the effect}
song=${2:?the song}
card=${3:-5060}
here=$(cd "$(dirname "$0")" && pwd)
studies='C:\Users\Khale\song-studies'
studies_copy="pc:C:/Users/Khale/song-studies"
videos='C:\Users\Khale\song-visualizer'
ffmpeg='C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
source "$here/again_on_pc.sh"
cd ~/projects/mvs-sp || exit 1
grep -q "scenes/$effect.js" song_visualizer/visualizer_page.html || { echo "STOPPED: the page does not name $effect"; exit 1; }

# 1. The files: the effect with the shared kits, the page, and the code of every other scene the page names and the folder lacks
on_pc=$(again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "dir /b $studies\\song_visualizer\\scenes\\*.js" | tr -d '\r')
printf '%s\n' "$on_pc" | grep -q '\.js$' || { echo "STOPPED: the PC did not name its scenes"; exit 1; }
files=()
while IFS= read -r file; do files+=("$file"); done < <(find song_visualizer/kit -maxdepth 1 -type f \( -name 'foldworld-*.js' -o -name 'sportfilm-*.js' -o -name 'dancing-*.js' -o -name song.js -o -name stage.js -o -name "$effect*.js" \))
while IFS= read -r file; do files+=("$file"); done < <(find song_visualizer/assets -maxdepth 1 -type f -name "$effect*")
files+=("song_visualizer/scenes/$effect.js")
while IFS= read -r named; do
  [ "$named" = "$effect" ] || printf '%s\n' "$on_pc" | grep -qxF "$named.js" && continue
  files+=("song_visualizer/scenes/$named.js")
  while IFS= read -r file; do files+=("$file"); done < <(find song_visualizer/kit -maxdepth 1 -type f -name "$named*.js")
done < <(grep -oE 'scenes/[A-Za-z0-9_-]+\.js' song_visualizer/visualizer_page.html | sed 's|scenes/||; s|\.js$||' | sort -u)
files+=(song_visualizer/held_pictures.mjs song_visualizer/render_visualizer.mjs song_visualizer/visualizer_page.html)
# One login for each folder: a login for each of eighty files took two minutes, and the PC refuses new logins after too many
for folder in song_visualizer song_visualizer/scenes song_visualizer/kit song_visualizer/assets; do
  in_folder=()
  for file in "${files[@]}"; do [ "${file%/*}" = "$folder" ] && in_folder+=("$file"); done
  [ ${#in_folder[@]} -eq 0 ] && continue
  again_on_pc scp -q "${in_folder[@]}" "$studies_copy/$folder/" || { echo "STOPPED: the files of $folder were not copied"; exit 1; }
done
ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist $studies\\temp\\$effect mkdir $studies\\temp\\$effect" > /dev/null
mkdir -p "temp/$effect"

# 2. The drawing; the full drawings this draft pauses go on whatever happens, and those that stood still before it stay so
name="RTX 5060"
[ "$card" = "3060" ] && name="RTX 3060"
pause_answer=$(bash "$here/pause_drawing.sh" "card-$card" < /dev/null) || { echo "STOPPED: the drawings on the card were not paused: $pause_answer"; exit 1; }
printf '%s\n' "$pause_answer"
case "$pause_answer" in *PAUSED:*) trap 'bash "$here/pause_drawing.sh" "card-$card" resume < /dev/null' EXIT ;; esac
draw() {      # <the video's name without .mp4> [more options of the drawing program]
  ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d $studies & set PATH=%PATH%;C:\\Users\\Khale\\AppData\\Local\\Microsoft\\WinGet\\Links& $videos\\node\\node.exe song_visualizer\\render_visualizer.mjs --song $videos\\$song.flac --features $videos\\input\\$song.json --scenes $effect --card \"$name\" --smear 2 ${2:-} --output temp\\$effect\\$1.mp4" 2>&1 | tr -d '\r' | tail -3
}
if [ -n "${4:-}" ]; then
  drawing_list=()
  for stretch in ${4//,/ }; do
    { answer=$(draw "part-$stretch" "--part $stretch"); printf '%s\n' "$answer"; case "$answer" in *" s of video in "*) echo "PART DRAWN: $stretch" ;; *) echo "STOPPED: $stretch was not drawn"; exit 1 ;; esac; } &
    drawing_list+=($!)
  done
  is_whole=yes
  for drawing in "${drawing_list[@]}"; do wait "$drawing" || is_whole=no; done
  [ "$is_whole" = yes ]
  exit
fi
# The older draft goes first and in a call of its own: when the connection breaks at the drawing, an old draft must not come back as the new one
draft_state() { again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "$1 if exist $studies\\temp\\$effect\\draft.mp4 (echo DRAFT THERE) else (echo NO DRAFT)" | tr -d '\r'; }
[ "$(draft_state "del /q $studies\\temp\\$effect\\draft*.mp4 2>nul &")" = "NO DRAFT" ] || { echo "STOPPED: the older draft on the PC was not deleted"; exit 1; }
draw draft
[ "$(draft_state "")" = "DRAFT THERE" ] || { echo "STOPPED: the PC drew no draft"; exit 1; }

# 3. The phone's copy and the sheets
again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "ver > nul" || { echo "STOPPED: the draft is drawn, the PC does not answer"; exit 1; }
ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d $studies\\temp\\$effect & $ffmpeg -nostdin -v error -y -i draft.mp4 -vf scale=1280:720 -c:v h264_nvenc -preset p6 -b:v 1850k -maxrate 2300k -bufsize 4M -c:a aac -b:a 160k -movflags +faststart draft-phone.mp4 & $ffmpeg -nostdin -v error -y -i draft-phone.mp4 -vf fps=1,scale=240:-1,tile=8x12 -frames:v 1 draft-sheet-1.jpg & $ffmpeg -nostdin -v error -y -ss 96 -i draft-phone.mp4 -vf fps=1,scale=240:-1,tile=8x12 -frames:v 1 draft-sheet-2.jpg"
for file in draft-phone.mp4 draft-sheet-1.jpg draft-sheet-2.jpg; do
  again_on_pc scp -q "$studies_copy/temp/$effect/$file" "temp/$effect/" || { echo "STOPPED: $file did not come back"; exit 1; }
done
echo "ALMOST BLACK, apart from the first and the last second:"
ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "cd /d $studies\\temp\\$effect & $ffmpeg -nostdin -hide_banner -i draft-phone.mp4 -vf scale=320:-1,blackdetect=d=0.4:pix_th=0.1 -an -f null - 2>&1" | tr '\r' '\n' | grep -o 'black_start.*'
echo "DRAFT HERE: ~/projects/mvs-sp/temp/$effect/draft-sheet-1.jpg, draft-sheet-2.jpg, draft-phone.mp4"
