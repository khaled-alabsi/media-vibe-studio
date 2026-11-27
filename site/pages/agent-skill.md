# Making a video through an agent

An agent such as Claude Code can make a d2v video for you with the vibe2video skill,
with no language model set up for d2v.

The agent answers every question that d2v's built-in model would answer, such as the outline, the
narration, and the plan of each scene. d2v still speaks the narration, draws the scenes, checks
every answer, and joins the video.

## When should I use it instead of the CLI?

Use the skill when you have no local or remote model host for d2v, or when you want to work with the
agent that you already use. Since the CLI makes the same video with its own model and works without
an agent, use the CLI when a model host is ready. See [Making a video](~/making-a-video/) for
that way.

The skill also makes a video step by step with you, and you read and approve each part before the
agent goes on. The commands for that are in [Step by step](~/step-by-step/).

## How do I start it?

Ask the agent to make a video with the vibe2video skill, like "make a vibe2video video about how
a TCP connection opens". The skill is `.claude/skills/vibe2video/SKILL.md` in the repository, and
an agent that works in the repository finds it there.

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

With `--wait`, the command waits until the run asks for the next answer or ends. d2v checks each
answer like a model's answer and asks again with the faults when it refuses one.

## What does the agent need?

Before the run, the models must be on disk, because the agent only answers requests and d2v speaks
and draws on this machine. Skill mode needs one voice model, one picture model, and one presenter model,
33.56 GB in the standard setup, and `mvs setup-skill-mode` downloads the setup you choose.
See [Setting up skill mode](~/skill-mode-setup/) for the choices and [Installation](~/installation/)
for the rest of the setup.

As with the CLI, a video is tall with the presenter `young-woman`
unless you ask for another shape or presenter. A request folder works too, and the agent starts it
with `--request` in place of `--topic`. See [Request folders](~/request-folders/) for how to write one.
