@echo off
rem Makes the videos of several songs on the PC, one song after the other. The task runs this file; change its lines for the next songs.
rem Runs in C:\Users\Khale\song-visualizer\ beside render_song_pc.cmd, whose log for each song is <song>.log.
cd /d C:\Users\Khale\song-visualizer
call render_song_pc.cmd last-light reactor 1
call render_song_pc.cmd freedom-two-solos speakers 1
call render_song_pc.cmd freedom-forged city 1
call render_song_pc.cmd freedom-two-solos speakers 1
