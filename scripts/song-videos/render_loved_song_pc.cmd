@echo off
rem Makes the wide and the tall video of one song on the PC with today's effects: render_loved_song_pc.cmd <song> <scene> <smear> [wide]
rem With "wide" as the last word it makes the wide video only, so render_tall_song_pc.cmd can draw the tall one beside it.
rem Ending the scheduled task does not stop the drawing: stop its node.exe with taskkill /pid <pid> /t /f.
rem Runs in C:\Users\Khale\song-visualizer\ as a scheduled task. song_visualizer\ there is a copy of mvs-sp's folder of that name; its log is <song>.log.
cd /d C:\Users\Khale\song-visualizer
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
echo wide started %date% %time% > %1.log
node\node.exe song_visualizer\render_visualizer.mjs --song %1.flac --features input\%1.json --scenes %2 --smear %3 --output out\%1-%2.mp4 >> %1.log 2>&1
if "%4"=="wide" goto end
echo tall started %date% %time% >> %1.log
node\node.exe song_visualizer\render_visualizer.mjs --song %1.flac --features input\%1.json --scenes %2 --smear %3 --size 1080x1920 --output out\%1-%2-tall.mp4 >> %1.log 2>&1
:end
echo ALL DONE %date% %time% >> %1.log
