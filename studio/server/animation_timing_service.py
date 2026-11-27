"""How long each beat of a scene lasts before its voice exists, read from its words at the voice's own pace."""

from __future__ import annotations

WORDS_PER_SECOND = 3.1          # the median pace of 7 finished English runs' 03_timing.json (2.35 to 3.57 words a second)
BEAT_GAP_SECONDS = 0.63         # the mean pause between two beats in the same 7 runs
EMPTY_BEAT_SECONDS = 2.0        # a beat with no words yet holds this long, so its actions can still be seen


def count_words(text: str) -> int:
    """Give me the number of words in a beat's text."""

    return len(text.split())


def estimate_scene_timing(slug: str,
                          beat_text_list: list[str]) -> dict:
    """Give me a scene's beats with their start and end seconds, at the pace the voice speaks, and the scene's
    length."""

    beat_list = []
    beat_start = 0.0
    for index, beat_text in enumerate(beat_text_list, start=1):
        word_count = count_words(text=beat_text)
        spoken_seconds = word_count / WORDS_PER_SECOND if word_count else EMPTY_BEAT_SECONDS
        beat_end = round(beat_start + spoken_seconds, 3)
        beat_list.append({"index": index, "start": round(beat_start, 3), "end": beat_end, "words": word_count})
        beat_start = beat_end + BEAT_GAP_SECONDS
    scene_seconds = round(beat_start, 3) if beat_list else EMPTY_BEAT_SECONDS

    return {"slug": slug, "duration": scene_seconds, "beats": beat_list}
