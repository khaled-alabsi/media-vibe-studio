"""Cut the person out of photos, for the pop-up book's paper figures: `.venv/bin/python scripts/cut_person.py <out folder> <photo> ...` saves each as
`<photo>-cut.png`, cropped to the person on a clear ground. It uses the program's own small model on the processor. Look at each cut at full size
before it goes into a video."""

import argparse
import sys
from pathlib import Path

PROGRAM = next(folder for folder in Path(__file__).resolve().parents if (folder / "main.py").is_file())
sys.path[:0] = [str(PROGRAM), str(PROGRAM / "src")]

from PIL import Image  # noqa: E402
from PIL import ImageOps  # noqa: E402

from services import image_cutout_service  # noqa: E402
from services import photo_cutout_service  # noqa: E402


def cut_person(photo: Path,
               out_dir: Path) -> Path | None:
    """Give me the file of the photo's person on a clear ground, cropped to the person, or None when no person was found."""

    with Image.open(photo) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    cutout = photo_cutout_service.make_solid_cutout(image=image)
    if cutout is None:
        return None
    target = out_dir / f"{photo.stem}-cut.png"
    cutout.crop(cutout.getchannel("A").getbbox()).save(target)

    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("photos", type=Path, nargs="+")
    arguments = parser.parse_args()
    if not image_cutout_service.is_available():
        print("the cut-out model is missing: run `main.py fetch-assets` once")
        return 1
    arguments.out_dir.mkdir(parents=True, exist_ok=True)
    has_missing = False
    for photo in arguments.photos:
        target = cut_person(photo=photo, out_dir=arguments.out_dir)
        has_missing = has_missing or target is None
        print(f"{photo.name}: {target if target else 'no person found'}")

    return 1 if has_missing else 0


if __name__ == "__main__":
    sys.exit(main())
