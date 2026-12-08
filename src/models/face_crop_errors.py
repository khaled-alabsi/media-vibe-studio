"""What stops a face's crop box from being cut out of its picture or pasted back into it."""

from __future__ import annotations


class FaceCropError(ValueError):
    """The face's picture or FlashHead's clip cannot be cut or pasted as the face's crop box says."""
