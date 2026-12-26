#!/bin/bash
# Stops the picture server on the PC so that the RTX 5060 Ti is free for a video model, or starts it again.
# Usage: bash picture_server_on_pc.sh stop|start
# Ending its scheduled task leaves the server itself running with 11 GB on the card, so `stop` also ends the process that listens on its port.
# Ends with SERVER STOPPED, SERVER STARTED or STOPPED: <why>.
set -u
todo=${1:?stop or start}
on_pc() { ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "$1" | tr -d '\r'; }

case "$todo" in
  start)
    on_pc "schtasks /run /tn mvs-serve-8791" > /dev/null
    echo "SERVER STARTED" ;;
  stop)
    on_pc "schtasks /end /tn mvs-serve-8791" > /dev/null
    server=$(on_pc "netstat -ano | findstr 127.0.0.1:8791 | findstr LISTENING" | awk 'NR == 1 {print $NF}')
    if [ -n "$server" ]; then
      # the port could have been taken by something else since: only a Python of our own model server is ended
      on_pc "powershell -NoProfile -Command \"(Get-CimInstance Win32_Process -Filter 'ProcessId=$server').CommandLine\"" | grep -q "serve-models --port 8791" || { echo "STOPPED: port 8791 belongs to another program"; exit 1; }
      on_pc "taskkill /f /pid $server" > /dev/null
    fi
    for _ in 1 2 3 4 5 6; do
      used=$(on_pc "nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
      [ -n "$used" ] && [ "$used" -lt 4000 ] && { echo "SERVER STOPPED: the card holds $used MB"; exit 0; }
      sleep 5
    done
    echo "STOPPED: the card still holds ${used:-unknown} MB"
    exit 1 ;;
  *) echo "STOPPED: say stop or start"; exit 1 ;;
esac
