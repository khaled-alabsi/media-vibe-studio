@echo off
rem Makes the marked copies of one song's videos on the PC: watermark_loved_song_pc.cmd <song> <scene> [mvs]
rem   out\<song>-<scene>-tall-tiktok.mp4 the tall one with the text MVS, for TikTok
rem and only with `mvs`, for a song that goes to the channel Media Vibe Studios (the channel PJ ABSI takes the videos with no mark, and these two are 0.6 GB a song):
rem   out\<song>-<scene>-mvs.mp4         the wide one with the text MVS, for YouTube
rem   out\<song>-<scene>-tall-mvs.mp4    the tall one with the text MVS, for YouTube
rem The tool is media-vibe-studio's internal\works\watermark\add_watermark.py, copied to C:\Users\Khale\mvs-server\works\watermark\, with the logo
rem beside it in works\atlas-end-logo\ and the font in assets\downloaded\fonts\. Its log is <song>-marks.log and ends with MARKS DONE.
cd /d C:\Users\Khale\mvs-server
set PATH=%PATH%;C:\Users\Khale\AppData\Local\Microsoft\WinGet\Links
set PYTHONPATH=C:\Users\Khale\mvs-server\src
set OUT=C:\Users\Khale\song-visualizer\out\%1-%2
set LOG=C:\Users\Khale\song-visualizer\%1-marks.log
set MARK=.venv\Scripts\python.exe works\watermark\add_watermark.py
echo marks started %date% %time% > %LOG%
if "%3"=="mvs" %MARK% %OUT%.mp4 %OUT%-mvs.mp4 --text >> %LOG% 2>&1
if "%3"=="mvs" %MARK% %OUT%-tall.mp4 %OUT%-tall-mvs.mp4 --text >> %LOG% 2>&1
%MARK% %OUT%-tall.mp4 %OUT%-tall-tiktok.mp4 --text >> %LOG% 2>&1
echo MARKS DONE %date% %time% >> %LOG%
