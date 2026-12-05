# Media Vibe Studio

Media Vibe Studio turns a topic, like "How Apache Kafka works", or a Markdown document into an MP4
with spoken narration and animated diagrams.

A language model writes the outline, the narration, the plan of the pictures, and one picture
description per scene, and programs on your own computer make every pixel and every sound.

## What you get

- A tall 1080 x 1920 video by default, with a presenter, or a wide one on request
- Narration in English, German, or Turkish, spoken by local voices
- Diagrams laid out by Graphviz and animated by Manim or a web renderer, joined into one video by FFmpeg
- Scenes you can approve one at a time, or a whole video from one command
- A web Studio where you build the video scene by scene and watch each scene while you edit it

## Make a video

Every command runs from the repository root.

```bash
mvs --topic "How a coffee order flows" --about-duration 90 --language en --output output/coffee.mp4
```

[Installation](https://khaled-alabsi.github.io/media-vibe-studio/installation/) gets the program running, and [Making a video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/)
shows every other way to start one. To build a video by clicking instead, open the
[Studio](https://khaled-alabsi.github.io/media-vibe-studio/studio/). To run everything in Podman or Docker, see
[Running in a container](https://khaled-alabsi.github.io/media-vibe-studio/container/).

The code is on [GitHub](https://github.com/khaled-alabsi/media-vibe-studio#readme).
