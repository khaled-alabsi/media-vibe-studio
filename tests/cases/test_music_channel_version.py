"""The music channel's own version of a video: a song 1.1 times as fast, a sleep video slower, in colours of its own, with a description whose times fit."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import music_channel_version


def test_a_blue_video_turns_violet_and_a_violet_one_does_not():
    harness.check("a blue night gets violet", music_channel_version.pick_shade(red=20, green=30) == "violet", "")
    harness.check("a violet or red picture gets the sea's colours", music_channel_version.pick_shade(red=90, green=40) == "sea", "")
    harness.check("a grey picture gets violet", music_channel_version.pick_shade(red=50, green=50) == "violet", "")


def test_the_times_of_a_description_fit_the_faster_video():
    text = "One song.\n\n0:00 Start\n1:06 The chorus\n2:12 The end\n\nThere is lightning at 1:32.\n"
    scaled = music_channel_version.scale_times(text=text, speed=1.1)
    harness.check("each time is divided by 1.1", scaled == "One song.\n\n0:00 Start\n1:00 The chorus\n2:00 The end\n\nThere is lightning at 1:24.\n", scaled)


def test_a_chapter_shorter_than_youtube_takes_leaves():
    text = "0:00 Start\n0:10 Too soon\n0:33 The chorus\n1:06 The end\n"
    scaled = music_channel_version.scale_times(text=text, speed=1.1)
    harness.check("the chapter of nine seconds is gone and the others stay", scaled == "0:00 Start\n0:30 The chorus\n1:00 The end\n", scaled)


def test_a_text_with_no_times_stays_and_a_web_address_too():
    text = "Music: ACE Music (https://acemusic.ai), five hours long, 4K, 30 pictures a second.\n"
    scaled = music_channel_version.scale_times(text=text, speed=1.1)
    harness.check("nothing is changed", scaled == text, scaled)


def test_the_description_says_once_what_is_different_here():
    adapted = music_channel_version.adapt_text(text="A quiet piano.\n\n0:00 Start\n\nCREDITS\nMusic: ours.\n")
    harness.check("the line comes after the first part", adapted.startswith(f"A quiet piano.\n\n{music_channel_version.SONG_LINE}\n\n0:00 Start"), adapted)
    harness.check("the line is there once", adapted.count(music_channel_version.SONG_LINE) == 1, adapted)
    harness.check("the credits stay", adapted.endswith("CREDITS\nMusic: ours.\n"), adapted)
    harness.check("a text of one part gets it too", music_channel_version.SONG_LINE in music_channel_version.adapt_text(text="A quiet piano."), "")


def test_a_sleep_video_gets_slower_and_says_so():
    adapted = music_channel_version.adapt_text(text="A quiet piano.\n\nIt begins at 0:09.\n", is_sleep=True)
    harness.check("the text says slower, and its times are later", "a little slower" in adapted and "faster" not in adapted and "0:10" in adapted, adapted)
    loop = " ".join(music_channel_version.build_version_command(video_path=Path("a.mp4"), out_path=Path("b.mp4"), shade="violet", is_loop=True, largest_side=1920))
    harness.check("the picture gets slower and shows each picture once", "setpts=PTS/0.9,fps=27," in loop, loop)


def test_the_sound_gets_as_fast_as_the_picture_and_a_loop_has_none():
    paths = {"video_path": Path("a.mp4"), "out_path": Path("b.mp4"), "shade": "violet"}
    song = " ".join(music_channel_version.build_version_command(**paths, is_loop=False, largest_side=1920))
    loop = " ".join(music_channel_version.build_version_command(**paths, is_loop=True, largest_side=1920))
    large = " ".join(music_channel_version.build_version_command(**paths, is_loop=False, largest_side=7680))
    harness.check("picture and sound get the same speed", "setpts=PTS/1.1" in song and "atempo=1.1" in song, song)
    harness.check("a loop has no sound", "-an" in loop and "atempo" not in loop, loop)
    harness.check("an 8K picture gets the newer codec", "hevc_nvenc" in large and "h264_nvenc" in song, large)


def test_a_thumbnail_goes_through_no_speed_filter_defect():
    # The defect: the command for a thumbnail said it had made the picture, and nothing was written: the speed filter swallowed the only picture.
    # The fix: a single picture goes through no speed filter, and the command stops when no file came out.
    picture_filter = music_channel_version.build_picture_filter(shade="sea", speed=None)
    harness.check("no speed is set for a picture", "setpts" not in picture_filter and "fps=" not in picture_filter, picture_filter)
    harness.check("it gets the same colours", music_channel_version.SHADE_DICT["sea"] in picture_filter, picture_filter)


def test_the_colours_of_a_jpg_are_read_without_a_jump_defect():
    # The defect: a JPG thumbnail stopped the program, since ffmpeg reads nothing from a JPG when it is told to jump to second 0.
    # The fix: a single picture is read with no jump, and a file with no picture in it is named.
    command_list = []
    old_run = music_channel_version._run
    music_channel_version._run = lambda argument_list: command_list.append(argument_list) or bytes([90, 40, 40])
    try:
        shade = music_channel_version.read_shade(video_path=Path("cover.jpg"), is_picture=True)
    finally:
        music_channel_version._run = old_run
    harness.check("its colours are read", shade == "sea", shade)
    harness.check("one picture is read, with no jump", len(command_list) == 1 and "-ss" not in command_list[0], str(command_list))


def test_the_hours_keep_their_length_and_fade_at_their_end():
    command = music_channel_version.build_hours_command(loop_path=Path("l.mp4"), sound_path=Path("s.wav"), out_path=Path("o.mp4"), seconds=18000)
    harness.check("they last five hours", command[command.index("-t") + 1] == "18000", str(command))
    harness.check("the sound is made slower and fades over the last 90 seconds", any("atempo=0.9" in part and "st=17910:d=90" in part for part in command), str(command))
