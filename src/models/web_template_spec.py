"""What one web template promises: the data it draws, the ids its events may name, and its actions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WebTemplateSpec:
    template: str                                             # the page's name, `renderer_web/templates/<template>.html`
    use_for: str                                              # one line for the director: when this scene fits
    data_schema: dict                                         # JSON Schema of the scene's data
    id_paths: dict[str, str]                                  # id kind -> where its ids sit in the data (see the service)
    actions: dict[str, dict]                                  # action -> {"targets": what it names, "does": what happens}
    example: dict                                             # {"data": ..., "events": [...]}, checked by the suite
    design_notes: tuple[str, ...] = ()                        # how to design a scene in it, for its scene designer only
    render_seconds_per_second: float = 0.0                    # how long one second of its video may take to draw; 0: the run's own limit alone
