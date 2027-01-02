#!/bin/bash
# Moves the working folders of a finished film from this computer to the external drive in the PC: its pictures and clips, and its stills and drafts.
# Every file is copied, then compared by its content, and only a folder whose files are all equal there is deleted here.
# Usage, from the program folder: bash scripts/song-videos/store_film_folders.sh <song> <effect> [<folder of mvs-sp>]
# It refuses a film that still has a scene to film, or whose folder another film's list names. Ends with STORED or STOPPED.
# LATER=yes before the command stores a film that is filmed only later, when this computer's disk is nearly full.
# BACK=yes before the command brings a stored film back, before its first scene is filmed. Ends with BACK or STOPPED.
set -u
song=${1:?the song, such as rain-remembers-me}
effect=${2:?the effect, such as desertbloom}
sp_folder=${3:-$HOME/projects/mvs-sp}
lists=internal/works/song-visualizer
store='F:\network-drive\media-vibe-studio\run-folders\song-films'
here=$(cd "$(dirname "$0")" && pwd)
source "$here/again_on_pc.sh"

[ "${LATER:-no}" = yes ] || [ "${BACK:-no}" = yes ] || while read -r scene; do
  grep -qxF "$song $scene" temp/filming/filmed-scenes.txt || grep -qxF "$song $scene again" temp/filming/filmed-scenes.txt || { echo "STOPPED: $song still has the scene $scene to film"; exit 1; }
done < <(grep "^$song " "$lists/scenes-to-film.txt" | cut -d' ' -f2 | sort -u)
others=$(grep -l "sportfilm/$song/\|\.\./$song/" "$lists"/sport-style/*.json | grep -v "/$song.json")
[ -z "$others" ] || { echo "STOPPED: another film uses pictures of $song: $others"; exit 1; }

# The files of a folder with their fingerprints, one a line, the same way on both computers: fingerprint, a space, the path with /
list_here() { (cd "$1" && find . -type f ! -name .DS_Store -exec md5 -r {} + | sed 's# \./# #' | LC_ALL=C sort); }
list_there() {
  again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "powershell -NoProfile -Command \"[Console]::OutputEncoding = [Text.Encoding]::UTF8; \$top = '$1'; Get-ChildItem -LiteralPath \$top -Recurse -File -Force | ForEach-Object { (Get-FileHash -Algorithm MD5 -LiteralPath \$_.FullName).Hash.ToLower() + ' ' + \$_.FullName.Substring(\$top.Length + 1).Replace('\\', '/') }\"" | tr -d '\r' | LC_ALL=C sort
}

store_folder() {
  local folder=$1 target="$store\\$2" mine theirs missing
  [ -d "$folder" ] || { echo "there is no $folder"; return 0; }
  mine=$(list_here "$folder")
  [ -n "$mine" ] || { echo "$folder is empty"; return 0; }
  again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist $target mkdir $target" || return 1
  COPYFILE_DISABLE=1 tar -C "$folder" --no-xattrs --exclude .DS_Store -cf - . | ssh -o ConnectTimeout=20 -o BatchMode=yes pc "tar -xf - -C $target" || return 1
  theirs=$(list_there "$target")
  missing=$(LC_ALL=C comm -23 <(printf '%s\n' "$mine") <(printf '%s\n' "$theirs") | head -3) # a file only there is from an earlier store
  [ -z "$missing" ] || { echo "the copy of $folder is not equal: $missing"; return 1; }
  echo "equal: $(printf '%s\n' "$mine" | wc -l | tr -d ' ') files of $folder in $target"
  rm -r "$folder"
}

bring_folder_back() {
  local folder=$1 target="$store\\$2" mine theirs
  [ ! -e "$folder" ] || { echo "$folder is here already"; return 1; }
  theirs=$(list_there "$target")
  [ -n "$theirs" ] || { echo "nothing is stored in $target"; return 1; }
  mkdir -p "$folder"
  ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "tar -cf - -C $target ." | tar -C "$folder" -xf - || return 1
  mine=$(list_here "$folder")
  [ "$mine" = "$theirs" ] || { echo "the files that came back to $folder are not equal to the stored ones"; return 1; }
  echo "equal: $(printf '%s\n' "$mine" | wc -l | tr -d ' ') files back in $folder; the stored copy stays there"
}

if [ "${BACK:-no}" = yes ]; then
  bring_folder_back "$sp_folder/temp/sportfilm/$song" "$song-pictures-and-clips" || { echo "STOPPED: $song is not back"; exit 1; }
  echo "BACK $song"
  exit 0
fi

store_folder "$sp_folder/temp/sportfilm/$song" "$song-pictures-and-clips" || { echo "STOPPED: $song stays on this computer"; exit 1; }
store_folder "$sp_folder/temp/$effect" "$effect" || { echo "STOPPED: the stills of $effect stay on this computer"; exit 1; }
echo "STORED $song"
