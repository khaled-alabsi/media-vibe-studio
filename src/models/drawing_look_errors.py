"""The errors of the drawing looks: a look that does not exist, a video that has none to choose, a picture that cannot be painted."""


class DrawingLookError(ValueError):
    """The video's look cannot be chosen or used, with the reason."""


class UnpaintablePictureError(ValueError):
    """The flat drawing cannot be painted over, with the reason."""
