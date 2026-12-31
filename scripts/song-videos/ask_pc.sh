# To be read by another script (`. "$folder/ask_pc.sh"`), never started by itself.
# The PC answers no login for some minutes while a film's model fills its memory, also in the middle of a script that asked it before. ssh then ends with 255.
#   ask_pc <command for the PC>       runs it there; when the login failed, it waits until the PC answers (wait_for_pc.sh) and sends the command again
#   send_to_pc <file> <pc:place>      copies a file there the same way
# A command that may have begun before the line broke is sent again whole, so give it only work that can be done twice.
ASK_PC_FOLDER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASK_PC_TIMES="${ASK_PC_TIMES:-5}"

run_until_pc_answers() {
  local time_number code
  for ((time_number = 1; time_number <= ASK_PC_TIMES; time_number++)); do
    "$@"
    code=$?
    [ "$code" = 255 ] || return "$code"
    bash "$ASK_PC_FOLDER/wait_for_pc.sh" >&2 || return 255
  done
  return 255
}
ask_pc() { run_until_pc_answers ssh -n -o ConnectTimeout=20 -o BatchMode=yes pc "$1" | tr -d '\r'; }
send_to_pc() { run_until_pc_answers scp -q -o ConnectTimeout=20 -o BatchMode=yes "$1" "$2"; }
