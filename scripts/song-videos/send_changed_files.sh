# Read with `source` by the scripts that bring many files to the PC: asks the PC once which files it has, and sends the others in one connection.
# Usage: send_changed_files <folder on the PC, such as C:\Users\Khale\song-visualizer\song_visualizer> <file> [<file> ...]   (from the folder the names start in)
# It ends well only when every file is equal on both sides. A lost connection costs only the files that were not there yet: it asks again and goes on.
SEND_TRIES=${SEND_TRIES:-6}
SEND_PAUSE_S=${SEND_PAUSE_S:-30}

send_changed_files() {
  local far_folder=$1 try answer hash file sent=0
  shift
  local changed
  for ((try = 1; try <= SEND_TRIES; try += 1)); do
    # 1. What the PC holds: one line `<hash> <file>` for each file it has, and END, without which the answer was cut off
    answer=$(printf '%s\n' "$@" | ssh -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o BatchMode=yes pc \
      "powershell -NoProfile -Command \"Set-Location '$far_folder'; \$input | ForEach-Object { if (Test-Path -LiteralPath \$_) { (Get-FileHash -Algorithm SHA1 -LiteralPath \$_).Hash.ToLower() + ' ' + \$_ } }; 'END'\"" | tr -d '\r')
    if printf '%s\n' "$answer" | grep -qx END; then
      # 2. The files that differ or are missing there
      changed=()
      while read -r hash file; do
        printf '%s\n' "$answer" | grep -qxF "$hash $file" || changed+=("$file")
      done < <(shasum "$@")
      [ "${#changed[@]}" -eq 0 ] && { echo "$# files equal on the PC, $sent sent"; return 0; }
      # 3. They travel as one stream; the next round asks for the hashes again
      echo "sends ${#changed[@]} of $# files"
      COPYFILE_DISABLE=1 tar --no-xattrs -cf - "${changed[@]}" | ssh -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4 -o BatchMode=yes pc "tar -xf - -C $far_folder" \
        && { sent=$((sent + ${#changed[@]})); continue; }
    fi
    [ "$try" -lt "$SEND_TRIES" ] || break
    echo "the PC did not answer or the connection broke, asked again in $SEND_PAUSE_S s ($try of $SEND_TRIES)" >&2
    sleep "$SEND_PAUSE_S"
  done
  return 1
}
