@echo off
rem Puts the watermarks on every song of songs-to-watermark.txt (beside this file on the PC), one song after the other, with no other machine.
rem Each line of the list is "<song> <scene>", with "mvs" behind it for a song that goes to the channel Media Vibe Studios. A song whose log says MARKS DONE is left out, so start it again after you added lines.
rem A song whose log still names the logo is marked again: every channel takes the text MVS now.
rem Run it as the scheduled task watermark-row. Its log is watermark-row.log and ends with ROW DONE.
set HOME_FOLDER=C:\Users\Khale\song-visualizer
echo row started %date% %time% > %HOME_FOLDER%\watermark-row.log
for /f "usebackq eol=# tokens=1-3" %%A in ("%HOME_FOLDER%\songs-to-watermark.txt") do (
  findstr /c:"MARKS DONE" %HOME_FOLDER%\%%A-marks.log > nul 2>&1 || cmd /c %HOME_FOLDER%\watermark_loved_song_pc.cmd %%A %%B %%C
  findstr /c:"logo at" %HOME_FOLDER%\%%A-marks.log > nul 2>&1 && cmd /c %HOME_FOLDER%\watermark_loved_song_pc.cmd %%A %%B
  echo %%A ended >> %HOME_FOLDER%\watermark-row.log
)
echo ROW DONE >> %HOME_FOLDER%\watermark-row.log
