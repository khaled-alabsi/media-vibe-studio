# Template gallery

Pick a web template by what it is for, what its scenes can do, and how it looks in a tall frame and a wide one.

Each still shows the example of the template's contract, drawn without the presenter.

## `agenda`

For: the agenda scene right after the intro, and only there: the video's stops drawn as a route, never a list. Choose the `look` that fits the subject, and vary it from video to video: `game_map` (a trail with checkpoint flags), `metro` (a line with stations), `road_trip` (a road with signposts), `puzzle` (pieces that fit together), `climb` (camps up a mountain, the summit last), `board_game` (squares and a game piece). With only two stops there is no route: the page draws the two parts as two big numbered cards (stacked in a tall video, side by side in a wide one) whatever the look, and a tall video gets no route strip on top. The program writes `stops` from the planner's agenda and sets `step` for the short returns at the start of each later stop; give `look` and the events.

Actions: `show`, `light`.

![agenda tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/agenda-tall.jpg) ![agenda wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/agenda-wide.jpg)

## `app_screen`

For: an app as its user sees it: a browser window or a phone where a form is filled in, a button clicked, a chat or a notice shown.

Actions: `show`, `type`, `click`, `highlight`.

![app_screen tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/app_screen-tall.jpg) ![app_screen wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/app_screen-wide.jpg)

## `atom`

For: an atom in the shell model: the nucleus of protons and neutrons, electrons circling on shells, and how an atom gains or loses an electron to become an ion.

Actions: `show`, `highlight`, `add`, `remove`, `nucleus`.

![atom tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/atom-tall.jpg) ![atom wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/atom-wide.jpg)

## `bits`

For: binary numbers and bits: a byte as a row of 0 and 1 cells with their place values and the number they make, bits flipped or set, a left or right shift.

Actions: `show`, `flip`, `set`, `shift`, `highlight`.

![bits tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/bits-tall.jpg) ![bits wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/bits-wide.jpg)

## `chalkboard`

For: a teacher writing on a real school chalkboard, stroke by stroke at a hand's pace: the scene's title, words (each alone, in a chalk box or circle, its meaning written small beneath), arrows between them and a sentence or two with a line under it, every piece in a chalk colour; the board carries over from scene to scene with what earlier scenes wrote already on it, and a scene writes only what it teaches; for a lesson's words and sentences, a grammar rule, a vocabulary set or a small chain of ideas; a cell may hold a hand-written formula (a fraction, a power, a root, a small matrix, a sum, an integral, a limit, a Greek letter, a comparison sign) for a maths lesson; the board may be several screens wide (`parts`), the camera gliding from one part to the next; a figure with angles and lengths built like a ruler and compass drawing (a triangle, a circle, Pythagoras) is the `geometry` template's.

Actions: `write`, `arrow`, `erase`, `point`, `mark`, `go`.

![chalkboard tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/chalkboard-tall.jpg) ![chalkboard wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/chalkboard-wide.jpg)

## `chapter`

For: a card between the parts of a video: a small label ("Part 2"), the part's name in big type, an optional line under it.

Actions: `show`.

![chapter tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/chapter-tall.jpg) ![chapter wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/chapter-wide.jpg)

## `clock`

For: time passing: a clock whose hands run from one time to another (a day in seconds), or a countdown or stopwatch ring that empties or fills with the time in the middle (a timeout, a time to live, a deadline); labels pop up at moments.

Actions: `show`, `run`, `mark`, `highlight`.

![clock tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/clock-tall.jpg) ![clock wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/clock-wide.jpg)

## `conveyor`

For: items flowing through stations on a belt, piling up in front of the slowest one: a bottleneck, a queue, a pipeline.

Actions: `start`, `highlight`.

![conveyor tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/conveyor-tall.jpg) ![conveyor wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/conveyor-wide.jpg)

## `cycle`

For: stages that repeat in a ring (the water cycle, a release cycle, plan-do-check-act, a product's life cycle): each stage joined to the next by an arrow and the last back to the first, a token travelling round and lighting the stage it reaches.

Actions: `show`, `highlight`, `start`, `advance`, `spin`.

![cycle tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/cycle-tall.jpg) ![cycle wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/cycle-wide.jpg)

## `data_structure`

For: an array, a stack or a queue and the steps an algorithm takes on it: a sort's swaps, a binary search's pointers and the half it drops, push and pop, and a counter of the looks or steps taken.

Actions: `show`, `highlight`, `done`, `cross_out`, `compare`, `swap`, `set`, `point`, `count`, `push`, `pop`, `enqueue`, `dequeue`.

![data_structure tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/data_structure-tall.jpg) ![data_structure wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/data_structure-wide.jpg)

## `dialogue`

For: people talking: one or two flat figures with speech or thought bubbles, waving, pointing, nodding.

Actions: `enter`, `say`, `wave`, `point`, `nod`.

![dialogue tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/dialogue-tall.jpg) ![dialogue wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/dialogue-wide.jpg)

## `flowchart`

For: steps, yes/no decisions and loops of a process, laid out top to bottom or left to right; arrows can be coloured (green for yes, red for no), dashed (a path that may not happen) or plain lines with no head, and the look of the chart (the lit step, the travelling dot, the line width, the space between the boxes) is set under `look`.

Actions: `show`, `highlight`, `send`.

![flowchart tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/flowchart-tall.jpg) ![flowchart wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/flowchart-wide.jpg)

## `function_plot`

For: a maths or science graph of one to four curves written as formulas in x (a polynomial, sin, cos, tan, exp, ln, a rule in parts) drawn on axes with a grid, then worked on by the teacher: a point running along a curve with its coordinates, the tangent and its slope (also sliding along the curve, to show the slope pass 0 at a top), the area under a curve with its value, the roots, tops and bottoms, a zoom into a part. Choose it for any lesson where the curve IS a formula: slope and derivative, area and integral, solving f(x) = 0, trigonometry (x ticks in multiples of pi), a loss or cost function, a physics graph such as position against time. Choose `scatter` instead for measured points with a fitted line (data, not a formula), `chalkboard` for the working written beside the graph (the derivative's steps), `plot` only when `function_plot` cannot draw the curve, and `physics` for a body moving in a world. Settings in `look` and `text_size` suit the lesson: a larger text and thicker curves for a phone, a different colour for the tangent so it is not mistaken for a curve, `show_numbers` false and the grid off for a quiet picture of a curve's shape, a dashed second curve for the derivative or a prediction.

Actions: `draw`, `formula`, `trace`, `tangent`, `slide`, `area`, `roots`, `maxima`, `minima`, `zoom`, `reset_view`, `show_grid`, `hide_grid`, `clear`.

No still yet.

## `funnel`

For: a funnel (people dropping out from stage to stage: visitors, sign-ups, buyers; each band as wide as its number against the first (600 of 6,000 is a tenth as wide); dots pouring through, the ones leaving turning red and falling out beside it) or a pyramid (levels stacked with the broadest at the bottom: a test pyramid, a hierarchy of needs, a food pyramid).

Actions: `show`, `highlight`, `pour`.

![funnel tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/funnel-tall.jpg) ![funnel wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/funnel-wide.jpg)

## `gantt`

For: a schedule (Gantt chart): tasks as bars over days or weeks, arrows from a task to the ones that wait on it, the critical path lit, a today line, how much of a task is done.

Actions: `show`, `grow`, `highlight`, `today`, `progress`, `delay`.

![gantt tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/gantt-tall.jpg) ![gantt wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/gantt-wide.jpg)

## `gauge`

For: a level on a meter: a dial whose needle moves through coloured zones (load, speed, a score), or progress bars that fill; a dial can be a speedometer (half circle), write its scale, and read 4.7 of 10 with a decimal; bars can each have a colour and a scale of their own and show their share in percent.

Actions: `show`, `set`, `highlight`.

![gauge tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/gauge-tall.jpg) ![gauge wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/gauge-wide.jpg)

## `geometry`

For: a maths teacher's construction on a plane: named points, segments, rays, lines, circles, arcs, angles that read their own degrees, triangles and polygons, squares on the sides, equal-length ticks, parallel marks, a perpendicular, bisectors, a midpoint, and a value written beside a part ('5 cm', 'α = 50°'); each part is drawn as with a ruler or a compass, then labelled, measured, shaded, moved (a point slides and every part tied to it follows, its angles and lengths changing live) or cleared. Choose it for triangles, the angle sum, Pythagoras, the circle (radius, chord, inscribed angle), midpoints and bisectors: a figure with measures or a point that moves. Choose `chalkboard` instead for handwriting: formulas, matrices, a word table or a worked line of text; choose `function_plot` for the graph of a function on axes and `number_line` for numbers on a line.

Actions: `place`, `draw`, `label`, `measure`, `highlight`, `unhighlight`, `move`, `orbit`, `shade`, `equation`, `caption`, `clear`, `show_grid`, `hide_grid`.

![geometry tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/geometry-tall.jpg) ![geometry wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/geometry-wide.jpg)

## `git_history`

For: a git history: commits on one or more branches, a branch made before its first commit, a branch splitting off and being merged back, a fast-forward that only moves a branch's name, a merge stopped by a conflict and the commit that resolves it, where HEAD points, which commit holds a fix or a release.

Actions: `show`, `head`, `highlight`, `done`, `branch`, `fast_forward`, `conflict`.

![git_history tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/git_history-tall.jpg) ![git_history wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/git_history-wide.jpg)

## `globe`

For: the earth from space: the globe turns to a place, arcs fly between cities.

Actions: `turn`, `mark`, `arc`.

![globe tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/globe-tall.jpg) ![globe wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/globe-wide.jpg)

## `graph_walk`

For: walking a graph as breadth-first or depth-first search does: the node visited now, the nodes already visited, and the queue or stack of nodes waiting their turn beside the graph.

Actions: `show`, `visit`, `explore`, `frontier`, `done`.

![graph_walk tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/graph_walk-tall.jpg) ![graph_walk wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/graph_walk-wide.jpg)

## `hash_table`

For: how a hash table stores and finds keys: a hash function sends a key to a bucket (an arrow shows which), keys in one bucket form a chain (a collision), a lookup reads the chain to its key or to its end (a missing key), and a full table grows (a resize moves the keys); a scene that goes on from the last one starts with its keys already in place (`start_shown`); `hash_name` renames the function's box for a video in another language, and `look` sets the colours of a found and a missing key and the arrows and turns the bucket numbers, the chain links and the rule on or off.

Actions: `show`, `put`, `get`, `remove`, `highlight`, `resize`.

![hash_table tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/hash_table-tall.jpg) ![hash_table wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/hash_table-wide.jpg)

## `heat_map`

For: a grid coloured by value (a heat map): busy hours by weekday, errors by service and day, temperature by month and city; a row, a column or one cell framed; the colours (blue to red for a temperature), the ends of the scale (0 to 100) and the legend can be set.

Actions: `show`, `sweep`, `highlight`.

![heat_map tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/heat_map-tall.jpg) ![heat_map wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/heat_map-wide.jpg)

## `hosts`

For: the video's two hosts, Ada (the host: short, a black bun with a yellow pencil through it, a blue top) and Milo (the curious learner: tall, copper curls, big round glasses, a mustard T-shirt), talking to each other and to the viewer in a dark studio with glowing rings; each animation's speaker moves the mouth with the real voice, and a host can raise a hand and open a glowing hologram that shows the point: a rocket launching, a booster landing, refuelling in orbit, the planets lining up, a ship on its way to Mars, a landing on Mars, Earth or Mars turning. Choose it when the request asks for hosts, presenters or a dialogue that explains, and the script gives the animations to the characters `ada` and `milo`; never for a scene of numbers, a diagram or a process the hologram shows do not cover.

Actions: `show`, `hologram`, `hologram_move`, `hologram_off`.

![hosts tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/hosts-tall.jpg) ![hosts wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/hosts-wide.jpg)

## `isometric`

For: a system in 3D: laptops, phones, routers, servers, databases and clouds on tiles, joined by links, a packet travelling, a device under attack; a person is never drawn here, their device stands for them ("Your laptop").

Actions: `show`, `send`, `highlight`, `alert`, `recover`.

![isometric tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/isometric-tall.jpg) ![isometric wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/isometric-wide.jpg)

## `kinetic_text`

For: the narration's key phrase on its own, word by word, the important words large in the accent colour.

Actions: `say`.

![kinetic_text tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/kinetic_text-tall.jpg) ![kinetic_text wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/kinetic_text-wide.jpg)

## `layer_stack`

For: layers stacked on one another (the OSI or TCP/IP model, a software stack, the layers of the Earth) and a packet passing through them: going down it gains one header per layer, going up it loses them; two stacks joined by a wire show a sender and a receiver.

Actions: `show`, `highlight`, `down`, `up`, `send`.

![layer_stack tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/layer_stack-tall.jpg) ![layer_stack wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/layer_stack-wide.jpg)

## `linked_list`

For: a linked list and how it changes: walking it node by node, inserting or removing a node and re-linking its neighbours, a head or current pointer; `kind` draws a singly linked list (every node points on), a doubly linked list (every node also points back) or a circular list (the last node points to the first), `end_marker_text` changes the word after the last node for a video in another language, and `look` sets the size of the nodes, the width and dashes of the arrows and a colour for each pointer's name (give head and current different colours so two pointers on one node can be told apart).

Actions: `show`, `highlight`, `done`, `point`, `insert`, `remove`.

![linked_list tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/linked_list-tall.jpg) ![linked_list wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/linked_list-wide.jpg)

## `map`

For: places on a flat world map: pins with names, routes drawn between them, countries shaded.

Actions: `show`, `mark`, `route`, `shade`, `highlight`.

![map tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/map-tall.jpg) ![map wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/map-wide.jpg)

## `matrix`

For: a 2 x 2 matrix: two axes, four named quadrants (urgent and important, effort and value, risk and impact) and items placed by where they score on both axes; an item can move to another quadrant. Not a matrix of numbers: a matrix that bends the plane (linear algebra) is `transform_plane`.

Actions: `show`, `place`, `move`, `highlight`.

![matrix tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/matrix-tall.jpg) ![matrix wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/matrix-wide.jpg)

## `memory`

For: how a program uses memory: stack frames of function calls with their variables, objects on the heap, pointers from variables to objects, a call returning, an object freed; colour the object two pointers share (aliasing) or an object that is leaked, set the names above the two areas for a video in another language, and under `areas` hide the stack for a lesson on objects only, or the heap for a lesson on calls only.

Actions: `show`, `push`, `pop`, `point`, `free`, `highlight`.

![memory tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/memory-tall.jpg) ![memory wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/memory-wide.jpg)

## `mind_map`

For: one idea in the centre with the parts it is made of around it, and each part's own ideas beyond it.

Actions: `show`, `highlight`.

![mind_map tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/mind_map-tall.jpg) ![mind_map wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/mind_map-wide.jpg)

## `motion`

For: objects that move about the frame, on a plain background or on photos of real places: pictures, drawn SVG pieces or cut-out people standing in a place (they usually just appear there) or walking along the ground when the story has them go, things travelling from one place to another, flying along a curve, saying or thinking a short word in a bubble, growing or pulsing when they are named; a story told by things moving (a trader carries goods across a border). Choose it over a word-only scene whenever the narration names who or what goes where. A moving picture never passes over a text (another object's label, the title): bend its path around it with `via`, or the scene is refused Movement is never an animation event: hop, move, say, appear, pulse, shake and the rest are `moves` in `web_data`, and an animation's events are only `show` and `highlight`. A picture whose last move ends on a text covers that text until the scene ends: end it at another place. The scene's title stands at the top left (x 81 to about 1000, y 40 to 100) and the photo credits along the bottom (below y 1000): keep every picture and its name inside x 100 to 1820 and y 150 to 960..

Actions: `show`, `highlight`.

No still yet.

## `number_line`

For: a number line for a maths lesson: a line with ticks and numbers over a range (whole numbers, negative numbers, decimals, fractions) on which the teacher marks points, jumps from number to number with an arc and its size (adding and taking away, +4 then -3), shades an interval with open or closed ends (x > 2, -1 <= x < 4), splits a unit into equal parts and takes some of them (3 of 4 parts is 3/4), compares two numbers (which is bigger, -3 < 2) and zooms in between two numbers to show the decimals between them (2 and 3, then 2.4 and 2.5). Choose it for arithmetic with signs, ordering numbers, inequalities and their solution sets, fractions and decimals as places on a line, and the idea that there is always another number between two numbers. In a tall frame the line stands upright and fills the frame. Choose `chalkboard` instead for a written sum or equation, `unit_chart` for counts of things, `function_plot` for a graph of a formula, and `bits` for a binary number. Settings suit the lesson: `denominator` for a fractions lesson, `step` 0.1 for decimals, `label_every` 2 or `show_numbers` false when the voice names the numbers, a larger `text_size` and `dot_size` for a phone.

Actions: `show`, `mark`, `jump`, `shade`, `split`, `take`, `compare`, `zoom`, `clear`, `caption`.

No still yet.

## `physics`

For: real motion: balls and boxes that fall, roll down ramps, collide and swing, worked out by a physics engine. Positions are pixels on a 1920 x 1080 world whose floor is at y 960; in a tall video the world is drawn as one tall panel, sky above and the ground at the bottom, and the bodies and ramps stand on that ground at the size the world's width allows: keep them close together and let them start high above the floor to use the sky.

Actions: `release`, `push`, `highlight`.

![physics tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/physics-tall.jpg) ![physics wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/physics-wide.jpg)

## `pie`

For: how a whole splits into shares, as a pie or a donut with a figure in its centre; the hole, the first slice's angle, the gaps, the order and what each label says (percent, number, name) can be set.

Actions: `show`, `highlight`.

![pie tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/pie-tall.jpg) ![pie wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/pie-wide.jpg)

## `racing_bars`

For: a ranking that changes over time (racing bars): one bar per item, largest first; the periods (years) run by, bars grow and shrink and overtake one another, the period's name large in the corner; all periods share one bar scale, and a value that falls is seen falling, and values keep the decimals the data gives (at most two).

Actions: `show`, `play`, `highlight`.

![racing_bars tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/racing_bars-tall.jpg) ![racing_bars wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/racing_bars-wide.jpg)

## `request_response`

For: messages between two to five parties over time, like a sequence chart (a client, a server, a database): each message is a card that travels from its sender to its receiver, and its answer comes back; with no list of parties, one call to an API between a client and a server.

Actions: `send`, `reply`, `highlight`.

![request_response tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/request_response-tall.jpg) ![request_response wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/request_response-wide.jpg)

## `sankey`

For: amounts that split and join (a Sankey diagram): where a budget goes, where energy is lost, where users come from; each band as thick as its amount, bands filling column by column, one path traced through.

Actions: `show`, `flow`, `highlight`, `trace`.

![sankey tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/sankey-tall.jpg) ![sankey wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/sankey-wide.jpg)

## `scatter`

For: how one quantity goes with another (dots on two axes, a trend line), or how values spread (a bell curve).

Actions: `show`, `trend`, `curve`, `highlight`, `note`.

![scatter tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/scatter-tall.jpg) ![scatter wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/scatter-wide.jpg)

## `scene_3d`

For: people doing everyday things in a 3D place: a street with cars and a zebra crossing, a park, a beach; up to six people from a ready-made cast, each walking, running, jumping, waving, nodding, shaking their head, sitting or reaching out at its animation, with cars that drive past and a camera that frames whom each shot names. Choose it when the narration tells a small story of people in a place (someone crosses a road, two friends meet, a child runs to a parent); never for a system, a diagram, numbers or a process with no people, and never for a person speaking: no one here laughs, cries, dances or talks; a feeling or a conversation goes to `motion` or `dialogue`.

Actions: `show`, `highlight`.

![scene_3d tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/scene_3d-tall.jpg) ![scene_3d wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/scene_3d-wide.jpg)

## `state_machine`

For: the states something can be in (an order, a connection, a traffic light) and the events that move it from one to the next; mark the state the machine begins in with `kind` start (a traffic light begins in Red) and a state it ends in with `kind` end, give a state another shape, colour or dash a move that is rare, and set the look of the chart under `look`.

Actions: `show`, `enter`, `transition`.

![state_machine tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/state_machine-tall.jpg) ![state_machine wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/state_machine-wide.jpg)

## `terminal`

For: a terminal session: a command typed letter by letter, then what it prints.

Actions: `type`, `highlight`.

![terminal tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/terminal-tall.jpg) ![terminal wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/terminal-wide.jpg)

## `text_card`

For: a card of words: a quote, a definition, a myth stamped and corrected, or a quiz question with its answer revealed.

Actions: `show`, `author`, `meaning`, `example`, `stamp`, `fact`, `think`, `reveal`.

![text_card tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/text_card-tall.jpg) ![text_card wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/text_card-wide.jpg)

## `transform_plane`

For: a linear algebra lesson where a matrix moves the whole plane (2 x 2) or space (3 x 3) and the viewer must SEE it: the grid stretches, squeezes, slants, turns, flips or is pressed flat; the two basis arrows î and ĵ land on the columns of the matrix; shapes and arrows drawn on the grid (the letter F, a square, a circle, one arrow, a fan of arrows) move with it; the unit square's area after the move is the determinant; steps pile up (B·A) and an undo runs the last step backwards and shows the inverse; and eigenvectors show as the arrows that stay on their own line while all the others turn, each with its eigenvalue (×3, ×0.5, ×-3). Choose it for: what a matrix does to a picture, stretch, shear, rotation, reflection and projection as matrices, the determinant as an area or a volume (det 0 means flat), the product of two matrices as one step after another, the inverse as the way back, and eigenvectors and eigenvalues (also the idea behind the axes of PCA in machine learning). Choose `chalkboard` instead to WRITE the matrix and its working (the entries, the product row by row, the determinant formula, solving A v = λ v by hand): a lesson usually shows the move here and the working there. Choose `matrix` only for a 2 x 2 table of items placed in four named quadrants (urgent and important), never for a matrix of numbers. Choose `function_plot` for the graph of a formula and `geometry` for a figure with angles and lengths. Settings by lesson: a first look at a matrix needs only `matrix` actions; the eigenvector lesson takes a `fan` shape, a quiet grid (`grid_colour` muted, `show_faint_grid` false) and the actions eigen, eigenvalues and equation; the determinant lesson takes a `polygon` shape and the determinant action; a lesson on a flip takes the F shape; the 3D lesson sets `dimension` to 3d with a `cube`..

Actions: `show`, `hide`, `stretch`, `squeeze`, `shear`, `rotate`, `flip`, `project`, `matrix`, `undo`, `determinant`, `eigen`, `eigenvalues`, `equation`, `camera`.

No still yet.

## `tree`

For: anything with a root and branches: an org chart, a file tree, a page's structure, a decision tree; a node can carry a second small line (a role under a name, a size under a file), and the look of the nodes, the branches and the space between them is set under `look` (plain words with no box suit a file tree).

Actions: `show`, `highlight`, `walk`.

![tree tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/tree-tall.jpg) ![tree wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/tree-wide.jpg)

## `unit_chart`

For: a count made visible as a grid of small dots or squares, some coloured: "1 in 3 people" (a person is never drawn as an icon, which makes people dots too); or a room of a few places that hold things, shown by their pictures, where one thing grows into more places and pushes another out: "room for about four things, and one big worry takes three".

Actions: `show`, `fill`, `highlight`, `caption`, `put`, `grow`, `take_out`.

![unit_chart tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/unit_chart-tall.jpg) ![unit_chart wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/unit_chart-wide.jpg)

## `venn`

For: two or three overlapping sets (a Venn diagram) and the things in each part: in one set only, in two, in all three; an overlap lit to say what two things share.

Actions: `show`, `place`, `highlight`.

![venn tall](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/venn-tall.jpg) ![venn wide](https://khaled-alabsi.github.io/media-vibe-studio/sources/assets/templates/venn-wide.jpg)
