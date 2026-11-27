"""Why a picture the program was asked to make could not be made."""

from __future__ import annotations


class PictureNotMadeError(RuntimeError):
    """No picture could be made: `detail` says why, `fix` what the scene designer can do instead."""

    def __init__(self,
                 detail: str,
                 fix: str) -> None:
        super().__init__(detail)
        self.detail = detail
        self.fix = fix


class PictureHostError(RuntimeError):
    """No machine of the network drew the picture: `detail` says why, for each host tried."""

    def __init__(self,
                 detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class PictureRefusedError(RuntimeError):
    """The picture critic refused a picture before it was drawn: `detail` says why, `fix` what the scene designer can
    choose instead. Never answered with a stand-in: the picture does not belong in the video."""

    def __init__(self,
                 detail: str,
                 fix: str) -> None:
        super().__init__(detail)
        self.detail = detail
        self.fix = fix
