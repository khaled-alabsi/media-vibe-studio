# Making a video through an agent

An agent such as Claude Code can make a Media Vibe Studio video for you with the agent skill,
with no language model set up for the program.

The agent answers every question that the built-in model would answer, such as the outline, the
narration, and the plan of each scene. The program still speaks the narration, draws the scenes, checks
every answer, and joins the video.

## When should I use it instead of the CLI?

Use the skill when you have no local or remote model host for the language model, or when you want to work with the
agent that you already use. Since the CLI makes the same video with its own model and works without
an agent, use the CLI when a model host is ready. See [Making a video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/) for
that way.

The skill also makes a video step by step with you, and you read and approve each part before the
agent goes on. The commands for that are in [Step by step](https://khaled-alabsi.github.io/media-vibe-studio/step-by-step/).

## How do I start it?

Ask the agent to make a video with the skill, like "make a video about how a TCP connection opens".
The skill is the folder `skill/media-vibe-studio/` in the repository, with `SKILL.md` in it,
and it calls itself `media-vibe-studio` inside. Add the folder to your agent's skills, or point the agent at `SKILL.md`.

The agent starts the run with the `harness` profile, which sends every worker's request to the
agent. Every command runs from the repository root.

```bash
mvs run --profile harness --topic "How a TCP connection opens" --about-duration 60 --language en --output output/tcp.mp4
```

The run stops at each request and waits for the answer. The request is in `.harness/request.md`,
and the agent sends its answer with `mvs answer`.

```bash
mvs answer --file .harness/answer.json --wait
```

With `--wait`, the command waits until the run asks for the next answer or ends. The program checks each
answer like a model's answer and asks again with the faults when it refuses one.

## What does the agent need?

Before the run, a model server must be running, because the agent only answers requests, and the program asks
that server for every spoken line and drawn picture. Skill mode needs one voice model, and one picture model when
you want drawn pictures. `mvs setup-skill-mode` shows the setups, fetches the program's own files, and names the
command that installs the models in [mvs-sp](https://github.com/khaled-alabsi/mvs-sp).
See [Setting up skill mode](https://khaled-alabsi.github.io/media-vibe-studio/skill-mode-setup/) for the choices and [Installation](https://khaled-alabsi.github.io/media-vibe-studio/installation/)
for the rest of the setup.

As with the CLI, a video is tall with the presenter `young-woman`
unless you ask for another shape or presenter. A request folder works too, and the agent starts it
with `--request` in place of `--topic`. See [Request folders](https://khaled-alabsi.github.io/media-vibe-studio/request-folders/) for how to write one.
