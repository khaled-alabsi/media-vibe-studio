# Studio tool usability: assessment

Created: 2026-12-10 07:35
Last updated: 2026-12-10 07:35

## What was checked, and what was not

Each of the 72 tools was put into a scene of a Long video at 1440 x 900 with its own example. For each, the boxes and
choices in the Tool tab were counted, up to 6 texts on the picture were clicked, one text was dragged, and the picture
was looked at. The pie was also double-clicked and given the Delete key, and the phone view was opened at 390 px with
it.

**Not checked yet, per tool:** making a scene of your own, changing it afterwards, and the phone. These are done in the
critic round of each pair. A gate line not tried there stays "not checked", never "pass".

## Faults shared by all tools

| # | Fault | What was seen | Gate | Weight |
|---|---|---|---|---|
| A1 | You can't type on the picture. | A click or double-click on a text moves the cursor to a box in the right panel. | 3 | blocks |
| A2 | Few tools let you drag, and none says so. | Dragging a marked item changed the scene in 18 tools: pie, map, terminal, scatter, racing_bars, number_line, geometry, gantt, app_screen, and, when dropped on the right target, tree, mind_map, venn, dialogue, sankey, linked_list, hash_table, data_structure, cycle. In function_plot 30 drops changed nothing. The rest mark no item. Nothing on the picture shows what can be dragged or where to drop it. | 4, G1 | blocks |
| A3 | No add, delete or reorder on the picture on a desktop. | Delete does nothing on a picked slice. The code has a Remove button for a picked item, shown on a phone only (`App.jsx`, `fieldPick`). | 5 | blocks |
| A4 | Far too many boxes at once. | 7 to 116 boxes and choices, 33 in the middle tool; all 72 show more than 5, 39 show more than 30. | 6 | blocks |
| A5 | Many texts on the picture lead nowhere. | 91 of 323 clicked texts reached no box: axis numbers, column headings, some labels. | 3 | slows |
| A6 | What you edit may not be on the picture. | The picture stands inside the first animation, so things that appear later are missing: the matrix has empty quadrants, geometry shows 3 points and no triangle, git history shows 1 commit. | 8 | blocks |
| A7 | On a phone, changing one thing hides the picture. | A tap on the drawing switches to the Details tab, which covers the view and opens at the top. | 11 | slows |

The chalkboard is the one tool with its own editing on the picture (`studio/FEATURES.md`, "Chalkboard, editing on the
board"). It was not tried in this pass.

## Faults of single tools

| # | Tool | What was seen | Weight |
|---|---|---|---|
| B1 | `brush_photo`, `face_tour`, `film_reel` | The tool starts on a black picture: "`resource:...jpg` names no picture the owner gave for this video". | blocks |
| B2 | `laptop_xray` | Choosing it left the whole Studio blank, also after a reload. Fixed in commit `a1515ba`. | fixed |
| B3 | `kinetic_text` | None of the 6 words clicked reached a box. | slows |
| B4 | `duel_rows`, `request_response`, `unit_chart` | No clicked text reached a box (`duel_rows` was still building when it was shot: check again). | slows |

## Boxes shown per tool

Boxes and choices visible in the Tool tab with the example, then the clicked texts that reached a box.

| Tool | Boxes | Reached | Tool | Boxes | Reached |
|---|---|---|---|---|---|
| function_plot | 96 | 1/6 | geometry | 116 | 3/6 |
| number_line | 67 | 2/6 | transform_plane | 69 | 2/6 |
| bits | 20 | 4/6 | chalkboard | 25 | own editor |
| heat_map | 34 | 4/6 | scatter | 47 | 3/6 |
| unit_chart | 62 | 0/3 | funnel | 34 | 3/6 |
| gauge | 28 | 1/2 | pie | 34 | 6/6 |
| racing_bars | 29 | 5/5 | results_table | 31 | 6/6 |
| sankey | 37 | 6/6 | conveyor | 17 | 2/3 |
| cycle | 23 | 5/5 | flowchart | 58 | 6/6 |
| state_machine | 43 | 5/5 | app_screen | 29 | 5/5 |
| git_history | 56 | 6/6 | isometric | 19 | 2/2 |
| layer_stack | 28 | 6/6 | memory | 42 | 3/6 |
| request_response | 7 | 0/6 | screen_recording | 33 | 1/3 |
| terminal | 15 | 4/4 | data_structure | 41 | 6/6 |
| graph_walk | 39 | 4/6 | hash_table | 43 | 4/6 |
| linked_list | 26 | 4/6 | atom | 17 | 2/3 |
| physics | 66 | 1/1 | clock | 12 | 2/3 |
| gantt | 37 | 5/6 | globe | 22 | 2/2 |
| map | 22 | 2/2 | brush_photo | 30 | black |
| dialogue | 30 | 4/4 | face_tour | 33 | black |
| film_reel | 29 | black | hosts | 65 | no text |
| motion | 115 | 2/2 | scene_3d | 66 | 2/2 |
| svg_drawing | 20 | no text | arcade_machine | 55 | 6/6 |
| bar_panels | 38 | 6/6 | board_mock | 27 | 2/6 |
| board_path | 27 | 4/6 | breakdown | 28 | 6/6 |
| duel_rows | 30 | 0/6 | face_off | 24 | 3/6 |
| game_cabinet | 54 | 6/6 | hardware_stack | 70 | 6/6 |
| laptop_xray | 115 | 0/6 | lineup | 46 | 3/6 |
| matrix | 34 | 6/6 | mind_map | 24 | 6/6 |
| pc_build | 33 | 4/6 | pixel_fx | 46 | no text |
| process_path | 38 | 6/6 | retro_dialogue | 22 | 3/4 |
| score_screen | 27 | 6/6 | split_title | 9 | 3/3 |
| stat_blocks | 43 | 4/6 | tree | 37 | 5/5 |
| venn | 35 | 5/5 | versus | 38 | 3/6 |
| text_card | 18 | 2/4 | agenda | 19 | 3/3 |
| chapter | 11 | 3/3 | kinetic_text | 12 | 0/6 |

## Tools that do the same job (gate 1)

Judged from the picker's lines and the example pictures.

| Job | Tools | Decision |
|---|---|---|
| Compare contenders | versus, face_off, duel_rows, lineup, score_screen | One picker card "Compare", the five as its styles. |
| People talking | dialogue, retro_dialogue, hosts | One card "Conversation", three styles. |
| Title or section card | chapter, split_title | One card "Section title", two styles. |
| A root and its branches | tree, mind_map, breakdown | One card "Tree", three styles. |
| Steps along a line | process_path, board_path, cycle | One card "Steps", three styles. `flowchart` stays: it has decisions. |
| A computer's memory | pc_build, hardware_stack, laptop_xray | One card "Computer memory", three styles. |
| A game on a machine | arcade_machine, game_cabinet | One card "Game", two styles. |
| Places | map, globe | One card "Map", flat or round. |

`bar_panels` and `racing_bars` stay apart: one compares cases, the other shows a ranking changing over time.

## Habits a user brings from other editors

Click selects, double-click types in place, drag moves, handles resize, guides snap, Delete removes, and one Undo takes
back a whole drag. The web search found these only in smaller canvas editors' documentation, not in PowerPoint's or
Figma's own pages.
