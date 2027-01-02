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

source "$here/store_folder_on_pc.sh"

if [ "${BACK:-no}" = yes ]; then
  bring_folder_back "$sp_folder/temp/sportfilm/$song" "$song-pictures-and-clips" || { echo "STOPPED: $song is not back"; exit 1; }
  echo "BACK $song"
  exit 0
fi

store_folder "$sp_folder/temp/sportfilm/$song" "$song-pictures-and-clips" || { echo "STOPPED: $song stays on this computer"; exit 1; }
store_folder "$sp_folder/temp/$effect" "$effect" || { echo "STOPPED: the stills of $effect stay on this computer"; exit 1; }
echo "STORED $song"
