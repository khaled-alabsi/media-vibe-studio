@echo off
rem Makes the copy of one song's 8K video with the text MVS on it, on the PC: mark_8k_video_pc.cmd <song>-<effect>
rem It reads D:\song-videos-8k\<song>-<effect>-8k.mp4 and writes -8k-mvs.mp4 beside it, 5 minutes (10 while both cards draw) and 3 GB. upload_long_song_8k.sh runs it
rem right before the upload and deletes the copy after it, so that the disk never holds a marked copy of every song.
rem The file -8k-mvs.txt is written only once the copy is whole: a copy that has it is not made again. The last line is MARKED or MARK FAILED.
setlocal
if "%~1"=="" (
  echo MARK FAILED: name the video, song-effect
  exit /b 1
)
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
set PYTHONPATH=C:\Users\Khale\mvs-server\src
set VIDEO=D:\song-videos-8k\%~1-8k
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
echo marked > %VIDEO%-mvs.txt
:marked
echo MARKED %~1
