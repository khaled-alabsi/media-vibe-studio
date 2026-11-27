This run makes ONE still picture, not a video. Nobody speaks. The program saves the scene as its last animation ends, and
that frame is the picture the viewer gets.

- When the last animation ends, every part is shown and at rest.
- In the last animation, never `hide` or `cross_out` a part.
- A `focus` is followed by a `reset_view`, so the camera shows the whole picture again before the last animation ends.
- No `caption` and no `say` in the last animation: nothing but the picture is left on screen.
- A web template scene: by the last animation every part has been shown (a `show` with no targets shows them all), and the
  last animation holds no action that removes something (`pop`, `free`, `remove`) or sets something moving (`send`,
  `pour`, `play`, `spin`).
- Each animation's text says what the picture shows after that animation; there is no narration to match.
