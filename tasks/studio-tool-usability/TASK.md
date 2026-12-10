# Studio tool usability

Created: 2026-12-10 07:09
Last updated: 2026-12-10 07:13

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
2. Start a helper agent as a critic of their usability. Give it the "Quality gate of a tool" section whole, and tell it
   to try both tools through the Playwright MCP server, to mark each gate line pass or fail with what it saw, and to
   name each bad sign.
3. Audit each finding: is it correct, is it fair, and does it fit the Studio's tools as a whole?
4. Apply the accepted findings. Write down why each rejected finding was rejected.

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
