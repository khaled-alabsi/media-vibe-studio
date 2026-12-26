@echo off
rem Not in use: songs are drawn in full HD only, since the PC's disk runs out of space. Start it only when the owner asks for 8K again.
rem Draws loved songs' wide videos in 8K (7680x4320) on the PC one after the other, with no watermark (mark_long_video_pc.cmd makes the marked copy):
rem   render_8k_queue_pc.cmd <queue> <5060 or 3060> <song>:<effect> ...
rem A 180 s song takes about 1 h 33 min on the RTX 5060 Ti and about 2.2 GB. The files go to D:\song-videos-8k\<song>-<effect>-8k.mp4.
rem Runs in C:\Users\Khale\song-visualizer\ as a scheduled task; two queues, one per card, may run side by side. A video that has its .json record
rem is not drawn again. The log queue8k-<queue>.log gets one DONE or FAILED line per video, and ends with ALL DONE;
rem what the programs print goes to queue8k-<queue>-drawing.log. A file named stop-drawing ends the queue after the video in work.
setlocal enabledelayedexpansion
cd /d C:\Users\Khale\song-visualizer
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
set PYTHONPATH=C:\Users\Khale\mvs-server\src
set QUEUE=%1
set CARD=RTX 5060 Ti
if "%2"=="3060" set CARD=RTX 3060
set LOG=C:\Users\Khale\song-visualizer\queue8k-%QUEUE%.log
set DETAILS=C:\Users\Khale\song-visualizer\queue8k-%QUEUE%-drawing.log
if not exist D:\song-videos-8k mkdir D:\song-videos-8k
echo 8K queue %QUEUE% started %date% %time% on %CARD% > %LOG%
echo drawing log of 8K queue %QUEUE% > %DETAILS%
shift

:next
shift
if "%~1"=="" goto end
if exist stop-drawing goto stopped
for /f "tokens=1-2 delims=:" %%A in ("%~1") do call :draw %%A %%B
goto next

:draw
set NAME=%1-%2-8k
set OUT=D:\song-videos-8k\%NAME%
rem every drawing writes the built page when it starts, so a start that meets another one is tried again
for %%T in (1 2 3) do if not exist !OUT!.json (
  echo !NAME! starts, try %%T, !time! >> %LOG%
  node\node.exe song_visualizer\render_visualizer_8k.mjs --song %1.flac --features input\%1.json --scenes %2 --seed 1 --smear 4 --size 7680x4320 --card "%CARD%" --output !OUT!.mp4 >> %DETAILS% 2>&1
)
if not exist %OUT%.json (
  echo %NAME% FAILED !time! >> %LOG%
  exit /b
)
echo %NAME% DONE !time! >> %LOG%
exit /b

:stopped
echo STOPPED by stop-drawing >> %LOG%
:end
echo ALL DONE %date% %time% >> %LOG%
