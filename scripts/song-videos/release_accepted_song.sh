#!/bin/bash
# Does what follows the owner's "Accepted" on a song's videos: the PC makes the watermarked copies when the picture does not show PJ ABSI, then the short and the long video
# go up, each for its next free song day.
# Usage: bash release_accepted_song.sh <song> <effect> "<song title>" "<tags, comma>"
# Before it, add "<song> <effect>" to accepted-songs-8k.txt, the list of finished songs. Several songs may run side by side.
# It ends with RELEASED, or with STOPPED and the reason.
set -u
song="$1"
effect="$2"
folder="$(cd "$(dirname "$0")" && pwd)"
pc_folder='C:\Users\Khale\song-visualizer'

stop() { echo "STOPPED: $1"; exit 1; }
on_pc() { ssh -n -o ConnectTimeout=15 pc "$1" 2>/dev/null | tr -d '\r'; }

# Waits until a log on the PC holds one of the words: wait_for_log <log> <words, as grep -E takes them> <hours>
wait_for_log() {
  local end_second=$(( SECONDS + $3 * 3600 ))
  until on_pc "type $pc_folder\\$1" | grep -qE -- "$2"; do
    [ "$SECONDS" -gt "$end_second" ] && stop "$1 has no line with $2 after $3 hours"
    sleep 30
  done
}

bash "$folder/build_song_video_title.sh" "$song" "$3" || stop "the title is wrong"
grep -qx "$song $effect" "$folder/../../internal/works/song-visualizer/accepted-songs-8k.txt" || stop "\"$song $effect\" is not in accepted-songs-8k.txt"

# 1. The watermarked copies, only for a picture that does not show PJ ABSI, made on the PC by a task that is switched off again at once
watermark="$("$folder/../../.venv/bin/python" "$folder/song_watermark.py" needed "$effect")" || stop "it is not clear whether $effect needs a watermark"
if [ "$watermark" = yes ]; then
on_pc "schtasks /create /f /tn loved-marks-$song /sc once /st 23:59 /tr \"$pc_folder\\watermark_loved_song_pc.cmd $song $effect mvs\" & schtasks /run /tn loved-marks-$song & schtasks /change /tn loved-marks-$song /disable"
sleep 10      # the task empties an older log first
wait_for_log "$song-marks.log" "MARKS DONE" 2
fi

# 2. The short, then the long video
bash "$folder/upload_loved_song.sh" "$song" "$effect" "$3" short "$4" || stop "the short is not up"
bash "$folder/upload_long_song.sh" upload "$song" "$effect" "$3" "$4" || stop "the long video is not up"
echo "RELEASED: $song $effect"
date
