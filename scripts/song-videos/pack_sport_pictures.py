"""Packs the drawn pictures of a sport film for the song visualizer: the empty places as they are, the athlete cut out of every other picture.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/pack_sport_pictures.py <list.json> enlarge   # each picture four times as large, slow, beside the picture as <id>-4x.png
  .venv/bin/python scripts/song-videos/pack_sport_pictures.py <list.json> pack
The list is the one `mvs draw` reads. Its part `pack` says what the visualizer takes:
  {"effect": "nightsprint", "places": ["front-place"], "athletes": ["front-stride"], "with_thing": []}
`with_thing` names the athletes beside whom a thing of theirs lies apart from the body, such as a ball on the floor: it stays in the cut-out.
`same_night`, such as {"road-dark": "road-lights"}, gives the photo with its lamps off the night colour of the one with its lamps on. Use it when the two skies
differ in colour: a film shows parts of both beside each other.
`dark_from`, such as {"street-dark": "street-lights"}, makes the photo with its lamps off from the one with its lamps on. Use it when the picture model's own dark
photo keeps lamps or reflections burning, or adds things the lit one does not have.
`fires_out`, such as {"hill-dark": "hill-lights"}, takes the fires alone out of the lit photo and leaves every other pixel. Use it for many small fires in a cold
blue night: smoke or sky that differs between the two photos shows as upright strips when the fires play the song.
`lamplight_off`, such as {"house-dark": "house-lights"}, takes the light of yellow lamps off the lit photo and leaves its blue evening light. Use it for a house or a
hall that is seen by evening light too: with `dark_from` its walls and its sky get brighter with the lamps, which shows as upright strips.
`fires_glow`, such as {"hill-lights": 1.0}, makes each small fire of the lit photo larger and brighter and lays its light on the ground. Use it when the fires are
seen from so far that they are points: 1.0 is the strength tried, 0 changes nothing.
It writes, into ~/projects/mvs-sp/song_visualizer/:
  assets/<effect>-<id>.webp     a place whole, an athlete cut out and cropped to the body
  kit/<effect>-pictures.js      where each cut-out lies in its picture: left, bottom, width and height in shares of it
"""

from __future__ import annotations

import argparse
import base64
import io
import json
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image

VISUALIZER = Path.home() / "projects/mvs-sp/song_visualizer"     # where the effects live
SERVER = "https://models.home.fromvoid.space/v1"                 # the server that cuts out and enlarges
WIDEST = 2304                                                    # a tall video shows a picture 1920 px high, which is 3360 px wide: larger files bring little
MARGIN = 6                                                       # free pixels round a cut-out, so its edge never touches the file's edge
SEEN = 24                                                        # a cover under this (of 255) is dust the model left beside the body
PART_SHARE = 0.3                                                 # a part of the cut-out at least this large beside the largest one belongs to the athlete
THING_SHARE = 0.02                                               # a thing apart from the body: a ball has about 0.07 of the area of a whole player
QUALITY = 90                                                    # WebP: no blocks seen at full size
NIGHT_SEEN = 30                                                  # darker than this (of 255) is black and has no colour of its own to compare
NIGHT_GAIN = 25                                                  # what gets lighter by more than this when the lamps are on is lit by them
NIGHT_SHARE = 0.03                                               # less night than this share of the photo says nothing
UNLIT = 0.12                                                     # darker than this share of white is lit by no lamp; tried on two streets of coloured lamps
MOON_TINT = (0.72, 1.0, 1.35)                                    # red, green and blue of what no lamp lights any more, tried on the same two
NIGHT_FLOOR = (3, 5, 9)                                          # added everywhere, so black walls still show in a dark room
FIRE_WARM = 4                                                    # more red than blue by this much is fire; a hill before sunrise had 0 at most between its fires
SKY_COLD = 60                                                    # more blue than red by this much is sky: it had 120 on that hill's photo, the hill itself 29 at most
FIRE_HALO = 400                                                 # the glow round a fire reaches this share of the photo's width, tried on that hill
EVENING_COLD = 12                                                # more blue than red by this much is evening light alone, tried on a car park of bare concrete
LAMP_YELLOW = 60                                                 # more red than blue by this much is the yellow edge of a lamp, tried on the same car park
LAMP_BRIGHT = 150                                                # redder than this (of 255) beside such an edge is the lamp itself, tried on the same
DEAD_GLASS = 62                                                  # the blue of a tube that is off, a little lighter than the ceiling behind it
WAIT_S = 1800                                               # one enlargement took over 110 s on the home server


def _ask_server(server: str,
                service: str,
                picture_path: Path) -> Image.Image:
    """Give me the picture the server makes of this one."""

    with picture_path.open("rb") as picture_file:
        response = requests.post(url=f"{server}/images/{service}", files={"image": picture_file}, timeout=WAIT_S)
    response.raise_for_status()
    is_picture = response.headers.get("content-type", "").startswith("image/")
    content = response.content if is_picture else base64.b64decode(response.json()["data"][0]["b64_json"])

    return Image.open(io.BytesIO(content))


def _load_picture(folder: Path,
                  picture_id: str) -> Image.Image:
    """Give me the picture, the enlarged one when there is one, at most `WIDEST` wide."""

    large_path = folder / f"{picture_id}-4x.png"
    picture = Image.open(large_path if large_path.exists() else folder / f"{picture_id}.png").convert("RGB")
    if picture.width > WIDEST:
        picture = picture.resize(size=(WIDEST, round(picture.height * WIDEST / picture.width)), resample=Image.LANCZOS)

    return picture


def _load_cover(server: str,
                folder: Path,
                picture_id: str,
                size: tuple[int, int],
                least_share: float) -> np.ndarray:
    """Give me how much of each pixel is the athlete, 0 to 255; the server is asked once and its answer kept."""

    cut_path = folder / f"{picture_id}-cut.png"
    if not cut_path.exists() or cut_path.stat().st_mtime < (folder / f"{picture_id}.png").stat().st_mtime:
        _ask_server(server=server, service="background-removal", picture_path=folder / f"{picture_id}.png").save(cut_path)
    cover = np.array(Image.open(cut_path).convert("RGBA").getchannel("A").resize(size=size, resample=Image.BICUBIC))

    # the largest part stays, and every part nearly as large, such as the other leg; what is small beside it is dust or a second thing
    count, label_array, stats, _ = cv2.connectedComponentsWithStats((cover > SEEN).astype(np.uint8))
    if count < 2:
        raise SystemExit(f"STOPPED: nobody was found in {picture_id}")
    area_array = stats[:, cv2.CC_STAT_AREA].copy()
    area_array[0] = 0
    kept_list = np.where(area_array >= area_array.max() * least_share)[0]

    return np.where(np.isin(label_array, kept_list), cover, 0).astype(np.uint8)


def _spread_colour(colour: np.ndarray,
                   cover: np.ndarray) -> np.ndarray:
    """Give me the picture with the body's own colours laid out past its edge, so no old background shines through a soft edge."""

    share = (cover > 235).astype(np.float32)[..., None]
    spread = cv2.GaussianBlur(src=colour.astype(np.float32) * share, ksize=(0, 0), sigmaX=6)
    much = cv2.GaussianBlur(src=share, ksize=(0, 0), sigmaX=6)[..., None]
    outside = spread / np.maximum(much, 1e-4)

    return np.where(share > 0, colour, np.where(much > 1e-3, outside, 0)).clip(0, 255).astype(np.uint8)


def match_night(dark: np.ndarray,
                lit: np.ndarray) -> np.ndarray:
    """Give me the photo with its lamps off in the night colour of the same photo with its lamps on."""

    dark_bright, lit_bright = dark.max(axis=2).astype(int), lit.max(axis=2).astype(int)
    is_night = (dark_bright > NIGHT_SEEN) & (lit_bright > NIGHT_SEEN) & (lit_bright < dark_bright + NIGHT_GAIN)
    if is_night.mean() < NIGHT_SHARE:
        raise SystemExit("STOPPED: the two photos share no night to compare: too little of them stays as dark when the lamps are on")
    share_array = np.median(lit[is_night], axis=0) / np.maximum(np.median(dark[is_night], axis=0), 1)

    return (dark * share_array).round().clip(0, 255).astype(np.uint8)


def switch_lamps_off(lit: np.ndarray) -> np.ndarray:
    """Give me the same photo after a power cut: every lamp and its reflection dim and grey, the sky and the dark walls as they were."""

    bright = lit.max(axis=2).astype(np.float32) / 255
    glow = cv2.GaussianBlur(src=bright, ksize=(0, 0), sigmaX=lit.shape[1] / 60)                 # the light a lamp throws on what is near it
    lit_share = np.clip((bright - UNLIT) * 3, 0, 1)[..., None]                                   # 1 where a lamp gives the colour
    moonlight = lit.mean(axis=2, keepdims=True) * np.array(MOON_TINT, dtype=np.float32)
    calm = lit * (1 - lit_share) + moonlight * lit_share
    share = 1 / (1 + 3 * bright + 1.5 * glow)

    return (calm * share[..., None] + np.array(NIGHT_FLOOR)).round().clip(0, 255).astype(np.uint8)


def put_fires_out(lit: np.ndarray) -> np.ndarray:
    """Give me the same photo with every small fire gone, and each other pixel as it was."""

    warmth = lit[..., 0].astype(int) - lit[..., 2].astype(int)
    is_sky = warmth < -SKY_COLD                          # never a fire's glow, and never what a fire on the ridge is painted over with
    reach = max(1, lit.shape[1] // FIRE_HALO)
    is_near = cv2.dilate(src=(warmth > FIRE_WARM).astype(np.uint8), kernel=np.ones(shape=(2 * reach + 1, 2 * reach + 1), dtype=np.uint8)) > 0
    is_fire = is_near & ~is_sky
    calm = np.array(lit, dtype=np.float32)
    share = (~is_near & ~is_sky).astype(np.float32)[..., None]

    # each fire gets the colour of what lies round it, from as near as something without fire is found
    filled = np.zeros_like(calm)
    is_open = is_fire.copy()
    for wide in (reach, reach * 4, reach * 16, reach * 64):
        much = cv2.GaussianBlur(src=share, ksize=(0, 0), sigmaX=wide)[..., None]
        near = cv2.GaussianBlur(src=calm * share, ksize=(0, 0), sigmaX=wide) / np.maximum(much, 1e-4)
        is_found = is_open & (much[..., 0] > 0.02)
        filled[is_found] = near[is_found]
        is_open &= ~is_found
    dark = np.where(is_fire[..., None], filled, calm)

    return dark.round().clip(0, 255).astype(np.uint8)


def take_lamplight_off(lit: np.ndarray) -> np.ndarray:
    """Give me the same photo in its evening light alone, without the light of its yellow lamps, and each pixel no lamp reaches as it was."""

    picture = lit.astype(np.float32)
    red, green, blue = picture[..., 0], picture[..., 1], picture[..., 2]
    is_evening = (red - blue < -EVENING_COLD) & (blue > NIGHT_SEEN)
    if is_evening.mean() < NIGHT_SHARE:
        raise SystemExit("STOPPED: too little of the photo is lit by a blue evening alone, so its lamplight cannot be told from it")
    red_share = np.median(red[is_evening] / blue[is_evening])                                    # how much red and green the evening has beside its blue
    green_share = np.median(green[is_evening] / blue[is_evening])

    warm = np.clip((red - blue + EVENING_COLD) / (2 * EVENING_COLD), 0, 1)                       # 0 where no lamp reaches, 1 where a lamp gives the colour
    glass = blue * (1 - 0.6 * np.clip((red - blue) / 120, 0, 1))                                 # a yellow lamp has some blue of its own; tried on a car park's tubes

    # the middle of a lamp is nearly white, so it is known by the yellow right beside it
    reach = 2 * max(1, lit.shape[1] // FIRE_HALO) + 1
    is_by_lamp = cv2.dilate(src=(red - blue > LAMP_YELLOW).astype(np.uint8), kernel=np.ones(shape=(reach, reach), dtype=np.uint8)) > 0
    is_lamp = is_by_lamp & (red > LAMP_BRIGHT)
    warm = np.where(is_lamp, 1, warm)
    glass = np.where(is_lamp, np.minimum(glass, DEAD_GLASS), glass)
    evening = np.stack([np.minimum(red, glass * red_share), np.minimum(green, glass * green_share), glass], axis=2)
    dark = picture * (1 - warm[..., None]) + evening * warm[..., None]

    return dark.round().clip(0, 255).astype(np.uint8)


def make_fires_glow(lit: np.ndarray,
                    strength: float) -> np.ndarray:
    """Give me the same photo with every small fire larger and brighter, and its light on the ground round it."""

    unit = lit.shape[1] / FIRE_HALO                                                              # the glow's reach, so a large and a small copy look alike
    fire = np.clip(lit.astype(np.float32) - put_fires_out(lit=lit), 0, None)
    wide = 2 * max(1, round(unit / 3)) + 1
    flame = cv2.GaussianBlur(src=cv2.dilate(src=fire, kernel=cv2.getStructuringElement(shape=cv2.MORPH_ELLIPSE, ksize=(wide, wide))), ksize=(0, 0), sigmaX=unit / 4)
    halo = cv2.GaussianBlur(src=flame, ksize=(0, 0), sigmaX=unit * 1.2)
    ground = cv2.GaussianBlur(src=flame, ksize=(0, 0), sigmaX=unit * 5)
    light = flame * 1.4 + halo * 1.6 + ground * 2.0                                              # tried on the hill of One More Stupid Hill
    is_sky = lit[..., 0].astype(int) - lit[..., 2].astype(int) < -SKY_COLD                       # clear air shows no light of a fire
    light = np.where(is_sky[..., None], 0, light)

    return (lit + light * strength).round().clip(0, 255).astype(np.uint8)


def enlarge_pictures(server: str,
                     folder: Path,
                     id_list: list[str]) -> None:
    """Make every picture four times as wide and as tall, one after the other, and leave out those that have it."""

    for picture_id in id_list:
        large_path = folder / f"{picture_id}-4x.png"
        if large_path.exists() and large_path.stat().st_mtime > (folder / f"{picture_id}.png").stat().st_mtime:
            continue
        _ask_server(server=server, service="upscale", picture_path=folder / f"{picture_id}.png").convert("RGB").save(large_path)
        print(f"enlarged {picture_id}", flush=True)


def pack_pictures(server: str,
                  folder: Path,
                  pack: dict) -> None:
    """Write the places, the cut-out athletes and the file that says where each lies."""

    effect = pack["effect"]
    box_dict = {}
    for picture_id in pack["places"]:
        source_dict = pack.get("dark_from", {}) | pack.get("fires_out", {}) | pack.get("lamplight_off", {})
        picture = _load_picture(folder=folder, picture_id=source_dict.get(picture_id, picture_id))
        if picture_id in pack.get("dark_from", {}):
            picture = Image.fromarray(switch_lamps_off(lit=np.array(picture)))
        if picture_id in pack.get("fires_out", {}):
            picture = Image.fromarray(put_fires_out(lit=np.array(picture)))
        if picture_id in pack.get("lamplight_off", {}):
            picture = Image.fromarray(take_lamplight_off(lit=np.array(picture)))
        if picture_id in pack.get("fires_glow", {}):
            picture = Image.fromarray(make_fires_glow(lit=np.array(picture), strength=pack["fires_glow"][picture_id]))
        if picture_id in pack.get("same_night", {}):
            lit = _load_picture(folder=folder, picture_id=pack["same_night"][picture_id]).resize(size=picture.size, resample=Image.LANCZOS)
            picture = Image.fromarray(match_night(dark=np.array(picture), lit=np.array(lit)))
        picture.save(VISUALIZER / f"assets/{effect}-{picture_id}.webp", quality=QUALITY)
    for picture_id in pack["athletes"]:
        picture = _load_picture(folder=folder, picture_id=picture_id)
        width, height = picture.size
        least_share = THING_SHARE if picture_id in pack.get("with_thing", []) else PART_SHARE
        cover = _load_cover(server=server, folder=folder, picture_id=picture_id, size=picture.size, least_share=least_share)
        row_list, column_list = np.where(cover.max(axis=1) > SEEN)[0], np.where(cover.max(axis=0) > SEEN)[0]
        left, right = max(0, column_list[0] - MARGIN), min(width, column_list[-1] + 1 + MARGIN)
        top, bottom = max(0, row_list[0] - MARGIN), min(height, row_list[-1] + 1 + MARGIN)
        colour = _spread_colour(colour=np.array(picture), cover=cover)
        body = np.dstack([colour, cover])[top:bottom, left:right]
        Image.fromarray(body).save(VISUALIZER / f"assets/{effect}-{picture_id}.webp", quality=QUALITY, exact=True)
        box_dict[picture_id] = [round(float(value), 5) for value in (left / width, 1 - bottom / height, (right - left) / width, (bottom - top) / height)]
        print(f"packed {picture_id}: {right - left} x {bottom - top}", flush=True)

    lines = "".join(f'  "{picture_id}": {{box: {json.dumps(box)}}},\n' for picture_id, box in box_dict.items())  # none for a film without cut-outs
    places = ", ".join(f'"{picture_id}"' for picture_id in pack["places"])
    text = ("// Written by media-vibe-studio's scripts/song-videos/pack_sport_pictures.py: the empty places, and where each cut-out athlete lies in the picture\n"
            "// (left, bottom, width and height, in shares of it)\n"
            f"export const PLACE_LIST = [{places}];\nexport const ATHLETE_DICT = {{\n{lines}}};\n")
    (VISUALIZER / f"kit/{effect}-pictures.js").write_text(data=text, encoding="utf-8")


def main() -> None:
    """Read what is asked and do it."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list_path", type=Path)
    parser.add_argument("step", choices=["enlarge", "pack"])
    parser.add_argument("--server", default=SERVER, help="the model server's address up to /v1, such as a tunnel to a machine with a graphics card")
    arguments = parser.parse_args()
    picture_list = json.loads(arguments.list_path.read_text(encoding="utf-8"))
    folder, pack = Path(picture_list["ref_dir"]), picture_list["pack"]
    if arguments.step == "enlarge":
        enlarge_pictures(server=arguments.server, folder=folder, id_list=pack["athletes"] + pack["places"])
    else:
        pack_pictures(server=arguments.server, folder=folder, pack=pack)


if __name__ == "__main__":
    main()
