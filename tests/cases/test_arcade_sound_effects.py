"""The ten retro arcade sound effects of the sound library: the index lists each one with the length its file really has,
each file is short and not too loud, the generator makes them the same every time, and the program's own effect loader
finds and plays them. The case that decodes a file with FFmpeg is an integration case: the unit run stops it and
`--integration` runs it."""

from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from services import music_bed_service
from services import sound_effect_service

ARCADE_IDS = ("arcade-select", "arcade-cursor", "arcade-open", "arcade-hop", "arcade-charge-up", "arcade-power-up",
              "arcade-blast", "arcade-bit-drop", "arcade-sparkle", "arcade-level-up")
MAX_SECONDS = 1.5                                             # the longest an effect may be: it lands under one animation
MAX_PEAK_DB = -1.0                                            # and its loudest sample stays below this, in dBFS
GENERATOR_FILE = config.PLAYBOOK_ROOT / "scripts" / "make_arcade_effects.py"


def _load_generator():
    spec = importlib.util.spec_from_file_location("make_arcade_effects", GENERATOR_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _read_arcade_entries() -> dict[str, dict]:
    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]

    return {sound["id"]: sound for sound in sound_list if sound["id"].startswith("arcade-") and sound["kind"] == "effect"}


def test_the_index_lists_the_ten_arcade_effects_with_a_credit_for_the_recipes():
    entry_by_id = _read_arcade_entries()
    harness.check("the index lists exactly the ten arcade effects", set(entry_by_id) == set(ARCADE_IDS),
                  str(sorted(entry_by_id)))
    for effect_id, entry in entry_by_id.items():
        harness.check(f"{effect_id} is a CC0 effect made by the generator script",
                      entry["licence"] == "CC0 1.0" and entry["source_url"] == "scripts/make_arcade_effects.py"
                      and entry["file"] == f"effects/{effect_id}.wav", str(entry))
        harness.check(f"{effect_id} says in its credit where the recipe comes from and under which licence",
                      "Lemo-Opuscar" in entry["credit"] and "MIT" in entry["credit"], str(entry["credit"]))
        harness.check(f"{effect_id} says when it fits", len(entry["mood"].split()) >= 5, entry["mood"])


def test_each_arcade_file_is_short_quiet_enough_and_as_long_as_the_index_says():
    for effect_id, entry in _read_arcade_entries().items():
        wav_file = music_bed_service.SOUND_DIR / entry["file"]
        harness.check(f"{effect_id} has its file", wav_file.is_file(), str(wav_file))
        samples, rate = soundfile.read(wav_file, dtype="float32")
        seconds = len(samples) / rate
        peak_db = 20 * np.log10(float(np.abs(samples).max()))
        harness.check(f"{effect_id} is mono", samples.ndim == 1, str(samples.shape))
        harness.check(f"{effect_id} lasts under {MAX_SECONDS} s", 0 < seconds < MAX_SECONDS, f"{seconds:.3f} s")
        harness.check(f"{effect_id} peaks below {MAX_PEAK_DB} dBFS", peak_db < MAX_PEAK_DB, f"{peak_db:.2f} dBFS")
        harness.check(f"{effect_id} is as long as the index says", abs(seconds - entry["seconds"]) < 0.005,
                      f"file {seconds:.3f} s, index {entry['seconds']} s")


def test_the_generator_makes_the_same_ten_effects_every_time_and_as_the_shipped_files():
    generator = _load_generator()
    first = generator.make_effects()
    second = generator.make_effects()
    harness.check("it makes the ten ids of the index", tuple(first) == ARCADE_IDS, str(list(first)))
    harness.check("a second run gives the same samples", all(np.array_equal(first[name], second[name]) for name in first))
    output_dir = Path(tempfile.mkdtemp())
    written = generator.write_effects(output_dir=output_dir)
    harness.check("it writes ten wav files", sorted(path.name for path in written) == sorted(f"{name}.wav" for name in ARCADE_IDS),
                  str([path.name for path in written]))
    for effect_id in ARCADE_IDS:
        made, _ = soundfile.read(output_dir / f"{effect_id}.wav", dtype="float32")
        shipped, _ = soundfile.read(music_bed_service.SOUND_DIR / "effects" / f"{effect_id}.wav", dtype="float32")
        harness.check(f"{effect_id}: the shipped file is what the generator makes",
                      len(made) == len(shipped) and float(np.abs(made - shipped).max()) < 0.01,
                      f"{len(made)} against {len(shipped)} samples")


def test_the_program_finds_every_arcade_effect_as_an_effect_by_its_id():
    for effect_id in ARCADE_IDS:
        found = sound_effect_service._find_effect_file(effect_id)
        harness.check(f"the effect loader finds {effect_id}", found.is_file() and found.suffix == ".wav", str(found))
    music_ids = {sound["id"] for sound in json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
                 if sound["kind"] == "music"}
    harness.check("no arcade effect is offered as a music track", not (music_ids & set(ARCADE_IDS)))


def test_an_arcade_effect_is_laid_under_a_narration_at_its_time_and_below_its_peak():
    rate = 24000
    narration = (0.5 * np.sin(2 * np.pi * 220 * np.arange(rate * 3) / rate)).astype(np.float32)
    silent = np.zeros(rate * 3, dtype=np.float32)
    silent[0] = 0.5                                           # a voice peak of 0.5 and nothing else
    mixed = sound_effect_service.add_effects(narration=silent, rate=rate, planned=[(1.0, "arcade-power-up")])
    heard = mixed[rate:rate + int(0.76 * rate)]
    before = mixed[1:rate]
    expected_peak = 0.5 * 10 ** (sound_effect_service.EFFECT_UNDER_VOICE_DB / 20)
    harness.check("nothing sounds before the effect's time", float(np.abs(before).max()) == 0.0)
    harness.check("the effect's peak is EFFECT_UNDER_VOICE_DB under the voice's peak",
                  abs(float(np.abs(heard).max()) - expected_peak) < 0.1 * expected_peak, f"{np.abs(heard).max():.4f}")
    harness.check("a narration with a real voice keeps its length", len(
        sound_effect_service.add_effects(narration=narration, rate=rate, planned=[(2.5, "arcade-level-up")])) == len(narration))
