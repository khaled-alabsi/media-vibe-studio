# Measure the song

1. Have the song in `internal/works/song-library/<song>/`: the sound file, `lyrics.txt`, and `<song>.abc`, its score.
2. Measure it and bring it to the PC. The program finds the beats, the kicks, the loud parts and the drops:

   ```bash
   bash scripts/song-videos/bring_song_to_pc.sh <song>
   ```

3. Read the printed pace against the score. A fast song is easily heard a third too slow.
4. Take the second of each part from the sung lines, never from the score: a song can have a bar or a whole part more or less than its score, and
   every later picture then comes seconds too early or too late. Listen yourself to each line the tool marks with `?`:

   ```bash
   .venv/bin/python scripts/song-videos/find_sung_lines.py internal/works/song-library/<song>/<song>.flac internal/works/song-library/<song>/lyrics.txt
   ```

**Go on when** the pace is right and you have the second of each part, each drop and each quiet part, with the words sung there.
