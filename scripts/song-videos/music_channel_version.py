"""Makes the music channel's own version of a finished video: a song's video plays 1.1 times as fast, a sleep video at 0.9 of its speed, picture and
sound, in other colours, a little closer, with a soft glow and darker edges. The song keeps its pitch.

Runs on the PC (make_music_channel_version.sh starts it there) or on this machine:
  python music_channel_version.py song <video.mp4> <out.mp4>
      The whole video with its sound.
  python music_channel_version.py loop <loop.mp4> <out.mp4>
      The picture loop of a sleep video, without sound: it still ends where it begins.
  python music_channel_version.py hours <loop made by `loop`> <sound.wav> <out.mp4> [hours, 5 when left out]
      The hours of a sleep video from that loop and its sound. The video keeps its full length, since its title names the hours.
  python music_channel_version.py picture <thumbnail> <out.jpg>
      The thumbnail in the same look.
  python music_channel_version.py text [--sleep] < <description>
      Prints the description for this version: every time in it is moved, and a line says what is different on this channel. --sleep for a sleep video.
It looks at the video's own colours first: a blue or green one turns violet and gold, a violet or red one turns to deep blue-green and gold.
It ends with VERSION MADE <out.mp4> and the length, or VERSION FAILED and the reason.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

SONG_SPEED = 1.1
SLEEP_SPEED = 0.9                                        # who wants to sleep gets it slower, never faster
CLOSER = 0.95                                            # the share of the picture that is kept: 2.5 % go at each edge
SHADE_DICT = {"violet": "colorchannelmixer=rr=0.94:rb=0.24:gg=0.86:gb=0.02:bb=1.0:br=0.06",
              "sea": "colorchannelmixer=rr=0.84:rg=0.10:gg=0.92:gb=0.14:bb=0.92:bg=0.12"}   # how much of each colour comes from another one
FRAME_RATE = 30
LARGEST_NVENC_H264 = 4096                                # pixels to a side: a larger picture needs the newer codec
SONG_LINE = "This is the PJ ABSI version: it plays a little faster, in colours of its own."
SLEEP_LINE = "This is the PJ ABSI version: it plays a little slower, in colours of its own."
SHORTEST_CHAPTER = 10                                   # seconds: with one shorter chapter YouTube shows none at all
TIME_PATTERN = re.compile(r"\b(\d{1,2}):([0-5]\d)\b")


def pick_shade(red: float,
               green: float) -> str:
    """Give me the colours that differ from the video's own: a video with more red than green is violet, red or gold already."""

    return "sea" if red > 1.1 * green else "violet"


def build_picture_filter(shade: str,
                         speed: float | None) -> str:
    """Give me the picture's filter: at another speed, closer, in other colours, with a glow and darker edges. A single picture has the speed None.
    A slower video shows fewer pictures a second, each of them once, since a picture shown twice makes the movement stumble."""

    speed_filter = "" if speed is None else f"setpts=PTS/{speed},fps={round(FRAME_RATE * min(speed, 1))},"

    return (f"[0:v]{speed_filter}format=gbrp,crop=trunc(iw*{CLOSER}/2)*2:trunc(ih*{CLOSER}/2)*2[near];"
            "[near][0:v]scale2ref=w=iw:h=ih:flags=lanczos[full][unused];[unused]nullsink;"
            f"[full]{SHADE_DICT[shade]},eq=saturation=1.15,split=3[sharp][small][size];"
            "[small]scale=iw/8:-2,gblur=sigma=6[blurred];[blurred][size]scale2ref=w=iw:h=ih[glow][unused2];[unused2]nullsink;"
            "[glow]format=gbrp[glow2];[sharp]format=gbrp[sharp2];"
            "[sharp2][glow2]blend=all_mode=screen:all_opacity=0.22,vignette=angle=PI/6,format=yuv420p[picture]")


def scale_times(text: str,
                speed: float) -> str:
    """Give me a description whose times fit the video at this speed; a chapter that got shorter than YouTube takes joins the one before it."""

    line_list = []
    last_chapter = None
    for line in text.splitlines():
        scaled_line = TIME_PATTERN.sub(lambda match: _write_time(seconds=(int(match.group(1)) * 60 + int(match.group(2))) / speed), line)
        chapter = re.match(r"(\d+):(\d\d) ", scaled_line)
        if chapter:
            seconds = int(chapter.group(1)) * 60 + int(chapter.group(2))
            if last_chapter is not None and seconds - last_chapter < SHORTEST_CHAPTER:
                continue
            last_chapter = seconds
        line_list.append(scaled_line)

    return "\n".join(line_list) + ("\n" if text.endswith("\n") else "")


def adapt_text(text: str,
               is_sleep: bool = False) -> str:
    """Give me the description for the music channel: its times fit this version, and a line after the first part says what is different here."""

    speed, version_line = (SLEEP_SPEED, SLEEP_LINE) if is_sleep else (SONG_SPEED, SONG_LINE)
    first_part, gap, rest = text.partition("\n\n")
    if not gap:
        return f"{scale_times(text=text, speed=speed).rstrip()}\n\n{version_line}\n"

    return f"{scale_times(text=first_part, speed=speed)}\n\n{version_line}\n\n{scale_times(text=rest, speed=speed)}"


def _write_time(seconds: float) -> str:
    whole = round(seconds)

    return f"{whole // 60}:{whole % 60:02d}"


def _run(argument_list: list[str]) -> bytes:
    answer = subprocess.run(args=argument_list, capture_output=True, check=False)
    if answer.returncode != 0:
        raise SystemExit(f"VERSION FAILED: {answer.stderr.decode(errors='replace')[-600:]}")

    return answer.stdout


def read_shade(video_path: Path,
               is_picture: bool = False) -> str:
    """Give me the colours for this video, from ten of its pictures, or for a single picture."""

    jump_list = [[]]                                     # a jump, even to second 0, finds nothing in a JPG
    if not is_picture:
        length = read_length(video_path=video_path)
        jump_list = [["-ss", f"{length * (number + 0.5) / 10:.2f}"] for number in range(10)]
    pixel_list = []
    for jump in jump_list:
        pixel = _run(["ffmpeg", "-nostdin", "-v", "error", *jump, "-i", str(video_path),
                      "-frames:v", "1", "-vf", "scale=1:1:flags=area,format=rgb24", "-f", "rawvideo", "-"])
        if len(pixel) < 3:
            raise SystemExit(f"VERSION FAILED: no picture could be read from {video_path}")
        pixel_list.append(pixel[:3])

    return pick_shade(red=sum(pixel[0] for pixel in pixel_list), green=sum(pixel[1] for pixel in pixel_list))


def read_length(video_path: Path) -> float:
    return float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video_path)]))


def _read_largest_side(video_path: Path) -> int:
    answer = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video_path)])

    return max(int(side) for side in answer.decode().strip().strip(",").split(","))


def build_version_command(video_path: Path,
                          out_path: Path,
                          shade: str,
                          is_loop: bool,
                          largest_side: int) -> list[str]:
    """Give me the ffmpeg command for a whole video, or for a picture loop, which has no sound and is drawn finer since it is repeated for hours."""

    picture_filter = build_picture_filter(shade=shade, speed=SLEEP_SPEED if is_loop else SONG_SPEED)
    command = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(video_path), "-filter_complex", picture_filter, "-map", "[picture]"]
    if is_loop:
        return [*command, "-an", "-c:v", "libx264", "-crf", "21", "-preset", "slow", str(out_path)]
    codec = (["-c:v", "hevc_nvenc", "-tag:v", "hvc1"] if largest_side > LARGEST_NVENC_H264 else ["-c:v", "h264_nvenc"])

    return [*command, "-map", "0:a", "-af", f"atempo={SONG_SPEED}", *codec, "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0",
            "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(out_path)]


def build_hours_command(loop_path: Path,
                        sound_path: Path,
                        out_path: Path,
                        seconds: int) -> list[str]:
    """Give me the ffmpeg command for the hours. The sound is repeated first and made slower after it, so the repeat stays without a seam."""

    sound_filter = f"atempo={SLEEP_SPEED},afade=t=in:d=8,afade=t=out:st={seconds - 90}:d=90"

    return ["ffmpeg", "-nostdin", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(loop_path), "-stream_loop", "-1", "-i", str(sound_path),
            "-map", "0:v", "-map", "1:a", "-t", str(seconds), "-c:v", "copy", "-af", sound_filter, "-c:a", "aac", "-b:a", "192k", str(out_path)]


def make_picture(picture_path: Path,
                 out_path: Path) -> str:
    """Make the thumbnail in this channel's look, and give me the name of its colours."""

    shade = read_shade(video_path=picture_path, is_picture=True)
    out_path.unlink(missing_ok=True)                     # ffmpeg ends well also when it wrote nothing, and an old picture would then pass for the new one
    _run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(picture_path),
          "-filter_complex", build_picture_filter(shade=shade, speed=None), "-map", "[picture]", "-frames:v", "1", "-q:v", "2", str(out_path)])
    if not out_path.is_file():
        raise SystemExit(f"VERSION FAILED: no picture came out of {picture_path}")

    return shade


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command_parsers = parser.add_subparsers(dest="command", required=True)
    for command in ("song", "loop", "picture"):
        command_parser = command_parsers.add_parser(command)
        command_parser.add_argument("video", type=Path)
        command_parser.add_argument("out", type=Path)
    hours_parser = command_parsers.add_parser("hours")
    hours_parser.add_argument("video", type=Path)
    hours_parser.add_argument("sound", type=Path)
    hours_parser.add_argument("out", type=Path)
    hours_parser.add_argument("hours", type=float, nargs="?", default=5)
    command_parsers.add_parser("text").add_argument("--sleep", action="store_true")
    options = parser.parse_args()

    if options.command == "text":
        sys.stdout.write(adapt_text(text=sys.stdin.read(), is_sleep=options.sleep))
        return
    if options.command == "picture":
        shade = make_picture(picture_path=options.video, out_path=options.out)
        print(f"VERSION MADE {options.out} in the colours {shade}")
        return
    if options.command == "hours":
        wanted_length = options.hours * 3600
        _run(build_hours_command(loop_path=options.video, sound_path=options.sound, out_path=options.out, seconds=int(wanted_length)))
    else:
        wanted_length = read_length(video_path=options.video) / (SLEEP_SPEED if options.command == "loop" else SONG_SPEED)
        shade = read_shade(video_path=options.video)
        print(f"colours: {shade}", flush=True)
        _run(build_version_command(video_path=options.video,
                                   out_path=options.out,
                                   shade=shade,
                                   is_loop=options.command == "loop",
                                   largest_side=_read_largest_side(video_path=options.video)))
    length = read_length(video_path=options.out)
    if abs(length - wanted_length) > 2:
        raise SystemExit(f"VERSION FAILED: it lasts {length:.1f} s and should last {wanted_length:.1f} s")
    print(f"VERSION MADE {options.out} {length:.1f} s")


if __name__ == "__main__":
    main()
