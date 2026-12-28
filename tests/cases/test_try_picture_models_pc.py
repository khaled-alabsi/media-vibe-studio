"""At most two picture programs draw on one card of the PC; a third one waits for its turn."""

import sys
import tempfile
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import try_picture_models_pc


def test_a_third_picture_program_waits_until_one_of_two_ends_defect():
    # Three programs drew on the RTX 3060 at once, filled its 12 GB, and none finished a picture in 27 minutes.
    # Each program now takes one of the card's two seats before it loads its model, and a third one waits for a free seat.
    held_name_set = set()
    pause_list = []

    def lock_file(seat_file) -> bool:
        seat_name = Path(seat_file.name).name
        if seat_name in held_name_set:
            return False
        held_name_set.add(seat_name)
        return True

    def pause(seconds: float) -> None:
        pause_list.append(seconds)
        held_name_set.discard("card-1-seat-2.lock")

    with tempfile.TemporaryDirectory() as folder_name:
        seat_file_list = [try_picture_models_pc.take_card_seat(card_number="1",
                                                               seat_folder=Path(folder_name),
                                                               lock_file=lock_file,
                                                               pause=pause) for _ in range(2)]
        harness.check("two programs start at once", pause_list == [])
        seat_file_list.append(try_picture_models_pc.take_card_seat(card_number="1",
                                                                   seat_folder=Path(folder_name),
                                                                   lock_file=lock_file,
                                                                   pause=pause))
        harness.check("the third one waited once", len(pause_list) == 1)
        seat_file_list.append(try_picture_models_pc.take_card_seat(card_number="0",
                                                                   seat_folder=Path(folder_name),
                                                                   lock_file=lock_file,
                                                                   pause=pause))
        harness.check("the other card has seats of its own", len(pause_list) == 1)
        name_list = [Path(seat_file.name).name for seat_file in seat_file_list]
        for seat_file in seat_file_list:
            seat_file.close()

    harness.check("the seats", name_list == ["card-1-seat-1.lock", "card-1-seat-2.lock", "card-1-seat-2.lock", "card-0-seat-1.lock"])
