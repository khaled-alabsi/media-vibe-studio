"""The final step's ffmpeg commands use only as many processor threads as the machine's settings allow."""

import subprocess

from support import harness

import config
from services import video_assembly_service
from utils import ffmpeg_path_utils

COMMAND = ["ffmpeg", "-v", "error", "-y", "-i", "a.mp4", "-loop", "1", "-i", "b.png", "-filter_complex", "[0:v][1:v]overlay[out]",
           "-map", "[out]", "-c:v", "libx264", "out.mp4"]   # two inputs, a filter and one output, as the assembly writes them


def test_a_limit_of_two_reaches_the_readers_the_filters_and_the_writer():
    limited = ffmpeg_path_utils.limit_threads(command=COMMAND, thread_count=2)
    wanted = ["ffmpeg", "-filter_threads", "2", "-filter_complex_threads", "2", "-v", "error", "-y",
              "-threads", "2", "-i", "a.mp4", "-loop", "1", "-threads", "2", "-i", "b.png",
              "-filter_complex", "[0:v][1:v]overlay[out]", "-map", "[out]", "-c:v", "libx264", "-threads", "2", "out.mp4"]
    harness.check("each input, the filters and the output get the limit", limited == wanted, str(limited))


def test_no_limit_leaves_the_command_as_it_was():
    limited = ffmpeg_path_utils.limit_threads(command=COMMAND, thread_count=0)
    harness.check("0 changes nothing", limited == COMMAND, str(limited))


def test_joining_the_scenes_takes_every_core_of_the_machine_defect():
    # Defect: joining a Short's scenes used 720 to 870 percent of the processor and pushed the Mac's load from 7 to 67.
    # Fix: the assembly starts ffmpeg with the thread limit of the setting `video.ffmpegThreads`.
    command_list = []

    def fake_run(command, **_options):
        command_list.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    real_run, real_limit = subprocess.run, config.settings.video.ffmpeg_threads
    subprocess.run, config.settings.video.ffmpeg_threads = fake_run, 2
    try:
        video_assembly_service._run_ffmpeg(["-i", "a.mp4", "-c:v", "libx264", "out.mp4"])
    finally:
        subprocess.run, config.settings.video.ffmpeg_threads = real_run, real_limit

    wanted = ["ffmpeg", "-filter_threads", "2", "-filter_complex_threads", "2", "-v", "error", "-y",
              "-threads", "2", "-i", "a.mp4", "-c:v", "libx264", "-threads", "2", "out.mp4"]
    harness.check("the assembly's command carries the setting's limit", command_list == [wanted], str(command_list))
