# Studio tool usability

Created: 2026-12-10 07:09
Last updated: 2026-12-10 07:15

**Parent:** `~/.agents/skills/AGENTS.md`

The tools you use in the Studio to build a new video are not intuitive. This task makes them easier to use.

## Objective

Make the Studio's tools for building a video intuitive: merge the tools that overlap, ask for less in input boxes, and
let the user change things with the mouse directly on the scene view, the way PowerPoint, a mockup tool or a video
editor does.

Reached when every tool is assessed, the plan is built, and every pair of tools has been through a critic round whose
accepted findings are applied and checked in the running Studio.

## Sub-objectives

1. Every tool is assessed. State: not started.
2. The enhancement plan is written. State: not started.
3. The plan is implemented. State: not started.
4. Every pair of tools has had its critic round. State: not started.

## The work

Do the assessment and the critic rounds with the Playwright MCP server: open the running Studio, use each tool in it
and judge what you see, never the code alone. The helper critic does the same.

### Quality gate of a tool

The yardstick for the assessment and for every critic round.

A good tool passes every line:

| # | Gate | Pass when |
|---|---|---|
| 1 | Clear purpose | Its name and picture tell you what it makes, and no other tool makes the same thing. |
| 2 | Quick first result | You turn its example into your own scene in under 2 minutes, without reading help. |
| 3 | Edit on the scene | You click a text on the scene view and type there. |
| 4 | Move with the mouse | You drag, resize and reorder things on the scene itself. |
| 5 | Add and remove in place | You add or delete an item from the scene view, next to where it appears. |
| 6 | Few input boxes | At most 5 show at first. The rest are behind "More". |
| 7 | No typing of codes | You pick colours, targets and positions. You never type an ID, a coordinate or JSON. |
| 8 | Instant feedback | Each change shows on the scene at once. |
| 9 | Safe to try | One Undo takes back each change. |
| 10 | Same as the other tools | Clicking, dragging, deleting and adding work the same way in every tool. |
| 11 | Works by touch | Everything above also works with a finger on a phone. |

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

1. List every tool the Studio offers for a scene.
2. For each tool, write down:
   - what it is for;
   - how many input boxes its form shows;
   - what you can change with the mouse on the scene view, and what only in the form;
   - which other tool overlaps it and could be merged with it;
   - pass or fail for each line of "Quality gate of a tool", with what you saw, and each bad sign it shows.
3. Search the web for how PowerPoint, mockup tools and video editors let a user edit directly on the canvas.
4. Write the enhancement plan: which tools to merge, which editing moves to the scene view, which input boxes go away.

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

None yet.

## Trace

No work unit has run yet.

## Todo

1. Assess every tool. Pending.
2. Write the enhancement plan. Pending.
3. Implement the plan. Pending.
4. Run the critic loop, two tools at a time. Pending.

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
