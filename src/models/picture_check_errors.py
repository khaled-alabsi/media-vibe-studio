"""The errors of the picture check, the reading of a built scene's pictures against the sentences they are shown with."""


class PictureCheckAnswerError(ValueError):
    """A model answered with no reading of the pictures the program can use."""


class PictureCheckInputError(ValueError):
    """The scene has no sentence to check, or a picture of it cannot be read from the video."""
