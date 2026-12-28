"""The real filming model of the starship for the Star Trek start intro: cut out of a museum photo, then flown through space.

    .venv/bin/python scripts/series-intros/ship_photo.py cut <photo> <cut-out.png>
    .venv/bin/python scripts/series-intros/ship_photo.py fly <cut-out.png> <parts folder> <frame,frame,...>

`cut` follows the outline below (measured on the photo at 1920 px wide) and lets the photo's own edges decide the last pixels.
`fly` writes ship-<frame>.png, 1080 x 1920 and clear around the ship. The photo is bent by a depth picture, near parts more
than far ones, so a small turn shows a solid ship; the light falls from the right, where the light on Saturn comes from.
"""

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

FPS = 30
WIDTH, HEIGHT = 1080, 1920
CUT_WIDTH = 1920                                  # the outline is measured on the photo at this width
EDGE_BAND_PX = 7                                  # how far the photo's own edge may lie from the outline
OUTLINE = np.array([
    (433, 541), (448, 526), (520, 509), (600, 495), (700, 485), (830, 480), (922, 481), (935, 474), (975, 474), (987, 482),
    (1080, 488), (1200, 506), (1320, 535), (1410, 561), (1460, 579), (1467, 590), (1440, 603), (1340, 607), (1250, 609),
    (1190, 614), (1120, 632), (1080, 660), (1050, 695), (1028, 732), (1016, 762), (1060, 785), (1110, 800), (1150, 832),
    (1174, 870), (1183, 910), (1178, 945), (1200, 973), (1240, 992), (1300, 1003), (1360, 1003), (1412, 985), (1440, 955),
    (1453, 920), (1450, 892), (1400, 855), (1345, 795), (1300, 750), (1291, 726), (1300, 711), (1330, 705), (1385, 712),
    (1480, 745), (1600, 795), (1700, 845), (1760, 885), (1780, 915), (1778, 950), (1765, 968), (1720, 974), (1640, 962),
    (1555, 935), (1562, 1000), (1563, 1060), (1550, 1100), (1500, 1130), (1430, 1146), (1250, 1146), (1080, 1136),
    (900, 1134), (780, 1136), (600, 1131), (490, 1114), (425, 1088), (380, 1045), (367, 1000), (374, 960), (390, 928),
    (330, 932), (230, 931), (178, 916), (168, 893), (172, 865), (200, 830), (300, 770), (420, 713), (500, 674), (560, 657),
    (602, 664), (616, 685), (606, 715), (570, 760), (530, 805), (480, 862), (465, 890), (470, 925), (490, 953), (530, 972),
    (600, 979), (660, 976), (710, 962), (738, 940), (728, 900), (724, 860), (735, 825), (762, 798), (820, 770), (880, 756),
    (905, 755), (893, 720), (872, 680), (838, 640), (788, 605), (720, 586), (600, 573), (480, 562), (437, 552)])
NACELLE_LIST = [np.array([(168, 893), (200, 830), (300, 765), (500, 668), (616, 665), (606, 715), (480, 862), (440, 915), (230, 935)]),
                np.array([(1291, 726), (1330, 703), (1480, 745), (1700, 845), (1780, 915), (1770, 970), (1640, 965), (1450, 892), (1345, 795)])]
# the middle of the brown strip along each long engine, and how wide the strip's surroundings are searched
STRIP_LIST = [np.array([(600, 698), (560, 755), (510, 805), (458, 858), (415, 888), (330, 907), (250, 909), (178, 897)]),
              np.array([(1318, 738), (1350, 782), (1400, 828), (1450, 868), (1540, 912), (1640, 942), (1720, 953), (1774, 947)])]
STRIP_SEARCH_PX = 30
# where the model's small engines are, on the photo at 1920 px wide: middle, half width, half height
IMPULSE_LIST = [((618, 566), (36, 7)), ((1294, 599), (38, 7)), ((959, 739), (44, 8))]
MARGIN_PX = 60
KEPT_WIDTH = 2400

# the flight: the planet stands (STANDS_AT in intros.html), then the ship jumps in out of the point the stars come from (SHIP_JUMPS_AT)
FROM_SECONDS, ARRIVED_SECONDS, END_SECONDS = 1.08, 1.52, 3.0
STARS_FROM = (540, 900)                                                       # where the stars of intros.html come from
PLACE_TO = (546, 1096)                                                        # the ship's middle: clear of the planet and the name
WIDE_FROM, WIDE_TO, WIDE_END = 26, 868, 905                                   # how wide the ship is, in px
BANK_FROM, BANK_TO, BANK_END = -14.0, -4.0, -2.0                              # degrees, as a plane leans in a curve
TURN_FROM, TURN_TO, TURN_END = -30.0, -9.0, 9.0                               # px the nearest part moves against the farthest


def ease_out(value):
    """Give me 0 to 1, fast at first and slowing to a stop."""
    share = min(1.0, max(0.0, value))

    return 1 - (1 - share) ** 3


def find_between(first, last, share):
    """Give me the value that lies `share` of the way from the first to the last."""
    return first + (last - first) * share


def cut_ship(photo_path, target):
    """Write the ship alone, with everything of the museum clear, at the photo's own size."""
    photo = cv2.imread(filename=str(photo_path))
    small = cv2.resize(src=photo, dsize=(CUT_WIDTH, round(photo.shape[0] * CUT_WIDTH / photo.shape[1])), interpolation=cv2.INTER_AREA)
    inside = np.zeros(small.shape[:2], np.uint8)
    cv2.fillPoly(img=inside, pts=[OUTLINE], color=1)

    # 1. inside the band round the outline the photo decides, everywhere else the outline
    brush = cv2.getStructuringElement(shape=cv2.MORPH_ELLIPSE, ksize=(EDGE_BAND_PX * 2 + 1, EDGE_BAND_PX * 2 + 1))
    surely_ship = cv2.erode(src=inside, kernel=brush)
    maybe_ship = cv2.dilate(src=inside, kernel=brush)
    marks = np.full(inside.shape, cv2.GC_BGD, np.uint8)
    marks[maybe_ship == 1] = cv2.GC_PR_BGD
    marks[inside == 1] = cv2.GC_PR_FGD
    marks[surely_ship == 1] = cv2.GC_FGD
    cv2.grabCut(img=small, mask=marks, rect=None, bgdModel=np.zeros((1, 65)), fgdModel=np.zeros((1, 65)), iterCount=6, mode=cv2.GC_INIT_WITH_MASK)
    found = np.where((marks == cv2.GC_FGD) | (marks == cv2.GC_PR_FGD), 1.0, 0.0)

    # 2. a smooth edge at the photo's size, one pixel further in, so no rim of the museum stays
    large = cv2.resize(src=found, dsize=(photo.shape[1], photo.shape[0]), interpolation=cv2.INTER_CUBIC)
    alpha = np.clip((cv2.GaussianBlur(src=large, ksize=(0, 0), sigmaX=3.0) - 0.62) / 0.3, 0, 1)
    rows, columns = np.nonzero(alpha > 0)
    scale = photo.shape[1] / CUT_WIDTH
    top, bottom = rows.min() - MARGIN_PX, rows.max() + MARGIN_PX
    left, right = columns.min() - MARGIN_PX, columns.max() + MARGIN_PX
    picture = np.dstack([photo, np.round(alpha * 255).astype(np.uint8)])[top:bottom, left:right]
    picture[alpha[top:bottom, left:right] == 0] = 0

    # 3. no larger than the flight shows it
    shrink = KEPT_WIDTH / picture.shape[1]
    picture = cv2.resize(src=picture, dsize=(KEPT_WIDTH, round(picture.shape[0] * shrink)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(filename=str(target), img=picture)
    place = {"left": left * shrink, "top": top * shrink, "scale": scale * shrink}
    Path(target).with_suffix(".json").write_text(data=json.dumps(place), encoding="utf-8")


def find_on_cut(points, place):
    """Give me points measured on the photo as places on the cut-out."""
    return np.asarray(a=points, dtype=float) * place["scale"] - (place["left"], place["top"])


def light_ship(picture, place):
    """Give me the ship lit for space: bright from the right, dark on the left, its engines alight."""
    height, width = picture.shape[:2]
    colour = picture[..., :3].astype(np.float32) / 255
    across = np.linspace(start=0, stop=1, num=width, dtype=np.float32)[None, :, None]

    # 1. the light: hard from the right, a cold rest on the left, more contrast than the museum's lamps gave
    colour = np.clip((colour - 0.10) * 1.12, 0, 1) ** 1.35
    warm, cold = np.array((0.86, 0.95, 1.0)), np.array((0.62, 0.50, 0.44))                # blue, green, red
    colour = colour * (cold * (1 - across) + warm * across) * (0.55 + 0.6 * across)

    # 2. the brown strips along the two long engines shine blue, the three small engines red
    strips = np.zeros((height, width), np.uint8)
    for strip in STRIP_LIST:
        cv2.polylines(img=strips, pts=[np.round(find_on_cut(points=strip, place=place)).astype(np.int32)], isClosed=False, color=1,
                      thickness=round(STRIP_SEARCH_PX * place["scale"]))
    blue, green, red = [picture[..., channel].astype(np.float32) for channel in range(3)]
    is_brown = (strips == 1) & (red < 150) & (red > blue * 1.12) & (red > 24)
    closing = cv2.getStructuringElement(shape=cv2.MORPH_ELLIPSE, ksize=(17, 17))              # one even strip, without gaps
    is_brown = cv2.morphologyEx(src=is_brown.astype(np.uint8), op=cv2.MORPH_CLOSE, kernel=closing) == 1
    shine = cv2.GaussianBlur(src=is_brown.astype(np.float32), ksize=(0, 0), sigmaX=3)[..., None]
    colour = colour * (1 - shine) + shine * np.array((1.0, 0.72, 0.34)) * (0.55 + 0.9 * red[..., None] / 150)
    halo = cv2.GaussianBlur(src=is_brown.astype(np.float32), ksize=(0, 0), sigmaX=26)[..., None]
    colour = colour + halo * np.array((0.60, 0.34, 0.10))
    for middle, half in IMPULSE_LIST:
        x, y = find_on_cut(points=middle, place=place)
        spot = np.zeros((height, width), np.float32)
        cv2.ellipse(img=spot, center=(round(x), round(y)), axes=(round(half[0] * place["scale"]), round(half[1] * place["scale"])),
                    angle=0, startAngle=0, endAngle=360, color=1.0, thickness=-1)
        core = cv2.GaussianBlur(src=spot, ksize=(0, 0), sigmaX=6)[..., None]
        wide = cv2.GaussianBlur(src=spot, ksize=(0, 0), sigmaX=34)[..., None]
        colour = colour + core * np.array((0.16, 0.30, 0.95)) + wide * np.array((0.04, 0.10, 0.45))

    return np.clip(colour, 0, 1)


def build_depth(shape, place):
    """Give me how near each part is, 0 at the front of the disc and 1 at the ends of the two long engines."""
    height, width = shape
    row = (np.arange(height, dtype=np.float32) + place["top"]) / place["scale"]
    depth = np.repeat(a=np.clip((row - 480) / (1140 - 480), 0, 1)[:, None], repeats=width, axis=1) * 0.75
    raised = np.zeros((height, width), np.float32)
    for nacelle in NACELLE_LIST:
        cv2.fillPoly(img=raised, pts=[np.round(find_on_cut(points=nacelle, place=place)).astype(np.int32)], color=0.32)
    raised = cv2.GaussianBlur(src=raised, ksize=(0, 0), sigmaX=40)

    return depth + raised


def find_flight(seconds):
    """Give me where the ship is, how wide, how far it leans and how far it has turned at this second."""
    share = ease_out(value=(seconds - FROM_SECONDS) / (ARRIVED_SECONDS - FROM_SECONDS))
    drift = min(1.0, max(0.0, (seconds - FROM_SECONDS) / (END_SECONDS - FROM_SECONDS)))
    # the width follows 1 / distance, and so does the way from the point the stars come from
    distance = find_between(first=1 / WIDE_FROM, last=1 / WIDE_TO, share=share)
    wide = 1 / distance * find_between(first=1, last=WIDE_END / WIDE_TO, share=drift)
    place = [STARS_FROM[axis] + (PLACE_TO[axis] - STARS_FROM[axis]) * wide / WIDE_TO for axis in (0, 1)]
    bank = find_between(first=BANK_FROM, last=BANK_TO, share=share) + (BANK_END - BANK_TO) * drift
    turn = find_between(first=TURN_FROM, last=TURN_TO, share=share) + (TURN_END - TURN_TO) * drift

    return place, wide, bank, turn


def draw_ship(colour, alpha, depth, seconds):
    """Give me the whole frame, clear round the ship, as it stands at this second."""
    height, width = alpha.shape
    (middle_x, middle_y), wide, bank, turn = find_flight(seconds=seconds)
    scale = wide / width
    angle = math.radians(bank)

    # 1. for each pixel of the screen: the place on the cut-out, leaned and sized
    screen_x, screen_y = np.meshgrid(np.arange(WIDTH, dtype=np.float32), np.arange(HEIGHT, dtype=np.float32))
    from_x, from_y = screen_x - middle_x, screen_y - middle_y
    cut_x = (from_x * math.cos(angle) + from_y * math.sin(angle)) / scale + width / 2
    cut_y = (-from_x * math.sin(angle) + from_y * math.cos(angle)) / scale + height / 2

    # 2. near parts lie further along the turn than far ones
    shifted_x = cut_x
    for _round in range(3):
        near = cv2.remap(src=depth, map1=shifted_x.astype(np.float32), map2=cut_y.astype(np.float32), interpolation=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)
        shifted_x = cut_x - turn * near * width / WIDE_TO
    premultiplied = np.dstack([colour * alpha[..., None], alpha]).astype(np.float32)
    if scale < 0.5:                                # small pictures are read from a softened copy, so no edge flickers
        premultiplied = cv2.GaussianBlur(src=premultiplied, ksize=(0, 0), sigmaX=0.42 / scale)
    drawn = cv2.remap(src=premultiplied, map1=shifted_x.astype(np.float32), map2=cut_y.astype(np.float32), interpolation=cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    return drawn


def fly_ship(cut_path, folder, frame_list):
    """Write ship-<frame>.png for each frame, with the blur of its own speed, and an empty list of further lights."""
    picture = cv2.imread(filename=str(cut_path), flags=cv2.IMREAD_UNCHANGED)
    place = json.loads(Path(cut_path).with_suffix(".json").read_text(encoding="utf-8"))
    colour = light_ship(picture=picture, place=place).astype(np.float32)
    alpha = picture[..., 3].astype(np.float32) / 255
    depth = build_depth(shape=alpha.shape, place=place)

    for frame in frame_list:
        seconds = frame / FPS
        speed = abs(find_flight(seconds=seconds + 0.5 / FPS)[1] - find_flight(seconds=seconds)[1]) / 2
        step_count = max(1, min(24, round(speed / 3)))
        drawn = sum(draw_ship(colour=colour, alpha=alpha, depth=depth, seconds=seconds + 0.8 * step / step_count / FPS) for step in range(step_count))
        drawn = drawn / step_count
        solid = drawn[..., 3:]
        clear = np.where(solid > 0.001, drawn[..., :3] / np.maximum(solid, 0.001), 0)
        frame_picture = np.round(np.clip(np.dstack([clear, solid]), 0, 1) * 255).astype(np.uint8)
        cv2.imwrite(filename=str(folder / f"ship-{frame:03d}.png"), img=frame_picture)
        (folder / f"ship-{frame:03d}.json").write_text(data="[]", encoding="utf-8")


def main():
    what, source, target, *rest = sys.argv[1:]
    if what == "cut":
        cut_ship(photo_path=Path(source), target=Path(target))
    elif what == "fly":
        fly_ship(cut_path=Path(source), folder=Path(target), frame_list=[int(frame) for frame in rest[0].split(",")])
    else:
        raise SystemExit(f"unknown command {what}: use cut or fly")


main()
