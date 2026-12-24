"""The error of a video's design: a style with no designs to choose from, or a design that does not exist."""


class VideoDesignError(ValueError):
    """The video's design cannot be chosen, with the reason."""
