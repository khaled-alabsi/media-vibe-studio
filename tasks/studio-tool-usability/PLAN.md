# Studio tool usability: plan

Created: 2026-12-10 07:35
Last updated: 2026-12-10 07:35

Fault numbers are those of `ASSESSMENT.md`. The order is: what blocks a new user first, shared faults before single
tools.

| # | Change | Tools | Fixes | Checked by | State |
|---|---|---|---|---|---|
| 1 | The three picture tools start with example pictures that exist. | brush_photo, face_tour, film_reel | B1, gate 2 | Pick each in the Studio: the picture shows. | pending |
| 2 | While you edit, the picture shows the moment where the thing you edit is on it. | all | A6, gate 8 | Matrix: click an item's box, the item is on the picture. | pending |
| 3 | The panel shows the boxes you need first; the rest sit behind "More settings". | all | A4, gate 6 | Count the boxes shown on opening, for all 72. | pending |
| 4 | Double-click a text on the picture and type there. | all | A1, gate 3 | Pie: double-click "Search", type, the label changes. | pending |
| 5 | A picked item has buttons on the picture: delete, copy, move earlier, move later, add. Delete key too. | all with lists | A3, gate 5 | Pie, flowchart, tree. | pending |
| 6 | Drag an item on the picture to reorder it, or to place it where the tool has positions. | all with lists | A2, gate 4 | Pie order, map pin, matrix item. | pending |
| 7 | On a phone, editing keeps the picture in sight. | all | A7, gate 11 | 390 px with touch. | pending |
| 8 | The picker shows one card per job, with the tools of that job as its styles; switching style keeps your words. | the 8 groups | gate 1 | Pick each card and each style. | pending |

## Decisions

- Merging is done in the picker first (change 8): the tools underneath stay, so saved projects keep opening. Removing a
  tool's own code is not part of this plan.
