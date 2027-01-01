# Fixing a video

You can continue a stopped run, make one scene again, or go back to an earlier phase,
without paying for the whole video a second time.

Every command runs from the repository root, and `--output` names the same file you gave the first time.
The six phases are told in [How it works](https://khaled-alabsi.github.io/media-vibe-studio/how-it-works/).

## Continue a stopped run

Since a run without `--resume` starts a new run, pass `--resume` to continue the newest run of that
output where it stopped.

```bash
mvs run --output output/kafka.mp4 --resume
```

## Make one scene again

Pass the scene's slug, like `s03-partitions-scaling`, to `--item`.

```bash
mvs run --output output/kafka.mp4 --item s03-partitions-scaling
```

`run --item` makes the scene again but not the video, and you need to join the video again afterwards
(see below). Give `--item` more than once to redo several scenes, and do not combine it with
`--phase`, `--from`, or `--to`.

To change one thing in a scene that is already accepted, add `--reason` with what should be different.
The scene is then repaired with your words, instead of being designed again from nothing.

```bash
mvs run --output output/kafka.mp4 --item s03-partitions-scaling \
  --reason "the cursor should stop at 3"
```

When you prefer to edit the scene yourself, change its spec file `items/<scene-slug>.json` in the run
folder and render it again with `render-scene`. It calls no model, prints each finding with its fix,
and exits 0 when the scene is accepted and 1 when it is refused. Add `--review` to let the reviewer
look at it as well.

```bash
mvs render-scene --output output/kafka.mp4 --item s03-partitions-scaling
```

## Join the video again

After `--item` or `render-scene`, run phase 6 to join the scenes into the video again.
Clips that did not change are reused.

```bash
mvs run --output output/kafka.mp4 --phase 6
```

The same command adds, changes, or removes the presenter of a finished video when you give
`--presenter` with it.

## Go back to an earlier phase

`reset-to N` removes every phase after phase `N` from a run folder, and `reset-to 0` removes all of
them. Without `--yes`, it only lists what it would remove. Name the run folder, which is the output
path without its ending, and continue with `--resume`.

```bash
mvs reset-to 2 --output output/kafka --yes
mvs run --output output/kafka.mp4 --resume
```

To run only some phases, use `--phase N` for exactly one phase, `--from N` for phase `N` and every
phase after it, and `--to N` to stop after phase `N`. The phases you skip are read from the run folder.

## See what the models would be asked

`--dry-run` writes every request the models would get and calls none, which makes it a safe way to
check a command before a long run.

```bash
mvs run --output output/kafka.mp4 --resume --dry-run
```
