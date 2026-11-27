# Making a video

One command turns a topic or a Markdown document into a narrated video.

Every command runs from the repository root.

## From a topic

```bash
mvs --topic "How a coffee order flows" --about-duration 90 --language en --output output/coffee.mp4
```

The video lands at the `--output` path, with its subtitles in `coffee.srt` beside it.
Everything the run made is in the folder of the same name without the ending, `output/coffee/`.

## From a document

Pass `--document` instead of `--topic` to teach a Markdown or text file scene by scene.

```bash
mvs --document input/kafka.md --about-duration 120 --output output/kafka.mp4
```

## Choose what the run makes

`--kind` picks what the run makes, and without it d2v reads the ending of `--output`,
then the words of the topic, and falls back to a narrated video.
The console prints a `kind` line with the choice and its reason before the first model call.

| Kind | Output | Use it for |
| --- | --- | --- |
| `video` | An MP4 with narration, a soft subtitle track, and an `.srt` | The default. |
| `silent` | An MP4 with no sound, each sentence burned on the picture as a caption | A feed that plays muted. |
| `animation` | One scene as an MP4, or as a looping GIF when the output ends in `.gif` | A short clip to embed. |
| `image` | The last frame of one scene as a 1920 x 1080 PNG | A single diagram. |

A topic like "animation of a TCP handshake" or "create a diagram shows kafka used in system"
picks the kind by itself, and an output ending in `.png` or `.gif` does the same.

```bash
mvs --topic "how DNS resolves a name" --kind silent --no-captions --output output/dns.mp4
```

`--no-captions` leaves the text off a silent video.
To see only the plan of a picture before anything is drawn, add `--kind image --to 4`.

## Shape and presenter

Every new video is tall, 1080 x 1920, for Shorts, TikTok, and Reels,
and has the presenter `young-woman`, a person who speaks the narration in a corner of the screen.
Pass `--format landscape` for a wide 1920 x 1080 video, though an image is always wide.

Pick another face with `--presenter older-woman`, `man`, `cartoon-woman`,
or the path of a front-on photo of a real face, and leave her out with `--presenter none`.
A silent video, an animation, and an image have no presenter.

```bash
mvs --topic "How a coffee order flows" --format landscape --presenter none --output output/coffee.mp4
```

The presenter needs a free GPU on this machine and makes the last phase much slower.
When the machine cannot make her, the video comes out without her and the run says why.

To add, change, or remove the presenter of a finished video, run its last phase again with the flag,
and leave out `--resume`, because a resume skips a finished phase.

```bash
mvs run --output output/coffee.mp4 --presenter man --phase 6
```

## Length

`--about-duration 90` tells every worker the video should run about 90 seconds,
and the video can come out longer or shorter.
`--duration 90` is a hard length, and d2v refuses a plan or a script that is far off it
and writes it again, which can fail a short video many times.
Prefer `--about-duration`, and never give both.

Without either, a video or a silent video aims for about 90 seconds and an animation for about 12.
An image has no length.

## Language

`--language` takes `en`, `de`, or `tr`, and sets the narration, the subtitles,
and the words d2v puts on screen.
Without it, d2v uses English.

## A run that stopped

Add `--resume` to the same command to continue the newest run of that output where it stopped.

```bash
mvs run --output output/coffee.mp4 --resume
```

For more control over a video, write a [request folder](~/request-folders/)
or make it [step by step](~/step-by-step/).
To change a finished video, see [Fixing a video](~/fixing-a-video/).
