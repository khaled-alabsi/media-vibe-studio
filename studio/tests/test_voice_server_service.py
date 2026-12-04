"""Features: the voice server the studio starts by itself, so the fast preview speaks with no server started by hand."""

import socket
import types

import voice_server_service


def _settings_with_no_voice_server(transcription_url: str = ""):
    speech = types.SimpleNamespace(url="")
    transcription = types.SimpleNamespace(url=transcription_url)
    providers = types.SimpleNamespace(speech=speech, transcription=transcription)
    return types.SimpleNamespace(settings=types.SimpleNamespace(providers=providers))


def test_a_studio_with_no_voice_server_named_starts_one_and_speaks_through_it_defect(tmp_path, monkeypatch):
    # Defect: the fast preview failed at its first word with "no model server is named for speech: set
    # `providers.speech.url` in playbook.local.json"; the person had to start `mvs serve-models` by hand and edit a file.
    # Fix: the studio starts the voice server beside itself and sends its voices there.
    started = []

    class FakeProcess:
        def __init__(self, command, **_):
            started.append(command)

    monkeypatch.setattr(voice_server_service.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(voice_server_service.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(voice_server_service, "is_port_answering", lambda port: False)
    config = _settings_with_no_voice_server()
    process, line = voice_server_service.start_voice_server(config_module=config, endpoints=[],
                                                            log_file=tmp_path / "voice.log", port=8899)
    assert process is not None
    assert started[0][-3:] == ["serve-models", "--port", "8899"]
    assert config.settings.providers.speech.url == "http://127.0.0.1:8899/v1"
    assert config.settings.providers.transcription.url == "http://127.0.0.1:8899/v1"
    assert "started the voice server on port 8899" in line


def test_the_spoken_line_check_uses_the_studios_voice_server_unless_another_is_named_defect(tmp_path, monkeypatch):
    # Defect: the full video skipped its spoken-line check ("no model server is named for transcription") though the
    # voice server the studio started also writes down speech.
    monkeypatch.setattr(voice_server_service, "is_port_answering", lambda port: True)
    config = _settings_with_no_voice_server(transcription_url="http://pc:9000/v1")
    voice_server_service.start_voice_server(config_module=config, endpoints=[], log_file=tmp_path / "v.log", port=8899)
    assert config.settings.providers.transcription.url == "http://pc:9000/v1"
    assert config.settings.providers.speech.url == "http://127.0.0.1:8899/v1"


def test_a_voice_server_named_in_the_settings_or_already_running_is_used_and_nothing_starts(tmp_path, monkeypatch):
    monkeypatch.setattr(voice_server_service.subprocess, "Popen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("started")))
    named = types.SimpleNamespace(base_url="http://pc:8791/v1")
    process, line = voice_server_service.start_voice_server(config_module=_settings_with_no_voice_server(), endpoints=[named],
                                                            log_file=tmp_path / "voice.log")
    assert process is None and "http://pc:8791/v1" in line

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        config = _settings_with_no_voice_server()
        process, line = voice_server_service.start_voice_server(config_module=config, endpoints=[],
                                                                log_file=tmp_path / "voice.log", port=port)
    assert process is None
    assert config.settings.providers.speech.url == f"http://127.0.0.1:{port}/v1"


def test_a_computer_without_the_voice_package_starts_nothing_and_says_the_preview_cannot_speak(tmp_path, monkeypatch):
    monkeypatch.setattr(voice_server_service.importlib.util, "find_spec", lambda name: None)
    monkeypatch.setattr(voice_server_service, "is_port_answering", lambda port: False)
    config = _settings_with_no_voice_server()
    process, line = voice_server_service.start_voice_server(config_module=config, endpoints=[], log_file=tmp_path / "v.log")
    assert process is None
    assert config.settings.providers.speech.url == ""
    assert "cannot speak" in line
