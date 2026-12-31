@echo off
rem Draws loved songs' videos on the PC one after the other: render_loved_queue_pc.cmd <queue> <song>:<effect>:<wide or tall> ...
rem A fourth part, 5060 or 3060, draws the video on that graphics card: <song>:<effect>:tall:5060. Without it Windows picks the card.
rem A fifth part, 4k, draws it in 4K under the same file name: <song>:<effect>:tall:3060:4k. Without it a video is full HD.
rem Runs in C:\Users\Khale\song-visualizer\ as a scheduled task; two queues with their own names (wide, tall) may run side by side.
rem A video that has its .json record in out\ is skipped. The log queue-<queue>.log gets one DONE or FAILED line per video and ends with ALL DONE;
rem what the drawing prints goes to queue-<queue>-drawing.log. A file named stop-drawing ends the queue after the video in work.
rem The page imports every effect: copy a page there that names finished effects only.
setlocal enabledelayedexpansion
cd /d C:\Users\Khale\song-visualizer
rem the second folder is where set_up_drawing_pc.ps1 puts FFmpeg on a machine that has none
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links;C:\Users\Khale\song-visualizer\ffmpeg\bin
set QUEUE=%1
set LOG=queue-%QUEUE%.log
echo queue %QUEUE% started %date% %time% > %LOG%
echo drawing log of queue %QUEUE% > queue-%QUEUE%-drawing.log

:next
shift
if "%~1"=="" goto end
if exist stop-drawing goto stopped
for /f "tokens=1-5 delims=:" %%A in ("%~1") do call :draw %%A %%B %%C %%D %%E
goto next

:draw
set NAME=%1-%2
set SIZE=1920x1080
if "%3"=="tall" set NAME=%1-%2-tall
if "%3"=="tall" set SIZE=1080x1920
if "%5"=="4k" set SIZE=3840x2160
if "%3%5"=="tall4k" set SIZE=2160x3840
rem only the 8K renderer can name a card; it draws every size
set RENDERER=render_visualizer.mjs
set CARD_CHOICE=
if "%4"=="5060" set CARD_CHOICE=--card "RTX 5060 Ti"
if "%4"=="3060" set CARD_CHOICE=--card "RTX 3060"
if not "%4"=="" set RENDERER=render_visualizer_8k.mjs
if exist out\%NAME%.json (
  echo %NAME% SKIPPED, it is made >> %LOG%
  exit /b
)
rem both queues write the built page when they start a video, so a start that meets the other one is tried again
for %%T in (1 2 3) do if not exist out\!NAME!.json (
  echo !NAME! starts, try %%T, !time! >> %LOG%
  node\node.exe song_visualizer\!RENDERER! --song %1.flac --features input\%1.json --scenes %2 --seed 1 --smear 4 --size !SIZE! !CARD_CHOICE! --output out\!NAME!.mp4 >> queue-%QUEUE%-drawing.log 2>&1
)
if exist out\%NAME%.json (echo %NAME% DONE !time! >> %LOG%) else (echo %NAME% FAILED !time! >> %LOG%)
exit /b

:stopped
echo STOPPED by stop-drawing >> %LOG%
:end
echo ALL DONE %date% %time% >> %LOG%
