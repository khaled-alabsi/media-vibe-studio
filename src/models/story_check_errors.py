"""The errors of the story check, the reading of a video's words as its viewer hears them."""


class StoryCheckAnswerError(ValueError):
    """The language model answered with no reading of the words the program can use."""


class StoryCheckInputError(ValueError):
    """The video has no spoken words to read."""
