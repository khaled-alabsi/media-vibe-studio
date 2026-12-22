"""Features: the page is given the place of every face it can show, the very places the video's build lays it at."""

import studio_server
from services import studio_project_service


def test_the_page_stands_a_face_where_the_video_lays_it_in_every_corner_and_size_defect():
    # Defect: the page worked out the face's place by itself, so a large face stood at the bottom middle of the live view while
    # the video laid it in its corner, and a wide video's small face was drawn at about half its size.
    # Fix: the catalogue holds, for each kind of video, the place the build gives every corner and size.
    kind_dict = studio_server.build_catalogue()["kinds"]

    assert sorted(kind_dict) == ["long", "short"]
    for kind, settings in kind_dict.items():
        for size in ("small", "large"):
            for corner in ("top-left", "top-right", "bottom-left", "bottom-right"):
                look = studio_project_service._build_avatar_look(
                    project={"kind": kind}, scene={"title": "Hello", "avatar": {"shape": "circle", "corner": corner, "size": size}})
                assert settings["avatarPlaces"][size][corner] == look["place"], f"{kind}, {size}, {corner}"
