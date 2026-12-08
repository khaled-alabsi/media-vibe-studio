"""Where the head is in a face's picture: the square FlashHead is fed and the ellipse its talking frames are pasted back
through. All numbers are pixels of the face picture's file."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FaceCropSpec:
    left: int                                                 # the square's left edge
    top: int                                                  # the square's top edge
    side: int                                                 # the square's width and height; the head fills about 60% of it
    head_center_x: int                                        # the centre of the ellipse round the head, from the picture's left
    head_center_y: int                                        # the centre of the ellipse round the head, from the picture's top
    head_radius_x: int                                        # half the ellipse's width
    head_radius_y: int                                        # half the ellipse's height
