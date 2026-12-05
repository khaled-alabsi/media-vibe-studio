"""Feature: each look tells the studio the colour each colour word draws in it (a box "Green" in the whiteboard look is
dark green), so a colour box in the form shows a swatch of the colour the drawing will have, not only the word."""

import scene_preview_service


def test_each_look_gives_the_colour_of_each_word_the_pages_draw_danger_and_accent_included_defect():
    # Defect: a box's colour was chosen from words ("Main colour", "Quiet grey") and the form showed no colour at all.
    colours = scene_preview_service.list_style_colours()

    assert colours["whiteboard"]["strokes"]["success"] == "#15803d"
    assert colours["neon"]["strokes"]["primary"] == "#22e3ff" and colours["neon"]["strokes"]["success"] == "#a3ff3f"
    assert colours["neon"]["accent"] == "#ff3fa4"
    assert colours["arcade"]["accent"] == "#5b3df5" and colours["arcade"]["strokes"]["success"] == "#0d664a"
    assert colours["arcade"]["background"] == "#f5f2ff"
    assert colours["dark"]["strokes"]["danger"] == colours["dark"]["strokes"]["danger"].lower()
    for look in colours.values():
        assert set(look["strokes"]) >= {"primary", "secondary", "success", "warning", "muted", "danger", "accent"}
        assert look["strokes"]["accent"] == look["accent"]
