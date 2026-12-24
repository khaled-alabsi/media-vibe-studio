@echo off
rem Makes only the tall video of one song on the PC, beside a wide one that render_loved_song_pc.cmd draws: render_tall_song_pc.cmd <song> <scene> <smear>
rem Its log is <song>-tall.log and ends with TALL DONE. Start the other script with "wide" as its last word, or it draws the tall one again into this file.
cd /d C:\Users\Khale\song-visualizer
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
echo tall started %date% %time% > %1-tall.log
node\node.exe song_visualizer\render_visualizer.mjs --song %1.flac --features input\%1.json --scenes %2 --smear %3 --size 1080x1920 --output out\%1-%2-tall.mp4 >> %1-tall.log 2>&1
echo TALL DONE %date% %time% >> %1-tall.log
