# Studio tool usability: plan

Created: 2026-12-10 07:35
Last updated: 2026-12-10 10:15

Fault numbers are those of `ASSESSMENT.md`. The order is: what blocks a new user first, shared faults before single
tools.

| # | Change | Tools | Fixes | Checked by | State |
|---|---|---|---|---|---|
| 1 | The three picture tools start with example pictures that exist. | brush_photo, face_tour, film_reel | B1, gate 2 | Pick each in the Studio: the picture shows. | done, `f1f21e4` |
| 2 | While you edit, the picture shows the moment where the thing you edit is on it. | all | A6, gate 8 | Matrix: click an item's box, the item is on the picture. | done: the cursor in a content box moves the picture to the last animation |
| 3 | The panel shows the boxes you need first; the rest sit behind "More settings". | all | A4, gate 6 | Count the boxes shown on opening, for all 72. | built; pie 34 to 14, geometry 116 to 60, gauge 28 to 19. Gate 6 (at most 5) is not met yet: lists of items and the action settings stay |
| 4 | Double-click a text on the picture and type there. | all | A1, gate 3 | Pie: double-click "Search", type, the label changes. | done on a desktop; tried on 11 tools |
| 5 | A picked item has buttons on the picture on a desktop too (the phone's Remove and Open), then copy, move earlier, move later, add. Delete key too. | all that mark their items | A3, gate 5 | Pie, flowchart, tree. | done on a desktop: move earlier, move later, add, remove, Done, Delete key; copy is left out |
| 6 | The picture shows what can be dragged (a grab hand over it) and where it can be dropped (the target lights up while you drag); function_plot's points are checked; the tools that mark no item mark them. | the 18 tools that drag, function_plot, then the rest | A2, gate 4, G1 | Point at and drag in each. | done for the 18 tools and function_plot: grab hand and drop outline; the tools that mark no item are left to the critic rounds |
| 7 | On a phone, editing keeps the picture in sight. | all | A7, gate 11 | 390 px with touch. | done: the Details tab keeps the picture on top |
| 8 | The picker shows one card per job, with the tools of that job as its styles; switching style keeps your words. | the 8 groups | gate 1 | Pick each card and each style. | done in the picker; switching tool still replaces the picture's content with the example |

## Decisions

- Merging is done in the picker first (change 8): the tools underneath stay, so saved projects keep opening. Removing a
  tool's own code is not part of this plan.
