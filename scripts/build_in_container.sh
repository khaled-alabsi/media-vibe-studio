#!/bin/bash
# Build a Studio project's video in a container on another Linux machine with Docker, for a machine whose own disk or memory is too small
# for it. It sends this program and the project there, runs the build, waits for its end and brings the finished video back. The run folder
# stays there.
#
#   bash scripts/build_in_container.sh <user@address> <folder there> <model server's /v1 address> <project folder> <video number> [build options]
#   bash scripts/build_in_container.sh anna@192.168.1.20 /data/mvs http://192.168.1.20:8791/v1 output/my-video 1 --voice-only
#
# The container holds only the tools (the stage `tools` of the Containerfile, made there at the first call, about 3 GB); the program's files are
# mounted, so a change here is in the next build. `assets/downloaded/` here has to be filled (`mvs fetch-assets`).
# Settings: MVS_SSH_KEY names the SSH key's file; MVS_CONTAINER_MEMORY (5g) and MVS_CONTAINER_CPUS (8) say what the build may take.
# The container uses that machine's own network, so a model server that lets only the home network in answers it too.
set -euo pipefail
export PATH="/opt/homebrew/bin:$PATH"                     # an agent's background shell on a Mac lacks it

if [ "$#" -lt 5 ]; then
    sed -n '2,13p' "$0"
    exit 2
fi
machine="$1"; remote_dir="$2"; model_url="$3"; project_dir="${4%/}"; video_number="$5"
shift 5
image=mvs-tools
SPARE_ROOM_KB=204800                                      # 200 MB stay free here after the finished video came back
name=$(basename "$project_dir")
container="mvs-build-$name"
program_dir="$remote_dir/program"
ssh_options=(-o BatchMode=yes -o ServerAliveInterval=30)
if [ -n "${MVS_SSH_KEY:-}" ]; then
    ssh_options+=(-i "$MVS_SSH_KEY")
fi

on_machine() {
    ssh -n "${ssh_options[@]}" "$machine" "$1"
}

copy() {
    rsync -rlt -e "ssh ${ssh_options[*]}" "$@"
}

# 1. What the build reads: the program with this project's music alone, the downloaded fonts and maps, and the project
music=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["music"])' "$project_dir/project.json")
track="assets/sound/music/$music.mp3"
test -s "$track" || { echo "the project's music is not in the library: $track" >&2; exit 1; }
on_machine "mkdir -p '$program_dir/assets/sound/music' '$program_dir/assets/downloaded' '$program_dir/output/$name'"
copy --relative --exclude __pycache__ --exclude .DS_Store --exclude '/settings/*.local.json' --exclude '/assets/downloaded/' --exclude '/assets/sound/music/' \
    --exclude '/agent-context/styles/examples/' main.py pyproject.toml requirements.txt package.json package-lock.json Containerfile \
    src renderer renderer_web agent-context schemas settings scripts voices assets studio/server "$machine:$program_dir/"
copy --exclude /models --exclude /piper --exclude /kokoro --exclude /highway --exclude /poker assets/downloaded/ "$machine:$program_dir/assets/downloaded/"
copy "$track" "$machine:$program_dir/assets/sound/music/"
copy --exclude full "$project_dir/" "$machine:$program_dir/output/$name/"
if [ -s "$project_dir/flow/version-of.md" ]; then          # a new version is only built where the finished video it names is there too
    finished_video=$(head -n 1 "$project_dir/flow/version-of.md" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
    # one that was built there is there already, in a folder that belongs to the container and takes no copy
    if [ -f "$project_dir/$finished_video" ] && ! on_machine "test -s '$program_dir/output/$name/$finished_video'"; then
        (cd "$project_dir" && copy --relative "./$finished_video" "$machine:$program_dir/output/$name/")
    fi
fi
echo "$(date +%H:%M:%S) the program and $name are on $machine"

# 2. The tools, made once; Docker keeps them until the requirements change
on_machine "cd '$program_dir' && docker build -q -t $image --target tools -f Containerfile ."

# 3. The build, in a container of its own; an earlier one of the same project that has ended makes room
on_machine "docker rm '$container' 2>/dev/null || true"
on_machine "docker run -d --name '$container' --network host \
    --memory '${MVS_CONTAINER_MEMORY:-5g}' --cpus '${MVS_CONTAINER_CPUS:-8}' --shm-size 1g \
    -e PYTHONUNBUFFERED=1 \
    -e PB_PROVIDERS__SPEECH__URL='$model_url' \
    -e PB_PROVIDERS__TRANSCRIPTION__URL='$model_url' \
    -e PB_PROVIDERS__BACKGROUND_REMOVAL__URL='$model_url' \
    -v '$program_dir:/app' \
    -v mvs-tools-node:/app/node_modules \
    $image python main.py build --project 'output/$name/project.json' --output 'output/$name/full/video-$video_number.mp4' $*" > /dev/null
echo "$(date +%H:%M:%S) the build of $name runs on $machine as $container"

# 4. Its end: the log's last lines, and the finished video
exit_code=$(on_machine "docker wait '$container'")
on_machine "docker logs --tail 40 '$container' 2>&1"
if [ "$exit_code" != 0 ]; then
    echo "$(date +%H:%M:%S) the build ended with $exit_code; its whole log: docker logs $container" >&2
    exit "$exit_code"
fi
mkdir -p "$project_dir/full"
video_there="$program_dir/output/$name/full/video-$video_number.mp4"
if on_machine "test -s '$video_there'"; then
    video_kb=$(on_machine "du -k '$video_there' | cut -f1")
    free_kb=$(df -Pk "$project_dir/full" | awk 'NR == 2 {print $4}')
    if [ "$free_kb" -lt $((video_kb + SPARE_ROOM_KB)) ]; then
        echo "$(date +%H:%M:%S) the video is finished and stays on $machine, since this disk has only $((free_kb / 1024)) MB free: $video_there"
        exit 0
    fi
    copy "$machine:$program_dir/output/$name/full/video-$video_number.*" "$project_dir/full/"
    echo "$(date +%H:%M:%S) $project_dir/full/video-$video_number.mp4"
fi
