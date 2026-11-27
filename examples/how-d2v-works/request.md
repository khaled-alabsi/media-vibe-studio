# Video request

Write what you want under any heading below, in your own words, and leave the rest empty: an empty section changes
nothing, and the program decides that part as it always does. Each section goes only to the worker it is named for,
in the order they work, and what you write there comes before that worker's general rules. The hints between `<!--`
and `-->` are for you; no worker reads them.

Make the video, from the repository root:

    mvs run --request examples/how-d2v-works --format shorts --output output/scenarios/round-13-how-d2v-works.mp4

## The video

Idea: how the program D2V turns a topic into a finished explainer video: the six phases it works through, who does each one, and the folder it leaves behind
Audience: people who will use D2V or build something like it, new to how it works
Length in seconds: 200
Language: en

## Planner

The parts to cover, in this order, each the part of the program it names. D2V is a program that makes a video from a
topic, with a local language model playing each worker and the program checking every result. The planner decides the
scenes: it may join small parts, and it adds the introduction, the agenda scene right after it and the closing summary.
1. What D2V is: you give it a topic and a length, it hands back a narrated video, with no hand editing.
2. The idea that holds it together: workers each do one job, and the program checks what each wrote by reading the
   files on disk, never by trusting the worker's word.
3. Phase 1, the outline: the planner turns the topic into scenes, each with a goal and a length.
4. Phase 2, the script: the scriptwriter writes each scene's words, and a fact critic reads them for false claims.
5. Phase 3, the voice: the words are spoken aloud and timed, so every animation has its length.
6. Phase 4, the direction: the director chooses a template for each scene and the cast, and a casting worker checks
   that every picture is one a viewer would recognise.
7. Phase 5, the scenes: a designer lays out each scene, the program draws it, and a reviewer looks at the pictures.
8. Phase 6, the assembly: the scenes are joined under the voice, with captions, into one MP4.
9. The output folder: one file or folder per phase, so a stopped run can be resumed and nothing is lost.
10. What a refused result does: the worker is told exactly what was wrong and writes it again.

## Scriptwriter

Facts to use, and no others: phase 3 is the program itself, with no language model: a speech engine reads each animation
aloud, and the program measures how long each animation lasts, so the scenes later fit the voice. Phase 4's director is a
worker too; a second worker, the casting worker, looks at each picture and says whether a viewer would recognise it.
Phase 5's designer is a worker; the program draws the scene, and a reviewer worker looks at stills of it. Phase 6 is
the program again: it joins the scenes under the voice with captions into one MP4. Nobody types or records anything.

Plain and friendly, like a developer showing a colleague around a tool they like. Short sentences. Say "worker" for
each model that does a job, and "check" for what the program does to its result. Name each phase by its number and its
job the first time it appears.

## Director

Blueprint look. Use a diagram for the six phases in a row, a folder tree for the output folder, and bullets only where
a list of three or fewer short items is all the scene holds.

## Scene designer

Keep every scene's picture simple and large: one idea per scene. Show the output folder as a tree of the real file
names: `00_input.json`, `01_outline.json`, `02_script.json`, `02_fact_check.json`, `03_timing.json`, `03_audio/`,
`04_direction.json`, `05_scenes/`, `06_assembly/`, and the finished `.mp4` beside the folder.

## Notes

Everything above is how D2V works today. Do not invent features: the six phases, the workers named, the checks on
disk and the resumable run folder are the whole story.
