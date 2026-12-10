# Studio tool usability

Created: 2026-12-10 07:09
Last updated: 2026-12-10 07:17

**Parent:** `~/.agents/skills/AGENTS.md`

The tools you use in the Studio to build a new video are not intuitive. This task makes them easier to use.

## Standing instructions

Non-stop mode, checked at every wake-up. In the owner's words: "you are in non stop mode. put cron job to make sure you
never die or sleep. you auto take the best decision, you dont wait for feedback, you unblock yourself if you're
blocked" and "if you really really hit a wall, write me on telegram, otherwise work autonomously. always commit and
push".

- The owner on speed: "maybe you can do faster ... maybe test only after multiple changes." Several helpers run at the
  same time, and the whole browser suite runs once per batch of several changes, not after each one.
- Every critic finding and suggestion (merge and split included) is written to a file the moment it is found, and the
  accepted ones of all rounds are planned together.
- A wake-up job runs every 20 minutes (job `e2031288`). It is deleted only when the Objective is reached.
- A decision is made on the best evidence and written under "Decisions".
- Telegram is used only for a block you cannot get past.

## Decisions

- Tools are tried in a Studio of my own: port 8797, projects in `temp/studio-tool-usability/projects/`, log in
  `temp/studio-tool-usability/server.log`. Your projects are not opened.
- Browser tests on this PC: 177 of 791 already failed before step 3 (old page parts and Windows). A change is judged by
  the tests that newly fail, so a regression inside an already failing test is not seen.

## Objective

Make the Studio's tools for building a video intuitive: merge the tools that overlap, ask for less in input boxes, and
let the user change things with the mouse directly on the scene view, the way PowerPoint, a mockup tool or a video
editor does.

Reached when every tool is assessed, the plan is built, and every pair of tools has been through a critic round whose
accepted findings are applied and checked in the running Studio.

## Sub-objectives

1. Every tool is assessed. State: done for all 72 tools; a scene of your own per tool and the phone check are left to
   the critic rounds.
2. The enhancement plan is written. State: done, 8 steps.
3. The plan is implemented. State: 4 of 8 steps pushed, step 5 in its test run.
4. Every pair of tools has had its critic round. State: not started, 0 of 36 pairs.

## The work

Do the assessment and the critic rounds with the Playwright MCP server: open the running Studio, use each tool in it
and judge what you see, never the code alone. The helper critic does the same.

### Quality gate of a tool

The yardstick for the assessment and for every critic round. The guide is the "Objective": tools that are intuitive,
none that overlap, little to fill into input boxes, and direct editing with the mouse on the scene view. When a line
here and the Objective disagree, the Objective wins.

Judge every line by doing the thing in the running Studio. Mark it **pass**, **fail** or **does not apply**, and write
what you did and saw. "Does not apply" needs its reason. A line that passes only after you read help or the form top to
bottom is a fail.

| # | Gate | How to check | Pass when |
|---|---|---|---|
| 1 | Clear purpose | Before opening it, write what you expect from its name and picture. | It does what you expected, and no other tool does the same job. |
| 2 | Quick first result | Turn its example into a scene of your own. Count clicks and typed boxes. | You finish without help, and every click and box was needed. |
| 3 | Edit on the scene | Click each text you see on the scene view. | You type right there. |
| 4 | Move with the mouse | Try to drag, resize and reorder each thing on the scene. | Whatever has a position, size or order follows the mouse. |
| 5 | Add and remove in place | Add one item and delete one. | You do both from the scene view, where the item appears. |
| 6 | Few input boxes | Count the boxes that show when the form opens. | At most 5. The rest are behind "More". |
| 7 | No typing of codes | Set a colour, a target and a position. | You pick each one. You never type an ID, a coordinate or JSON. |
| 8 | Instant feedback | Watch the scene during each change. | The change shows at once, where you can see it. |
| 9 | Safe to try | Press Undo after each kind of change. | One press takes back exactly that change. |
| 10 | Same as the other tools | Click, drag, delete and add as you did in the last tool. | Each works the same way. |
| 11 | Works by touch | Repeat lines 2 to 5 with a finger on a phone screen. | Each still passes. |
| 12 | Easy to find your way | Make a mistake on purpose, then try to fix it. | You see what is wrong, where it is and how to fix it. |

Gates 2, 3 and 12 weigh most: a tool that fails one of them blocks a new user.

A bad tool shows one or more of these signs:

1. You can't tell from its name when to use it, or two tools do the same job.
2. It opens as a long form, and you have to read it all before you change one thing.
3. You see a thing on the scene but have to find its input box in the side panel to change it.
4. You set a position, size or order by typing numbers.
5. You have to know an internal name, such as a target ID.
6. It lets you make a broken scene and only shows a red message afterwards.
7. It behaves differently from the other tools for the same action.

A tool that fails gate 1 is a candidate to merge. A tool that fails gates 3 to 5 needs editing on the scene view. A tool
that fails gates 6 or 7 needs a smaller form.

### What the critic must catch

Check every tool against these too, in the assessment and in each critic round. Report each hit with the steps you took
and what you saw.

General patterns:

| # | Pattern |
|---|---|
| G1 | You can't see what is clickable or draggable until you try it. |
| G2 | A common change takes more clicks than it needs. |
| G3 | The control sits far from the thing it changes, so you look back and forth. |
| G4 | You change tab, open a section or scroll to finish one change. |
| G5 | A new item starts with values you must fix before it makes sense. |
| G6 | A label is a code word, or needs a long help text to be understood. |
| G7 | Rare settings sit beside common ones with the same weight. |
| G8 | The same value can be set in two places. |
| G9 | One setting does nothing because of another, and the form does not say so. |
| G10 | The form lets you enter what the tool then refuses. |
| G11 | Selecting a thing does not show which input box belongs to it, or the other way round. |
| G12 | A change moves or resets something you did not touch. |
| G13 | The usual keys do nothing: Delete, Escape, arrows, copy and paste, Undo. |
| G14 | You can't select several things and change them together. |
| G15 | A control or part of the scene is cut off or out of reach on a small screen. |

Specific to the Studio's tools:

| # | Where | Pattern |
|---|---|---|
| S1 | Lists of items | Add, remove and reorder exist only as buttons in the form. |
| S2 | Charts | A number can't be changed by dragging its bar, slice or point. |
| S3 | Diagrams and trees | You connect two boxes by picking names from lists instead of dragging a line. |
| S4 | Maps, geometry, plots | You type coordinates for a thing you could place with a click. |
| S5 | Tables and grids | Cells are separate input boxes in the form, with no editing in the table and no pasting. |
| S6 | Animations | You can't see or set on the scene which thing appears in which animation. |
| S7 | Actions | You pick an action and its targets by name instead of clicking the thing on the scene. |
| S8 | "Look of ..." settings | A long group of colour and size boxes that most videos never change. |
| S9 | Typed targets and JSON | A normal change is only possible by typing a target or editing JSON. |
| S10 | Change tool | Switching to a similar tool throws away what you wrote. |
| S11 | Chalkboard compared with the rest | Direct editing that the chalkboard has is missing in another tool. |
| S12 | Tool picker | You can't tell two similar tools apart from their pictures and lines. |

These lists are not complete. A new pattern a critic finds is added here in the same round.

### Step 1: assess every tool and write the plan

You judge as a person making a new video who has not learned the Studio. Read the "Objective" first and judge every
tool against it: is it intuitive, should it be merged, does it ask too much in input boxes, and what could the mouse
do on the scene view instead? Find what stands between that person and the Objective, and don't just describe the
tools. The gate and the patterns above are the minimum; report everything else that gets in the way too.

**Before the first tool**

1. Search the web for how PowerPoint, mockup tools and video editors let a user edit on the canvas: selecting,
   dragging, resizing, typing in place, adding, deleting, grouping. Write the short list of habits a user brings with
   them.
2. List every tool the Studio offers for a scene, grouped by the job a user has ("show numbers", "show steps").

**For each tool, one at a time**

1. Write what you expect from its name and picture, before you open it.
2. Think of a scene of your own, with content different from the example, and write it in one sentence.
3. Make it with a mouse on a desktop screen. Note each click that did nothing, each place you had to search and each
   point where you gave up.
4. Make a change a person would ask for afterwards: another item, another order, another colour, a longer text.
5. Repeat on a phone screen with touch.
6. Check every gate line and every pattern.
7. Write the entry while the tool is still open:
   - what it is for and the scene you tried to make, and whether you got it;
   - clicks, typed boxes and input boxes shown at first;
   - what the mouse can change on the scene, and what only the form can;
   - each gate line: pass, fail or does not apply, with what you saw;
   - each finding: the steps, what you saw, why it hurts the user, a screenshot, and **blocks**, **slows** or
     **annoys**.

**After the last tool**

1. Compare the tools by job: which do the same one, and for each such group keep both, merge them or drop one, with
   the reason.
2. Compare the same actions across tools (select, type, drag, add, delete, undo) and write where they differ.
3. Name the faults that repeat in many tools. Each is fixed once for all of them, never tool by tool.

**Write the plan**

Order it: shared faults first, then merges, then single tools. Inside each part, what blocks comes before what slows.
Each item says the problem, the evidence, the change, the tools it affects, the gate lines it fixes and how you will
check it in the running Studio.

Write the entries in `ASSESSMENT.md` and the plan in `PLAN.md`, both beside this file. Screenshots go in
`temp/studio-tool-usability/`.

### Step 2: implement the plan

### Step 3: critic loop, two tools at a time

Repeat until no tool is left:

1. Take the next two tools.
2. Start a helper agent as a critic of their usability, with the instructions under "Instructions for the critic"
   below.
3. Audit each finding: is it correct, is it fair, and does it fit the Studio's tools as a whole?
4. Apply the accepted findings. Write down why each rejected finding was rejected.

### Instructions for the critic

Give the helper these, in this order:

1. The goal, which is the "Objective" section whole, and who it serves: a person making a new video who has not learned
   the Studio.
2. Its job: use both tools through the Playwright MCP server to make something of its own, and report everything that
   stands between that person and the goal.
3. The "Quality gate of a tool" and "What the critic must catch" sections whole, with this sentence: "These are only a
   start. Your main job is to find what is not listed here. A report that only marks these lines is not enough."
4. What to return: for each finding, the steps taken, what it saw, why it hurts the goal, and a proposed change. Then
   the pass or fail of each gate line.

## Anti-patterns

- Saying a thing does not work (dragging) without trying it on the scene.
- Comparing the failures of a browser suite that had not ended, then pushing on that result.
- Reading the code when asked only to improve instructions.

## Trace

- Assessment: sub-objectives 1 and 2.
- Plan steps 1 to 4: laptop x-ray no longer blanks the Studio, 3 picture tools show their example, the finished scene
  shows while you edit, unused settings are folded, text is typed on the picture.

## Todo

1. Assess every tool. Done: `ASSESSMENT.md`.
2. Write the enhancement plan. Done: `PLAN.md`.
3. Implement the plan. Done: all 8 steps pushed.
4. Run the critic loop, two tools at a time. Doing: 0 of 36 pairs audited, pairs 1 and 2 with their helpers (11:39).

## The owner's request, in their words

"the task is to enhance the ui tooling usage, enhancing in loops: critic, then fixing. the goal, the usability
enhancement, currently the tools to create a new video, are not intuitive, some can be merged, some have too much input
boxes and don't have mouse support (changes directly on the scene view component, like let say power point app or andy
mockup ui, or any video editor: search for details if you don't know). we do in first step all tools assessment and
creating enhancement plan, implement, loop: for each 2 tools run critic helper, audit critic if it is fair and correct
and fit to the overall tooling, and apply accepted"

"by the way, critic and tooling assessment should be done using playwright mcp server"

"the helper should understand the general goal, and get the critic instruction we define. those are only a start and not
only what the helper should catch. if we know what is wrong exactly we wouldn't need a critic agent for that"

## Resources and dependencies

- The Studio page's code: `studio/web/src/`.
- What each part of the Studio does today: `studio/FEATURES.md`. Update it in the same change as the feature.
- The tools' pages and contracts: `renderer_web/templates/`.
- The rules for any page change: `studio/BRO-UI-DEV-MODE.md`. Read it before the first change.
- Rules: `~/.agents/skills/_usecases/programming/web-ui.md`, `~/.agents/skills/_usecases/testing.md`.

## Quality gate

- The assessment has one entry for every tool the Studio offers.
- Every change was checked in the running Studio with a mouse, and at the screen widths `studio/BRO-UI-DEV-MODE.md`
  names.
- Every critic finding is marked accepted or rejected, with a reason for each rejection.
