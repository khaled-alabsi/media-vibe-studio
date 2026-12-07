# Video request

Write what you want under any heading below, in your own words, and leave the rest empty: an empty section changes
nothing, and the program decides that part as it always does. Each section goes only to the worker it is named for,
in the order they work, and what you write there comes before that worker's general rules. The hints between `<!--`
and `-->` are for you; no worker reads them.

Made in the style `software-explainer` (`agent-context/styles/software-explainer.md`); each section below carries
that style's part for its worker. Draft the plan, from the repository root:

    mvs new-request examples/media-vibe-studio-skill --draft --about-duration 120 --profile harness

## The video

Idea: how the Media Vibe Studio skill makes a video: an agent such as Claude Code plays every worker of the d2v program, while d2v still speaks, draws, checks every answer and assembles the video; what it uses, and how to start it
Audience: developers who use an agent such as Claude Code and have not used the Media Vibe Studio skill yet
Length in seconds: 120
Language: en

## Planner

The parts to cover, in this order. Add the hook, the introduction and the closing summary; join small parts if needed.
1. The hook: you have a topic and want a narrated video, but no local language model to write it.
2. What the Media Vibe Studio skill is: the second way to run d2v. The first way, the command line, uses a model on a machine
   to play every worker; with the skill, the agent you already talk to plays every worker instead.
3. The big picture: d2v writes each question it would ask a model into a request file, waits, reads the agent's
   answer, and checks it exactly as it checks a model's.
4. One round: the request file names the worker (planner, scriptwriter, director, scene designer, reviewer and the
   rest); the agent answers with one JSON object through `mvs answer`; a refused answer comes back with the
   findings, and the agent writes it again.
5. The critics: the fact critic, the casting worker, the picture critic, the reviewer and the final critic are each
   played by a fresh subagent, so the work is judged by eyes that did not make it.
6. What d2v still does itself: the voices, the drawing of every scene, the presenter's talking clips, every check, and
   joining the scenes into one MP4.
7. What it uses: three models on the machine, a voice model, a picture model and a presenter model, fetched once by
   the setup wizard `mvs setup-skill-mode`, which offers six setups and their download sizes.
8. How to start it: one command, `mvs run --profile harness --topic "..."`, and the first request appears.
9. What comes out: a tall video with a talking presenter by default; on request a video without a voice, an
   animation or one picture.

## Scriptwriter

Facts to use, and no others: the skill is called Media Vibe Studio; it was called the vibe2video skill and the d2v skill before. Skill mode needs no
language model, but it still needs a voice model, a picture model and a presenter model on the machine; the wizard
fetches the ones the chosen setup includes. The agent answers
only through `mvs answer`, never by writing into the run folder. Each answer is one JSON object that matches the
schema at the end of the request. The run waits at `.harness/request.md` for each answer. The four kinds a run
makes are a narrated video, a silent video, an animation and an image. The setup wizard's six setups are least, voice,
voice-pictures, standard, small-nvidia and second-machine; the standard one downloads about 34 GB. Every new video is
tall, 1080 by 1920, with the young woman as presenter.

Speak as one developer showing another a tool she likes: short sentences, "you" for the viewer. Say "worker" for each
job a model or the agent does, and "check" for what d2v does to an answer. Open each scene with what the viewer sees,
then why it matters. Say a command in words; it is shown in full on screen. Warm for the greeting, curious for the
hook, calm for each step, happy for the close.

## Director

Blueprint look. The big picture is a flowchart, top to bottom: d2v, the request file, the agent, the answer, the
check, and back on a refusal. One round is a request_response between d2v and the agent. The command to start and its
first line are a terminal. The models and the setups are a table. What d2v keeps doing is a layer_stack or a short
flowchart. No icons, no people besides the presenter, and the presenter's corner stays free in every scene.

## Scene designer

One idea per scene, drawn large: text in a box at least 40 px tall, a terminal line at least 34 px, nothing under the
presenter. A box or a line appears on the animation that names it, never all at once before it is said. Spell commands and
file names exactly: `mvs run --profile harness`, `mvs answer`, `mvs setup-skill-mode`,
`.harness/request.md`.

## Notes

Everything above is how the Media Vibe Studio skill works today. Do not invent features, speeds or numbers.
