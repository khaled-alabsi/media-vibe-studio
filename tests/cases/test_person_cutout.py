"""The person of a depth photo is cut out of its photo by the program: a scene names only the photo, and the cut-out is made once for each photo
and kept. The background removers are stand-ins here, so no model and no server is asked."""

from __future__ import annotations

import contextlib
import tempfile
from collections.abc import Iterator
from pathlib import Path

from PIL import Image

from support import harness

from services import image_cutout_service
from services import photo_cutout_service
from services import studio_project_service

PHOTO_SIZE = (240, 300)
FACE = {"x": 0.3, "y": 0.1, "w": 0.4, "h": 0.35}


class _StandInRemovers:
    """Stands for the model server's remover and the program's own: each call is counted, and each can be made to give nothing."""

    def __init__(self,
                 is_server_named: bool,
                 is_server_answering: bool,
                 is_own_installed: bool) -> None:
        self.is_server_named = is_server_named
        self.is_server_answering = is_server_answering
        self.is_own_installed = is_own_installed
        self.call_list: list[str] = []
        self.person_share = 0.5
        self.person_top_share = 0.0

    def _cut_out(self,
                 image: Image.Image) -> Image.Image:
        cutout = Image.new(mode="RGBA", size=image.size, color=(0, 0, 0, 0))
        person = Image.new(mode="RGBA", size=(image.width, round(image.height * self.person_share)), color=(200, 150, 120, 255))
        cutout.paste(person, (0, round(image.height * self.person_top_share)))

        return cutout

    def build_server_cutout(self,
                            image: Image.Image) -> Image.Image | None:
        self.call_list.append("server")

        return self._cut_out(image=image) if self.is_server_answering else None

    def build_cutout_image(self,
                           image: Image.Image,
                           is_cropped: bool) -> Image.Image:
        self.call_list.append("own, cropped" if is_cropped else "own")

        return self._cut_out(image=image)


@contextlib.contextmanager
def _use_removers(is_server_named: bool = True,
                  is_server_answering: bool = True,
                  is_own_installed: bool = True) -> Iterator[tuple[_StandInRemovers, Path]]:
    """Give me the stand-ins in the place of both removers, with an empty folder of kept cut-outs and a photo in it."""

    removers = _StandInRemovers(is_server_named=is_server_named, is_server_answering=is_server_answering, is_own_installed=is_own_installed)
    seam_dict = {"is_server_named": lambda: removers.is_server_named, "is_available": lambda: removers.is_own_installed,
                 "build_server_cutout": removers.build_server_cutout, "build_cutout_image": removers.build_cutout_image}
    before_dict = {name: getattr(image_cutout_service, name) for name in seam_dict}
    cutout_dir_before = photo_cutout_service.CUTOUT_DIR
    with tempfile.TemporaryDirectory() as folder:
        photo = Path(folder) / "photo.png"
        Image.new(mode="RGB", size=PHOTO_SIZE, color=(120, 90, 160)).save(photo)
        photo_cutout_service.CUTOUT_DIR = Path(folder) / "cutouts"
        photo_cutout_service.UNANSWERED_KEY_SET.clear()
        for name, stand_in in seam_dict.items():
            setattr(image_cutout_service, name, stand_in)
        try:
            yield removers, photo
        finally:
            for name, before in before_dict.items():
                setattr(image_cutout_service, name, before)
            photo_cutout_service.CUTOUT_DIR = cutout_dir_before
            photo_cutout_service.UNANSWERED_KEY_SET.clear()


def _add_cutout(photo: Path,
                cutout: Path | None = None,
                template: str = "depth_photo") -> dict:
    data = {"src": str(photo), "face": FACE, **({"cutout": {"src": str(cutout)}} if cutout else {})}

    return photo_cutout_service.add_person_cutout(template=template, template_data=data)


def test_a_depth_photo_with_only_its_photo_gets_the_person_cut_out_whole_and_once_defect():
    # Defect: the person had to be cut out in another part of the page and chosen as a second picture, and that cut-out was cropped, so the tool
    # refused it as another photo's. Fix: the program cuts the person out of the scene's own photo, at the photo's size, and keeps it.
    with _use_removers() as (removers, photo):
        first = _add_cutout(photo=photo)
        with Image.open(first["cutout"]["src"]) as cutout:
            harness.check("the cut-out has the photo's own size", cutout.size == PHOTO_SIZE, str(cutout.size))
            harness.check("and a clear background", cutout.mode == "RGBA" and cutout.getpixel((5, PHOTO_SIZE[1] - 5))[3] == 0, cutout.mode)
        harness.check("a second drawing takes the kept one", _add_cutout(photo=photo) == first and removers.call_list == ["server"], str(removers.call_list))


def test_a_half_clear_patch_inside_the_person_is_solid_and_the_soft_edge_stays_defect():
    # Defect: the remover left patches of a white jacket half clear, and the darkened background showed through them as jagged grey spots.
    # Fix: every pixel of the person that lies further than the soft edge from the background is kept whole.
    person_rows, patch_alpha, edge_alpha = PHOTO_SIZE[1] // 2, 185, 200
    with _use_removers(is_server_named=False) as (removers, photo):
        cutout = removers.build_cutout_image(image=Image.open(photo), is_cropped=False)
        cutout.putpixel((120, 60), (200, 150, 120, patch_alpha))
        cutout.putpixel((120, person_rows - 1), (200, 150, 120, edge_alpha))
        image_cutout_service.build_cutout_image = lambda image, is_cropped: cutout
        data = photo_cutout_service.add_person_cutout(template="depth_photo", template_data={"src": str(photo), "face": FACE})
        with Image.open(data["cutout"]["src"]) as kept:
            alpha = kept.getchannel("A")
            harness.check("the patch inside the person is solid", alpha.getpixel((120, 60)) == 255, str(alpha.getpixel((120, 60))))
            harness.check("the edge keeps its softness", alpha.getpixel((120, person_rows - 1)) == edge_alpha, str(alpha.getpixel((120, person_rows - 1))))
            harness.check("the background stays clear", alpha.getpixel((120, person_rows + 5)) == 0, str(alpha.getpixel((120, person_rows + 5))))


def test_a_hole_in_the_clothes_is_filled_from_the_photo_and_a_gap_that_shows_the_background_stays_clear_defect():
    # Defect: the remover left holes in a white sleeve, and the darkened background showed through them as dark spots on the arm.
    # Fix: a hole whose colour in the photo is that of the person round it is filled from the photo; one of the background's colour stays clear.
    cloth, ground, clear = (230, 228, 225), (20, 22, 30), (0, 0, 0, 0)
    person_box, hole_box, gap_box = (0, 0, PHOTO_SIZE[0], 150), (60, 60, 90, 90), (150, 60, 180, 90)
    edge_box = (0, 110, 20, 150)                              # cloth lost at the picture's edge, joined to the background under it
    with _use_removers(is_server_named=False) as (_, photo):
        picture = Image.new(mode="RGB", size=PHOTO_SIZE, color=ground)
        picture.paste(cloth, person_box)
        picture.paste(ground, gap_box)
        picture.save(photo)
        cutout = Image.new(mode="RGBA", size=PHOTO_SIZE, color=clear)
        cutout.paste((*cloth, 255), person_box)
        cutout.paste(clear, hole_box)
        cutout.paste(clear, gap_box)
        cutout.paste(clear, edge_box)
        image_cutout_service.build_cutout_image = lambda image, is_cropped: cutout
        with Image.open(_add_cutout(photo=photo)["cutout"]["src"]) as kept:
            harness.check("cloth lost at the picture's edge is filled", kept.getpixel((8, 130)) == (*cloth, 255), str(kept.getpixel((8, 130))))
            harness.check("the hole in the cloth holds the photo's cloth", kept.getpixel((75, 75)) == (*cloth, 255), str(kept.getpixel((75, 75))))
            harness.check("the gap that shows the background stays clear", kept.getpixel((165, 75))[3] == 0, str(kept.getpixel((165, 75))))
            harness.check("the background stays clear", kept.getpixel((120, 250))[3] == 0, str(kept.getpixel((120, 250))))


def test_a_photo_saved_again_under_its_name_gets_a_new_cut_out():
    with _use_removers() as (removers, photo):
        first = _add_cutout(photo=photo)
        Image.new(mode="RGB", size=PHOTO_SIZE, color=(10, 200, 30)).save(photo)
        harness.check("the new photo is cut out again", _add_cutout(photo=photo) != first and removers.call_list == ["server", "server"],
                      str(removers.call_list))


def test_a_server_that_does_not_answer_is_asked_once_for_a_photo_and_the_programs_own_model_cuts_it_out():
    with _use_removers(is_server_answering=False) as (removers, photo):
        first = _add_cutout(photo=photo)
        second = _add_cutout(photo=photo)
        harness.check("the program's own model made it, whole", "cutout" in first and first == second, str(first))
        harness.check("each was asked once", removers.call_list == ["server", "own"], str(removers.call_list))


def test_the_servers_finer_cut_out_takes_the_place_of_the_programs_own_once_it_answers():
    with _use_removers(is_server_named=False) as (removers, photo):
        own = _add_cutout(photo=photo)
        removers.is_server_named = True
        finer = _add_cutout(photo=photo)
        harness.check("the server's cut-out is taken", finer != own and removers.call_list == ["own", "server"], str(removers.call_list))


def test_a_cut_out_the_scene_names_stays_when_it_has_the_photos_shape_and_another_shape_gives_way_to_the_photos_own():
    with _use_removers() as (removers, photo):
        half_size = photo.with_name("half.png")
        Image.new(mode="RGBA", size=(PHOTO_SIZE[0] // 2, PHOTO_SIZE[1] // 2)).save(half_size)
        kept = _add_cutout(photo=photo, cutout=half_size)
        harness.check("one of the photo's shape stays, nothing is asked", kept["cutout"]["src"] == str(half_size) and removers.call_list == [], str(kept))
        cropped = photo.with_name("cropped.png")
        Image.new(mode="RGBA", size=(100, 60)).save(cropped)
        replaced = _add_cutout(photo=photo, cutout=cropped)
        harness.check("a cropped one gives way", replaced["cutout"]["src"] != str(cropped) and removers.call_list == ["server"], str(replaced))


def test_with_no_remover_or_no_person_in_the_photo_the_scene_has_no_cut_out():
    with _use_removers(is_server_named=False, is_own_installed=False) as (_, photo):
        harness.check("no remover, no cut-out", "cutout" not in _add_cutout(photo=photo))
    with _use_removers() as (removers, photo):
        removers.person_share = 0.0
        harness.check("an empty cut-out is none", "cutout" not in _add_cutout(photo=photo))


def test_a_photo_a_camera_kept_on_its_side_is_cut_out_as_the_page_shows_it():
    with _use_removers() as (_, photo):
        turned = photo.with_name("turned.jpg")
        exif = Image.Exif()
        exif[0x0112] = 6                       # the camera's note "turn a quarter to the right", which a browser follows
        Image.new(mode="RGB", size=PHOTO_SIZE, color=(120, 90, 160)).save(turned, exif=exif)
        with Image.open(_add_cutout(photo=turned)["cutout"]["src"]) as cutout:
            harness.check("the cut-out is turned too", cutout.size == PHOTO_SIZE[::-1], str(cutout.size))


def _list_head_refusals(person_share: float,
                        template: str = "depth_photo",
                        face: dict | None = None,
                        is_server_named: bool = True,
                        person_top_share: float = 0.0) -> list[str]:
    """Give me the check's refusals of a scene whose photo's cut-out holds the person over `person_share` of the photo's height, from
    `person_top_share` of it down."""

    with _use_removers(is_server_named=is_server_named) as (removers, photo):
        removers.person_share = person_share
        removers.person_top_share = person_top_share
        scene_list = [{"id": "s09-question", "template": template, "data": {"src": f"resource:{photo.name}", "face": face or FACE}}]

        return studio_project_service.list_broken_cutout_refusals(project={"scenes": scene_list}, media_dir=photo.parent)


def test_a_cut_out_of_a_head_with_no_body_is_refused_before_the_voice_defect():
    # The defect: a singer in dark clothes on a dark stage was cut out as his head alone, so the closing scene showed a head floating over
    # the photo. The fix: the build cuts the photo out first and refuses one whose cut-out holds hardly any body under the face.
    head_list = _list_head_refusals(person_share=0.48)
    harness.check("a cut-out that ends under the face is refused, naming its scene and photo",
                  len(head_list) == 1 and "'s09-question'" in head_list[0] and "'photo.png'" in head_list[0], str(head_list))
    whole_list = _list_head_refusals(person_share=1.0)
    harness.check("a cut-out with the body passes", whole_list == [], str(whole_list))
    close_list = _list_head_refusals(person_share=0.9, face={"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.85})
    harness.check("a close portrait that ends at the chin has no body to miss", close_list == [], str(close_list))
    other_list = _list_head_refusals(person_share=0.48, template="spotlight_photo")
    harness.check("a tool that cuts nobody out is not looked at", other_list == [], str(other_list))


def test_a_head_with_no_body_names_the_model_server_as_the_first_way_out_defect():
    # The defect: a closing photo was refused with "choose a photo whose clothes stand out", while a model server's remover kept his whole suit.
    # The fix: when no server is named, the refusal says first how to name one.
    own_list = _list_head_refusals(person_share=0.48, is_server_named=False)
    harness.check("with the small model alone, the server is the first way out",
                  len(own_list) == 1 and 0 < own_list[0].find("PB_PROVIDERS__BACKGROUND_REMOVAL__URL") < own_list[0].find("choose a photo"), str(own_list))
    server_list = _list_head_refusals(person_share=0.48)
    harness.check("with a server named, only another photo helps",
                  len(server_list) == 1 and "PB_PROVIDERS__BACKGROUND_REMOVAL__URL" not in server_list[0], str(server_list))


def test_a_cut_out_of_a_body_with_no_head_is_refused_before_the_voice_defect():
    # The defect: a white figure with a crown before a pale wall was cut out without its head, so a body with no head came forward, and the
    # build said nothing. The fix: the build refuses a cut-out that holds hardly anything of the face's box.
    headless_list = _list_head_refusals(person_share=0.5, person_top_share=0.5)
    harness.check("a cut-out that starts under the face is refused once, naming its scene, its photo and the missing head",
                  len(headless_list) == 1 and "'s09-question'" in headless_list[0] and "'photo.png'" in headless_list[0]
                  and "the head is missing" in headless_list[0], str(headless_list))
    hat_list = _list_head_refusals(person_share=0.75, person_top_share=0.25)
    harness.check("a cut-out that holds over half of the face's box passes", hat_list == [], str(hat_list))


def test_no_other_tool_gets_a_cut_out():
    with _use_removers() as (removers, photo):
        harness.check("another tool's data stays as it is", "cutout" not in _add_cutout(photo=photo, template="spotlight_photo") and removers.call_list == [])
