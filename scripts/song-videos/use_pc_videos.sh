# Sourced by the two upload scripts: lets scripts/youtube_upload.py and the video drive's copy tool read the PC's videos over SSH, given as pc:<path>,
# with nothing saved on this machine. It puts the reader script on the PC, and says where the PC's Python and ffprobe are.
export MVS_REMOTE_READER="C:/Users/Khale/song-visualizer/read_file_part.py"
export MVS_REMOTE_PYTHON="C:/Users/Khale/AppData/Local/Programs/Python/Python312/python.exe"
export MVS_REMOTE_FFPROBE="C:/Users/Khale/AppData/Local/Microsoft/WinGet/Links/ffprobe.exe"

prepare_pc_reader() {
  scp -q -o BatchMode=yes -o ConnectTimeout=15 "$HOME/projects/media-vibe-studio/scripts/read_file_part.py" "pc:$MVS_REMOTE_READER"
}

# is_on_pc <path on the PC>: says whether the PC has that file, and that it is not empty
is_on_pc() {
  local size
  size="$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 pc "$MVS_REMOTE_PYTHON" "$MVS_REMOTE_READER" "$1" size 2>/dev/null | tr -d '\r')"
  [ "${size:-0}" -gt 0 ] 2>/dev/null
}

# A finished sleep video waits on the large video drive for its upload (make_hours_on_pc.sh moves it there), or lies where it was made
SLEEP_VIDEO_WAITING_FOLDER="E:/media-vibe-studio/waiting-for-upload/sleep-videos"
SLEEP_VIDEO_MADE_FOLDER="D:/sleep-videos"

# find_sleep_video <name>: prints the path of the finished video on the PC; it prints nothing and fails when no drive holds it
find_sleep_video() {
  local place
  for place in "$SLEEP_VIDEO_WAITING_FOLDER" "$SLEEP_VIDEO_MADE_FOLDER"; do
    is_on_pc "$place/$1.mp4" && { printf '%s\n' "$place/$1.mp4"; return 0; }
  done
  return 1
}
