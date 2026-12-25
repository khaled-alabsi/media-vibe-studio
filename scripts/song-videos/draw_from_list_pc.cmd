@echo off
rem Draws the videos named in videos-to-draw.txt on the PC, one after the other: draw_from_list_pc.cmd <row name> [5060 or 3060]
rem Always name the card: the row then takes only the lines of that card, and both cards work. A row with no card takes any line, and four such rows once
rem drew on the 5060 alone while the 3060 stood idle. Never copy this file over the one a row runs from:
rem cmd reads it line by line while it runs. Rows three and four run from a copy named draw_from_list_card_pc.cmd.
rem Start it as a scheduled task, once per row; rows side by side share the list, and each video is drawn by one row only.
rem A line of the list is <song>:<effect>:<wide or tall>:<5060 or 3060>. Add lines at any time: a row reads the list again after each video.
rem Each video has its own log queue-<song>-<effect>[-tall].log, so fetch_drawn_video_sheet.sh takes the video's name as the queue's name.
rem A row claims a video by making the folder claims\<video>. To draw a video again, delete its out\<video>.json and that folder.
rem With nothing left to draw a row looks again every 30 seconds, for 12 hours. A file named stop-list ends every row after its video.
setlocal enabledelayedexpansion
cd /d C:\Users\Khale\song-visualizer
if not exist claims mkdir claims
set ROW=%1
set CARD=%2
set ROWLOG=row-%ROW%.log
set IDLE=0
echo row %ROW% started %date% %time% > %ROWLOG%

:look
if exist stop-list goto end
set ITEM=
set VIDEO=
for /f "usebackq tokens=1-4 delims=:" %%A in ("videos-to-draw.txt") do if not defined ITEM call :claim %%A %%B %%C %%D
if not defined ITEM (
  set /a IDLE+=1
  if !IDLE! gtr 1440 goto end
  ping -n 31 127.0.0.1 > nul
  goto look
)
set IDLE=0
echo %VIDEO% starts !time! >> %ROWLOG%
call C:\Users\Khale\song-visualizer\render_loved_queue_pc.cmd %VIDEO% %ITEM%
echo %VIDEO% ended !time! >> %ROWLOG%
goto look

:claim
set NAME=%1-%2
if "%3"=="tall" set NAME=%1-%2-tall
if exist out\%NAME%.json exit /b
if defined CARD if not "%4"=="%CARD%" exit /b
rem mkdir fails when another row has made the folder already, so only one row gets the video
mkdir claims\%NAME% 2> nul || exit /b
set VIDEO=%NAME%
set ITEM=%1:%2:%3:%4
exit /b

:end
echo ROW ENDED %date% %time% >> %ROWLOG%
