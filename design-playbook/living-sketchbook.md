# Living sketchbook

A sketchbook lies on a desk, and everything in it is drawn by hand while one watches. Two odd figures dance through the whole song on changing papers, a crowd
joins them, and in the choruses they stand up from the page.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Two Left Feet | long video and Short |

## Inspiration

- **Drawings on the edge of a school notebook:** loose lines, crossed out mistakes, hatching.
- **The song:** nu disco about somebody with two left feet who dances all the same. His stumble becomes the best move of all.
- **Films drawn by hand:** every line is drawn again several times a second by a slightly different hand, so it lives.
- **Pop-up books:** drawings that stand up as cut paper with an edge and a shadow.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own for pen strokes | draws lines, paper, desk and figures | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part: every figure is made of strokes set by hand.

## Steps

1. **Build a pen** whose stroke swells, thins, trembles and overshoots its end.
2. **Draw the two figures alone** on white paper in twelve poses. Go on only when they are funny and look drawn by a gifted hand.
3. **Draw the crowd,** each figure different, from the same strokes.
4. **Make the papers:** squared school paper, brown packing paper, black paper with neon pens, an old map, sheet music, a napkin. Each has grain, folds and shadows.
5. **Give each part of the song its paper and its two or three pen colours.**
6. **Lay the dance moves on the beat,** with a squash before and a stretch after each jump.
7. **Build the desk:** lamp, pencil, eraser crumbs, real shadows.
8. **Check** each dance move as a strip of stills, and that no figure is half hidden behind another thing.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | a dance step, and the lines jump |
| Low to high sounds | rows of pen strokes that grow and shrink as a skyline, a comb or grass |
| Bass line | a wavy line along the page's edge |
| Chorus | the drawings stand up from the page |
| Three loud parts | the pages race by as a flipbook, spilled ink becomes a neon city, the figures climb off the page into the room |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| A figure was half hidden behind another thing | every figure stays whole in every view, wide and tall |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/doodle.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/doodle-*.js` (pen, leads, paper, page, desk, events)

## Ideas for the next video in it

- Another tool than the pen: chalk on a wall, a finger on a steamed window, thread on cloth.
