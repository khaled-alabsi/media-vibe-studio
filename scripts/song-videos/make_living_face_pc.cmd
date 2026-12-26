@echo off
rem Makes a still face breathe, blink and move its head a little: FlashHead-Lite gets silence as its voice, so the mouth stays closed.
rem It runs on the PC's RTX 3060 (about 3.3 GB), so the songs and drawings on the RTX 5060 Ti go on.
rem   make_living_face_pc.cmd <name of a 512x512 PNG in C:\Users\Khale\flashhead, without .png> <seconds> [<name of a WAV there, without .wav>]
rem A face hardly moves in silence: with the third word it hears that sound (16000 Hz, one channel), such as heavy breathing, and moves with it.
rem It writes out\<name>-alive.mp4 there and prints EXIT 0 when it is made. Alone on the card it takes about 2 minutes, beside four drawings over half an hour.
setlocal
cd /d C:\Users\Khale\flashhead
set CUDA_DEVICE_ORDER=PCI_BUS_ID
set CUDA_VISIBLE_DEVICES=1
for /f "delims=" %%f in ('.venv\Scripts\python.exe -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"') do set FFMPEG=%%f
.venv\Scripts\python.exe -c "import torch; print(torch.cuda.get_device_name(0))"
"%FFMPEG%" -hide_banner -loglevel error -y -f lavfi -i anullsrc=r=16000:cl=mono -t %2 out\silence-%2.wav
set SOUND=out\silence-%2.wav
if not "%3"=="" set SOUND=%3.wav
.venv\Scripts\python.exe flashhead_cuda_entry.py --flashhead-dir C:\Users\Khale\flashhead --face %1.png --audio %SOUND% --output out\%1-alive.mp4 --ffmpeg "%FFMPEG%"
echo EXIT %errorlevel%
