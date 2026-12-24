@echo off
rem Checks one song's watermarked 8K video on the PC itself, so nothing large is copied to the Mac: check_8k_video_pc.cmd <song>-<effect> <second>
rem Run it over SSH in the background. It prints the picture's size and the length, then a line for each black part or damage, and ends with CHECKED.
rem It writes two pictures to look at: <song>-<effect>-check.jpg (one picture every 4 s) and -frame.jpg (the picture at <second>, 1920 wide).
setlocal
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
cd /d D:\song-videos-8k
set VIDEO=%1-8k-mvs.mp4
if not exist %VIDEO% (
  echo STOPPED: %VIDEO% is missing
  exit /b 1
)
ffprobe -v error -select_streams v:0 -show_entries stream=width,height:format=duration,size -of default=noprint_wrappers=1 %VIDEO%
ffmpeg -hide_banner -nostats -y -hwaccel cuda -i %VIDEO% -an -vf "scale=960:-2,blackdetect=d=0.1:pix_th=0.05,fps=1/4,scale=384:-1,tile=5x10" -frames:v 1 -update 1 %1-check.jpg 2>&1 | findstr /i "black_start error corrupt invalid"
ffmpeg -v error -y -ss %2 -i %VIDEO% -frames:v 1 -vf scale=1920:-1 -update 1 %1-frame.jpg
echo CHECKED %1
