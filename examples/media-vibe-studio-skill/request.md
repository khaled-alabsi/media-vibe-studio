# Video request

Write what you want under any heading below, in your own words, and leave the rest empty: an empty section changes
nothing, and the program decides that part as it always does. Each section goes only to the worker it is named for,
in the order they work, and what you write there comes before that worker's general rules. The hints between `<!--`
and `-->` are for you; no worker reads them.

Pictures you want in the video go in `resources/` beside this file, as PNG, JPG or SVG. Name one in the Director or
the Scene designer section as `resource:<file name>`, such as `resource:logo.png`.

Make the video, from the repository root:

    mvs run --request examples/media-vibe-studio-skill --output output/media-vibe-studio-skill.mp4

The program drafted every section below from the idea, without drawing anything: it planned the scenes, wrote the
words and chose each scene's template and the cast. Change what you want and leave the rest; a section you empty is
decided again by the program. The pictures in `resources/` are the library pictures the cast uses: replace a file with
your own picture under the same name, or name another one in the Director section.

## The video

<!-- What the video is about. Only the idea is needed; the length and the language here are used when the command line does not give them (the language is en, de or tr). -->

Idea: how the Media Vibe Studio skill makes a video: an agent such as Claude Code plays every worker of the d2v program, while d2v still speaks, draws, checks every answer and assembles the video; what it uses, and how to start it
Audience: developers who use an agent such as Claude Code and have not used the Media Vibe Studio skill
Length in seconds: 120
Language: en

## Planner

<!-- The scenes in the order you want them, each with what it must show or teach. Leave it empty and the planner chooses the scenes. -->

Title: How the Media Vibe Studio skill makes a video

The viewer takes away:
- Say in one sentence what the Media Vibe Studio skill is: the agent plays every worker of d2v
- Explain one round: d2v writes a request, the agent answers, d2v checks the answer
- Name what d2v still does itself: the voice, the drawing, the presenter, the checks and the assembly
- Start a first run with the setup wizard and one command
- Choose how a video looks: a playbook, one of its styles, and a type of that style

The scenes, in this order:
1. Introduction, "A video, written by your agent" (about 18 s): The viewer knows the video is about d2v's Media Vibe Studio skill and why they would want it.
   It asks: "Want a narrated video, but have no language model of your own?" The viewer's situation: You have a topic and an agent like Claude Code open beside you. It promises: Let's follow one video through the skill, from the first request to the file. It opens on: A developer at a desk with a laptop, a finished video playing on a second screen beside a code editor.
   New terms: d2v, Media Vibe Studio skill
2. Agenda, "Where we are going" (about 11 s): The viewer sees the four stops: two ways to run, one round, what d2v keeps, the first run.
   Its stops: Two ways to run d2v (scene 3); One round of work (scene 4, 5); What d2v still does (scene 6, 7); Your first run (scene 8)
3. "Two ways to run d2v" (about 14 s): The viewer sees that the same workers are played either by a model on a machine (the command line) or by the agent they already talk to (the skill), and why the skill needs no model of its own.
   New terms: worker, command line, skill mode
4. "One round: request, answer, check" (about 20 s): The viewer follows one round: d2v writes the request file naming the worker, the agent answers with one JSON object through mvs answer, d2v checks it, and a refused answer comes back with its findings to be written again.
   New terms: request file, mvs answer, check, finding
5. "Fresh eyes judge the work" (about 12 s): The viewer learns that the critics (fact critic, casting, picture critic, reviewer, final critic) are each played by a fresh subagent, adding to the round that the maker never judges its own work.
   New terms: subagent, critic
6. "What d2v still does itself" (about 12 s): The viewer sees the layers d2v keeps under the agent's answers: the voices, drawing every scene, the presenter's talking clips, every check, and joining the scenes into one MP4.
   New terms: voice model, picture model, presenter model
7. "Playbook, style, type" (about 14 s): The viewer sees the three levels that say how a video is made: a playbook is the general kind (teaching, news report), a style is one detailed way to make it with a part for every worker (a language lesson, a software explainer), and a type is the same style a little different (other characters, voices or music).
   New terms: playbook, style, type
8. "Your first run" (about 15 s): The viewer sees the two commands to start: the setup wizard that fetches the three models once, then mvs run with the harness profile, and the first request appearing.
   New terms: setup-skill-mode, --profile harness
9. Closing summary, "From topic to video" (about 10 s): The viewer sees the whole path again, the agent answering and d2v checking and making, and the finished tall video with its presenter from the intro.

## Scriptwriter

<!-- The tone, words to use or to avoid, and characters who speak besides the narrator (a name, a woman's or a man's voice). -->

The words of every scene, one numbered line per animation; after `screen:`, what the screen shows while it is said.

### Scene 1: A video, written by your agent

1. Want a narrated video, but no language model of your own? [said curious] (screen: a laptop with a code editor and a blank video player beside it)
2. Well, you have a topic, and an agent like Claude Code open beside you. [said warm] (screen: the title card appears over the laptop)
3. The program d2v makes videos, and its Media Vibe Studio skill lets your agent do the writing. (screen: the words d2v and Media Vibe Studio skill appear under the title)
4. Let's follow one video through the skill, from the first request to the file. (screen: the title stays, the laptop dims behind it)
5. By the end, you can start your own first run. [said happy] (screen: the title is lit)

### Scene 2: Where we are going

1. Here is the plan. First, the two ways to run d2v. (screen: the first stop of the route is lit)
2. Then, one round of work. (screen: the second stop is lit)
3. Then, what d2v still does itself. (screen: the third stop is lit)
4. And at the end, your first run. [said happy] (screen: the last stop is lit)

### Scene 3: Two ways to run d2v

1. Here are d2v's workers: the planner, the scriptwriter, the director and the rest. Each worker does one job. (screen: a box of workers appears in the middle)
2. On the command line, a model on a machine plays every worker. (screen: a model box appears on the left, an arrow to the workers)
3. In skill mode, your agent plays them instead. So you need no language model of your own! [said happy] (screen: an agent box appears on the right, an arrow to the workers)

### Scene 4: One round: request, answer, check

1. Now one round. d2v writes a request file, and its first line names the worker it needs. (screen: d2v appears, an arrow to the request file box)
2. Your agent reads it and answers with one JSON object, through main dot py answer. (screen: the agent box appears, then the answer box)
3. Then d2v checks the answer, exactly as it checks a model's. (screen: the check decision box appears after the answer)
4. Refused? It comes back with its findings, and the agent writes it again. [said serious] (screen: the no arrow goes back from the check to the agent)
5. Accepted, and d2v moves on to the next worker. [said happy] (screen: the yes arrow goes to the next worker box)

### Scene 5: Fresh eyes judge the work

1. Some workers judge the work: the fact critic, casting, the picture critic, the reviewer and the final critic. (screen: five critic boxes appear in a row)
2. Each critic is played by a fresh subagent. So the work is judged by eyes that did not make it. (screen: a subagent box joins each critic, the maker box crossed out)

### Scene 6: What d2v still does itself

1. Your agent only answers. Under it, d2v keeps the real making. (screen: the agent layer appears on top of the stack)
2. A voice model speaks, a picture model draws, and a presenter model makes the talking clips. (screen: the voice, picture and presenter layers appear)
3. Then d2v checks everything and joins the scenes into one MP4. (screen: the checks and assembly layers appear at the bottom)

### Scene 7: Playbook, style, type

1. And how should your video look? You choose it in three levels. (screen: an empty tree, its top box lit)
2. A playbook is the general kind, like teaching or a news report. (screen: the playbook boxes Teaching and News report appear at the top)
3. A style is one detailed way to make it, like a language lesson or a software explainer. (screen: the style boxes appear under Teaching and News report)
4. And a type is the same style, a little different: other characters, other voices, other music. [said happy] (screen: the type box Signature cast appears under Language lesson)

### Scene 8: Your first run

1. So, how do you start? First the setup wizard. It offers six setups, and fetches the models of the one you pick. (screen: the setup-skill-mode command is typed, its six setups print)
2. Then one command: main dot py run, with the harness profile and your topic. (screen: the run command with profile harness is typed)
3. And there it is... the first request, waiting for your agent. [said surprised] (screen: the line waiting for the planner prints)

### Scene 9: From topic to video

1. So: d2v asks, your agent answers, and d2v checks every answer. (screen: the request, answer and check boxes light in turn)
2. Then d2v speaks, draws, adds the presenter and joins it all into one tall video. Wonderful! [said happy] (screen: the finished video box with the presenter lights at the end)

## Director

<!-- The look (dark, whiteboard, chalkboard, blueprint or neon), the cast and how each part looks. A picture of yours is named resource:<file name>. -->

Look: blueprint
Music: tech-synth-ambient

The cast, the same in every scene:
- d2v: the d2v program that writes requests, checks answers and makes the video; colour primary, shape box; no picture, shown by its name
- Workers: d2v's workers: planner, scriptwriter, director and the rest; colour primary, shape box; no picture, shown by its name
- Model on a machine: a language model on a machine that plays every worker on the command line; colour muted, shape round; no picture, shown by its name
- Your agent: the agent the viewer talks to, such as Claude Code; colour secondary, shape round; no picture, shown by its name
- Fresh subagent: a new subagent that did not make the work it judges; colour success, shape round; no picture, shown by its name
- Fact critic: the worker that checks the script's facts; colour warning, shape box; no picture, shown by its name
- Casting: the worker that checks each picture is recognisable; colour warning, shape box; no picture, shown by its name
- Picture critic: the worker that judges what an image model will draw; colour warning, shape box; no picture, shown by its name
- Reviewer: the worker that looks at the stills of a scene; colour warning, shape box; no picture, shown by its name
- Final critic: the worker that watches the cuts of the finished video; colour warning, shape box; no picture, shown by its name

The template of each scene:
1. A video, written by your agent: title
2. Where we are going: agenda
3. Two ways to run d2v: diagram
4. One round: request, answer, check: flowchart
5. Fresh eyes judge the work: diagram
6. What d2v still does itself: layer_stack
7. Playbook, style, type: diagram
8. Your first run: terminal
9. From topic to video: flowchart

## Scene designer

<!-- Scene by scene, what each picture shows; a heading such as ### Scene 1 per scene helps. A picture of yours is named resource:<file name>, such as resource:logo.png. -->

What each scene shows, one numbered line per animation.

### Scene 1: A video, written by your agent (title)

1. the opening picture holds
2. the opening picture holds
3. the title and subtitle appear
4. the title stays
5. the title is lit

### Scene 2: Where we are going (agenda)

1. the metro line draws, stop 1 Two ways to run d2v is lit
2. stop 2 One round of work is lit
3. stop 3 What d2v still does is lit
4. stop 4 Your first run is lit

### Scene 3: Two ways to run d2v (diagram)

1. Workers appears in the middle, then is highlighted; on screen: Workers
2. Model on a machine appears, its arrow to Workers is drawn; on screen: Workers, Model on a machine
3. Your agent appears, its arrow to Workers is drawn and highlighted; on screen: Workers, Model on a machine, Your agent

### Scene 4: One round: request, answer, check (flowchart)

1. d2v step appears, arrow to Request file box naming the worker
2. Your agent step appears, then the mvs answer box with one JSON object
3. the Check decision appears after the answer and is lit
4. the no arrow with findings goes back from Check to Your agent
5. the yes arrow goes to Next worker, a dot travels along it

### Scene 5: Fresh eyes judge the work (diagram)

1. the five critic boxes appear one after another; on screen: Fact critic, Casting, Picture critic, Reviewer, Final critic
2. Fresh subagent joins the critics with arrows; Your agent, the maker, crossed out; on screen: Fact critic, Casting, Picture critic, Reviewer, Final critic, Fresh subagent, Your agent

### Scene 6: What d2v still does itself (layer_stack)

1. the Your agent layer appears on top of the d2v stack
2. the Voice model, Picture model and Presenter model layers appear in turn
3. the Checks and Assembly layers appear, an MP4 packet goes down the stack

### Scene 7: Playbook, style, type (diagram)

A tree drawn from top to bottom, filling the screen: Teaching and News report on top; Language lesson and Software
explainer under Teaching, News under News report; Signature cast under Language lesson.

1. the tree's frame appears; on screen: nothing yet but a label "Playbook" on the top row
2. Teaching and News report appear on the top row; on screen: Teaching, News report
3. Language lesson, Software explainer and News appear under their playbook, arrows down; on screen: Teaching, News report, Language lesson, Software explainer, News
4. Signature cast appears under Language lesson and is highlighted; on screen: all of the above and Signature cast

### Scene 8: Your first run (terminal)

1. mvs setup-skill-mode is typed, its six setups print
2. mvs run --profile harness --topic is typed
3. the line saying the planner waits for the agent prints and is marked

### Scene 9: From topic to video (flowchart)

1. d2v asks, Your agent answers and Check boxes appear and light in turn
2. Speak, draw, presenter and join steps appear, then Tall video lights at the end

## Notes

<!-- Anything else. Every worker above reads it. -->

The pictures in `resources/` come from the program's own library: Fluent Emoji by Microsoft, MIT.
