"""Cut a walking soldier out of a photo, as a clean shape on a clear ground.

    python3 cut_soldiers.py <a|b> <photo.jpg> <folder>      writes soldier-a.png or soldier-b.png

Both photos are U.S. Marine Corps pictures of the annual 30 km Norwegian Foot March, public domain, on Wikimedia Commons:
`a` is the man on the right of "MRF-E 19 2- Annual 30 km Norwegian Foot March (5419433).jpg" (Lance Cpl. Larisa Chavez),
walking away; `b` the man with number 41 in "... (5419449).jpg", who walks and looks back. Each carries a pack and no
weapon; as a dark shape neither shows a badge. An outline is traced by hand and OpenCV's GrabCut tightens it to the edge
in the photo, with no model.
"""

import sys
from pathlib import Path

import cv2
import numpy as np

OUTLINE_A = [
    (495, 135), (520, 100), (570, 75), (640, 80), (700, 105), (750, 150), (765, 185), (757, 228), (850, 245), (1000, 290),
    (1062, 345), (1092, 395), (1096, 530), (1125, 580), (1195, 645), (1262, 722), (1300, 795), (1305, 835), (1288, 875),
    (1270, 1000), (1250, 1080), (1228, 1170), (1228, 1290), (1200, 1342), (1140, 1352), (1110, 1345), (1096, 1300),
    (1100, 1240), (1085, 1185), (1030, 1150), (1002, 1105), (1005, 1270),
    (1025, 1295), (980, 1325), (950, 1400), (935, 1500), (920, 1600), (900, 1700), (868, 1722), (862, 1800), (885, 1842),
    (858, 1885), (870, 2000), (892, 2100), (900, 2190), (872, 2212), (878, 2300), (900, 2350), (920, 2425), (933, 2530),
    (900, 2560), (800, 2574), (660, 2574), (640, 2540), (648, 2470), (665, 2300), (640, 2252), (628, 2200), (600, 2100),
    (560, 2000), (545, 1930), (520, 1860), (495, 1780), (470, 1700), (458, 1650), (426, 1500), (430, 1430), (415, 1300),
    (415, 1215), (400, 1160), (360, 1100), (350, 1030), (357, 950),
    (376, 860), (288, 878), (265, 895), (225, 965), (228, 1060), (232, 1132), (272, 1172), (278, 1220), (250, 1222),
    (240, 1272), (200, 1295), (160, 1282), (132, 1222), (150, 1200), (120, 1165), (140, 1100), (95, 990), (88, 940),
    (110, 860), (150, 775), (200, 690), (260, 600), (340, 522), (420, 470), (430, 440), (430, 380), (470, 300),
    (490, 288), (486, 250), (500, 238), (496, 200),
]
OUTLINE_B = [
    (930, 40), (1000, 55), (1050, 90), (1080, 130), (1070, 170), (1062, 195), (1072, 230), (1050, 270), (1040, 320),
    (1010, 380), (990, 405), (950, 410), (945, 440), (965, 470), (990, 520), (1000, 560), (1015, 600), (1012, 695),
    (975, 700), (945, 712), (960, 760), (1000, 815), (1045, 800), (1055, 860), (1040, 875), (1070, 920), (1100, 955),
    (1135, 950), (1180, 975), (1215, 1015), (1222, 1040), (1205, 1065), (1200, 1100), (1180, 1125), (1130, 1120),
    (1112, 1095), (1122, 1070), (1095, 1040), (1085, 1020), (1040, 1022), (990, 985), (960, 930), (940, 905),
    (905, 930), (860, 965), (830, 1070), (815, 1100), (832, 1140), (855, 1200), (862, 1300), (865, 1400), (862, 1500),
    (850, 1650), (830, 1750), (820, 1850), (800, 1950), (810, 2050), (800, 2150), (815, 2230), (772, 2240), (775, 2300),
    (792, 2370), (850, 2420), (855, 2480), (800, 2520), (700, 2532), (640, 2515), (630, 2532), (520, 2526), (455, 2500),
    (455, 2440), (470, 2350), (475, 2272), (460, 2220), (460, 2150), (480, 2080), (490, 2000), (505, 1880), (510, 1750),
    (500, 1700), (470, 1550), (455, 1450), (430, 1400), (425, 1372), (445, 1330), (420, 1300), (395, 1250), (372, 1215),
    (340, 1270), (335, 1320), (335, 1380), (325, 1440), (300, 1445), (290, 1412), (280, 1465), (245, 1460), (225, 1420),
    (205, 1410), (195, 1360), (195, 1320), (215, 1290), (250, 1230), (280, 1170), (320, 1080), (345, 1040), (300, 1060),
    (200, 1030), (140, 990), (90, 960), (80, 900), (45, 880), (50, 790), (60, 700), (35, 640), (40, 600), (100, 590),
    (160, 540), (180, 470), (230, 420), (290, 390), (350, 370), (420, 350), (470, 310), (540, 280), (650, 285),
    (770, 300), (790, 270), (800, 200), (795, 130), (820, 80), (870, 45),
]
MEN = {  # the photo's size, the part of it that holds the man (corner and size), the width of the view he was traced on
    "a": ((5760, 3840), (2750, 420), (1900, 3400), 1440, OUTLINE_A),
    "b": ((5206, 3471), (2630, 650), (1300, 2650), 1264, OUTLINE_B),
}
LABELS = {  # white papers and name labels, as boxes on the traced view; each is painted over from the cloth round it
    "a": [(868, 588, 956, 722), (416, 1420, 470, 1680)],
    "b": [(568, 1352, 730, 1570)],
}
EDGE_PLAY = 14                                         # how far, in pixels of half size, GrabCut may move the traced edge


def cut_man(photo: np.ndarray, which: str) -> np.ndarray:
    """Give me the man with a clear ground (BGRA), cut to his own box."""

    _size, (left, top), piece_size, view_wide, outline = MEN[which]
    piece = photo[top:top + piece_size[1], left:left + piece_size[0]]
    half = cv2.resize(piece, (piece_size[0] // 2, piece_size[1] // 2), interpolation=cv2.INTER_AREA)
    traced = np.zeros(half.shape[:2], np.uint8)
    cv2.fillPoly(traced, [np.round(np.array(outline) * piece_size[0] / view_wide / 2).astype(np.int32)], 255)
    brush = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (EDGE_PLAY * 2 + 1, EDGE_PLAY * 2 + 1))
    mask = np.full(traced.shape, cv2.GC_BGD, np.uint8)
    mask[cv2.dilate(traced, brush) > 0] = cv2.GC_PR_BGD
    mask[traced > 0] = cv2.GC_PR_FGD
    mask[cv2.erode(traced, brush) > 0] = cv2.GC_FGD
    cv2.grabCut(half, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    shape = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(shape)
    shape = np.where(labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
    shape = cv2.morphologyEx(shape, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    shape = cv2.GaussianBlur(cv2.resize(shape, piece_size, interpolation=cv2.INTER_CUBIC), (0, 0), 1.4)
    covered = np.zeros(piece.shape[:2], np.uint8)
    for box in LABELS[which]:
        left, top, right, bottom = (round(value * piece_size[0] / view_wide) for value in box)
        covered[top:bottom, left:right] = 255
    man = cv2.cvtColor(cv2.inpaint(piece, covered, 12, cv2.INPAINT_TELEA), cv2.COLOR_BGR2BGRA)
    man[:, :, 3] = shape
    x, y, wide, high = cv2.boundingRect((shape > 8).astype(np.uint8))

    return man[y:y + high, x:x + wide]


def main():
    which, source, folder = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    photo = cv2.imread(str(source), cv2.IMREAD_COLOR)
    size = MEN[which][0]
    if (photo.shape[1], photo.shape[0]) != size:
        raise SystemExit(f"{source} is {photo.shape[1]} x {photo.shape[0]}, the outline of man {which} is for {size}")
    man = cut_man(photo, which)
    target = folder / f"soldier-{which}.png"
    cv2.imwrite(str(target), man)
    print(target, man.shape[1], man.shape[0])


if __name__ == "__main__":
    main()
