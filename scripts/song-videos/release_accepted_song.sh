#!/bin/bash
# Does what follows the owner's "Accepted" on a song's long video, up to the look at its 8K version: the PC makes the watermarked copies, the short
# goes up for the next free song day, and the script waits until the PC has drawn the long video in 8K.
# Usage: bash release_accepted_song.sh <song> <effect> "<song title>" "<tags, comma>"
# Before it, add "<song> <effect>" to accepted-songs-8k.txt and keep draw_accepted_songs_8k.sh running. Several songs may run side by side.
# It ends with 8K READY (then: fetch_8k_check_pictures.sh, look, upload_long_song_8k.sh upload), or with STOPPED and the reason.
set -u
song="$1"
effect="$2"
folder="$(cd "$(dirname "$0")" && pwd)"
pc_folder='C:\Users\Khale\song-visualizer'

stop() { echo "STOPPED: $1"; exit 1; }
on_pc() { ssh -n -o ConnectTimeout=15 pc "$1" 2>/dev/null | tr -d '\r'; }

# Waits until a log on the PC holds one of the words: wait_for_log <log> <words, as grep -E takes them> <hours>; leaves the log in `log`
wait_for_log() {
  local end_second=$(( SECONDS + $3 * 3600 ))
  until log="$(on_pc "type $pc_folder\\$1")"; printf '%s' "$log" | grep -qE -- "$2"; do
    [ "$SECONDS" -gt "$end_second" ] && stop "$1 has no line with $2 after $3 hours"
    sleep 30
  done
}

bash "$folder/build_song_video_title.sh" "$song" "$3" || stop "the title is wrong"
grep -qx "$song $effect" "$folder/../../internal/works/song-visualizer/accepted-songs-8k.txt" || stop "\"$song $effect\" is not in accepted-songs-8k.txt"

# 1. The watermarked copies, made on the PC by a task that is switched off again at once
on_pc "schtasks /create /f /tn loved-marks-$song /sc once /st 23:59 /tr \"$pc_folder\\watermark_loved_song_pc.cmd $song $effect\" & schtasks /run /tn loved-marks-$song & schtasks /change /tn loved-marks-$song /disable"
sleep 10      # the task empties an older log first
wait_for_log "$song-marks.log" "MARKS DONE" 2

# 2. The short
bash "$folder/upload_loved_song.sh" "$song" "$effect" "$3" short "$4" || stop "the short is not up"

# 3. The long video in 8K
wait_for_log "queue8k-$song.log" "-8k DONE|FAILED" 12
printf '%s\n' "$log" | tail -3
printf '%s' "$log" | grep -q -- "-8k DONE" || stop "the PC did not draw $song in 8K"
echo "8K READY: $song $effect"
date
