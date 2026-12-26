@echo off
rem Makes the copy of one song's long video with the text MVS on it, on the PC: mark_long_video_pc.cmd <the video's whole path without .mp4>
rem It reads <path>.mp4, in 8K or in full HD, and writes <path>-mvs.mp4 beside it (8K: 5 minutes, 10 while both cards draw, and 3 GB). upload_long_song.sh
rem runs it right before the upload and deletes the copy after it, so that the disk never holds a marked copy of every song.
rem The file <path>-mvs.txt is written only once the copy is whole: a copy that has it is not made again. The last line is MARKED or MARK FAILED.
setlocal
if "%~1"=="" (
  echo MARK FAILED: name the video's path without .mp4
  exit /b 1
)
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
set PYTHONPATH=C:\Users\Khale\mvs-server\src
set VIDEO=%~1
if exist %VIDEO%-mvs.mp4 if exist %VIDEO%-mvs.txt goto marked
if not exist %VIDEO%.mp4 (
  echo MARK FAILED: %VIDEO%.mp4 is missing
  exit /b 1
)
cd /d C:\Users\Khale\mvs-server
.venv\Scripts\python.exe works\watermark\add_watermark.py %VIDEO%.mp4 %VIDEO%-mvs.mp4 --text
if errorlevel 1 (
  echo MARK FAILED %~1
  exit /b 1
)
>%VIDEO%-mvs.txt echo marked
:marked
echo MARKED %~1
