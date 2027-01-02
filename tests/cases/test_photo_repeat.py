"""One photo is used twice at the most in a studio project: the same file, cuts of one source photo, and colour photos of one
shoot (the same clothes and background) all count as one photo."""

import sys
import tempfile
from pathlib import Path

from PIL import Image
from PIL import ImageDraw

from services import studio_project_service


def _write_photo(path: Path,
                 background: tuple[int, int, int],
                 clothes: tuple[int, int, int],
                 head_left: int) -> None:
    """A stand-in photo: a background, a person's clothes and a head turned to one side or the other."""

    image = Image.new(mode="RGB", size=(200, 200), color=background)
    draw = ImageDraw.Draw(im=image)
    draw.rectangle(xy=(40, 100, 160, 200), fill=clothes)
    draw.ellipse(xy=(head_left, 30, head_left + 50, 100), fill=(210, 150, 120))
    image.save(fp=path)


def _build_project(file_list: list[str],
                   picture_list: list[dict]) -> dict:
    frame_list = [{"id": f"frame-{position}", "src": f"resource:{file}"} for position, file in enumerate(file_list)]

    return {"scenes": [{"id": "s01-reel", "data": {"frames": frame_list}}], "pictures": picture_list}


def _list_refusals(file_list: list[str],
                   picture_list: list[dict] | None = None) -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name, head_left in (("talk-left.png", 55), ("talk-middle.png", 75), ("talk-right.png", 95)):
            _write_photo(path=media_dir / name, background=(210, 200, 160), clothes=(150, 140, 110), head_left=head_left)
        _write_photo(path=media_dir / "beach.png", background=(60, 140, 220), clothes=(200, 40, 40), head_left=70)
        _write_photo(path=media_dir / "forest.png", background=(30, 110, 40), clothes=(240, 220, 30), head_left=80)
        for name, head_left in (("grey-one.png", 55), ("grey-two.png", 75), ("grey-three.png", 95)):
            _write_photo(path=media_dir / name, background=(120, 120, 120), clothes=(60, 60, 60), head_left=head_left)
        project = _build_project(file_list=file_list, picture_list=picture_list or [])

        return studio_project_service.list_repeated_photo_refusals(project=project, media_dir=media_dir)


def test_one_shoot_shown_more_than_twice_is_refused_defect() -> None:
    # The defect: a video showed one talk's photos over and over, the head turned one way or the other, and nothing refused it;
    # the owner: "the same closes, the same background, so it is one photo". The fix refuses a third use of one photo.
    refusal_list = _list_refusals(file_list=["talk-left.png", "talk-middle.png", "talk-right.png", "beach.png"])

    assert len(refusal_list) == 1 and "3 times" in refusal_list[0] and "talk-right.png" in refusal_list[0], refusal_list
    assert "beach.png" not in refusal_list[0], refusal_list


def test_one_file_or_one_source_used_three_times_is_refused() -> None:
    credit = "A Person | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Talk.jpg"
    cut_list = [{"file": name, "credit": credit} for name in ("grey-one.png", "beach.png", "forest.png")]

    assert len(_list_refusals(file_list=["beach.png", "beach.png", "beach.png"])) == 1
    assert len(_list_refusals(file_list=["grey-one.png", "beach.png", "forest.png"], picture_list=cut_list)) == 1


def test_two_uses_other_shoots_grey_photos_and_drawings_are_left_alone() -> None:
    drawn_list = [{"file": name, "drawn": True, "credit": "Picture made by a model"}
                  for name in ("talk-left.png", "talk-middle.png", "talk-right.png")]

    assert _list_refusals(file_list=["talk-left.png", "talk-middle.png", "beach.png", "beach.png"]) == []
    assert _list_refusals(file_list=["talk-left.png", "beach.png", "forest.png"]) == []
    assert _list_refusals(file_list=["grey-one.png", "grey-two.png", "grey-three.png"]) == []
    assert _list_refusals(file_list=["talk-left.png", "talk-middle.png", "talk-right.png"], picture_list=drawn_list) == []


def test_different_old_prints_toned_in_one_brown_are_different_photos_defect() -> None:
    # The defect: three black-and-white photos (a woman in a cloak, an old woman, a house) toned in the same brown were refused as "the same
    # photo comes 3 times", since their colour counts are alike. The fix reads a photo of one single hue as grey.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name, head_left in (("one.png", 20), ("two.png", 70), ("three.png", 130)):
            image = Image.new(mode="RGB", size=(200, 200), color=(133, 120, 104))
            draw = ImageDraw.Draw(im=image)
            draw.rectangle(xy=(40, 100, 160, 200), fill=(69, 61, 53))
            draw.ellipse(xy=(head_left, 30, head_left + 50, 100), fill=(190, 173, 150))
            image.save(fp=media_dir / name)
        project = _build_project(file_list=["one.png", "two.png", "three.png"], picture_list=[])

        assert studio_project_service.list_repeated_photo_refusals(project=project, media_dir=media_dir) == []


def test_pictures_from_space_of_one_fall_are_each_their_own_picture_defect() -> None:
    # The defect: a place video's fall from space through four pictures of one lake (48, 24, 12 and 6 km wide) was
    # refused as "the same photo comes 5 times", since the land round the lake gives every picture the same colours.
    # The fix lets the pictures a place_dive scene falls through count only as themselves: each file still counts its uses.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name, head_left in (("space-48.png", 55), ("space-24.png", 75), ("space-12.png", 95)):
            _write_photo(path=media_dir / name, background=(30, 110, 40), clothes=(150, 140, 110), head_left=head_left)
        dive_scene = {"id": "s02-where", "template": "place_dive",
                      "data": {"pictures": [{"id": "w48", "src": "resource:space-48.png"},
                                            {"id": "w24", "src": "resource:space-24.png"},
                                            {"id": "w12", "src": "resource:space-12.png"}]}}
        closing_scene = {"id": "s08-closing", "template": "place_dive",
                         "data": {"pictures": [{"id": "w48", "src": "resource:space-48.png"}]}}
        today_scene = {"id": "s07-today", "template": "spotlight_photo",
                       "data": {"photos": [{"src": "resource:space-12.png"}]}}
        third_use_scene = {"id": "s09-again", "template": "spotlight_photo",
                           "data": {"photos": [{"src": "resource:space-48.png"}]}}
        fall_project = {"scenes": [dive_scene, today_scene, closing_scene], "pictures": []}
        overused_project = {"scenes": [dive_scene, today_scene, closing_scene, third_use_scene], "pictures": []}
        fall_refusal_list = studio_project_service.list_repeated_photo_refusals(project=fall_project, media_dir=media_dir)
        overused_refusal_list = studio_project_service.list_repeated_photo_refusals(project=overused_project,
                                                                                    media_dir=media_dir)

    assert fall_refusal_list == [], fall_refusal_list
    assert len(overused_refusal_list) == 1 and "space-48.png" in overused_refusal_list[0], overused_refusal_list


def test_grey_photos_with_large_black_areas_are_no_colour_photos_defect() -> None:
    # The defect: three black-and-white portraits of two shoots were refused as one photo, since black pixels that are a hair
    # off grey, as an enlarged photo holds them, read as strong colour. The fix measures the colour on the pixels a viewer sees.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name, head_left in (("street.png", 55), ("studio.png", 75), ("face.png", 95)):
            _write_photo(path=media_dir / name, background=(3, 0, 2), clothes=(2, 0, 3), head_left=head_left)
            with Image.open(fp=media_dir / name) as image:
                grey_head_image = image.copy()
            ImageDraw.Draw(im=grey_head_image).ellipse(xy=(head_left, 30, head_left + 50, 100), fill=(170, 170, 170))
            grey_head_image.save(fp=media_dir / name)
        for name, head_left in (("stage-one.png", 55), ("stage-two.png", 75), ("stage-three.png", 95)):
            _write_photo(path=media_dir / name, background=(3, 0, 2), clothes=(200, 40, 40), head_left=head_left)
        grey_project = _build_project(file_list=["street.png", "studio.png", "face.png"], picture_list=[])
        stage_project = _build_project(file_list=["stage-one.png", "stage-two.png", "stage-three.png"], picture_list=[])
        grey_refusal_list = studio_project_service.list_repeated_photo_refusals(project=grey_project, media_dir=media_dir)
        stage_refusal_list = studio_project_service.list_repeated_photo_refusals(project=stage_project, media_dir=media_dir)

    assert grey_refusal_list == [], grey_refusal_list
    assert len(stage_refusal_list) == 1 and "3 times" in stage_refusal_list[0], stage_refusal_list


def test_the_board_and_the_figure_of_a_board_game_are_no_photos_shown_again_defect() -> None:
    # The defect: a video in the board game look was refused as "the same photo comes 4 times", since its two opening and closing cards
    # and its two board scenes lie on the same board. The fix counts the photo on the card, and no longer the game's board and figure.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_photo(path=media_dir / "board.png", background=(60, 140, 220), clothes=(200, 40, 40), head_left=70)
        _write_photo(path=media_dir / "figure.png", background=(30, 110, 40), clothes=(240, 220, 30), head_left=80)
        _write_photo(path=media_dir / "person.png", background=(210, 200, 160), clothes=(150, 140, 110), head_left=55)
        card_scene = {"id": "s01-words", "template": "boardgame_quote",
                      "data": {"src": "resource:person.png", "board": "resource:board.png"}}
        board_scene = {"id": "s02-way", "template": "boardgame_trip",
                       "data": {"board": "resource:board.png", "figure": "resource:figure.png"}}
        game_project = {"scenes": [card_scene, board_scene, board_scene, board_scene, card_scene], "pictures": []}
        overused_project = {"scenes": [card_scene, board_scene, card_scene, card_scene], "pictures": []}
        game_refusal_list = studio_project_service.list_repeated_photo_refusals(project=game_project, media_dir=media_dir)
        overused_refusal_list = studio_project_service.list_repeated_photo_refusals(project=overused_project, media_dir=media_dir)

    assert game_refusal_list == [], game_refusal_list
    assert len(overused_refusal_list) == 1 and "3 times (person.png)" in overused_refusal_list[0], overused_refusal_list


def test_a_closing_photo_and_its_own_cutout_are_one_showing_defect() -> None:
    # The defect: a video that opened on a photo and closed on a wider cut of it, whose middle comes forward, was refused as "the same photo
    # comes 3 times", since the piece cut out of the closing photo counted as a photo of its own. The fix counts the two as one picture.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name, head_left in (("close.png", 55), ("wide.png", 75), ("cutout.png", 75)):
            _write_photo(path=media_dir / name, background=(210, 200, 160), clothes=(150, 140, 110), head_left=head_left)
        opening_scene = {"id": "s01", "template": "footage_mix", "data": {"footage": [{"id": "close", "src": "resource:close.png"}]}}
        closing_scene = {"id": "s02", "template": "depth_photo",
                         "data": {"src": "resource:wide.png", "cutout": {"src": "resource:cutout.png"}}}
        project = {"scenes": [opening_scene, closing_scene], "pictures": []}
        overused_project = {"scenes": [opening_scene, opening_scene, closing_scene], "pictures": []}
        refusal_list = studio_project_service.list_repeated_photo_refusals(project=project, media_dir=media_dir)
        overused_refusal_list = studio_project_service.list_repeated_photo_refusals(project=overused_project, media_dir=media_dir)

    assert refusal_list == [], refusal_list
    assert len(overused_refusal_list) == 1 and "3 times (close.png, wide.png)" in overused_refusal_list[0], overused_refusal_list


def test_a_photo_too_large_to_read_is_refused_by_name_defect() -> None:
    # The defect: a satellite photo of 235 million pixels stopped the build's photo check with a traceback from the
    # picture library, naming no photo. The fix refuses that photo by name and asks for it cut to what the video shows.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        Image.new(mode="1", size=(15000, 12000)).save(fp=media_dir / "huge.png")
        _write_photo(path=media_dir / "beach.png", background=(60, 140, 220), clothes=(200, 40, 40), head_left=70)
        project = _build_project(file_list=["huge.png", "beach.png"], picture_list=[])
        refusal_list = studio_project_service.list_repeated_photo_refusals(project=project, media_dir=media_dir)

    assert len(refusal_list) == 1 and "huge.png" in refusal_list[0] and "too large" in refusal_list[0], refusal_list


if __name__ == "__main__":
    from support import harness

    harness.run_module(sys.modules[__name__])
