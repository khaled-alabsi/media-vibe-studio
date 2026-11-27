"""The shape of the finished video: wide for a screen, or tall for a phone's short-video feed."""

from __future__ import annotations

LANDSCAPE = "landscape"                                       # 1920 x 1080, 16:9; an image is always this
SHORTS = "shorts"                                             # 1080 x 1920, 9:16, for YouTube Shorts, TikTok and Reels
VIDEO_FORMATS = (LANDSCAPE, SHORTS)
# the shape of a run folder whose record names none: it was made before the shape could be chosen, so it is wide. A
# new run's shape when its line gives no `--format` is the setting `video.defaultFormat`
UNRECORDED_VIDEO_FORMAT = LANDSCAPE

# A tall video's default length is the video kind's own, about 90 seconds, told to the workers as a wish. The feeds
# allow a vertical video up to 3 minutes (YouTube Shorts) or 10 (TikTok), and no length is ever checked for them.
