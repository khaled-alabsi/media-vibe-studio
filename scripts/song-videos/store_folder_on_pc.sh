# Read with `source` by the scripts that move folders between this computer and the external drive in the PC. Read again_on_pc.sh first, and set
# store='F:\<folder of the drive>'. Every file is compared by its content, and a folder is deleted here only when all of its files are equal there.

# The files of a folder with their fingerprints, one a line, the same way on both computers: fingerprint, a space, the path with /
list_here() {
  local fingerprint=(md5 -r) # the Mac's program; Windows and Linux have md5sum, which puts a space or a star before the path
  command -v md5 > /dev/null || fingerprint=(md5sum)
  (cd "$1" && find . -type f ! -name .DS_Store -exec "${fingerprint[@]}" {} + | sed -E 's# [ *]?\./# #' | LC_ALL=C sort)
}
list_there() {
  again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "powershell -NoProfile -Command \"[Console]::OutputEncoding = [Text.Encoding]::UTF8; \$top = '$1'; Get-ChildItem -LiteralPath \$top -Recurse -File -Force | ForEach-Object { (Get-FileHash -Algorithm MD5 -LiteralPath \$_.FullName).Hash.ToLower() + ' ' + \$_.FullName.Substring(\$top.Length + 1).Replace('\\', '/') }\"" | tr -d '\r' | LC_ALL=C sort
}

# Usage: store_folder <folder here> <its name in the store>   KEEP_HERE=yes before it copies and compares, and deletes nothing here
store_folder() {
  local folder=$1 target="$store\\$2" mine theirs missing
  [ -d "$folder" ] || { echo "there is no $folder"; return 0; }
  mine=$(list_here "$folder")
  [ -n "$mine" ] || { echo "$folder is empty"; return 0; }
  again_on_pc ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "if not exist $target mkdir $target" || return 1
  # The posix format marks a file name as UTF-8, so the PC writes an Arabic or Turkish name as it is
  COPYFILE_DISABLE=1 tar -C "$folder" --format=posix --no-xattrs --exclude .DS_Store -cf - . | ssh -o ConnectTimeout=20 -o BatchMode=yes pc "tar -xf - -C $target" || return 1
  theirs=$(list_there "$target")
  missing=$(LC_ALL=C comm -23 <(printf '%s\n' "$mine") <(printf '%s\n' "$theirs") | head -3) # a file only there is from an earlier store
  [ -z "$missing" ] || { echo "the copy of $folder is not equal: $missing"; return 1; }
  echo "equal: $(printf '%s\n' "$mine" | wc -l | tr -d ' ') files of $folder in $target"
  [ "${KEEP_HERE:-no}" = yes ] || rm -r "$folder"
}

# Usage: bring_folder_back <folder here> <its name in the store>
bring_folder_back() {
  local folder=$1 target="$store\\$2" mine theirs
  [ ! -e "$folder" ] || { echo "$folder is here already"; return 1; }
  theirs=$(list_there "$target")
  [ -n "$theirs" ] || { echo "nothing is stored in $target"; return 1; }
  mkdir -p "$folder"
  ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "tar -cf - -C $target ." | tar -C "$folder" -xf - || return 1
  mine=$(list_here "$folder")
  [ "$mine" = "$theirs" ] || { echo "the files that came back to $folder are not equal to the stored ones"; return 1; }
  echo "equal: $(printf '%s\n' "$mine" | wc -l | tr -d ' ') files back in $folder; the stored copy stays there"
}
