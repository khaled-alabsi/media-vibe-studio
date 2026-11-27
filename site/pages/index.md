# d2v

d2v turns a topic, like "How Apache Kafka works", or a Markdown document into an MP4 with spoken
narration and animated diagrams. A language model writes the outline, the narration, the plan of the
pictures, and one picture description per scene, and local programs make every pixel and every sound.

## What you get

- A tall 1080 x 1920 video by default, with a presenter, or a landscape one on request
- Narration in English, German, or Turkish, spoken by local voices
- Diagrams laid out by Graphviz and animated by Manim or a web renderer, joined into one video by FFmpeg
- Scenes you can approve one at a time, or a whole video from one command

## Make a video

Every command runs from the repository root.

```bash
mvs --topic "How a coffee order flows" --about-duration 90 --language en --output output/coffee.mp4
```

The [README](https://github.com/khaled-alabsi/media-vibe-studio#readme) has the install steps and every other way to
start a video.
