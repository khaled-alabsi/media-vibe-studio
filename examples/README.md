# Template examples

Filled request folders for `mvs run --request`. Each one is a `mvs new-request` template with its sections
written and its pictures in `resources/`, so it shows what a request folder can hold and gives the enhancing loop
an input besides a plain topic.

| Folder | The video |
|---|---|
| `how-d2v-works/` | how D2V itself turns a topic into a video: the six phases, the workers and the output folder (about 200 s, English, no pictures of yours; the owner's request for round 13) |
| `inflation-and-money/` | why the same banknote buys less every year (60 s, English, four pictures of yours) |

Make a video from one, from the repository root:

    mvs run --request examples/inflation-and-money --output output/inflation-and-money.mp4

Add one: `mvs new-request examples/<name>`, fill `request.md`, copy the pictures
into its `resources/`, and add its row above.
