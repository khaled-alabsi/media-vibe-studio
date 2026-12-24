#!/bin/bash
# Has the PC keep itself awake while it draws, makes songs or makes dances, until 15 minutes after the last such job. Run it before you start a job there.
# Usage: bash hold_pc_awake.sh   It ends well only when Windows lists the hold.
here="$(cd "$(dirname "$0")" && pwd)"
script='C:\Users\Khale\song-visualizer\keep_awake_while_working.ps1'

scp -q "$here/keep_awake_while_working.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "STOPPED: the PC was not reached"; exit 1; }
ssh -n -o ConnectTimeout=15 pc "schtasks /create /f /tn keep-awake-work /sc once /st 23:59 /tr \"powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File $script\" & schtasks /run /tn keep-awake-work & schtasks /change /tn keep-awake-work /disable" > /dev/null
for _ in 1 2 3 4 5 6; do
  sleep 3
  if ssh -n -o ConnectTimeout=15 pc "powercfg /requests" | tr -d '\r' | sed -n '/^SYSTEM:/,/^AWAYMODE:/p' | grep -qi powershell; then echo "the PC stays awake while it works"; exit 0; fi
done
echo "STOPPED: Windows does not list the hold, the PC may fall asleep"
exit 1
