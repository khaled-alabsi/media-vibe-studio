"""The shape of the finished video: wide for a screen, or tall for a phone's short-video feed."""

from __future__ import annotations

LANDSCAPE = "landscape"                                       # 1920 x 1080, 16:9; an image is always this
SHORTS = "shorts"                                             # 1080 x 1920, 9:16, for YouTube Shorts, TikTok and Reels
VIDEO_FORMATS = (LANDSCAPE, SHORTS)
# the shape of a run folder whose record names none: it was made before the shape could be chosen, so it is wide. A
# new run's shape when its line gives no `--format` is the setting `video.defaultFormat`
UNRECORDED_VIDEO_FORMAT = LANDSCAPE

# A tall video's default length is the video kind's own, about 90 seconds, told to the workers as a wish, and a wished
# length is never checked. The one length that is checked is the platform's own: YouTube counts a tall video as a Short
# only under 3 minutes (`video.shortsMaxSeconds`), so a script whose narration would reach it is sent back in phase 2 and
# phase 3 fails on a narration that does.

# the last picture held after the narration's last scene (constitution rule 36), so every video is this much longer than its narration
ENDING_HOLD_S = 1.5
