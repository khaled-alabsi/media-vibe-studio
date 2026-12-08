#!/bin/zsh
# Sends a "blocked" message again after 5 min, 10 min, then every 2 min, and stops the moment the block is gone.
# Usage: remind_obs_permissions.sh <command that succeeds when the block is gone> <block message>
cd /Users/Khaled.Alabsi/projects/media-vibe-studio || exit 1
block_gone_check=$1
block_message=$2
started=$(date +%s)
echo "block gone now: $(zsh -c "$block_gone_check" >/dev/null 2>&1 && echo yes || echo no)"
for wait_seconds in 300 600 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120 120; do
  waited=0
  while (( waited < wait_seconds )); do
    if zsh -c "$block_gone_check" >/dev/null 2>&1; then
      echo "block is gone"
      exit 0
    fi
    sleep 10
    (( waited += 10 ))
  done
  minutes=$(( ($(date +%s) - started) / 60 ))
  python3 /Users/Khaled.Alabsi/.claude/skills/telegram-link/scripts/tg.py send --task video-maker \
    --about "Game recorder and avatar tool" --icon 🎬 "blocked, waiting ${minutes} min: ${block_message}"
done
echo "gave up after the last reminder"
exit 3
