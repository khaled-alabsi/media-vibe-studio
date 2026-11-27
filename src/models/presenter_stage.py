"""The two versions of a video with a presenter: the draft shows her still portrait where her talking clip will be, the
final animates her. A run records which one it makes as `presenterStage` in `00_input.json`."""

DRAFT = "draft"
FINAL = "final"
STAGES = (DRAFT, FINAL)

DRAFT_LINE = "draft: the presenter is a still photo"
FINAL_LINE = "final: the presenter is animated"
