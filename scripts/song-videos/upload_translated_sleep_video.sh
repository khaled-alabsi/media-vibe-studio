#!/bin/bash
# Uploads the Arabic or the Turkish version of a sleep video to the channel of its language: a video of its own, with its own picture, its own sound,
# and a title and text in that language.
# Usage, from anywhere: bash upload_translated_sleep_video.sh try|upload <name> [<name> ...]
#   `try` checks everything and prints the channel, the title, the tags and the day; nothing goes out.
# It needs for each: the entry with its "language" and "title" in internal/works/song-visualizer/sleep-video-texts.json and its text (write_sleep_texts.py <name>),
# youtube/<name>-sleeploop-thumbnail.jpg, the line "<name> sleeploop" in accepted-sleep-videos.txt, and the finished <name>.mp4 on the PC,
# where find_sleep_video looks for it (use_pc_videos.sh).
# Each takes the next day of that channel with no sleep video. It goes without an end logo, whose sound would wake a sleeper.
# The raw copy for the video drive is stored later, by upload_songs_to_studio.py copies.
# It ends with ALL UPLOADED, or STOPPED and the reason: YouTube then takes no more, and the ones after it would fail too.
set -u
export PATH="/opt/homebrew/bin:$PATH"

stop() { echo "STOPPED: $1"; exit 1; }

[ "$#" -ge 2 ] && { [ "$1" = try ] || [ "$1" = upload ]; } || stop "say: try|upload <name> [<name> ...]"
job="$1"
shift
folder="$(cd "$(dirname "$0")" && pwd)"
cd "$HOME/projects/media-vibe-studio" || exit 1
visualizer="internal/works/song-visualizer"
. "$folder/use_pc_videos.sh"
export YT_STYLE=sleep-loop YT_ASKED_FOR=yes YT_CHECKED=yes YT_ARCHIVE=no
show() { .venv/bin/python scripts/song-videos/write_sleep_texts.py --show "$1" "$2"; }
wait_for_allowance() { .venv/bin/python scripts/song-videos/wait_for_youtube_allowance.py "$@"; }
# The next day of the channel with no sleep video, as `public_at`
find_day() {
  days="$(.venv/bin/python internal/works/upload-schedule/upload_schedule.py free-day --kind long --sleep --plan "$YT_CHANNEL:0")"
  public_at="$(printf '%s\n' "$days" | grep "^$YT_CHANNEL" | grep -oE '20[0-9-]+T[0-9:]+Z')"
  [ -n "$public_at" ] || { printf '%s\n' "$days"; stop "no free day for $name"; }
}
# Sends the video for that day: `answer` holds what YouTube said, `video_id` is empty when it refused
send_video() {
  answer="$(.venv/bin/python scripts/youtube_upload.py upload "pc:$video" "$title" "$text" private "$public_at" 2>&1)"
  video_id="$(printf '%s\n' "$answer" | grep -oE '(watch\?v=|youtu\.be/)[A-Za-z0-9_-]{11}' | tail -1 | tail -c 12)"
}
prepare_pc_reader || stop "the PC does not answer"

for name in "$@"; do
  # 1. Everything it needs is there before anything goes out
  YT_CHANNEL="$(show channel "$name")" || stop "$name has no channel"
  YT_LANGUAGE="$(show language "$name")" || stop "$name has no language"
  title="$(show title "$name")" || stop "$name has no title"
  YT_TAGS="$(show tags "$name")" || stop "$name has no tags"
  YT_MADE_FOR_KIDS="$(show kids "$name")" || stop "it is not clear whether $name is made for children"
  playlist="$(show playlist "$name")" || stop "$name has no playlist"
  playlist_text="$(show playlist-text "$name")" || stop "$name has no playlist"
  export YT_CHANNEL YT_LANGUAGE YT_TAGS YT_MADE_FOR_KIDS
  text="$visualizer/youtube/$name-sleeploop.txt"
  thumbnail="$visualizer/youtube/$name-sleeploop-thumbnail.jpg"
  for file in "$text" "$thumbnail"; do [ -s "$file" ] || stop "$file is missing"; done
  grep -qx "$name sleeploop" "$visualizer/accepted-sleep-videos.txt" || stop "\"$name sleeploop\" is not in accepted-sleep-videos.txt"
  video="$(find_sleep_video "$name")" || stop "$name.mp4 is not on the PC, or the PC broke off while it looked for it"

  # 2. The day, then the video
  [ "$job" = try ] || bash "$folder/wait_for_other_videos.sh" || stop "another video still goes up first"
  [ "$job" = try ] || wait_for_allowance || stop "YouTube does not answer"
  find_day
  if [ "$job" = try ]; then
    printf 'READY %s for %s at %s\n %s\n %s\n for children: %s\n %s\n' "$name" "$YT_CHANNEL" "$public_at" "$title" "$YT_TAGS" "$YT_MADE_FOR_KIDS" "$playlist"
    continue
  fi
  send_video
  if [ -z "$video_id" ] && printf '%s\n' "$answer" | grep -q quotaExceeded; then
    wait_for_allowance --refused && find_day && send_video
  fi
  [ -n "$video_id" ] || { printf '%s\n' "$answer" | tail -15; stop "no video id for $name"; }
  echo "LONG https://www.youtube.com/watch?v=$video_id at $public_at $title"
  printf '%s\n' "$answer" | grep "location"

  # 3. Its thumbnail, its playlist and the calendar
  bash "$folder/when_youtube_allows.sh" .venv/bin/python scripts/youtube_upload.py thumbnail "$video_id" "$thumbnail"
  bash "$folder/when_youtube_allows.sh" .venv/bin/python scripts/youtube_upload.py playlist "$video_id" "$playlist" "$playlist_text"
  bash "$folder/when_youtube_allows.sh" .venv/bin/python internal/works/upload-schedule/upload_schedule.py refresh
done
[ "$job" = try ] && { echo "TRY ENDED"; exit 0; }
echo "ALL UPLOADED"
