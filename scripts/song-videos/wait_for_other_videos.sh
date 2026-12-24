#!/bin/bash
# Holds a song's upload while a video that is not music is ready for Media Vibe Studios: such a video goes up before every song.
# Whoever has one ready makes the empty file output/ready-to-upload/OTHER-VIDEO-FIRST, uploads after the song that runs now has ended, and deletes the file.
# Both song upload scripts call this before each song. It ends as soon as the file is gone, and with an error after 12 hours.
set -u
hold_file="$HOME/projects/media-vibe-studio/output/ready-to-upload/OTHER-VIDEO-FIRST"
[ -e "$hold_file" ] && echo "HELD: another video goes up first, $(date '+%H:%M')"
while [ -e "$hold_file" ]; do
  [ "$SECONDS" -gt 43200 ] && { echo "the other video was not uploaded within 12 hours"; exit 1; }
  sleep 30
done
exit 0
