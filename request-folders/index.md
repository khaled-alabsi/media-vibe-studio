# Request folders

A request folder lets you write what each worker should do before the video is made.

Every command runs from the repository root.

## Make the folder

```bash
mvs new-request input/coffee
```

The folder holds `request.md` and an empty `resources/` for your pictures.
Running the command on a folder that has a `request.md` keeps your file.

## Fill request.md

`request.md` has one section for the video and one for each of the planner, the scriptwriter,
the director, the scene designer, and your notes.
Under each heading, write what you want in your own words, and what you write there
comes before that worker's general rules.

A worker reads its own section and the Notes section, which is the place for what every worker should know.
Fill only the sections you care about, since one you leave empty changes nothing.

The video section holds the idea, the audience, the length in seconds, and the language.
Its length is a wish like `--about-duration`, and the length and language lines apply
when you pass none of `--duration`, `--about-duration`, and `--language`.

To use a picture, put the file in `resources/` and write `resource:<file name>`
where a worker should use it, like `resource:cups.png`.

A screen recording is an `.mp4` file in the same folder, used the same way, like `resource:checkout-2-pc.mp4`.
A `motion` scene plays it inside the object's box, without sound, from its start (or from the object's `clip_start`
second) for as long as the scene lasts, and keeps its last picture when the recording ends first. The scene designer is
told each recording's size and length, so it sizes the box like a screenshot's.

## Let Media Vibe Studio draft the folder

`new-request --draft` plans the scenes, writes the words, and chooses each scene's look and cast,
and draws nothing. It writes all of it into `request.md` as text, and copies the library pictures
of the cast into `resources/`.

```bash
mvs new-request input/coffee --draft --topic "How a coffee order flows" --about-duration 60
```

`--language`, `--format`, and `--presenter` work as they do for a [video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/),
and the last two, when you pass them, go into the run line at the top of `request.md`.
Without `--topic`, the draft plans from the `request.md` already there,
and keeps your old file as `request.before-draft.md`.

A draft that stopped goes on when you give the same command again.
Change only what you want in the result, then run the folder.

## Run the folder

```bash
mvs run --request input/coffee --output output/coffee.mp4
```

`run --request` takes `--format`, `--presenter`, `--kind`, and `--resume` like any other run.
For more examples, copy a filled folder from `examples/`,
like `examples/inflation-and-money`, which comes with four pictures.

To make a video with an approval at every stage, use [step by step](https://khaled-alabsi.github.io/media-vibe-studio/step-by-step/) instead.
