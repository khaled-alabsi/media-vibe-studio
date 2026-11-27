"""The studio server's errors."""


class StudioRequestError(ValueError):
    """A request the server cannot carry out as sent: the page shows its message to the owner."""


class StudioLoginError(Exception):
    """Nobody is logged in, or the name and password do not match: the page shows its login screen."""


class StudioHostError(Exception):
    """A model host the studio needs (the language model, the picture model, the voice) does not answer or is not set:
    the page shows the message in place of the made result."""


class StudioAccessError(Exception):
    """The logged-in user may not open or change this project: it is neither theirs nor shared with them."""
