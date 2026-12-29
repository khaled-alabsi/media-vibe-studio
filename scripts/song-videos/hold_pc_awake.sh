#!/bin/bash
# Has the PC keep itself awake while it draws, films scenes, makes songs or makes dances, until 15 minutes after the last such job. Run it before you start a job there.
# Usage: bash hold_pc_awake.sh   It ends well only when Windows lists the hold.
here="$(cd "$(dirname "$0")" && pwd)"
script='C:\Users\Khale\song-visualizer\keep_awake_while_working.ps1'

scp -q "$here/keep_awake_while_working.ps1" pc:C:/Users/Khale/song-visualizer/ || { echo "STOPPED: the PC was not reached"; exit 1; }
# A copy that runs already is ended first, or an older text of it would go on and hold for fewer kinds of work. The ping is a pause of
# 3 seconds: a copy that starts while the one before it still ends finds the place taken and goes away
ssh -n -o ConnectTimeout=15 pc "schtasks /end /tn keep-awake-work & ping -n 4 127.0.0.1 >nul & schtasks /create /f /tn keep-awake-work /sc once /st 23:59 /tr \"powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File $script\" & schtasks /run /tn keep-awake-work & schtasks /change /tn keep-awake-work /disable" > /dev/null
# A PC with busy disks needs up to a minute to start the script
for _ in {1..20}; do
  sleep 3
  if ssh -n -o ConnectTimeout=15 pc "powercfg /requests" | tr -d '\r' | sed -n '/^SYSTEM:/,/^AWAYMODE:/p' | grep -qi powershell; then echo "the PC stays awake while it works"; exit 0; fi
done
echo "STOPPED: Windows does not list the hold, the PC may fall asleep"
exit 1
