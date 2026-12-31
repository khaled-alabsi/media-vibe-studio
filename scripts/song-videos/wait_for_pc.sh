#!/bin/bash
# Waits until the PC answers a login. While its memory is full of a film's model, the PC opens the connection and answers nobody for some minutes:
# a script that asks it only once then takes a busy PC for a full or a broken one.
# Usage: bash scripts/song-videos/wait_for_pc.sh [times to ask, 40 when left out] [seconds between two times, 30 when left out]
# It ends with 0 when the PC answered, and with 1 and a line that begins with STOPPED when it never did.
set -u
time_count="${1:-40}"
pause_s="${2:-30}"
for ((time_number = 1; time_number <= time_count; time_number++)); do
  said="$(ssh -n -o ConnectTimeout=25 -o BatchMode=yes pc "echo ANSWERS" 2> /dev/null | tr -d '\r ')"
  [ "$said" = ANSWERS ] && exit 0
  [ "$time_number" = 1 ] && echo "waits for the PC's answer since $(date +%H:%M)"
  [ "$time_number" = "$time_count" ] || sleep "$pause_s"
done
echo "STOPPED: the PC did not answer $time_count times"
exit 1
