# Step by step

The `step` commands make one video in five steps, and you approve each step before Media Vibe Studio makes the next.

Every command runs from the repository root.

## The five steps

| Step | What Media Vibe Studio makes | What you read |
| --- | --- | --- |
| Content | The book the video is made from | `content.md` |
| Plan | The scenes and their words | The video, planner, and scriptwriter sections of `request.md` |
| Direction | Each scene's look and cast | The director and scene designer sections of `request.md` |
| Scenes | Each scene, one at a time, as a clip to watch | The clip of the scene |
| Finish | The whole video | The video |

## Start a project

```bash
mvs step new input/coffee --topic "How a coffee order flows" --context "For new café staff"
```

`step new` makes the project folder, which is a [request folder](https://khaled-alabsi.github.io/media-vibe-studio/request-folders/) with
`context.md` and `content.md`, and drafts the content.
`--context` holds what the author must know, like the audience or facts that must be in,
and you can extend `context.md` later.

`step new` also takes `--language`, `--about-duration`, `--kind`, `--format`, `--presenter`,
and `--output`, which work as they do for a [video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/).
Without `--output`, the video lands in `output/` under the folder's name, here `coffee.mp4`.

## Approve or change a step

Read the file of the current step. When it is right, approve it, and it drafts the next step.

```bash
mvs step approve input/coffee
```

When it is not, say what to change, or edit the file yourself and run `change` with no words.
`change` makes the current step again, and marks every later step you already made to be redone.

```bash
mvs step change input/coffee "the customer is a nurse after a night shift"
```

At the scenes step, add `--scene` with a number or a scene name to change one scene.

## Go back

```bash
mvs step back input/coffee plan
```

`back` names an earlier step, one of `content`, `plan`, `direction`, `scenes`, and `finish`,
and makes it the current one. Nothing is made until you run `change`.

## See where a project stands

```bash
mvs step status input/coffee
```

`step status` prints the state of each step and each scene, the step you are on,
and the file to read next.
You can leave a project and come back to it in a new session.
