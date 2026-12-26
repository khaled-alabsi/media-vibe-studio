#!/bin/bash
# Not in use: songs are drawn in full HD only, since the PC's disk runs out of space. Start it only when the owner asks for 8K again.
# Has the PC draw every accepted song's long video in 8K, one song per graphics card, from the list accepted-songs-8k.txt in
# internal/works/song-visualizer: one line per song, "<song> <effect>". Add a line whenever he accepts a song: a running copy of this script takes it up by itself.
# Usage: bash draw_accepted_songs_8k.sh <hours> [<card> ...]      (cards: 5060 and 3060, only 5060 when none is named)
# It ends after that time; what the PC draws then goes on. Name only cards that ~/.agents/resources.md gives you.
# It prints one line per event: STARTED, READY (drawn: check and upload it), FAILED, and DISK FULL when the PC's D: has no room. Start one copy only.
# On the PC each song is a scheduled task `loved-8k-<song>` with the log queue8k-<song>.log (render_8k_queue_pc.cmd).
set -u
folder="$(cd "$(dirname "$0")" && pwd)"
song_list="$folder/../../internal/works/song-visualizer/accepted-songs-8k.txt"
pc_folder='C:\Users\Khale\song-visualizer'
end_second=$(( $(date +%s) + $1 * 3600 ))
shift
[ $# -gt 0 ] || set -- 5060
told_list=" "

on_pc() { ssh -n -o ConnectTimeout=15 pc "$1" 2>/dev/null | tr -d '\r'; }

# Prints an event once: tell <event> <song> [<more words>]
tell() {
  case "$told_list" in *" $1:$2 "*) return ;; esac
  told_list="$told_list$1:$2 "
  echo "$1 $2 ${3:-}$(date '+%H:%M')"
}

# Prints the cards of this list's songs that are still being drawn. A drawing that loads holds almost no card memory yet, so the
# memory alone let a second song start on the same card. A song whose log says DONE has left its card.
find_drawing_cards() {
  on_pc "cd /d $pc_folder & findstr /c:\"8K queue\" /c:\" DONE\" /c:\"FAILED\" /c:\"STOPPED\" queue8k-*.log" \
    | awk 'NR == FNR { is_listed["queue8k-" $1 ".log"] = 1; next }
           { file = $0; sub(/:.*/, "", file) }
           !(file in is_listed) { next }
           / started / { card[file] = $NF; next }
           { delete card[file] }
           END { for (file in card) print card[file] }' "$song_list" -
}

# Prints the first named card that nobody uses. The 3060 also holds the screen (up to 640 MiB), and the 5060 packs the video of the song that the
# 3060 draws (about 1420 MiB); a drawing holds about 7000 MiB, and a model far more than 2000 MiB.
find_free_card() {
  local card_table card used_mib drawing_cards
  card_table="$(on_pc 'nvidia-smi --query-gpu=name,memory.used --format=csv,noheader,nounits')"
  drawing_cards="$(find_drawing_cards)"
  for card in "$@"; do
    case "$drawing_cards" in *"$card"*) continue ;; esac
    used_mib="$(printf '%s\n' "$card_table" | grep "$card" | sed 's/.*, *//')"
    if [ -n "$used_mib" ] && [ "$used_mib" -lt 2000 ]; then echo "$card"; return; fi
  done
}

# One drawing needs about 17 GB of the PC's main memory.
has_memory_for_a_drawing() {
  local free_gb
  free_gb="$(on_pc 'powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)"')"
  [ -n "$free_gb" ] && [ "$free_gb" -ge 18 ]
}

# Two drawings write about 2.3 GB each and an upload's marked copy takes up to 3.6 GB (the files of 2026-12-23 to 25), so 15 GB leaves room for all three.
has_disk_for_a_drawing() {
  local free_gb
  free_gb="$(on_pc 'powershell -NoProfile -Command "[int][math]::Floor((Get-PSDrive D).Free/1GB)"')"
  [ -n "$free_gb" ] || return 1
  [ "$free_gb" -ge 15 ] || { tell "DISK FULL" "$free_gb" "GB free on D: "; return 1; }
}

while [ "$(date +%s)" -lt "$end_second" ]; do
  # At most one start per round, so the card a drawing was just given is full before the next look. The PC not answering changes nothing.
  while read -r song effect; do
    [ -n "$song" ] || continue
    [ "$(on_pc 'echo here')" = "here" ] || break
    log="$(on_pc "type $pc_folder\\queue8k-$song.log")"
    if printf '%s' "$log" | grep -q -- "-8k DONE"; then tell READY "$song"; continue; fi
    if printf '%s' "$log" | grep -q "FAILED"; then tell FAILED "$song"; continue; fi
    # A log with no end line: this song is being drawn
    [ -z "$log" ] || continue
    card="$(find_free_card "$@")"
    [ -n "$card" ] || break
    has_memory_for_a_drawing || break
    has_disk_for_a_drawing || break
    bash "$folder/hold_pc_awake.sh" > /dev/null || echo "WARNING: the PC may fall asleep during $song"
    on_pc "schtasks /create /f /tn loved-8k-$song /sc once /st 23:59 /tr \"$pc_folder\\render_8k_queue_pc.cmd $song $card $song:$effect\" & schtasks /run /tn loved-8k-$song & schtasks /change /tn loved-8k-$song /disable" > /dev/null
    tell STARTED "$song" "on the $card "
    break
  done < "$song_list"
  sleep 60
done
echo "ENDED"
