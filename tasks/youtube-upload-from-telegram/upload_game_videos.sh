#!/bin/zsh
# Taken over from agent #8 at the owner's order: uploads the game benchmark long video and its Short, private with a
# publish time, once YouTube's rolling 24-hour upload limit frees a slot (the first of 7 Dec's uploads went up 08:53
# UTC). Waits until 08:55 UTC on 8 Dec, tries every 10 minutes until 12:55 UTC, one line per try.
# It uploads nothing while #8's own job (pid given as $1) still runs, so the two never upload the same video.
cd ~/projects/media-vibe-studio || exit 1
OTHER_PID="$1"
export YT_TAGS="Claude Haiku 5.5, game benchmark, AI game building, Claude, Anthropic, phone games, LLM benchmark, AI coding, browser games, WebGL"
START=$(date -j -u -f "%Y-%m-%dT%H:%M:%S" "2026-12-08T08:55:00" +%s)
END=$(( START + 4 * 3600 ))
echo "waiting until $(date -r $START) to upload; now $(date); #8's job pid ${OTHER_PID:-none}"
while [ $(date +%s) -lt $START ]; do sleep 60; done
if [ -n "$OTHER_PID" ] && kill -0 "$OTHER_PID" 2>/dev/null; then
  echo "$(date +%H:%M) #8's job $OTHER_PID still runs: not uploading, so no video goes up twice"; exit 2
fi

try() {  # video, title, publish time; prints the last line of the upload
  timeout 1200 .venv/bin/python scripts/youtube_upload.py upload "$1" "$2" tasks/youtube-upload-from-telegram/game-description.txt private "$3" 2>&1 \
    | grep -v -i "token\|secret" | tail -1
}
LONG_DONE=""
while [ $(date +%s) -lt $END ]; do
  if [ -z "$LONG_DONE" ]; then
    OUT=$(try output/studio-projects/game-benchmark-draft-two-by-two/full/video-22.mp4 \
      "How far can Claude Haiku 5.5 go building games? Four phone games tested" 2026-12-12T17:00:00Z)
    echo "$(date +%H:%M) long: $OUT"
    echo "$OUT" | grep -q "youtube.com\|youtu.be" && LONG_DONE=1
  fi
  if [ -n "$LONG_DONE" ]; then
    OUT=$(try output/studio-projects/game-benchmark-draft-two-by-two-short/full/video-10.mp4 \
      "Claude Haiku 5.5 built four phone games. How good are they? #Shorts" 2026-12-13T17:00:00Z)
    echo "$(date +%H:%M) short: $OUT"
    echo "$OUT" | grep -q "youtube.com\|youtu.be" && { echo "both uploaded"; exit 0; }
  fi
  sleep 600
done
echo "gave up at $(date): still refused"; exit 1
