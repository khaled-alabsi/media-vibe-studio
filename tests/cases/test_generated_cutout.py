"""A picture no library holds is made by an image model on a green screen and keyed out (`make:<words>`, and `object:`
words the 3D library does not hold); a green thing is drawn again on magenta. The image model is faked: no test loads
one. The cut-out model that finds the subject is the real one."""

import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import ImageDraw

from support import harness

import config
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import MachineStateSnapshot
from models.validation_report import ValidationReport
from services import chroma_key_service
from services import image_cutout_service
from services import image_generation_service
from services import language_model_host_service
from services import picture_source_service

CUTOUT_MODEL = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"
BOTH_MODELS = frozenset({"klein", "sdxs"})
KLEIN = image_generation_service.find_model(name="klein")
SDXS = image_generation_service.find_model(name="sdxs")


PALE_GREEN = (104, 195, 107)                     # the pale green an image model drew when asked for #00FF00
DULL_MAGENTA = (200, 69, 139)                    # the dull magenta it drew when asked for #FF00FF


class _FakePictureMaker:
    """Draws a ball of `ball_colour` on the screen colour the prompt names, the way an image model draws it: pale and
    darker towards the bottom, with a soft edge; keeps each call's model, device and prompt."""

    def __init__(self, ball_colour: str = "#884422") -> None:
        self.ball_colour = ball_colour
        self.call_list: list[tuple[str, str, str]] = []

    def __call__(self, spec, device: str, prompt: str) -> Image.Image:
        self.call_list.append((spec.name, device, prompt))
        screen = (PALE_GREEN if "green (#00FF00)" in prompt else
                  (250, 250, 250) if "white background" in prompt else DULL_MAGENTA)
        picture = Image.new("RGB", (512, 512), screen)
        draw = ImageDraw.Draw(picture)
        for row in range(384, 512):                   # the screen shaded darker near the floor, as a model draws it
            shade = 1.0 - (row - 384) / 512
            draw.line((0, row, 511, row), fill=tuple(int(channel * shade) for channel in screen))
        draw.ellipse((110, 110, 400, 400), fill=self.ball_colour)
        draw.ellipse((108, 108, 402, 402), outline=tuple((a + b) // 2 for a, b in zip(screen, (136, 68, 34))))

        return picture


def _build_state(is_language_model_loaded: bool,
                 unused_memory_gb: float,
                 installed: frozenset[str] = BOTH_MODELS) -> MachineStateSnapshot:
    return MachineStateSnapshot(is_language_model_loaded=is_language_model_loaded,
                                unused_memory_gb=unused_memory_gb,
                                installed_model_names=installed)


def _resolve_with_fakes(source_list: list[str],
                        state: MachineStateSnapshot,
                        maker: _FakePictureMaker,
                        cache_dir: Path) -> tuple[dict | None, ValidationReport]:
    """Resolve the objects named by `source_list` with the fake model and the machine `state`, caching in
    `cache_dir`; the real seams and paths are put back after."""

    previous_maker = image_generation_service.set_picture_maker(maker)
    previous_reader = image_generation_service.set_machine_state_reader(lambda: state)
    previous_cache, previous_cutout = image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH
    image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = cache_dir, CUTOUT_MODEL
    # a picture drawn while a language model is loaded frees the GPU through `lms`: a test never reaches the real LM
    # Studio, which a run on this Mac may be using; the fake host holds nothing, so nothing is unloaded or loaded
    previous_host = language_model_host_service.set_command_runner(
        lambda arguments, timeout_s: subprocess.CompletedProcess(arguments, 0, "[]", ""))
    # no machine of the network draws here, whatever `playbook.local.json` names: test_picture_host covers that way
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    try:
        objects = [{"id": f"o{number}", "src": source} for number, source in enumerate(source_list)]
        report = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(scene_data={"objects": objects}, report=report)
    finally:
        config.settings.image.hosts = previous_hosts
        language_model_host_service.set_command_runner(previous_host)
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = previous_cache, previous_cutout

    return resolved, report


KEYING_STATE = _build_state(is_language_model_loaded=False, unused_memory_gb=30.0)   # klein on a free GPU: it keys


def test_a_thing_a_library_holds_is_taken_from_it_before_any_model_draws_it_defect():
    # Defect: `make:price tag` went straight to the small image model, which drew a white disc; the casting agent
    # refused it and the scene was blocked, while the library held a price tag. Fix: a library picture comes first.
    # (That library tag was a flat icon the casting agent refuses too, so it was removed; the same rule is tested on
    # a picture of the library that stays.)
    maker = _FakePictureMaker()
    resolved, report = _resolve_with_fakes(source_list=["make:banana bunch"], state=KEYING_STATE, maker=maker,
                                           cache_dir=Path(tempfile.mkdtemp()))
    harness.check("the library's banana bunch is taken", report.ok and resolved is not None
                  and Path(resolved["objects"][0]["src"]).name == "banana-bunch.png", report.render_summary())
    harness.check("and no model is asked to draw it", maker.call_list == [], str(maker.call_list))


def test_the_model_is_chosen_by_what_the_gpu_holds():
    choose = image_generation_service.choose_model
    free_gpu_state = _build_state(is_language_model_loaded=False, unused_memory_gb=20.0)
    small_gpu_state = _build_state(is_language_model_loaded=False, unused_memory_gb=6.0)
    busy_gpu_state = _build_state(is_language_model_loaded=True, unused_memory_gb=30.0)
    full_memory_state = _build_state(is_language_model_loaded=False, unused_memory_gb=4.0)
    klein_only_state = _build_state(is_language_model_loaded=True, unused_memory_gb=30.0,
                                    installed=frozenset({"klein"}))
    nothing_state = _build_state(is_language_model_loaded=False, unused_memory_gb=30.0, installed=frozenset())
    harness.check("a free GPU with room for klein makes it with klein",
                  choose(state=free_gpu_state) == (KLEIN, "mps"))
    harness.check("a free GPU with room only for SDXS makes it with SDXS on the GPU",
                  choose(state=small_gpu_state) == (SDXS, "mps"))
    harness.check("a loaded language model sends it to SDXS on the CPU, whatever memory is unused",
                  choose(state=busy_gpu_state) == (SDXS, "cpu"))
    harness.check("too little unused memory sends it to the CPU",
                  choose(state=full_memory_state) == (SDXS, "cpu"))
    harness.check("klein alone, beside a language model, makes nothing: it does not run on the CPU",
                  choose(state=klein_only_state) is None)
    harness.check("no installed model makes nothing", choose(state=nothing_state) is None)


def test_a_made_picture_is_cut_out_credited_and_made_once():
    maker = _FakePictureMaker()
    cache_dir = Path(tempfile.mkdtemp())
    busy_state = _build_state(is_language_model_loaded=True, unused_memory_gb=1.0)
    first, report = _resolve_with_fakes(source_list=["make:Salt  Shaker"], state=busy_state, maker=maker,
                                        cache_dir=cache_dir)
    harness.check("made with no finding", report.ok and first is not None, report.render_summary())
    path = Path(first["objects"][0]["src"])
    harness.check("the file is the cut-out, with a clear background", path.is_file()
                  and path.name.endswith(image_cutout_service.CUTOUT_SUFFIX)
                  and Image.open(path).getpixel((0, 0))[3] == 0, str(path))
    # Defect: the small model painted the thing itself in the screen's colour (a magenta truck, a green disc for "price
    # tag"), and the key removed it: round 16's price tag became a stand-in icon and its scene was refused. Fix: the
    # small model draws on white, and the cut-out model lifts the thing off.
    harness.check("the small model's prompt is built from the words by code, asking for a white background",
                  maker.call_list == [("sdxs", "cpu", "a salt shaker, product photo, isolated on a plain white "
                                                      "background, centred, whole object visible, no shadow")],
                  str(maker.call_list))
    # Defect: a drawn picture carried "Picture made by ..." on screen, which its licence never asked for and the owner
    # did not want. Fix: a picture the image model drew is credited nowhere on screen.
    harness.check("a drawn picture puts no credit line on screen",
                  SDXS.credit not in (first.get("credits") or []), str(first.get("credits")))
    busy_state = _build_state(is_language_model_loaded=True, unused_memory_gb=1.0)
    second, _ = _resolve_with_fakes(source_list=["make:salt shaker"], state=busy_state, maker=maker,
                                    cache_dir=cache_dir)
    harness.check("the same words a second time, the GPU still busy, take the kept cut-out with no model call",
                  len(maker.call_list) == 1 and second["objects"][0]["src"] == str(path), str(maker.call_list))
    # Defect: a cocoa pod SDXS drew on the CPU was served again when klein was free to draw a good one
    free_state = _build_state(is_language_model_loaded=False, unused_memory_gb=30.0)
    _resolve_with_fakes(source_list=["make:salt shaker"], state=free_state, maker=maker, cache_dir=cache_dir)
    harness.check("on a free GPU the better model draws it again instead of the CPU model's kept picture",
                  [call[0] for call in maker.call_list] == ["sdxs", "klein"], str(maker.call_list))
    _resolve_with_fakes(source_list=["make:salt shaker"], state=busy_state, maker=maker, cache_dir=cache_dir)
    harness.check("the better model's picture is kept for good, the GPU busy or not",
                  len(maker.call_list) == 2, str(maker.call_list))


def test_an_object_the_library_does_not_hold_is_made_instead_of_refused_defect():
    # Defect: an `object:` whose words matched no 3D object was refused as OBJECT_NOT_FOUND, and the scene lost the
    # thing. Fix: the program makes it with the image model and credits the model, as `make:` does.
    maker = _FakePictureMaker()
    free_state = _build_state(is_language_model_loaded=False, unused_memory_gb=20.0)
    resolved, report = _resolve_with_fakes(source_list=["object:quantum flux capacitor", "object:chocolate bar"],
                                           state=free_state, maker=maker, cache_dir=Path(tempfile.mkdtemp()))
    harness.check("both objects are files, with no finding", report.ok and resolved is not None
                  and all(Path(item["src"]).is_file() for item in resolved["objects"]), report.render_summary())
    harness.check("only the thing the library lacks is made, with klein on the free GPU",
                  [call[:2] for call in maker.call_list] == [("klein", "mps")], str(maker.call_list))
    harness.check("the library's object stays the library's",
                  resolved["objects"][1]["src"].endswith("chocolate-bar.png"), resolved["objects"][1]["src"])
    harness.check("the made picture puts no credit line on screen",
                  KLEIN.credit not in (resolved.get("credits") or []), str(resolved.get("credits")))


def test_a_picture_no_model_can_make_is_refused_with_what_to_do():
    maker = _FakePictureMaker()
    nothing_state = _build_state(is_language_model_loaded=False, unused_memory_gb=30.0, installed=frozenset())
    free_state = _build_state(is_language_model_loaded=False, unused_memory_gb=30.0)
    # Defect: round 12's scenes were blocked by pictures the small image model could not make cut-out ready (a warning
    # triangle, a desk, a target) while the icon library held each. Fix: an icon of the thing stands in, and the scene
    # is not blocked.
    stood_in, stand_report = _resolve_with_fakes(source_list=["make:container ship", "make:warning triangle"],
                                                 state=nothing_state, maker=maker, cache_dir=Path(tempfile.mkdtemp()))
    harness.check("a thing the icon library holds is shown as its icon, with no finding",
                  stand_report.ok and stood_in is not None
                  and all(Path(item["src"]).suffix == ".svg" for item in stood_in["objects"]),
                  stand_report.render_summary())
    resolved, report = _resolve_with_fakes(source_list=["make:qwertyuiop zxcvb"], state=nothing_state, maker=maker,
                                           cache_dir=Path(tempfile.mkdtemp()))
    harness.check("refused as PICTURE_NOT_MADE, with no model call", resolved is None
                  and harness.codes(report) == {"PICTURE_NOT_MADE"} and not maker.call_list, report.render_summary())
    harness.check("the fix names the libraries and the photo instead",
                  "`object:`" in report.findings[0].fix and "`photo:`" in report.findings[0].fix,
                  report.findings[0].fix)
    previous_reader = image_generation_service.set_machine_state_reader(lambda: nothing_state)
    previous_cache, previous_cutout = image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH
    image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = Path(tempfile.mkdtemp()), CUTOUT_MODEL
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    try:
        image_generation_service.build_generated_cutout(words="container ship")
        harness.check("the service itself raises PictureNotMadeError", False)
    except PictureNotMadeError as failed:
        harness.check("the service itself raises PictureNotMadeError, naming no model",
                      "no image model is installed" in failed.detail and bool(failed.fix), failed.detail)
    finally:
        config.settings.image.hosts = previous_hosts
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = previous_cache, previous_cutout
    too_many, words_report = _resolve_with_fakes(source_list=["make:a big old rusty container ship"],
                                                 state=free_state, maker=maker,
                                                 cache_dir=Path(tempfile.mkdtemp()))
    harness.check("more than four words are refused before any model call", too_many is None
                  and harness.codes(words_report) == {"MAKE_WORDS"} and not maker.call_list,
                  words_report.render_summary())


def test_a_made_picture_keeps_no_screen_colour_at_its_edge_defect():
    # Defect: a made picture cut out with the cut-out model kept a white halo (drawn on white) or a green ring (drawn on
    # green) around curly hair. Fix: the picture is drawn on a green screen and keyed out, and the screen's tint is taken
    # out of the edge.
    maker = _FakePictureMaker()
    busy_state = KEYING_STATE                     # the colour key is klein's route; the small model draws on white
    resolved, report = _resolve_with_fakes(source_list=["make:brown ball"], state=busy_state, maker=maker,
                                           cache_dir=Path(tempfile.mkdtemp()))
    harness.check("made with no finding", report.ok and resolved is not None, report.render_summary())
    cutout_array = np.asarray(Image.open(resolved["objects"][0]["src"]).convert("RGBA"), dtype=int)
    visible_array = cutout_array[cutout_array[..., 3] > 0]
    green_excess_array = visible_array[:, 1] - np.maximum(visible_array[:, 0], visible_array[:, 2])
    harness.check("no visible pixel is greener than its red and blue: no green ring is left",
                  int(green_excess_array.max()) <= 0, f"largest green excess {int(green_excess_array.max())}")
    harness.check("the floor shading of the screen is cleared too", int(cutout_array[-1, :, 3].max()) == 0,
                  str(cutout_array[-1, :, 3].max()))
    centre_rgba = tuple(int(value) for value in cutout_array[cutout_array.shape[0] // 2, cutout_array.shape[1] // 2])
    harness.check("the ball's own colour is kept, solid", centre_rgba == (0x88, 0x44, 0x22, 255), str(centre_rgba))


def test_a_subject_unlike_the_screen_is_kept_whole_by_the_key():
    # the key must spare what only resembles the screen: a teal shirt and skin sit close to green on the colour wheel
    picture = Image.new("RGB", (256, 256), PALE_GREEN)
    ImageDraw.Draw(picture).rectangle((40, 40, 120, 215), fill=(9, 153, 157))       # teal, as a model drew a shirt
    ImageDraw.Draw(picture).rectangle((130, 40, 215, 215), fill=(221, 171, 133))    # skin, a second piece
    ImageDraw.Draw(picture).rectangle((248, 248, 250, 250), fill=(30, 30, 30))      # a speck far off, to be dropped
    picture_path = Path(tempfile.mkdtemp()) / "teal-and-skin.png"
    picture.save(picture_path)
    cutout_path = chroma_key_service.build_key_cutout(picture_path=str(picture_path), key_colour="green")
    cutout = Image.open(cutout_path).convert("RGBA")
    teal = cutout.getpixel((80 - 28, 128 - 28))
    skin = cutout.getpixel((172 - 28, 128 - 28))
    harness.check("the teal shirt stays solid and teal", teal == (9, 153, 157, 255), str(teal))
    harness.check("the skin stays solid and its colour", skin == (221, 171, 133, 255), str(skin))
    margin = chroma_key_service.CROP_MARGIN_PX
    harness.check("both pieces are kept and the far speck is dropped: the cut-out spans the two pieces only",
                  cutout.size == (215 - 40 + 1 + 2 * margin, 215 - 40 + 1 + 2 * margin), str(cutout.size))


def test_a_grey_thing_drawn_with_a_green_tint_keeps_its_front_solid_defect():
    # Defect: in round 9 the made cash box showed a see-through patch and smears on its front in four scenes: Iris drew
    # the grey box greenish (RGB 97, 121, 99), the key took its front for half screen, and those pixels took the
    # nearest solid pixel's colour.
    # Fix: a half-see-through piece mostly enclosed by solid subject, and a weak clear speck inside it, are the
    # subject's own surface and stay solid; a shadow on the screen and a real hole stay as keyed.
    screen = (90, 190, 95)                                       # key strength 95
    picture = Image.new("RGB", (400, 400), screen)
    draw = ImageDraw.Draw(picture)
    draw.rectangle((100, 100, 300, 280), fill=(90, 90, 92))       # the box's solid grey outline
    draw.rectangle((106, 106, 294, 274), fill=(100, 128, 102))   # its front, tinted green: strength 26
    draw.rectangle((100, 170, 105, 210), fill=(100, 128, 102))   # the front reaches the screen at one gap
    draw.rectangle((150, 150, 153, 153), fill=(95, 160, 98))     # a speck the key clears: strength 62
    draw.rectangle((230, 170, 260, 200), fill=screen)            # a real hole: the open screen shows through
    draw.rectangle((100, 281, 330, 330), fill=(70, 110, 75))     # a shadow on the screen below it: strength 35
    picture_path = Path(tempfile.mkdtemp()) / "tinted-box.png"
    picture.save(picture_path)
    cutout_path = chroma_key_service.build_key_cutout(picture_path=str(picture_path), key_colour="green")
    alpha_array = np.asarray(Image.open(cutout_path).getchannel("A"), dtype=int)
    margin = chroma_key_service.CROP_MARGIN_PX
    left, top = 100 - margin, 100 - margin                       # the cut-out starts at the box, less its margin

    front_alpha_array = alpha_array[120 - top:260 - top, 120 - left:220 - left]
    harness.check("the tinted front is solid all over", int(front_alpha_array.min()) == 255,
                  f"lowest alpha on the front {int(front_alpha_array.min())}")
    harness.check("the speck inside the front is solid", int(alpha_array[151 - top, 151 - left]) == 255,
                  str(alpha_array[151 - top, 151 - left]))
    harness.check("the real hole stays clear", int(alpha_array[185 - top, 245 - left]) == 0,
                  str(alpha_array[185 - top, 245 - left]))
    shadow_alpha = int(alpha_array[290 - top, 200 - left])
    harness.check("the shadow on the screen stays half see-through", 0 < shadow_alpha < 250, str(shadow_alpha))


def test_a_green_thing_is_drawn_again_on_magenta():
    maker = _FakePictureMaker(ball_colour="#2e9a3a")
    busy_state = KEYING_STATE
    # a thing no library holds: the library's own green apple is taken before any drawing
    resolved, report = _resolve_with_fakes(source_list=["make:green gecko"], state=busy_state, maker=maker,
                                           cache_dir=Path(tempfile.mkdtemp()))
    harness.check("made with no finding", report.ok and resolved is not None, report.render_summary())
    screens = ["green" if "green (#00FF00)" in call[2] else "magenta" for call in maker.call_list]
    harness.check("the green screen is tried first, then magenta", screens == ["green", "magenta"], str(screens))
    path = resolved["objects"][0]["src"]
    harness.check("the cut-out served is the magenta one", "-magenta-" in Path(path).name, path)
    centre = Image.open(path).convert("RGBA").getpixel((Image.open(path).width // 2, Image.open(path).height // 2))
    harness.check("the green gecko stays solid and green", centre[3] == 255 and centre[1] > centre[0], str(centre))
    harness.check("the green screen's failed cut-out is not kept to be served again",
                  not list(Path(path).parent.glob("*-green-*-cut.png")),
                  str(list(Path(path).parent.glob("*-cut.png"))))


class _BicycleMaker:
    """Draws a bicycle, two wheels of thin spokes and a frame, on the screen the prompt names: the cut-out model takes
    the open wheels for subject, and the screen shows through them on either screen."""

    def __init__(self) -> None:
        self.screen_list: list[str] = []

    def __call__(self, spec, device: str, prompt: str) -> Image.Image:
        screen_name = "green" if "green (#00FF00)" in prompt else "magenta"
        self.screen_list.append(screen_name)
        picture = Image.new("RGB", (512, 512), PALE_GREEN if screen_name == "green" else DULL_MAGENTA)
        draw = ImageDraw.Draw(picture)
        for centre_x in (140, 372):
            draw.ellipse((centre_x - 100, 200, centre_x + 100, 400), outline=(25, 25, 25), width=14)
            for spoke in range(16):
                angle = spoke * math.pi / 8
                draw.line((centre_x, 300, centre_x + 92 * math.cos(angle), 300 + 92 * math.sin(angle)),
                          fill=(60, 60, 60), width=2)
        draw.line((140, 300, 250, 300, 372, 300, 300, 190, 210, 190, 140, 300), fill=(70, 70, 80), width=12)
        draw.line((250, 300, 210, 190), fill=(70, 70, 80), width=12)

        return picture


def test_a_bicycle_whose_wheels_show_the_screen_is_made_on_the_second_screen_defect():
    # Defect: `make:mountain bike` was refused on both screens ("the key cleared 49% of the subject: it is green
    # itself", then magenta), so the casting agent's fix "finds no picture"; the drawn bike was right, and the cleared
    # part was the screen seen between its spokes.
    # Fix: when the second screen clears the same share of the subject as the first, the screen shows through the
    # thing; the second screen's cut-out is kept. A green thing is still drawn again on magenta (test above).
    maker = _BicycleMaker()
    busy_state = KEYING_STATE
    resolved, report = _resolve_with_fakes(source_list=["make:mountain bike"], state=busy_state, maker=maker,
                                           cache_dir=Path(tempfile.mkdtemp()))
    harness.check("made with no finding", report.ok and resolved is not None, report.render_summary())
    harness.check("tried on green, then made on magenta", maker.screen_list == ["green", "magenta"],
                  str(maker.screen_list))
    path = resolved["objects"][0]["src"] if resolved else ""
    harness.check("the cut-out served is the magenta one", "-magenta-" in Path(path).name, path)
    alpha_array = np.asarray(Image.open(path).getchannel("A"), dtype=int) if path else np.zeros((1, 1), dtype=int)
    rows, columns = np.nonzero(alpha_array > 127)
    # the drawing's leftmost solid pixel is the tyre at x 40, its topmost the frame's top tube at y 184
    shift_x, shift_y = 40 - int(columns.min()), 184 - int(rows.min())
    between_spokes = int(alpha_array[312 - shift_y, 199 - shift_x])                # left wheel, between two spokes
    tyre = int(alpha_array[300 - shift_y, 47 - shift_x])                          # left tyre, at the wheel's middle
    harness.check("the screen between the spokes is clear in the cut-out, the tyre solid",
                  between_spokes == 0 and tyre == 255, f"between spokes {between_spokes}, tyre {tyre}")


class _EmptyScreenMaker:
    """Draws only the screen the prompt names, with nothing on it: no screen can keep a thing from it."""

    def __call__(self, spec, device: str, prompt: str) -> Image.Image:
        screen = PALE_GREEN if "green (#00FF00)" in prompt else DULL_MAGENTA

        return Image.new("RGB", (512, 512), screen)


def test_a_thing_no_screen_can_keep_is_refused_naming_both_screens():
    previous_maker = image_generation_service.set_picture_maker(_EmptyScreenMaker())
    busy_state = KEYING_STATE
    previous_reader = image_generation_service.set_machine_state_reader(lambda: busy_state)
    previous_cache = image_generation_service.CACHE_DIR
    image_generation_service.CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        image_generation_service.build_generated_cutout(words="empty screen")
        harness.check("an empty screen raises PictureNotMadeError", False)
    except PictureNotMadeError as failed:
        harness.check("an empty screen raises PictureNotMadeError naming what each screen gave",
                      "on green:" in failed.detail and "on magenta:" in failed.detail and bool(failed.fix),
                      failed.detail)
    finally:
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.CACHE_DIR = previous_cache
