#!/bin/bash
# Build a Studio project's video in the program's container on another Linux machine with Docker, for a machine whose own disk or memory is too
# small for it. It copies the project there, runs the build, waits for its end and brings the finished video back. The run folder stays there.
#
#   bash scripts/build_in_container.sh <user@address> <folder there> <model server's /v1 address> <project folder> <video number> [build options]
#   bash scripts/build_in_container.sh anna@192.168.1.20 /data/mvs http://192.168.1.20:8791/v1 output/my-video 1 --voice-only
#
# In the folder there, `downloaded/` holds the files `mvs fetch-assets` fetches. The image is fetched first, by hand:
#   docker pull ghcr.io/khaled-alabsi/media-vibe-studio:latest
# Settings: MVS_SSH_KEY names the SSH key's file, MVS_CONTAINER_MEMORY (5g) and MVS_CONTAINER_CPUS (8) what the build may take.
# The container uses that machine's own network, so a model server that lets only the home network in answers it too.
set -euo pipefail
export PATH="/opt/homebrew/bin:$PATH"                     # an agent's background shell on a Mac lacks it

if [ "$#" -lt 5 ]; then
    sed -n '2,12p' "$0"
    exit 2
fi
machine="$1"; remote_dir="$2"; model_url="$3"; project_dir="${4%/}"; video_number="$5"
shift 5
image=ghcr.io/khaled-alabsi/media-vibe-studio:latest
name=$(basename "$project_dir")
container="mvs-build-$name"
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

# 1. What the build reads: the project, the sound library's list with this project's track, and how names are spoken
music=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["music"])' "$project_dir/project.json")
track="assets/sound/music/$music.mp3"
test -s "$track" || { echo "the project's music is not in the library: $track" >&2; exit 1; }
on_machine "mkdir -p '$remote_dir/output/$name' '$remote_dir/sound' '$remote_dir/cache'"
copy --exclude full "$project_dir/" "$machine:$remote_dir/output/$name/"
copy assets/sound/index.json "$track" "$machine:$remote_dir/sound/"
copy assets/pronunciations "$machine:$remote_dir/"

# 2. The build, in a container of its own; an earlier one of the same project that has ended makes room
on_machine "docker rm '$container' 2>/dev/null || true"
on_machine "docker run -d --name '$container' --network host \
    --memory '${MVS_CONTAINER_MEMORY:-5g}' --cpus '${MVS_CONTAINER_CPUS:-8}' --shm-size 1g \
    -e PYTHONUNBUFFERED=1 \
    -e PB_PROVIDERS__SPEECH__URL='$model_url' \
    -e PB_PROVIDERS__TRANSCRIPTION__URL='$model_url' \
    -e PB_PROVIDERS__BACKGROUND_REMOVAL__URL='$model_url' \
    -v '$remote_dir/output:/app/output' \
    -v '$remote_dir/cache:/app/.cache' \
    -v '$remote_dir/downloaded:/app/assets/downloaded' \
    -v '$remote_dir/pronunciations:/app/assets/pronunciations:ro' \
    -v '$remote_dir/sound/index.json:/app/assets/sound/index.json:ro' \
    -v '$remote_dir/sound/$music.mp3:/app/$track:ro' \
    '$image' python main.py build --project 'output/$name/project.json' --output 'output/$name/full/video-$video_number.mp4' $*" > /dev/null
echo "$(date +%H:%M:%S) the build of $name runs on $machine as $container"

# 3. Its end: the log's last lines, and the finished video
exit_code=$(on_machine "docker wait '$container'")
on_machine "docker logs --tail 40 '$container' 2>&1"
if [ "$exit_code" != 0 ]; then
    echo "$(date +%H:%M:%S) the build ended with $exit_code; its whole log: docker logs $container" >&2
    exit "$exit_code"
fi
mkdir -p "$project_dir/full"
if on_machine "test -s '$remote_dir/output/$name/full/video-$video_number.mp4'"; then
    copy "$machine:$remote_dir/output/$name/full/video-$video_number.*" "$project_dir/full/"
    echo "$(date +%H:%M:%S) $project_dir/full/video-$video_number.mp4"
fi
