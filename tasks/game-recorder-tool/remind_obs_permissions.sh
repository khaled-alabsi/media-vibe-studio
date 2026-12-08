#!/bin/zsh
# Sends the "OBS waits for your permissions" block again after 5 min, 10 min, then every 2 min,
# and stops the moment OBS's remote control answers on port 4455 (the block is gone).
cd /Users/Khaled.Alabsi/projects/media-vibe-studio || exit 1
started=$(date +%s)
echo "watching port 4455: $(nc -z 127.0.0.1 4455 && echo open || echo closed)"
for wait_seconds in 300 600 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120; do
  waited=0
  while (( waited < wait_seconds )); do
    if nc -z 127.0.0.1 4455; then
      echo "OBS remote control answers: block is gone"
      exit 0
    fi
    sleep 10
    (( waited += 10 ))
  done
  minutes=$(( ($(date +%s) - started) / 60 ))
  python3 /Users/Khaled.Alabsi/.claude/skills/telegram-link/scripts/tg.py send --task video-maker \
    --about "Game recorder and avatar tool" --icon 🎬 \
    "blocked, waiting ${minutes} min: OBS is open on the Mac and waits on its first-start window - need: at the Mac, allow OBS the screen recording, camera and microphone permissions it asks for"
done
echo "gave up after the last reminder"
exit 3
