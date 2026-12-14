"""The facts the model server's record of a model shows: licence, full name, maker, repository, what it does, how large it
is on disk, how much memory it takes. Nothing here loads a model or reaches the network: the sizes are read from a
Hugging Face cache this test builds in a temporary folder."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from services import model_facts_service
from services import server_model_service
from services import speech_engine_facts
from services import tts_service

CARD_FIELD_LIST = ("kind", "name", "maker", "repository", "huggingface_url", "licence", "does")


def _build_cache_with_files(repository: str,
                            file_size_dict: dict[str, int]) -> Path:
    """Give me a Hugging Face cache folder that holds `repository` the way the library lays it out: each file is a link
    from the snapshot to a blob, and `refs/main` names the snapshot."""

    cache_dir = Path(tempfile.mkdtemp())
    repository_dir = cache_dir / ("models--" + repository.replace("/", "--"))
    snapshot_dir = repository_dir / "snapshots" / "abc123"
    (repository_dir / "blobs").mkdir(parents=True)
    snapshot_dir.mkdir(parents=True)
    (repository_dir / "refs").mkdir()
    (repository_dir / "refs" / "main").write_text("abc123", encoding="utf-8")
    for position, (file_name, size) in enumerate(file_size_dict.items()):
        blob_path = repository_dir / "blobs" / f"blob{position}"
        blob_path.write_bytes(b"x" * size)
        os.symlink(blob_path, snapshot_dir / file_name)

    return cache_dir


def test_every_model_the_server_can_list_has_a_licence_a_repository_a_name_a_maker_and_a_line_on_what_it_does():
    # Defect: the model server knew the licence of four image models only; the ten voice engines, Whisper and FlashHead
    # recorded nothing, so a person choosing a model could not see its licence. Fix: every model has a record with them.
    id_list = model_facts_service.list_model_id_list()
    for model_id in id_list:
        facts = model_facts_service.describe_model(model_id=model_id)
        for field in ("licence", "repository", "name", "maker", "does"):
            harness.check(f"{model_id} has a non-empty {field}", bool(facts and facts.get(field)), str(facts))
    speech_engine_list = sorted(tts_service.ENGINES)
    harness.check("every speech engine of the program has facts",
                  all(engine in id_list for engine in speech_engine_list),
                  str([engine for engine in speech_engine_list if engine not in id_list]))
    server_model_name_list = [model.name for model in server_model_service.list_server_models(platform_name="darwin")]
    harness.check("every model the setup lists has facts, a voice engine under the engine's own name",
                  all(name in id_list or name == "velvetvoice" for name in server_model_name_list),
                  str([name for name in server_model_name_list if name not in id_list]))
    harness.check("Whisper and FlashHead have facts", {"whisper-small", "flashhead"} <= set(id_list), str(id_list))


def test_the_velvet_engine_takes_its_facts_from_velvetvoice_and_velvetvoice_is_not_a_model_of_its_own():
    facts = model_facts_service.describe_model(model_id="velvet")
    harness.check("velvet is a speech model on VelvetVoice's repository", facts is not None and facts["kind"] == "speech"
                  and facts["repository"] == "YatharthS/VelvetVoice", str(facts))
    harness.check("its record tells the name the setup lists it under", facts["install_name"] == "velvetvoice", str(facts))
    harness.check("`velvetvoice` is no model id", model_facts_service.describe_model(model_id="velvetvoice") is None)
    harness.check("an unknown id has no facts", model_facts_service.describe_model(model_id="no-such-model") is None)


def test_no_music_model_has_weights_for_non_commercial_use_and_each_says_its_licence_conditions_and_credit():
    music_id_list = ["ace-step-1.5", "magenta-realtime-2-small", "heartmula-3b", "stable-audio-3-small-music",
                     "stable-audio-3-medium", "ace-music-v1-flash"]
    for model_id in music_id_list:
        facts = model_facts_service.describe_model(model_id=model_id)
        harness.check(f"{model_id} is a music model with a licence free of NC", facts["kind"] == "music"
                      and "NC" not in facts["licence"], str(facts))
        harness.check(f"{model_id} carries conditions and credit_line in its details, null when there are none",
                      {"max_seconds", "conditions", "credit_line"} <= set(facts["details"]), str(facts["details"]))
    facts = model_facts_service.describe_model(model_id="stable-audio-3-medium")
    harness.check("Stable Audio 3 says its revenue limit and its credit line",
                  "USD 1,000,000" in facts["details"]["conditions"]
                  and facts["details"]["credit_line"] == "Powered by Stability AI" and facts["details"]["max_seconds"] == 380,
                  str(facts["details"]))
    harness.check("Magenta says its credit line", model_facts_service.describe_model(
        model_id="magenta-realtime-2-small")["details"]["credit_line"].endswith("CC BY 4.0"))
    ace_music_details = model_facts_service.describe_model(model_id="ace-music-v1-flash")["details"]
    harness.check("ACE Music says its revenue limit and its credit line",
                  "USD 500,000" in ace_music_details["conditions"]
                  and ace_music_details["credit_line"] == "ACE Music (https://acemusic.ai)", str(ace_music_details))
    vidu_facts = model_facts_service.describe_model(model_id="vidu-s3-avatar")
    harness.check("Vidu S3 Avatar is a presenter whose record says the countries it may not be used in, its revenue "
                  "limit and its credit", vidu_facts["kind"] == "presenter"
                  and "South Korea" in vidu_facts["details"]["conditions"]
                  and "USD 1,000,000" in vidu_facts["details"]["conditions"]
                  and vidu_facts["details"]["credit_line"] == "Vidu S3", str(vidu_facts))
    harness.check("MIT ACE-Step needs neither", model_facts_service.describe_model(
        model_id="ace-step-1.5")["details"] == {"max_seconds": 30, "conditions": None, "credit_line": None})
    harness.check("HeartMuLa's size counts the music model and its decoder: none of it is here, so there is no size",
                  model_facts_service.describe_model(model_id="heartmula-3b")["size_on_disk_bytes"] is None)
    harness.check("a model whose card does not settle its licence says `unknown`",
                  model_facts_service.describe_model(model_id="nano")["licence"].startswith("unknown"))


def test_the_facts_of_an_image_model_equal_what_image_models_json_records():
    catalogue = json.loads((config.PLAYBOOK_ROOT / "image-models.json").read_text(encoding="utf-8-sig"))
    for entry in catalogue["models"]:
        facts = model_facts_service.describe_model(model_id=entry["name"])
        harness.check(f"{entry['name']} has facts", facts is not None)
        if facts is None:
            continue
        # a model with a build for NVIDIA cards names that build's repository there; this test runs on a Mac or elsewhere
        is_mac = sys.platform == "darwin"
        repository = entry["repository"] if is_mac or not entry.get("cudaRepository") else entry["cudaRepository"]
        harness.check(f"{entry['name']}: licence, repository and measured memory and time are the file's",
                      (facts["licence"], facts["repository"], facts["memory_gb"], facts["seconds_per_item"])
                      == (entry["licence"], repository, entry["gpuMemoryGb"], entry["secondsPerPicture"]),
                      str(facts))
        harness.check(f"{entry['name']}: the details are the file's size, steps, guidance, quality, draws, credit, reference "
                      f"pictures and conditions",
                      facts["details"] == {"side_px": entry["sidePx"], "steps": entry["steps"],
                                           "guidance": entry["guidance"], "quality": entry["quality"],
                                           "draws": entry["draws"], "credit": entry["credit"],
                                           "takes_reference_pictures": entry["canTakeReferencePicture"],
                                           "follows_reference_size": entry.get("followsReferenceSize", False),
                                           "conditions": entry.get("conditions") or None}, str(facts["details"]))
        # the credit line is `Picture made by <name> (<maker>), <licence>`: the name and the maker are its first two parts
        harness.check(f"{entry['name']}: its full name and maker are read from the credit line",
                      bool(facts["name"]) and bool(facts["maker"])
                      and entry["credit"].startswith(f"Picture made by {facts['name']} ({facts['maker']}), "),
                      str((facts["name"], facts["maker"])))


def test_the_huggingface_address_is_the_repositorys_page():
    facts = model_facts_service.describe_model(model_id="kokoro")
    harness.check("the address is huggingface.co and the repository", facts["huggingface_url"]
                  == "https://huggingface.co/hexgrad/Kokoro-82M", facts["huggingface_url"])


def test_the_size_on_disk_counts_the_files_of_the_patterns_that_the_cache_holds_and_never_asks_the_network():
    cache_dir = _build_cache_with_files(repository="maker/model", file_size_dict={"a.bin": 1000, "b.bin": 200, "c.json": 30})
    harness.check("the files matching the patterns are added up, the links followed",
                  model_facts_service.find_size_on_disk_bytes(repository="maker/model", file_patterns=("*.bin",),
                                                              cache_dir=cache_dir) == 1200)
    harness.check("every file is counted with the pattern `*`",
                  model_facts_service.find_size_on_disk_bytes(repository="maker/model", file_patterns=("*",),
                                                              cache_dir=cache_dir) == 1230)
    harness.check("a repository the cache does not hold has no size, not zero",
                  model_facts_service.find_size_on_disk_bytes(repository="maker/other", file_patterns=("*",),
                                                              cache_dir=cache_dir) is None)
    harness.check("a repository whose patterns match no file has no size",
                  model_facts_service.find_size_on_disk_bytes(repository="maker/model", file_patterns=("*.gguf",),
                                                              cache_dir=cache_dir) is None)


def test_a_file_that_two_versions_of_a_repository_share_is_counted_once_defect():
    # Defect: Pocket TTS sits in the models folder as two versions with no `main` pointer, and its size came out as none.
    # Fix: the size reads every version's folder and counts each file once.
    cache_dir = _build_cache_with_files(repository="maker/model", file_size_dict={"a.bin": 1000})
    repository_dir = cache_dir / "models--maker--model"
    (repository_dir / "refs" / "main").unlink()
    second_snapshot_dir = repository_dir / "snapshots" / "def456"
    second_snapshot_dir.mkdir()
    os.symlink(repository_dir / "blobs" / "blob0", second_snapshot_dir / "a.bin")
    (repository_dir / "blobs" / "blob1").write_bytes(b"x" * 40)
    os.symlink(repository_dir / "blobs" / "blob1", second_snapshot_dir / "b.bin")
    harness.check("the shared file counts once and the other version's own file is added",
                  model_facts_service.find_size_on_disk_bytes(repository="maker/model", file_patterns=("*",),
                                                              cache_dir=cache_dir) == 1040)


def test_the_size_of_files_outside_the_cache_adds_up_the_files_that_exist():
    folder = Path(tempfile.mkdtemp())
    (folder / "one.onnx").write_bytes(b"x" * 70)
    (folder / "two.bin").write_bytes(b"x" * 5)
    harness.check("the sizes of the files there are added",
                  model_facts_service.find_files_size_bytes(path_list=[folder / "one.onnx", folder / "two.bin"]) == 75)
    harness.check("a file that is not there is left out",
                  model_facts_service.find_files_size_bytes(path_list=[folder / "one.onnx", folder / "no.bin"]) == 70)
    harness.check("no file there gives no size", model_facts_service.find_files_size_bytes(path_list=[folder / "no.bin"]) is None)


def test_the_engine_facts_name_a_kind_and_the_same_keys_for_every_model():
    for model_id, facts in speech_engine_facts.ENGINE_FACT_DICT.items():
        harness.check(f"{model_id} names its kind", facts["kind"] in ("speech", "transcription", "presenter"), str(facts))
    record = model_facts_service.describe_model(model_id="kokoro")
    harness.check("a record carries each field of the card", all(field in record for field in CARD_FIELD_LIST), str(record))
