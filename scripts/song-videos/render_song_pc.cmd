@echo off
rem Makes the wide and the tall video of one song on the PC: render_song_pc.cmd <song> <scene> <smear>
rem Runs in C:\Users\Khale\song-visualizer\ (README, "On the PC") as a scheduled task; its log is <song>.log.
cd /d C:\Users\Khale\song-visualizer
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
echo wide started %date% %time% > %1.log
node\node.exe render_visualizer.mjs --repo C:\Users\Khale\song-visualizer --song %1.flac --features input\%1.json --scenes %2 --smear %3 --output out\%1-%2.mp4 >> %1.log 2>&1
node\node.exe render_visualizer.mjs --repo C:\Users\Khale\song-visualizer --song %1.flac --features input\%1.json --scenes %2 --smear %3 --size 1080x1920 --output out\%1-%2-tall.mp4 >> %1.log 2>&1
echo ALL DONE >> %1.log
