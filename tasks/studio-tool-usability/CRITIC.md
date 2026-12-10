# Critic rounds

Created: 2026-12-10 11:15
Last updated: 2026-12-10 11:15

One helper per pair. Its brief is "Instructions for the critic" of `TASK.md` with the sections it names, then the
facts below. Findings are audited here: accepted (with the commit that applied it) or rejected (with the reason).

## Facts every helper gets

- The Studio runs at `http://127.0.0.1:8797/` (user `admin`, password `admin`). Make a project of your own; leave the
  others.
- Use the Playwright MCP tools. If the browser is held by another process, write your own Node script with
  `playwright` in `temp/studio-tool-usability/critic/<pair>/` and run it from the repository root.
- Change no file outside `temp/studio-tool-usability/critic/<pair>/`. Run no git command. Do not start, stop or
  restart the Studio. Put a time limit on every command. Write each finding as you find it.
- Already changed, so check them and do not propose them again: double-click types on the picture; a picked item has a
  bar on the picture and Delete removes it; a grab hand and a drop outline show what drags; unused settings sit behind
  "More settings"; on a phone the Details tab keeps the picture on top; the picker shows one card per job.

## Pairs

| # | Tools | State |
|---|---|---|
| 1 | pie, bar_panels | helper running (11:39) |
| 2 | flowchart, process_path | helper running (11:39) |
| 3 | tree, mind_map | helper running |
| 4 | versus, face_off | helper running |
| 5 | text_card, chapter | helper running |
| 6 | map, globe | pending |
| 7 | terminal, app_screen | pending |
| 8 | dialogue, retro_dialogue | pending |
| 9 | scatter, function_plot | pending |
| 10 | gantt, agenda | pending |
| 11 | data_structure, linked_list | pending |
| 12 | brush_photo, face_tour | pending |
| 13 | chalkboard, board_mock | pending |
| 14 | results_table, stat_blocks | pending |
| 15 | racing_bars, unit_chart | pending |
| 16 | funnel, sankey | pending |
| 17 | cycle, board_path | pending |
| 18 | geometry, number_line | pending |
| 19 | venn, breakdown | pending |
| 20 | duel_rows, lineup | pending |
| 21 | score_screen, hosts | pending |
| 22 | split_title, kinetic_text | pending |
| 23 | hash_table, memory | pending |
| 24 | state_machine, graph_walk | pending |
| 25 | request_response, git_history | pending |
| 26 | pc_build, hardware_stack | pending |
| 27 | laptop_xray, layer_stack | pending |
| 28 | arcade_machine, game_cabinet | pending |
| 29 | film_reel, motion | pending |
| 30 | svg_drawing, isometric | pending |
| 31 | scene_3d, pixel_fx | pending |
| 32 | screen_recording, conveyor | pending |
| 33 | matrix, transform_plane | pending |
| 34 | heat_map, bits | pending |
| 35 | physics, atom | pending |
| 36 | clock, gauge | pending |

## Findings

None yet.
