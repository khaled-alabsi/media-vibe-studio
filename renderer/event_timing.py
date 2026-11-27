"""Place every event of a timeline at the second it starts, the same for the Manim and the web renderer.

An animation's events are spread across its speaking time in their written order: event k of n starts k/n into the animation. An
event with `at` (a share of the animation, 0 to below 1) starts there, and the events without one are spread evenly between
their neighbours. A caption without `at` starts with its animation and takes no turn; a `show` the compile step added for
the event after it (`joins_next`) starts with that event.
"""

from __future__ import annotations

import copy

START_DECIMALS = 3                                            # a millisecond: finer than one frame at any frame rate


def _find_shares(events: list[dict]) -> list[float]:
    """Give me where each event starts as a share of its animation: its `at`, or evenly between its neighbours."""

    share_list = [event.get("at") for event in events]
    if share_list and share_list[0] is None:
        share_list[0] = 0.0
    index = 0
    while index < len(share_list):
        if share_list[index] is not None:
            index += 1
            continue
        run_end = index
        while run_end < len(share_list) and share_list[run_end] is None:
            run_end += 1
        before = share_list[index - 1]                        # the first share is never None, so this exists
        after = share_list[run_end] if run_end < len(share_list) else 1.0
        gap_count = run_end - index + 1                       # n events between two neighbours leave n + 1 gaps
        for offset in range(run_end - index):
            share_list[index + offset] = before + (offset + 1) * (after - before) / gap_count
        index = run_end
    for earlier, later in zip(share_list, share_list[1:]):
        if later < earlier:
            raise ValueError(f"an event's `at` {later} comes before the event written ahead of it ({earlier})")

    return share_list


def _place_animation(animation: dict,
                events: list[dict]) -> None:
    """Write `start` into each of one animation's events."""

    animation_start = float(animation["start"])
    animation_length = float(animation["end"]) - animation_start

    # 1. A caption without `at` labels the whole animation: it comes with the animation and takes no turn.
    is_caption = [event["action"] == "caption" and event.get("at") is None for event in events]
    for event, is_animation_caption in zip(events, is_caption):
        if is_animation_caption:
            event["start"] = animation_start

    # 2. Every other event, except the shows that join the next event, takes its turn in the spread.
    spread_list = [event for event, is_animation_caption in zip(events, is_caption)
                   if not is_animation_caption and not event.get("joins_next")]
    for event, share in zip(spread_list, _find_shares(events=spread_list)):
        event["start"] = round(animation_start + share * animation_length, START_DECIMALS)

    # 3. A show the compile step added for the event after it starts with that event.
    next_start = None
    for event in reversed(events):
        if not event.get("joins_next"):
            next_start = event["start"]
        elif next_start is None:
            raise ValueError(f"animation {animation['index']} ends with a `{event['action']}` that joins an event after it")
        else:
            event["start"] = next_start


def place_event_starts(timeline: dict) -> dict:
    """Give me a copy of the timeline in which every event holds `start`, the second it starts in the scene."""

    placed = copy.deepcopy(timeline)
    for animation in placed["animations"]:
        animation_events = [event for event in placed["events"] if event["animation"] == animation["index"]]
        _place_animation(animation=animation, events=animation_events)

    return placed
