"""A scene can ask for the music up where nobody speaks (`musicInPauses` `up` on a Studio project scene, `music_in_pauses`
`up` in the direction the build reads): the music rises from its level under the voice in the scene's lead-in before its
first word, in the gaps between its sentences and in its tail, and falls back before the next word, each over 0.4 s.

The cases check the windows found from a scene's speech times, the FFmpeg filter text, the music command, and how the
assembly and the Studio project carry the choice; no case starts FFmpeg."""

from __future__ import annotations

from pathlib import Path

from support import harness

from models.music_mix_request import MusicMixRequest
from services import music_bed_service
from services import studio_project_service
from services import video_assembly_service

# a scene 12 s long placed at 10 s: a 1 s lead-in, words 1-3 s, a 0.4 s gap, words 3.4-6 s, a 1.5 s gap, words 7.5-9 s, a 3 s tail
SPOKEN_ANIMATIONS = [{"start": 0.0, "end": 3.0, "speechStart": 1.0, "speechEnd": 3.0, "text": "Santorini rises from the sea."},
                     {"start": 3.4, "end": 6.0, "speechStart": 3.4, "speechEnd": 6.0, "text": "Its villages sit on the cliff."},
                     {"start": 7.5, "end": 9.0, "speechStart": 7.5, "speechEnd": 9.0, "text": "The sun sets over them."}]
PAUSE_GAIN = 10 ** ((music_bed_service.PAUSE_MUSIC_DB - music_bed_service.MUSIC_UNDER_SPEECH_DB) / 20)


def _make_scene(animations: list[dict],
                is_music_up: bool = True) -> dict:
    return {"start": 10.0, "seconds": 12.0, "isMusicUp": is_music_up, "animations": animations}


def _find_gain(filter_text: str,
               second: float) -> float:
    """The music's gain the pause filter gives at `second`: its expression read as Python, with FFmpeg's clip()."""

    expression = filter_text.split("'")[1]
    names = {"clip": lambda value, low, high: min(max(value, low), high), "t": second}

    return eval(expression, names)


def _find_middle_windows(gap: float) -> list:
    """The windows of a scene whose two sentences fill it, `gap` seconds apart: only that gap can be a pause."""

    animations = [{"start": 0.0, "end": 3.0, "speechStart": 0.0, "speechEnd": 3.0, "text": "First words."},
                  {"start": 3.0 + gap, "end": 12.0, "speechStart": 3.0 + gap, "speechEnd": 12.0, "text": "Last words."}]
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(animations)])

    return [(round(start, 3), round(end, 3)) for start, end in window_list]


def _make_request(level_db: float | None,
                  pause_window_list: tuple[tuple[float, float], ...]) -> MusicMixRequest:
    return MusicMixRequest(narration_file=Path("/sound/narration.wav"), track_file=Path("/sound/track.mp3"), seconds=30.0,
                           output_file=Path("/sound/mixed.wav"), level_db=level_db, pause_window_list=pause_window_list)


def test_a_scene_that_asks_gets_its_lead_in_its_long_gap_and_its_tail_as_windows():
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(SPOKEN_ANIMATIONS)])
    rounded = [(round(start, 3), round(end, 3)) for start, end in window_list]
    harness.check("the lead-in, the 1.5 s gap and the tail, in the video's seconds", rounded == [(10.0, 11.0), (16.0, 17.5), (19.0, 22.0)],
                  str(rounded))


def test_no_window_overlaps_a_spoken_word():
    spoken_list = [(10.0 + animation["speechStart"], 10.0 + animation["speechEnd"]) for animation in SPOKEN_ANIMATIONS]
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(SPOKEN_ANIMATIONS)])
    overlap_list = [(window, spoken) for window in window_list for spoken in spoken_list
                    if window[0] < spoken[1] and spoken[0] < window[1]]
    harness.check("every window lies outside every span of words", window_list != () and overlap_list == [], str(overlap_list))


def test_a_gap_shorter_than_the_least_pause_gets_no_window():
    harness.check("a 0.4 s gap between two sentences keeps the music down", _find_middle_windows(gap=0.4) == [], str(_find_middle_windows(gap=0.4)))
    harness.check("a 0.59 s gap keeps it down too", _find_middle_windows(gap=0.59) == [], str(_find_middle_windows(gap=0.59)))
    harness.check("a 0.6 s gap is a pause", _find_middle_windows(gap=0.6) == [(13.0, 13.6)], str(_find_middle_windows(gap=0.6)))


def test_a_scene_that_keeps_the_music_the_same_gets_no_window():
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(SPOKEN_ANIMATIONS, is_music_up=False)])
    harness.check("a scene with `same` keeps its music under the voice all through", window_list == (), str(window_list))


def test_a_silent_animation_is_a_pause_and_a_persons_voice_goes_on_three_seconds_after_its_words():
    animations = [{"start": 0.0, "end": 2.0, "speechStart": 0.0, "speechEnd": 2.0, "text": ""},
                  {"start": 2.0, "end": 5.0, "speechStart": 2.0, "speechEnd": 5.0, "text": "His own words.", "isRecording": True}]
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(animations)])
    harness.check("the silent first animation is a window, and the tail starts 3 s after the recording's chosen words",
                  window_list == ((10.0, 12.0), (18.0, 22.0)), str(window_list))


def test_the_filter_rises_and_falls_in_each_window_over_its_fade():
    filter_text = music_bed_service.build_pause_filter(window_list=((2.0, 5.0), (9.0, 9.6)), gain_db=12)
    harness.check("one volume step, each window a rise from its start and a fall to its end; a short window fades over half its length",
                  filter_text == "volume='1+2.9810*(clip((t-2)/0.4,0,1)*clip((5-t)/0.4,0,1)"
                                 "+clip((t-9)/0.3,0,1)*clip((9.6-t)/0.3,0,1))':eval=frame,", filter_text)
    harness.check("no window, or no rise, gives no filter",
                  music_bed_service.build_pause_filter(window_list=(), gain_db=12) == ""
                  and music_bed_service.build_pause_filter(window_list=((2.0, 5.0),), gain_db=0) == "", "")


def test_the_music_is_at_its_level_on_every_word_and_never_above_ten_db_under_the_voice():
    window_list = music_bed_service.find_pause_window_list(scene_list=[_make_scene(SPOKEN_ANIMATIONS)])
    filter_text = music_bed_service.build_pause_filter(window_list=window_list, gain_db=12)
    word_second_list = [10.0 + animation[key] for animation in SPOKEN_ANIMATIONS for key in ("speechStart", "speechEnd")]
    word_gain_list = [round(_find_gain(filter_text=filter_text, second=second), 4) for second in word_second_list]
    harness.check("the music is back at its level where each sentence starts and ends", word_gain_list == [1.0] * 6, str(word_gain_list))
    harness.check("0.4 s into the long gap the music is fully up",
                  abs(_find_gain(filter_text=filter_text, second=16.4) - PAUSE_GAIN) < 0.001,
                  str(_find_gain(filter_text=filter_text, second=16.4)))
    harness.check("0.2 s into it the music is half way up",
                  abs(_find_gain(filter_text=filter_text, second=16.2) - (1 + (PAUSE_GAIN - 1) / 2)) < 0.001,
                  str(_find_gain(filter_text=filter_text, second=16.2)))
    highest = max(_find_gain(filter_text=filter_text, second=step / 100) for step in range(0, 3000))
    harness.check("no second is louder than 10 dB under the voice", highest <= PAUSE_GAIN + 1e-9, str(highest))


def test_the_music_command_raises_the_music_in_the_windows_from_its_level():
    command = music_bed_service.build_music_mix_command(request=_make_request(level_db=None, pause_window_list=((16.0, 17.5),)))
    graph = command[command.index("-filter_complex") + 1]
    harness.check("the bed at -22 dB rises by 12 dB to -10 dB in the window",
                  "volume=-22dB,volume='1+2.9810*(clip((t-16)/0.4,0,1)*clip((17.5-t)/0.4,0,1))':eval=frame,afade=t=in" in graph,
                  graph)
    loud_command = music_bed_service.build_music_mix_command(request=_make_request(level_db=-8, pause_window_list=((16.0, 17.5),)))
    loud_graph = loud_command[loud_command.index("-filter_complex") + 1]
    harness.check("a track already louder than -10 dB does not rise", "volume=-8dB,afade=t=in" in loud_graph, loud_graph)
    plain_command = music_bed_service.build_music_mix_command(request=_make_request(level_db=None, pause_window_list=()))
    plain_graph = plain_command[plain_command.index("-filter_complex") + 1]
    harness.check("no window leaves the chain as it was", "volume=-22dB,afade=t=in" in plain_graph, plain_graph)


def test_the_assembly_reads_each_scenes_choice_from_the_direction_and_leaves_out_an_agenda_return():
    placed = [{"slug": "s01-island", "start": 0.0, "seconds": 12.0},
              {"slug": "s01-return", "start": 12.0, "seconds": 2.0, "agendaReturn": 1},
              {"slug": "s02-village", "start": 14.0, "seconds": 8.0}]
    timing_by_slug = {"s01-island": {"animations": SPOKEN_ANIMATIONS}, "s02-village": {"animations": SPOKEN_ANIMATIONS[:1]}}
    direction = {"scenes": [{"id": "s01-island", "music_in_pauses": "up"}, {"id": "s02-village"}]}
    scene_list = video_assembly_service._build_pause_scene_list(placed=placed, timing_by_slug=timing_by_slug, direction=direction)
    harness.check("the opening asks for the music up, the second scene keeps it, the agenda return is not a scene",
                  [(scene["start"], scene["isMusicUp"]) for scene in scene_list] == [(0.0, True), (14.0, False)], str(scene_list))
    harness.check("a direction with no scenes asks for nothing",
                  video_assembly_service._build_pause_scene_list(placed=placed[:1], timing_by_slug=timing_by_slug,
                                                                 direction={})[0]["isMusicUp"] is False, "")


def test_a_studio_scenes_music_in_pauses_reaches_the_direction():
    project = {"scenes": [{"template": "spotlight_photo", "animations": [{"words": "One."}], "musicInPauses": "up"},
                          {"template": "film_reel", "animations": [{"words": "Two."}], "musicInPauses": "same"},
                          {"template": "film_reel", "animations": [{"words": "Three."}]}]}
    direction = studio_project_service._build_direction(project, ["s01-opening", "s02-reel", "s03-reel"])
    harness.check("only the scene that asks gets `music_in_pauses` `up`",
                  [scene.get("music_in_pauses") for scene in direction["scenes"]] == ["up", None, None], str(direction["scenes"]))
