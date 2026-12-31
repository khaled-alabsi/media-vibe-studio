# Read with `source` by the scripts that work on the PC. The PC's login service refuses every new login from this computer for some minutes when too many came at once,
# while the work there goes on. So one refused copy or question is no reason to give up hours of filming: it is asked again, once a minute.
# Usage: again_on_pc <command> [<argument> ...], for a command that may run twice: a copy, a question, a folder made. Never for the filming or the drawing itself.
AGAIN_TRIES=${AGAIN_TRIES:-20}                # so many minutes until it gives up
AGAIN_PAUSE_S=${AGAIN_PAUSE_S:-60}

# The machine that films and draws pictures, by its name in ~/.ssh/config: MVS_WORKER=pc-2 before a script's name sends its work to PC-2, whose only drive is C:
worker=${MVS_WORKER:-pc}
case "$worker" in
  pc) worker_drive="D:"; worker_python='C:\Users\Khale\mvs-server\.venv\Scripts\python' ;;
  *) worker_drive="C:"; worker_python="python" ;;
esac

again_on_pc() {
  local try
  for ((try = 1; try <= AGAIN_TRIES; try += 1)); do
    "$@" && return 0
    [ "$try" -lt "$AGAIN_TRIES" ] || break
    echo "the PC took no login, asked again in $AGAIN_PAUSE_S s ($try of $AGAIN_TRIES)" >&2
    sleep "$AGAIN_PAUSE_S"
  done
  return 1
}

# Usage: start_on_pc <file for its words> <command> [<argument> ...], for the work itself (filming, drawing, cutting out), which must never run twice at once.
# Each program says something in any case, the filming and the drawing "starts" as their first word. A command that said nothing at all never began,
# since the PC refused its login: only then it is asked again.
start_on_pc() {
  local said=$1 try
  shift
  for ((try = 1; try <= AGAIN_TRIES; try += 1)); do
    "$@" | tr -d '\r' | tee "$said"
    [ -s "$said" ] && return 0
    [ "$try" -lt "$AGAIN_TRIES" ] || break
    echo "the PC began nothing, asked again in $AGAIN_PAUSE_S s ($try of $AGAIN_TRIES)" >&2
    sleep "$AGAIN_PAUSE_S"
  done
  return 1
}
