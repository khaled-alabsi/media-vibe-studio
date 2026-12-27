"""Cut a soldier walking away from the camera out of a photo, as a clean dark shape on a clear ground.

    python3 cut_soldiers.py <photo.jpg> <folder>      writes soldier-a.png

The photo: "MRF-E 19 2- Annual 30 km Norwegian Foot March (5419433).jpg", U.S. Marine Corps (Lance Cpl. Larisa Chavez),
public domain, on Wikimedia Commons; the man on the right. He carries a pack and no weapon; as a dark shape he shows no
badge. His outline is traced by hand and OpenCV's GrabCut tightens it to the edge in the photo, with no model.
"""

import sys
from pathlib import Path

import cv2
import numpy as np

PHOTO_SIZE = (5760, 3840)
CORNER, PIECE = (2750, 420), (1900, 3400)              # the part of the photo that holds him
TRACE_SCALE = 1900 / 1440                              # the outline was traced on a view 1440 px wide
OUTLINE = [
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
EDGE_PLAY = 14                                         # how far, in pixels of half size, GrabCut may move the traced edge


def cut_man(photo: np.ndarray) -> np.ndarray:
    """Give me the man with a clear ground (BGRA), cut to his own box."""

    left, top = CORNER
    piece = photo[top:top + PIECE[1], left:left + PIECE[0]]
    half = cv2.resize(piece, (PIECE[0] // 2, PIECE[1] // 2), interpolation=cv2.INTER_AREA)
    traced = np.zeros(half.shape[:2], np.uint8)
    cv2.fillPoly(traced, [np.round(np.array(OUTLINE) * TRACE_SCALE / 2).astype(np.int32)], 255)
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
    shape = cv2.GaussianBlur(cv2.resize(shape, PIECE, interpolation=cv2.INTER_CUBIC), (0, 0), 1.4)
    man = cv2.cvtColor(piece, cv2.COLOR_BGR2BGRA)
    man[:, :, 3] = shape
    x, y, wide, high = cv2.boundingRect((shape > 8).astype(np.uint8))

    return man[y:y + high, x:x + wide]


def main():
    source, folder = Path(sys.argv[1]), Path(sys.argv[2])
    photo = cv2.imread(str(source), cv2.IMREAD_COLOR)
    if (photo.shape[1], photo.shape[0]) != PHOTO_SIZE:
        raise SystemExit(f"{source} is {photo.shape[1]} x {photo.shape[0]}, the outline is for {PHOTO_SIZE}")
    man = cut_man(photo)
    cv2.imwrite(str(folder / "soldier-a.png"), man)
    print(folder / "soldier-a.png", man.shape[1], man.shape[0])


if __name__ == "__main__":
    main()
