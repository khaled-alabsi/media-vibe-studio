# Studio usability pass (template)

Created: 2026-12-10 11:44
Last updated: 2026-12-10 11:44

**Parent:** `~/.agents/skills/AGENTS.md`

A task that is ready to run again: another pass that makes the Studio's tools easier to use. To run it, copy this folder
to `tasks/studio-usability-pass-<n>/` and work in the copy. Never write progress into the template. The first run was
`tasks/studio-tool-usability/`.

## Start here

1. Read this file whole, then the `ASSESSMENT.md`, `PLAN.md` and `HANDOFF.md` of the run before, if there is one.
2. Do the steps of "The work" in order. Each step is finished before the next one starts.

## Objective

Make the Studio's tools for building a video intuitive: merge the tools that overlap, split the ones that do too much,
ask for less in input boxes, and let the user change things with the mouse directly on the scene view, the way
PowerPoint, a mockup tool or a video editor does.

Reached when every tool is assessed, the plan made from the whole assessment is built, and every pair of tools has been
through a critic round whose accepted findings are applied and checked in the running Studio.

## The owner's words on how to work

- "the worker should write the assessment directly for each tool. And suggestion. Why? Because maybe the worker session
  is compacted and then the worker forgets what it wanted to write."
- "it should suggest splitting the tool into more tools, or merging it, or splitting and then merging; there are many
  possibilities for a split or merge, and the worker should also do suggestions during assessment."
- "in the planning the worker looks at the assessment, so the worker can see everything at once; then it can design a
  better solution for the implementation."
- "maybe you can do faster ... maybe test only after multiple changes."

## The work

Use the Playwright MCP server (or a script of your own with Playwright) for the assessment and the critic rounds: open
the running Studio, use each tool in it and judge what you see, never the code alone.

1. **Assessment.** For each tool, one at a time, follow "Assessing one tool" and write its entry in `ASSESSMENT.md`
   before you open the next tool. The entry holds the findings and your suggestions for that tool: what to change,
   what to merge it with, how to split it, or split and merge.
2. **Planning.** Read the whole `ASSESSMENT.md` at once. Design the solution across all tools: which tools to merge,
   which to split, which shared faults are fixed once for all, and in what order. Write it to `PLAN.md`.
3. **Implementation.** Build the plan. Run the targeted tests after each change and the whole browser suite once per
   batch of several changes.
4. **Critic loop.** Give two tools to a helper (several helpers may run at the same time), audit each finding (is it
   correct, is it fair, does it fit the Studio's tools as a whole), apply the accepted ones, and write why each rejected
   one was rejected. Repeat until no tool is left.

## Quality gate of a tool

Use the table "Quality gate of a tool", the signs of a bad tool and the patterns G1 to G15 and S1 to S12 of
`tasks/studio-tool-usability/TASK.md`, whole. Add every new pattern a run finds to that list in the same round.

## Assessing one tool

1. Write what you expect from its name and picture, before you open it.
2. Think of a scene of your own, with content different from the example.
3. Make it with a mouse on a desktop screen. Note each click that did nothing, each place you had to search and each
   point where you gave up.
4. Make a change a person would ask for afterwards: another item, another order, another colour, a longer text.
5. Repeat on a phone screen with touch.
6. Check every gate line and every pattern.
7. Write the entry while the tool is still open: what you tried to make and whether you got it, the clicks and boxes,
   what the mouse can change and what only the form can, each gate line, each finding (steps, what you saw, why it
   hurts, a screenshot, blocks or slows or annoys), and your suggestions, merge and split included.

## Todo

1. Assess every tool. Pending.
2. Plan from the whole assessment. Pending.
3. Implement the plan. Pending.
4. Run the critic loop. Pending.

## Quality gate

- The assessment has one entry for every tool, each with its suggestions.
- The plan was written after the whole assessment.
- Every change was checked in the running Studio with a mouse, and at the screen widths `studio/BRO-UI-DEV-MODE.md`
  names.
- Every critic finding is marked accepted or rejected, with a reason for each rejection.
