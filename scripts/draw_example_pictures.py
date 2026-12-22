"""Draws the stand-in pictures the picture tools' examples show (`sample:` files), so a tool never opens on a black
screen. Each face and title sits where the tool's example says it is, as shares of the picture.

Usage: .venv/Scripts/python.exe scripts/draw_example_pictures.py
"""
import pathlib
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

SAMPLES_FOLDER = pathlib.Path(__file__).resolve().parents[1] / "assets" / "samples"
WIDTH, HEIGHT = 1600, 1000
BACKGROUND, FLOOR, INK, SKIN = "#31575c", "#24454a", "#f4efe4", "#e3b08a"
PLACE_LONG_SIDE, PLACE_SHORT_SIDE = 4320, 2700     # large enough for a camera that comes close, in the 16:10 shape of the example photos
PLACE_WORD_SHARE = 0.05                   # the words' size, as a share of the shorter side
PLACE_GREY, PLACE_INK = "#8b9094", "#ffffff"
PLACE_SECONDS = 12                        # longer than a scene's part of a recording


def draw_person(draw: ImageDraw.ImageDraw, left: float, top: float, width: float, height: float, coat: str) -> None:
    """Draws a head filling the box given as shares of the picture, with shoulders under it."""
    x, y, w, h = left * WIDTH, top * HEIGHT, width * WIDTH, height * HEIGHT
    draw.ellipse((x - w * 0.7, y + h * 0.95, x + w * 1.7, y + h * 2.9), fill=coat)
    draw.ellipse((x, y, x + w, y + h), fill=SKIN)
    draw.pieslice((x - w * 0.04, y - h * 0.04, x + w * 1.04, y + h * 0.75), 180, 360, fill="#4a3628")
    for eye in (0.32, 0.68):
        draw.ellipse((x + w * eye - 7, y + h * 0.52 - 7, x + w * eye + 7, y + h * 0.52 + 7), fill="#2b2b2b")
    draw.arc((x + w * 0.3, y + h * 0.55, x + w * 0.7, y + h * 0.82), 20, 160, fill="#2b2b2b", width=6)


def draw_picture(file_name: str, person_list: list, title: str = "") -> None:
    """Draws one picture with its people, a title where one is given, and the words that say it is an example."""
    picture = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((0, HEIGHT * 0.72, WIDTH, HEIGHT), fill=FLOOR)
    for person in person_list:
        draw_person(draw, *person)
    if title:
        draw.text((WIDTH * 0.16, HEIGHT * 0.54), title, fill=INK, font=ImageFont.load_default(size=82))
    draw.text((WIDTH * 0.5, HEIGHT * 0.94), "Example picture: choose your own", fill=INK, anchor="mm",
              font=ImageFont.load_default(size=40))
    picture.save(SAMPLES_FOLDER / file_name, quality=88)


def draw_empty_place(words: str, width: int, height: int) -> Image.Image:
    """Give me the grey place shown where nothing is chosen yet, its words in the middle."""
    picture = Image.new("RGB", (width, height), PLACE_GREY)
    ImageDraw.Draw(picture).text((width / 2, height / 2), words, fill=PLACE_INK, anchor="mm",
                                 font=ImageFont.load_default(size=min(width, height) * PLACE_WORD_SHARE))

    return picture


def write_empty_places() -> None:
    """Write the grey place for a picture in a wide and in a tall frame, and one as a short recording for a box that takes a recording."""
    draw_empty_place("Choose a picture", PLACE_LONG_SIDE, PLACE_SHORT_SIDE).save(SAMPLES_FOLDER / "choose-picture-wide.jpg", quality=60)
    draw_empty_place("Choose a picture", PLACE_SHORT_SIDE, PLACE_LONG_SIDE).save(SAMPLES_FOLDER / "choose-picture-tall.jpg", quality=60)
    with tempfile.TemporaryDirectory() as folder:
        still = pathlib.Path(folder) / "still.png"
        draw_empty_place("Choose a recording", 1920, 1080).save(still)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(still), "-t", str(PLACE_SECONDS), "-r", "25", "-pix_fmt", "yuv420p",
                        "-c:v", "libx264", "-movflags", "+faststart", str(SAMPLES_FOLDER / "choose-recording.mp4")], check=True)


def main() -> None:
    write_empty_places()
    draw_picture("example-photo.jpg", [(0.395, 0.16, 0.115, 0.21, "#8a3b2e")], title="THE FILM TITLE")
    draw_picture("example-group.jpg", [(0.115, 0.065, 0.09, 0.15, "#8a3b2e"), (0.365, 0.105, 0.082, 0.19, "#2e4d8a"),
                                       (0.7925, 0.097, 0.08, 0.19, "#6a2e8a")])
    draw_picture("example-young.jpg", [(0.42, 0.18, 0.16, 0.3, "#2e4d8a")])
    draw_picture("example-later.jpg", [(0.42, 0.18, 0.16, 0.3, "#8a3b2e")])


if __name__ == "__main__":
    main()
