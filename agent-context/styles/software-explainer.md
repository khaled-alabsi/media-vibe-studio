# Style: software explainer

Fits: a video that explains how a piece of software works (a program, a tool, a skill, a library, a system) to the
people who will use it or build on it: what it is, what it does step by step, what it uses, and how to start it. Not
for a lesson on a general science topic, and not for a news story.

Concept: `teaching` (`agent-context/concepts/teaching.md`). Tastes: none yet
(`agent-context/tastes/software-explainer/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The video is tall (1080 x 1920), about 90 to 150 seconds, with the talking presenter (`young-woman` unless the
  request names another face) as a developer showing a colleague a tool she likes.
- The viewer is a developer or a technical user who has not used the software yet. After the video, the viewer can
  say in one sentence what the software does, name its main parts, and type the first command.
- Every claim is true of the software as it is today: a command, a file name, a flag or a part named in the video
  exists. Never invent a feature, a number or a speed.
- The software is shown, not only told: a command in a terminal, the files it writes as a tree, its parts as a
  flowchart or a layer stack, a call between two parts as a request and its response.
- One idea per scene, drawn large: a flowchart of at most 6 boxes, a tree of at most 10 names, a terminal of at most
  6 lines.
- The same part is called by the same name in every scene, the name the software itself uses ("worker", "check",
  "run folder"). The first time a name appears it is explained by what it does, with one example, since the viewer has
  never seen the software: "a worker is one step of the program with one job, like the planner, who chooses the
  scenes", never "here are the workers" or "each worker does one job".

## Planner

- Plan these parts in order: what the video is about in plain words ("This video shows how to make a video from a topic."), what the
  software is in one sentence, the big picture (its main parts and how they connect, one scene), how one job flows
  through it (one to three scenes, in the order the software does them), what it uses (models, files, machines, one
  scene), how to start it (the first command and what it prints, one scene), and a short closing summary that names
  the parts again.
- The intro meets the presenter and the viewer's problem; it never lists the scenes.
- A program is a process as much as a system: explain it from the top down. The big picture scene shows the whole
  process one job goes through, its main steps in order and nothing else ("request, plan, script, pictures, video").
  The scenes after it take one step each, in that order. A branch comes after the main path it leaves: another way to
  run the software (a command line and a skill mode), a refusal and its retry, an option. The first body scene's goal
  names this order ("The whole process at a glance; the next scenes take one step each.").
- Every name the software gives its own parts is a key term of the scene that first uses it.
- The agenda gets about 5 seconds a stop: the scriptwriter names each stop and adds a few words on what waits there.
- A part of the software the viewer never touches is left out, however much code it is.

## Scriptwriter

- The presenter speaks as one developer to another: short sentences, "you" for the viewer, the software's own names
  for its parts.
- Each scene opens with what the viewer sees ("Here is the folder a run leaves behind."), then says why it matters.
- A command is said in words and shown in full on screen; the narration never spells out flags or paths letter by
  letter.
- Say exactly what the software does without, never a wider claim: "you need no language model of your own", not
  "you need no model", when it still uses a voice or picture model.
- The agenda is the moment that keeps the viewer watching: every animation of it is `excited`, opens or joins with energy
  ("So, here is our trip!", "Next, the clever part:"), and gives each stop a few words of what the viewer gets there:
  "Next, the clever part: how your agent's answer is checked before it counts." Never a list read out as "first,
  then, then, at the end".
- Explain each part's name in the animation that first says it, by what it does, with one example ("a worker is one step
  of the program with one job, like the planner, who chooses the scenes").
- The big picture scene says the whole process in one go, its steps in order, and that the next scenes take them one
  by one; each later scene's first animation says which step it is.
- Moods: warm for the greeting, curious for the hook, excited for the agenda, calm for each step, happy for the
  closing.

## Fact critic

- Check every command, flag, file name, part and number against the facts the request gives; one the request does not
  give is a major fault.
- Check that each part is called by one name through the whole script.
- Check that each part's name is explained by what it does where it is first said; a name said with no explanation
  ("Here are the workers.") is an `unclear_step` and `major`.
- Check that the whole process is said before any one step's detail or any branch; a body that opens on a branch
  (two ways to run it) before the main path is a `missing_step` and `major`.
- Check that every agenda animation is `excited` and says a few words of what waits at its stop; a stop's name read out
  alone is `other` and `major`.

## Director and casting

- The look is `blueprint` unless the request names another.
- The big picture is a `flowchart` (direction `down` in the tall frame) or a `layer_stack`; a call between two parts
  (a program and a worker, a client and a server) is a `request_response`; a command and what it prints is a
  `terminal`; the files a run leaves are a `tree`; a choice between options is a `table` or a `compare`; a code
  fragment is `code`. A person is never needed: the presenter is the only person in the video.
- No icons: a box carries its label alone.
- Keep the top right of the title's row free in every scene: the presenter's small round face stands there.

## Scene designer

- Text in a box is at least 40 px tall in the tall frame; a terminal line at least 34 px; nothing runs off the frame
  or under the presenter's face at the top right.
- A box, a line or a file name appears on the animation that names it, never all at once before it is said.

## Voice

- The presenter speaks in the narrator's voice, calm and clear, at normal speed; a command is said a little slower.
- The agenda is spoken excited, so it draws attention. Only a voice that acts an animation's mood can say it so: Chatterbox
  (the standing voice; `excited` is its exaggeration 1.1) or Pocket. Kokoro and Piper say every mood the same, so a
  video made with them carries the agenda's excitement only in its words.

## Assembly

- Soft background music, low under the voice.
- No captions: the scene fills the screen, and its words are on the drawing itself.

## Tools

- The presenter's clips are made as for every tall video (FlashHead, on a model server of `providers.presenter.urls`).
- The templates this style uses are all in the web template catalogue: `flowchart`, `layer_stack`,
  `request_response`, `terminal`, `tree`, `table`, `compare`, `code`.

## Reviewers and final critic

- Check that every command and file name on screen is spelled as the request gives it, and readable at full size.
- Check that each scene shows one idea, and that what it shows is what the narration says at that moment.
- Check that the same part has the same name and the same colour in every scene.
