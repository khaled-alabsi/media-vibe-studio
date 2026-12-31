#!/bin/bash
# Runs a small YouTube step (a thumbnail, a playlist, the calendar) and, when YouTube refuses it because the day's allowance is used up, waits until the
# allowance opens again and runs it once more. Small questions still pass when only a little of the allowance is left, so asking before the step is not enough.
# Usage, from the program folder: bash scripts/song-videos/when_youtube_allows.sh <command> [<its words> ...]
# It ends as the command ended. A step that was refused twice, or failed for another reason, leaves a line that begins with WARNING.
set -u
[ "$#" -ge 1 ] || { echo "STOPPED: name the command"; exit 1; }
waiter="${YOUTUBE_WAITER:-.venv/bin/python scripts/song-videos/wait_for_youtube_allowance.py}"
for time_number in 1 2; do
  answer="$("$@" 2>&1)"
  code=$?
  [ "$code" = 0 ] && { printf '%s\n' "$answer"; exit 0; }
  printf '%s\n' "$answer" | grep -q quotaExceeded || break
  [ "$time_number" = 2 ] || $waiter --refused || break
done
printf '%s\n' "$answer" | tail -3
echo "WARNING: this step is still to do: $*"
exit "$code"
