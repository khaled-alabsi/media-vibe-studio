# Read with `source` by the scripts that send an effect to the PC: an effect can draw with the kits and the scene of another one, and those have to travel with it.
# Usage: imported_files <scene file, such as song_visualizer/scenes/silkhall.js>
# Prints the scene and every file of the project it imports, also those the imported ones import, each once.
imported_files() {
  local files=("$1") number=0 file folder parent name known is_known
  while [ "$number" -lt "${#files[@]}" ]; do
    file=${files[$number]}
    number=$((number + 1))
    [ -f "$file" ] || { echo "STOPPED: $file is imported and does not exist" >&2; return 1; }
    printf '%s\n' "$file"
    folder=${file%/*}
    case "$folder" in */*) parent="${folder%/*}/" ;; *) parent="" ;; esac
    while IFS= read -r name; do
      case "$name" in ../*) name="$parent${name#../}" ;; *) name="$folder/${name#./}" ;; esac
      is_known=no
      for known in "${files[@]}"; do [ "$known" = "$name" ] && is_known=yes; done
      [ "$is_known" = yes ] || files+=("$name")
    done < <(grep -E '^(import|export|\}).*"\.[^"]*\.js"' "$file" | sed -E 's/.*"(\.[^"]*\.js)".*/\1/')
  done
}
