#!/bin/bash
# Has the PC keep itself awake while it draws, films scenes, makes songs or dances, or sends a video that goes up, until 15 minutes after the last such job.
# Run it before you start a job there.
# Usage: bash hold_pc_awake.sh   It ends well only when Windows lists the hold.
here="$(cd "$(dirname "$0")" && pwd)"
there='C:\Users\Khale\song-visualizer'
source "$here/again_on_pc.sh"

again_on_pc scp -q "$here/keep_awake_while_working.ps1" "$here/renew_keep_awake_pc.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "STOPPED: the PC was not reached"; exit 1; }
# Never end the running copy from here: the PC falls asleep in the seconds before the next one starts. This script stays awake for both
again_on_pc ssh -n -o ConnectTimeout=15 pc "powershell -NoProfile -ExecutionPolicy Bypass -File $there\\renew_keep_awake_pc.ps1" > /dev/null || { echo "STOPPED: the PC may fall asleep, its hold was not renewed"; exit 1; }
for _ in {1..20}; do
  if ssh -n -o ConnectTimeout=15 pc "powercfg /requests" | tr -d '\r' | sed -n '/^SYSTEM:/,/^AWAYMODE:/p' | grep -qi powershell; then echo "the PC stays awake while it works"; exit 0; fi
  sleep 3
done
echo "STOPPED: Windows does not list the hold, the PC may fall asleep"
exit 1
