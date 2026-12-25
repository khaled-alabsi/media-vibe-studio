# Tools by use case

Every tool a scene can be drawn with, grouped by what a video is about. Find your scene's topic, read that use case's
tools, and choose the one whose line fits the scene best.

- A tool stands in full under one use case, its home: its line, its actions and its link. Under another use case it
  stands with its role there only.
- A web template's actions are written after its line: they are all its events may use. A built-in template's extra
  actions are in its entry, and the common actions of every template are in the catalogue's opening part.
- `entry` links to the tool's full entry: the shape of its data, its ids, what each action does with its targets, and an
  example scene.

## Maths graphs and geometry

When a video needs it: The lesson is maths and shows something drawn: the graph of a function, its slope or the area under it, numbers placed on a line, a shape with its angles, a plane bent by a matrix. A written formula or a worked sum is the next use case, and a matrix of numbers is written there on the chalkboard.

- `function_plot`: One to four curves written as formulas in x, drawn on axes, then worked: a point running along a curve, the tangent and its slope, the area under it, roots, tops and bottoms, a zoom. Choose it over `plot` whenever the curve is a formula. Actions: draw, formula, trace, tangent, slide, area, roots, maxima, minima, zoom, reset_view, show_grid, hide_grid, clear. [entry](../contracts/web-template-catalogue.md#function_plot)
- `geometry`: A construction on a plane built like a ruler and compass drawing: named points, segments, circles, angles that read their degrees, triangles, a perpendicular, bisectors, lengths written beside parts, and a point that slides while its angles and lengths change. For triangles, the angle sum, Pythagoras, the circle, midpoints and bisectors; choose it over `custom` for any figure with measures. Actions: place, draw, label, measure, highlight, unhighlight, move, orbit, shade, equation, caption, clear, show_grid, hide_grid. [entry](../contracts/web-template-catalogue.md#geometry)
- `number_line`: A line of numbers (whole, decimal, fraction, negative) with marked points, jumps that add and take away, a shaded interval for an inequality, a unit split into equal parts, two numbers compared, a zoom between two numbers. Better than `chalkboard` when the viewer must see where numbers sit. Actions: show, mark, jump, shade, split, take, compare, zoom, clear, caption. [entry](../contracts/web-template-catalogue.md#number_line)
- `transform_plane`: A grid of the plane or of space that a matrix bends: the two basis arrows land on the matrix's columns, a shape and a fan of arrows stretch, shear, turn, flip or squash, the eigenvector arrows keep their line, the determinant shows as the area, and steps combine or undo. For linear algebra: what a matrix does, eigenvectors, determinant, composition, inverse; choose it over `chalkboard` when the viewer must see the plane move. Actions: show, hide, stretch, squeeze, shear, rotate, flip, project, matrix, undo, determinant, eigen, eigenvalues, equation, camera. [entry](../contracts/web-template-catalogue.md#transform_plane)
- `plot`: An older, plainer graph: one curve from an expression, points and tangents on it, a dot running along it. `function_plot` does all of it and more, so choose that first. [entry](../contracts/template-catalogue.md#plot)
- `chalkboard`: The working around a drawing: the curve's formula, the slope as a fraction, a label with an arrow, written by hand. It draws no graph.
- `scatter`: Measured points on two axes with a fitted line or a bell curve: for data, not for a formula.
- `custom`: Code for a figure or a movement no tool above draws; slow and often refused, so only when none of them fits.

## Maths equations and numbers

When a video needs it: The lesson works a formula, an equation or a calculation step by step, or teaches how numbers are written: algebra, fractions, matrices and vectors, sums and limits, binary. Choose by how much is written: one formula changing in place, or a lesson's whole working over several scenes.

- `chalkboard`: A teacher writing on a school board stroke by stroke: equations, fractions, powers, roots, sums, integrals and small matrices, with slow arrows from the numbers a step uses to the entry it makes and a mark on the part to look at; the board carries over from scene to scene. Choose it for any working of more than one step, and for a language lesson of several scenes. Actions: write, arrow, erase, point, mark, go. [entry](../contracts/web-template-catalogue.md#chalkboard)
- `equation`: One formula in up to five steps on one line; a step turns into the next and keeps the shared symbols, one step boxed. For a short derivation; choose `chalkboard` when steps pile up or need arrows or a matrix. [entry](../contracts/template-catalogue.md#equation)
- `bits`: A binary number as a row of 0 and 1 cells with their place values and the number they make; bits are flipped, set or shifted. Actions: show, flip, set, shift, highlight. [entry](../contracts/web-template-catalogue.md#bits)
- `number_line`: Arithmetic made visible: jumps for adding and taking away, a unit cut into fractions, which number is bigger, an inequality's interval.
- `text_card`: A definition, a rule or a theorem said once in words before it is worked.
- `kinetic_text`: A famous formula or one key sentence said big, word by word.

## Statistics and probability

When a video needs it: The lesson is about data and chance: how two quantities go together, how values spread, how likely something is, what a share of a group means. Plain figures (a ranking, a budget, a total) are in Numbers, shares and rankings.

- `scatter`: Dots on two axes with a trend line (how one quantity goes with another), grouped and named dots, or a bell curve (how values spread); a note rings one dot. The first choice for correlation, regression, outliers and a distribution. Actions: show, trend, curve, highlight, note. [entry](../contracts/web-template-catalogue.md#scatter)
- `unit_chart`: A count as a grid of dots or squares with some coloured: '1 in 3 people', a risk, a proportion. Better than `pie` when the viewer must count units, not read an angle. Actions: show, fill, highlight, caption, put, grow, take_out. [entry](../contracts/web-template-catalogue.md#unit_chart)
- `heat_map`: A grid of two categories coloured by value (counts by weekday and hour, errors by service and day); a row, a column or a cell framed. For a table of frequencies or a correlation grid. Actions: show, sweep, highlight. [entry](../contracts/web-template-catalogue.md#heat_map)
- `venn`: Two or three overlapping sets and what is in each part, an overlap lit: 'and' and 'or' in probability, what two groups share.
- `pie`: A whole split into slices with a figure in the centre: a probability or a share of one group.
- `bars`: A bar chart of two to six values: which is bigger, by how much.
- `table`: Facts in rows and columns: a small table of counts or results, a row flagged.
- `function_plot`: A distribution or any curve drawn from its formula, the area under it shaded.

## Machine learning and clustering

When a video needs it: The lesson shows how a model learns from data: points grouped into clusters, a line fitted to points, a decision tree, a loss that falls, a score on test data. No tool draws a network of neurons and weights: show its layers with `layer_stack` and its steps with `flowchart`.

- `scatter`: Clusters as named, coloured groups of dots, a fitted line for regression, a note on one point: the first choice for k-means, nearest neighbours and any model drawn on two features.
- `tree`: A decision tree: a question at each node, a branch for each answer, a walk that follows one sample down to its label.
- `function_plot`: A loss, a cost or an activation function drawn from its formula; the tangent and a point sliding along the curve show gradient descent.
- `heat_map`: A confusion matrix or a correlation grid: rows and columns coloured by count or strength.
- `transform_plane`: What a matrix does to space, the linear algebra under a model: a weight matrix stretching and turning the plane, the eigenvectors that keep their line (the idea behind PCA), the determinant as the area that squashes to nothing.
- `layer_stack`: A model as layers stacked on one another with data passing down through them; no neurons or weights are drawn.
- `flowchart`: The training pipeline or loop: collect, clean, train, test, with a yes or no decision such as 'good enough?' that goes back.
- `gauge`: An accuracy or an error as a dial or filling bars, with zones for poor, fair and good.
- `unit_chart`: Class imbalance: one fraud in a hundred as dots, the rare class coloured.
- `venn`: Precision and recall: what the model found against what was true, their overlap lit.

## Numbers, shares and rankings

When a video needs it: The video is about figures: how a whole splits, which is biggest, how a total changes over the years, where an amount goes, how many drop out at each step, a level against a limit.

- `pie`: How a whole splits into shares, as a pie or a donut with a figure in the centre. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#pie)
- `bars`: A bar chart of two to six values that makes one point: which is bigger and by how much. Better than `pie` when the values are not parts of one whole. [entry](../contracts/template-catalogue.md#bars)
- `racing_bars`: A ranking that changes over periods: one bar per item, bars grow, shrink and overtake one another while the years run by. For 'who was first when'. Actions: show, play, highlight. [entry](../contracts/web-template-catalogue.md#racing_bars)
- `funnel`: A funnel where people drop out from stage to stage (visitors, sign-ups, buyers), each band as wide as its number; or a pyramid of levels. For conversion and attrition. Actions: show, highlight, pour. [entry](../contracts/web-template-catalogue.md#funnel)
- `sankey`: Amounts that split and join: where a budget goes, where energy is lost, where users come from; each band as thick as its amount. Actions: show, flow, highlight, trace. [entry](../contracts/web-template-catalogue.md#sankey)
- `gauge`: One level on a dial with coloured zones, or progress bars that fill: a load, a speed, a score against a limit. Actions: show, set, highlight. [entry](../contracts/web-template-catalogue.md#gauge)
- `number`: One number in large type with what it counts, for a figure the narration makes a point of. [entry](../contracts/template-catalogue.md#number)
- `table`: Facts in rows and columns, up to five rows and four columns: prices, plans or results side by side. [entry](../contracts/template-catalogue.md#table)
- `results_table`: Results in rows and columns, up to eight rows and six columns: a ranking, a score card or the marks of each stage, the winner's row lit and a failing row flagged in red. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#results_table)
- `heat_map`: Values on a grid of two categories: a month by city, a weekday by hour.
- `unit_chart`: '1 in 3' as a grid of dots: a proportion made countable.

## Processes and flows

When a video needs it: The video explains how something happens step by step or how work moves: a business or technical process, a choice with yes and no, a cycle that repeats, the states something can be in, a queue or a pipeline.

- `flowchart`: Steps, yes or no decisions and loops laid out top to bottom or left to right, with a token that travels along an arrow. The first choice for a process or an algorithm's steps. Actions: show, highlight, send. [entry](../contracts/web-template-catalogue.md#flowchart)
- `process_path`: A business process as big cards along a path, with or without side paths (a rejection, a request sent back) hanging under their step; an arcade look for retro videos. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#process_path)
- `cycle`: Stages that repeat in a ring (the water cycle, plan-do-check-act, a product's life), each joined to the next, a token going round. Actions: show, highlight, start, advance, spin. [entry](../contracts/web-template-catalogue.md#cycle)
- `state_machine`: The states something can be in (an order, a connection, a traffic light) and the events that move it from one to the next. Actions: show, enter, transition. [entry](../contracts/web-template-catalogue.md#state_machine)
- `conveyor`: Items flowing through stations on a belt and piling up in front of the slowest one: a bottleneck, a queue, a pipeline. Actions: start, highlight. [entry](../contracts/web-template-catalogue.md#conveyor)
- `diagram`: Boxes joined by arrows with tokens travelling, value badges and speech bubbles; its boxes are cast members that come back in other scenes. Choose it over `flowchart` when the same parts return in several scenes. [entry](../contracts/template-catalogue.md#diagram)
- `sequence`: Two to five parties exchanging messages in time order, each message sent as a token, a lost one crossed out. For 'who asks whom'. [entry](../contracts/template-catalogue.md#sequence)
- `funnel`: Stages where some drop out, each band as wide as its number.
- `sankey`: How an amount splits and joins on its way.
- `gantt`: A project's tasks over time, with what waits on what.

## Software, networks and tools

When a video needs it: The video is about software or how it is used: a command typed in a terminal, an app's screen, a git history, an API call, the layers or devices of a network, a program's memory, a piece of code.

- `terminal`: A terminal session: a command typed letter by letter, then what it prints. Actions: type, highlight. [entry](../contracts/web-template-catalogue.md#terminal)
- `app_screen`: An app as its user sees it: a browser window or a phone where a form is filled in, a button clicked, a chat or a notice shown. Actions: show, type, click, highlight. [entry](../contracts/web-template-catalogue.md#app_screen)
- `screen_recording`: A real screen recording of an app (an .mp4 of a walk with the mouse) that plays and stops on the words, with a place circled like a laser pen, red for a fault or in the accent colour for a strength, and a zoom onto it. The one tool for a game's or an app's recording: it plays full screen, edge to edge, with no frame, cabinet or phone round it, and the scene ends zoomed out on the whole recording. Actions: play, pause, point, zoom, clear, title, text, next. [entry](../contracts/web-template-catalogue.md#screen_recording)
- `git_history`: Commits on branches, a branch split off and merged, a fast-forward, a conflict and its resolution, where HEAD points. Actions: show, head, highlight, done, branch, fast_forward, conflict. [entry](../contracts/web-template-catalogue.md#git_history)
- `request_response`: Messages between up to five parties over time, like a sequence chart (a browser, an API, a database): each message is a card that travels from its sender to its receiver and its answer comes back. With no list of parties, one API call between a client and a server. Actions: send, reply, highlight. [entry](../contracts/web-template-catalogue.md#request_response)
- `layer_stack`: Layers stacked on one another (OSI or TCP/IP, a software stack) and a packet passing through: one header gained per layer going down, lost going up; two stacks show a sender and a receiver. Actions: show, highlight, down, up, send. [entry](../contracts/web-template-catalogue.md#layer_stack)
- `isometric`: A system in 3D: laptops, phones, routers, servers, databases and clouds on tiles with links, a packet travelling, a device under attack. Actions: show, send, highlight, alert, recover. [entry](../contracts/web-template-catalogue.md#isometric)
- `memory`: How a program uses memory: stack frames with variables, objects on the heap, pointers, a call returning, an object freed. Actions: show, push, pop, point, free, highlight. [entry](../contracts/web-template-catalogue.md#memory)
- `code`: A short piece of code (up to 12 lines) shown line by line, the line being discussed lit and a piece of it boxed. [entry](../contracts/template-catalogue.md#code)
- `sequence`: A protocol as messages between up to five parties in time order.
- `state_machine`: The states of a connection or a session and the events between them.
- `flowchart`: A program's or a deployment's steps with their decisions.
- `bits`: A byte or a set of flags as a row of bits.

## Data structures and algorithms

When a video needs it: The video teaches how data is kept and how an algorithm works on it: arrays, stacks and queues, lists, hash tables, trees and graphs, sorting and searching.

- `data_structure`: An array, a stack or a queue and the steps an algorithm takes on it: a sort's swaps, a binary search's pointers and the half it drops, push and pop, a counter of the steps. Up to 20 cells. Actions: show, highlight, done, cross_out, compare, swap, set, point, count, push, pop, enqueue, dequeue. [entry](../contracts/web-template-catalogue.md#data_structure)
- `linked_list`: A linked list: walking it node by node, inserting or removing a node and re-linking its neighbours, a head or current pointer. Actions: show, highlight, done, point, insert, remove. [entry](../contracts/web-template-catalogue.md#linked_list)
- `hash_table`: How keys go to buckets: the hash, an arrow to the bucket, a chain when keys collide, a lookup, a missing key, a resize. Actions: show, put, get, remove, highlight, resize. [entry](../contracts/web-template-catalogue.md#hash_table)
- `graph_walk`: A graph walked breadth-first or depth-first: the node visited now, the visited ones, and the queue or stack of nodes waiting beside it. Actions: show, visit, explore, frontier, done. [entry](../contracts/web-template-catalogue.md#graph_walk)
- `log`: Rows of cells with writers on one side, readers on the other and pointers under cells: a queue, a buffer, a log appended to and read. For a few rows; `data_structure` for an algorithm's steps. [entry](../contracts/template-catalogue.md#log)
- `tree`: A binary or search tree, or a file tree, with a walk that visits the nodes.
- `memory`: Where the variables and objects of a program live: the stack and the heap.
- `bits`: A number as bits, flipped and shifted.
- `code`: The algorithm's code line by line beside its picture.
- `flowchart`: The algorithm's steps and decisions as a chart.

## Science and nature

When a video needs it: The video teaches a science idea: atoms, forces and motion, the cycles of nature, the earth, a measured value over time.

- `atom`: An atom in the shell model: the nucleus of protons and neutrons, electrons circling on shells, an atom gaining or losing an electron to become an ion. Actions: show, highlight, add, remove, nucleus. [entry](../contracts/web-template-catalogue.md#atom)
- `physics`: Real motion worked out by a physics engine: balls and boxes that fall, roll down ramps, collide and swing on strings. Better than `motion` when the motion must obey physics. Actions: release, push, highlight. [entry](../contracts/web-template-catalogue.md#physics)
- `cycle`: A process that repeats: the water cycle, the carbon cycle, a life cycle.
- `globe`: The earth from space turning to a place, arcs between places: climate, migration, time zones.
- `function_plot`: A physics graph drawn from its formula: position against time, a decay, a wave; the tangent as speed.
- `heat_map`: Measurements on a grid of two categories, such as temperature by month and city.
- `gauge`: A reading on a dial with zones: a pH, a speed, a temperature.
- `motion`: A story of things moving (a water drop's trip, a migration) on a scenery.
- `tree`: A classification of living things or materials as a tree.

## Time and plans

When a video needs it: The video is about when things happen: a schedule, a deadline, a history, versions over time, a day, a rhythm that repeats.

- `gantt`: Tasks as bars over days or weeks with arrows to the tasks that wait on them, the critical path lit, a today line, progress and delays. Actions: show, grow, highlight, today, progress, delay. [entry](../contracts/web-template-catalogue.md#gantt)
- `clock`: Time passing: a clock whose hands run from one time to another, or a countdown or stopwatch ring (a timeout, a time to live, a deadline). Actions: show, run, mark, highlight. [entry](../contracts/web-template-catalogue.md#clock)
- `timeline`: Two to six dated cards along a line: history, the steps of a week, versions. [entry](../contracts/template-catalogue.md#timeline)
- `cycle`: A rhythm that repeats: a week, a sprint, a season.
- `racing_bars`: A ranking that changes over the years.
- `git_history`: How a project changed over time: commits, branches, releases.

## Places and geography

When a video needs it: The video is about where things are: countries, cities, routes, the earth, a real place or object seen as a photo.

- `map`: Places on a flat world map: pins with names, routes between them, countries shaded, rivers. The first choice for 'where'. Actions: show, mark, route, shade, highlight. [entry](../contracts/web-template-catalogue.md#map)
- `globe`: The earth from space: the globe turns to a place, arcs fly between cities. For distances and routes across the world; `map` for regions. Actions: turn, mark, arc. [entry](../contracts/web-template-catalogue.md#globe)
- `place_dive`: Where one place is, in one fall from space: the earth turns to it and the country is named, the camera falls into the map round it, then into real pictures from space you give, widest first, each taking over at the same scale, and the place's name on a pill; its photo comes up last. Needs each picture's ground width in km. Choose it for the "where it is" part of a video about a place; `map` for a route, `globe` for places far apart. Actions: country, city, map, zoom, name, photo, rise. [entry](../contracts/web-template-catalogue.md#place_dive)
- `footage_mix`: Real footage of a place or a thing: clips and photos mixed on the narration, each filling the screen; an item takes the screen over a short crossfade, is cut in for a few seconds, jumps on in its clip or is stretched, and a photo is shown as if filmed, the camera moving through it. Choose it wherever the place itself is shown; `screen_recording` for an app or a game, `spotlight_photo` for one photo talked over. Actions: show, insert, cut, stretch, focus, text. [entry](../contracts/web-template-catalogue.md#footage_mix)
- `picture`: A real photo of a thing or place no diagram draws, found by the photo search, with up to three points beside it. [entry](../contracts/template-catalogue.md#picture)
- `motion`: Things and cut-out people moving on a photo of a real place.
- `scene_3d`: People doing everyday things in a 3D street, park or beach.
- `racing_bars`: Cities or countries ranked over the years.

## People and stories

When a video needs it: The video tells what people do or say: a small story, a conversation, a person's day, hosts explaining a topic to each other.

- `motion`: Pictures, drawn pieces and cut-out people standing on a place, walking, travelling, saying or thinking in a bubble: a story told by things moving. The first choice for who goes where. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#motion)
- `film_reel`: A life or a body of work told photo by photo as a strip of film running down the frame under a projector's light: each frame a whole photo with its year and a short caption, the strip rolling the next frame into the light at its word, and a theatre sign of bulbs for an honour. Choose it over motion for a biography whose photos should be seen whole and large, one moment of the life after another. Actions: roll, caption, quote, marquee, rename. [entry](../contracts/web-template-catalogue.md#film_reel)
- `face_tour`: One photo of several people (a cast on a stage, a team, a band, a family) toured face by face: at the word that names a person the camera zooms in on that face and pans to it, and once the camera rests there a small name card fades in beside the face and fades out before the next move, ending on the whole group with no card. The zoom stops where the photo would stop being sharp, so a small photo zooms little or not at all. Needs the request's own photo and the box of each face. Choose it for a group photo whose people the narration names, never for one person's portrait (`picture`). Actions: visit, overview. [entry](../contracts/web-template-catalogue.md#face_tour)
- `brush_photo`: One photo held while the voice keeps talking, a brush drawing on it at the words so the photo is never a dead still: it circles a face or a thing, underlines a name or a title in the photo, writes one small word beside a box (a year, a place, never a word the voice says), and can paint the photo in by broad strokes instead of a fade. At most 2 marks stand at once. Needs the request's own photo and the box of each thing the words point at. Choose it for a photo the narration talks over for more than about 6 seconds, never for a group toured face by face (`face_tour`) or many photos one after another (`film_reel`). The brush takes at most ten percent of a video's time, and two brush scenes never follow each other: the first choice for one photo is `spotlight_photo`. Actions: circle, underline, scribble_note, paint_in. [entry](../contracts/web-template-catalogue.md#brush_photo)
- `spotlight_photo`: One photo held with no brush: it fills the frame and comes up out of the dark as a projector's lamp warms, pushes in slowly, and at the words the camera glides to a part of it (a face, a medal, a sign) while a soft round light falls on that part and the rest dims; a short card with a year or a place slides in beside a part, never over a face. Needs the request's own photo and the box of each part the words name. The first choice for a person's portrait or any one photo the narration talks over, the opening of a biography included. Actions: light_up, focus, label, quote, wide. [entry](../contracts/web-template-catalogue.md#spotlight_photo)
- `clipping_photo`: A photo of the person and a yellowed newspaper clipping that drops onto it with the paper's name, the year and the words the press printed, when the voice quotes a newspaper or a magazine about the person. Actions: clip_in, clip_out. [entry](../contracts/web-template-catalogue.md#clipping_photo)
- `depth_photo`: One photo of a person that gains depth: the background blurs, darkens and drifts back while the person, cut out of the same photo, comes forward with a soft shadow, when the voice names who the person is. Actions: pop, settle. [entry](../contracts/web-template-catalogue.md#depth_photo)
- `sketch_strip`: A film strip of sketches of the person's best known roles runs up the frame and stops on one. For the opening run over a person's work. Actions: run. [entry](../contracts/web-template-catalogue.md#sketch_strip)
- `role_run`: Drawings of the person's best known roles, each filling the whole frame and pushed out upwards by the next, resting on the last one. For the opening run over a person's work in a light look, with no words. Actions: run. [entry](../contracts/web-template-catalogue.md#role_run)
- `comic_roles`: Drawings of the person's best known roles slam in as the panels of one comic page until it is full, then the last one opens to the whole frame. For the opening run over a person's work in the comic look, with no words. Tall video only. Actions: run. [entry](../contracts/web-template-catalogue.md#comic_roles)
- `comic_photo`: One to six photos printed like a comic: dots of ink grow until each photo is whole and fills the frame, and a yellow box slams in with a name or a place. For the opening on the person's face in the comic look. Tall video only. Actions: show, caption. [entry](../contracts/web-template-catalogue.md#comic_photo)
- `comic_page`: A life in time order as one page of a comic book: the camera goes from panel to panel, each event's photo is printed in growing dots with its year in a yellow box, and at the end the camera draws back to the whole page. For the life, or one part of it, in the comic look. Tall video only. Actions: show, caption, whole. [entry](../contracts/web-template-catalogue.md#comic_page)
- `comic_quote`: A person's own words in the comic look: their photo closes into a panel, a speech balloon opens above it with its tail at the mouth, and the words come in line by line. Tall video only. Actions: show. [entry](../contracts/web-template-catalogue.md#comic_quote)
- `comic_farewell`: The death of the video's own person in the comic look: the photo's print goes back into dots until bare paper is left, on which the name, a yellow bar and the years stand; up to two more photos are printed above them for what came after. Once in a video. Tall video only. Actions: remember, show. [entry](../contracts/web-template-catalogue.md#comic_farewell)
- `jewel_roles`: The person's best known roles as cut stones: each lands in a jewel case on dark velvet with the gold sign of one role in it, then the last one opens to the whole frame. For the opening run over a person's work in the jewel case look, with no words. Tall video only. Actions: run. [entry](../contracts/web-template-catalogue.md#jewel_roles)
- `jewel_photo`: One to six photos that come together out of a cut stone's facets until each is whole and fills the frame, and a light uncovers a name or a place in gold letters. For the opening on the person's face in the jewel case look. Tall video only. Actions: show, caption. [entry](../contracts/web-template-catalogue.md#jewel_photo)
- `jewel_necklace`: A life in time order as one gold necklace: the camera follows the chain from locket to locket, each event's photo opens in its locket with its year on a gold plate, and at the end the camera draws back to the whole necklace. Two to nine events. For the life, or one part of it, in the jewel case look. Tall video only. Actions: show, caption, whole. [entry](../contracts/web-template-catalogue.md#jewel_necklace)
- `jewel_quote`: A person's own words in the jewel case look: their photo stands in a large locket, the locket opens downward, and the words come in line by line, engraved on the gold plate of its lower half. Tall video only. Actions: show. [entry](../contracts/web-template-catalogue.md#jewel_quote)
- `jewel_farewell`: The death of the video's own person in the jewel case look: the photo's facets go dark from the bottom up while the face stays in the light, and the name and the years come in gold on the dark; up to two more photos come above them for what came after. Once in a video. Tall video only. Actions: remember, show. [entry](../contracts/web-template-catalogue.md#jewel_farewell)
- `popup_roles`: The person's best known roles as pages of a pop-up book: each page falls towards the viewer, paper scenery stands up on it, and one paper thing of the role flies, rolls over, loops or drives in; the last page stays. For the opening run over a person's work in the pop-up book look, with no words. Tall video only. Actions: run. [entry](../contracts/web-template-catalogue.md#popup_roles)
- `popup_photo`: One to six photos on one large card of a pop-up book: a paper tab is pulled and the card's slats turn over to the next photo, and a name or a place stands up on a paper ribbon. For the opening on the person's face in the pop-up book look, above all for a turn from one side of the person to the other. Tall video only. Actions: show, caption. [entry](../contracts/web-template-catalogue.md#popup_photo)
- `popup_life`: A life in time order as a pop-up book: at each event a page falls, paper scenery stands up (a street, a desert town, the sea, a stage), and the person stands in it as a paper figure or a photo card with the year on a sign; the last page holds every event. Two to nine events. For the life, or one part of it, in the pop-up book look. Tall video only. Actions: show, caption, whole. [entry](../contracts/web-template-catalogue.md#popup_life)
- `popup_quote`: A person's own words in the pop-up book look: their photo stands as a tall card, then a strip of paper folds open under it, one fold for each line of the words. Tall video only. Actions: show. [entry](../contracts/web-template-catalogue.md#popup_quote)
- `popup_farewell`: The death of the video's own person in the pop-up book look: they stand on an evening page between paper trees, the trees and hills fold away, and a sign with the name and the years stands up; up to two more photos stand up in their place for what came after. Once in a video. Tall video only. Actions: remember, show. [entry](../contracts/web-template-catalogue.md#popup_farewell)
- `train_roles`: The person's best known roles as real-looking things in the lit windows of a night train: a red carriage rolls past a wet platform, slows, and stands with the best known role in the middle. For the opening run over a person's work in the night train look, with no words. Tall video only. Actions: run. [entry](../contracts/web-template-catalogue.md#train_roles)
- `train_photo`: One to six photos through the window of a night train: a passing lamp's light crosses the wet glass and the photo fills the frame, and a name or a place runs in on an enamel station sign. For the opening on the person's face in the night train look. Tall video only. Actions: show, caption. [entry](../contracts/web-template-catalogue.md#train_photo)
- `train_life`: A life in time order as a journey by night train: each event is a station whose photo fills the window, its year and place on enamel signs, and between two stations a real-looking steam train rides through another country each time. Two to eight events. For the life, or one part of it, in the night train look. Tall video only. Actions: show, caption. [entry](../contracts/web-template-catalogue.md#train_life)
- `train_quote`: A person's own words in the night train look: their photo fills the window, a printed paper ticket slides up under the face, and the words come on it line by line. Tall video only. Actions: show. [entry](../contracts/web-template-catalogue.md#train_quote)
- `train_farewell`: The death of the video's own person in the night train look: the train rolls into a tunnel, the last photo loses its colours, the lamps go out one after the other, and the name and the years stand in the dark under the face; up to two more photos come above them for what came after. Once in a video. Tall video only. Actions: remember, show. [entry](../contracts/web-template-catalogue.md#train_farewell)
- `duel_poster`: Two fighters on a fight poster, each in a frame of its own picture's shape at opposite corners, a torn seam and VS between them. For the opening and the closing question of an imagined fight. Tall video only. Actions: show, clash. [entry](../contracts/web-template-catalogue.md#duel_poster)
- `duel_files`: One page for each fighter of an imagined fight from our world: the name, real photos kept in their own shape and short fact plates that slide in as they are said, and a page for the closest real test. Tall video only. Actions: open, photo, fact. [entry](../contracts/web-template-catalogue.md#duel_files)
- `duel_strip`: An imagined fight told turn by turn: one comic drawing for each turn in a lit frame, the camera gliding down between them, a shake and flash where a blow lands, and a bar of who is ahead. Tall video only. Actions: name, show, label, hit. [entry](../contracts/web-template-catalogue.md#duel_strip)
- `duel_verdict`: The decision of an imagined fight: the winner's drawing on a lit card with up to three reasons under it, then the card turns over to who wins under other rules. Tall video only. Actions: crown, reason, turn, result. [entry](../contracts/web-template-catalogue.md#duel_verdict)
- `set_take`: An actor's opening on a film set: the photo fills the frame in a camera viewfinder, the focus pulls sharp, and a clapperboard comes up under the chin on which a marker writes the role, the fact and the name at their words, then claps and drops away. Actions: focus, slate, write, clap. [entry](../contracts/web-template-catalogue.md#set_take)
- `transcript_quote`: A person's own words, opened on their photo: the photo fills the frame and pushes in, a card of paper in the photo's tone comes up under the chin with a large quotation mark in the accent colour, and the person's words are written on it large, each word coming in as it is spoken, with no subtitles over the scene. For a video that opens on a quotation, and its closing that brings the words back. Actions: mark. [entry](../contracts/web-template-catalogue.md#transcript_quote)
- `stage_bar`: A singer's opening: the portrait fills the frame, and under the chin a dark bar slides in across the whole width, with the singer on stage in a small window and the song and the name beside it, in the font and ornament of the singer's kind of music. For the first scene of a singer's or a band's story. Actions: bar, print. [entry](../contracts/web-template-catalogue.md#stage_bar)
- `tour_photos`: A singer's life in time order, one photo to an event: each photo fills the frame while the camera travels across it, a fast sideways move brings the next, and a backstage pass with the year and the place drops in on its strap and is pulled up again. For the life of a singer or a band; in any other video two photos at most, since each sideways move is the wind effect, allowed once in a video. Actions: stop. [entry](../contracts/web-template-catalogue.md#tour_photos)
- `record_crate`: A singer's songs or albums as plain records in a wooden crate: at the word that names a work its sleeve is pulled up with the name and the year, and a real record slides out of it; nothing plays. For a singer's best known works. Actions: pull. [entry](../contracts/web-template-catalogue.md#record_crate)
- `gold_disc_wall`: A singer's songs or albums as a wall of real gold record awards, any number of them: at the word that names a work the camera is close on its award, a light comes on over its gold disc and its brass plate is engraved with the name and the year; the camera moves down and sideways to the next, and zooms out to the whole wall at the end. For a singer's best known works; the first choice over `record_crate`. Actions: award. [entry](../contracts/web-template-catalogue.md#gold_disc_wall)
- `poster_print`: A singer's opening as a screen print in daylight colours: the portrait is printed one colour after the other until it stands in its own colours, the best-known song and the name in large poster letters under the chin. For the first scene in the concert-poster look. Tall video only. Actions: ink, print. [entry](../contracts/web-template-catalogue.md#poster_print)
- `poster_fold`: A part of a life in the concert-poster look: each photo folds open over the one before like the poster out of a record's sleeve, its place and year printed at their words. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#poster_fold)
- `poster_tear`: A part of a life in the concert-poster look: the photo on top is torn off along a ragged white edge and the next one is under it. For a change, a break or years that follow each other fast. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#poster_tear)
- `poster_column`: A part of a life in the concert-poster look: the photos are posters round an advertising column that turns to the next one. The calmest of the poster tools: for several people, a family, a loss. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#poster_column)
- `poster_wall`: A singer's best-known songs in the concert-poster look: each song a coloured poster with a photo, pasted on a light wall at its words, its title and year printed on it; at the end the camera draws back to all of them. Shows no record award. Tall video only. Actions: paste, title, foot, whole. [entry](../contracts/web-template-catalogue.md#poster_wall)
- `poster_quote`: A person's own words in the concert-poster look: the photo fills the frame, the camera draws back until it is the top of a poster, and the words are printed on the coloured paper under it line by line. Tall video only. Actions: open, print. [entry](../contracts/web-template-catalogue.md#poster_quote)
- `thread_quote`: A person's own words in the red-thread look: the photo is printed on linen and runs out into bare cloth under the chin, where a needle stitches the words large, each while it is spoken; the line under one word can tear and the line under another hold. For a video that opens on a quotation, and its closing that brings the words back. Tall video only. Actions: sew. [entry](../contracts/web-template-catalogue.md#thread_quote)
- `thread_cloth`: A part of a story in the red-thread look: photos printed on linen and sewn together, the camera going over the seams, and one thread that shows what each sentence tells: it writes a name, stitches a year, draws a person, a heart or a star, ties two loose ends to a bow, follows an outline, or is pulled tight and tears. Tall video only. Actions: show, sew, tear, shake, fill. [entry](../contracts/web-template-catalogue.md#thread_cloth)
- `book_quote`: A person's own words in the book look: a real old book lies open on a wooden table in the light of a window, the person's photo laid into its page, and a pencil underlines the words in book type while they are spoken, up to three of them in red. For a video that opens on a quotation, and its closing that brings the words back. Tall video only. Actions: mark. [entry](../contracts/web-template-catalogue.md#book_quote)
- `book_pages`: A part of a story in the book look: each page of the old book holds a photo or two and the sentence the voice reads, the pages turn at the words as real paper does, and one can be torn in two for a parting or a loss. Nothing is underlined. Tall video only. Actions: turn, tear. [entry](../contracts/web-template-catalogue.md#book_pages)
- `sound_bars`: A singer's opening in the sound-picture look: the portrait stands in eighteen columns whose outer ones move a little with the voice, the next portrait is uncovered column by column, and the song and the name jump up letter by letter under the chin. For the first scene in that look. Tall video only. Actions: show, song, name. [entry](../contracts/web-template-catalogue.md#sound_bars)
- `sound_rings`: A part of a life in the sound-picture look: each photo spreads out in rings from the face it shows, like a sound in water, its place and year curved on a ring. The calmest of the sound tools: for a beginning, a family, a loss. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#sound_rings)
- `sound_string`: A part of a life in the sound-picture look: a plucked string in three colours runs across the frame and the next photo stands behind it. For a band that comes together, a break, or years that follow each other fast. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#sound_string)
- `sound_wave`: A singer's best-known songs in the sound-picture look: each song's photo opens in round columns in the shape of a sound wave on a clear coloured page, its title and year jump up under it, and the next song slides in. Shows no record award. Tall video only. Actions: show, title, foot. [entry](../contracts/web-template-catalogue.md#sound_wave)
- `sound_quote`: A person's own words in the sound-picture look: the photo fills the frame, its lower edge is drawn up in round columns like a sound wave, and the words come line by line on the clear page under it. Tall video only. Actions: open, print. [entry](../contracts/web-template-catalogue.md#sound_quote)
- `sea_shore`: A singer's opening in the sea look: the portrait stands large in the sand of a beach, one wave runs back from the sand under it, and the song and the name are pressed into the wet sand it leaves. For the first scene in that look. Tall video only. Actions: show, song, name. [entry](../contracts/web-template-catalogue.md#sea_shore)
- `sea_steps`: A part of a life in the sea look, as a walk: photographs lie one behind the other on a beach, and bare footprints lead beside them from one to the next, with a place and a year pressed into the sand. For years that follow each other or a journey. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#sea_steps)
- `sea_dawn`: A part of a life in the sea look that goes from night to day: a photo stands in blue night light and turns to its own daylight at the words that bring the relief. For work or danger at night that ends well. Tall video only. Actions: show, dawn, place, year. [entry](../contracts/web-template-catalogue.md#sea_dawn)
- `sea_prints`: Several photos of one part of a life in the sea look: large prints lie side by side on dry sand and the camera goes on from one to the next, with a title and a line pressed into the sand under it. For works, friends or a family. Tall video only. Actions: show, title, foot. [entry](../contracts/web-template-catalogue.md#sea_prints)
- `sea_sand`: A person's own words in the sea look: sand comes up over the lower part of the photo and the words are pressed into it while they are spoken. Tall video only. Actions: open, print. [entry](../contracts/web-template-catalogue.md#sea_sand)
- `sea_farewell`: The death of the video's own person in the sea look: the photograph on the beach loses its colours, the name and the years are pressed into the sand under it, and one wave takes them along and leaves dark wet sand. Once in a video. Tall video only. Actions: remember, wave. [entry](../contracts/web-template-catalogue.md#sea_farewell)
- `march_rise`: The opening of a video about somebody who stood up for others, in the march look: the portrait is a printed sign held up before a brick wall, and the song and the name are signs raised under it. For the first scene in that look. Tall video only. Actions: show, song, name. [entry](../contracts/web-template-catalogue.md#march_rise)
- `march_walk`: A part of a life in the march look: photo after photo is a sign on a wooden lath, carried past a brick wall in low sun, its place and year on smaller signs raised under it. Tall video only. Actions: show, place, year. [entry](../contracts/web-template-catalogue.md#march_walk)
- `march_quote`: A person's own words in the march look: the photo is one large sign, and each part of the words is a sign of its own, raised as the voice speaks it. Tall video only. Actions: open, print. [entry](../contracts/web-template-catalogue.md#march_quote)
- `march_farewell`: The death of the video's own person in the march look: their sign is set down against a low wall and turns grey with the name and the years, then other people raise their signs behind it. Once in a video. Tall video only. Actions: remember, join, sign. [entry](../contracts/web-template-catalogue.md#march_farewell)
- `year_ruler`: A life in time order: a low band at the top holds the year and a ruler of years under a needle, each event's photo fills the frame below and pushes the one before out, and the band takes the colour of the photo. For the whole life in one scene. Actions: show, caption, focus. [entry](../contracts/web-template-catalogue.md#year_ruler)
- `memorial_fade`: The death of the video's own person in a light look: the photo fills the frame, loses its colour while the camera draws back, its lower part pales into paper of the photo's tone, and the name, the years and the place rise there. Once in a video. Actions: remember. [entry](../contracts/web-template-catalogue.md#memorial_fade)
- `memorial_photo`: The death of the video's own person: at the words of the death the colour photo drains to black and white and draws back into a framed portrait, and under it the name, the years and the place rise in, as on a memorial page. Once in a video, never for a living person's date or place. Actions: remember. [entry](../contracts/web-template-catalogue.md#memorial_photo)
- `video_shelf`: A person's roles as old boxes on a video shop's shelf at night: the camera slides along the shelves, and at the words that name a role its box tips forward with its title and year. For the closing scene that asks which role to watch. Actions: tip. [entry](../contracts/web-template-catalogue.md#video_shelf)
- `lobby_wall`: A cinema lobby's red velvet wall of gold frames, one role in each with a brass sign of its role, year and number: a picture light comes on over each at its words, then all light up. For the closing question of a biography. Actions: light, wide. [entry](../contracts/web-template-catalogue.md#lobby_wall)
- `film_cans`: An archive shelf of round film cans with paper labels: one by one a can comes forward, its lid lifts and the photo of that role rises out of it. For the roles or films of an actor's or a director's life. Actions: open, close. [entry](../contracts/web-template-catalogue.md#film_cans)
- `film_archive`: A person's works as closed film cans on an archive shelf, each label the work's name and year, the person's photo standing among them: the camera comes in from afar and runs along the shelf, and only a can with a real photo of that work opens to show it. Actions: visit, wide. [entry](../contracts/web-template-catalogue.md#film_archive)
- `scene_3d`: Up to six 3D people doing everyday things (walking, running, jumping, waving, sitting) in a street, a park or a beach, with cars passing. Never for a feeling or a conversation. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#scene_3d)
- `dialogue`: One or two flat figures talking in speech or thought bubbles, waving, pointing, nodding: a conversation example. Actions: enter, say, wave, point, nod. [entry](../contracts/web-template-catalogue.md#dialogue)
- `hosts`: Two hosts, Ada and Milo, talking to each other and to the viewer in a studio, a hologram showing the point. Only when the request asks for hosts. Actions: show, hologram, hologram_move, hologram_off. [entry](../contracts/web-template-catalogue.md#hosts)
- `svg_drawing`: One simple picture (a cartoon animal, a sticker, an icon) redrawn as a sharp drawing that draws itself part by part, then a named part moves: the tail wiggles, the eye pulses. Never a photo or a busy scene. Actions: build, move, hide. [entry](../contracts/web-template-catalogue.md#svg_drawing)
- `text_card`: A quote with its author, or a myth stamped and corrected.
- `picture`: A real photo of a person's place or thing.

## Ideas, comparisons and hierarchies

When a video needs it: The video explains a concept by how its parts relate: what belongs to what, what is the same or different, what sits on top of what, how two options compare.

- `mind_map`: One idea in the centre with its parts around it and each part's own ideas beyond. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#mind_map)
- `hardware_stack`: A machine's memory drawn as a stack of chips, a cell per few gigabytes: the model, its context and what the system already holds, each at its measured size in each memory (graphics card, main memory, disk as a bar), with a colour key; or one file filling the cells in turn; an arcade look. Actions: show, fill, highlight, callout. [entry](../contracts/web-template-catalogue.md#hardware_stack)
- `pc_build`: An open PC drawn as real parts filling the frame: the model as a cartridge whose blocks fly into graphics cards with spinning fans and into memory sticks, each part at its measured size, with tags naming the setting changed on each part. Actions: show, label, fill, highlight, mark, setup. [entry](../contracts/web-template-catalogue.md#pc_build)
- `laptop_xray`: An open laptop whose keys turn see-through: the model's file arrives from outside, is seen to be too big for the graphics card and splits into pieces that fly into the card and into main memory at their measured sizes; a card can overfill and spill into main memory while the speed drops; the laptop's own screen shows typed lines, a big speed number or a result stamp, and a dial on its side turns a setting. Light look, wide and tall. Actions: show, label, fill, spill, screen, stamp, dial, highlight. [entry](../contracts/web-template-catalogue.md#laptop_xray)
- `retro_dialogue`: Two people talking as in a retro game: framed portraits (hacker, android or person), the speaker steps out of the frame with a moving mouth, the words typed in a box; an arcade look. Actions: enter, say, badge, clear, light. [entry](../contracts/web-template-catalogue.md#retro_dialogue)
- `score_screen`: A final-score screen, as an arcade score board or a pixel role-playing game's menu (framed blue windows, status bars, a pointing hand): two to four contenders (three at most in a tall video), rows of values with small bars and a BEST tag on the better one, and a banner typed under them; for the closing summary of a comparison. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#score_screen)
- `bar_panels`: Side-by-side bar panels, one per measure (such as reading and writing speed), a bar per case growing to its number; an arcade look for retro videos. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#bar_panels)
- `pixel_fx`: Retro pixel-art effects for a beat in the narration: a 3-2-1-GO countdown, LEVEL UP, a combo counter, an achievement toast, coins, confetti and the CRT-off and glitch-wipe cuts; adds emphasis, explains nothing; an arcade and cyberpunk look. Actions: play. [entry](../contracts/web-template-catalogue.md#pixel_fx)
- `board_mock`: A board of columns and cards where a pointer drags a card to another column and a note tag points at a part; for what a screen is expected to do, an arcade look for retro videos. Actions: show, drag, note. [entry](../contracts/web-template-catalogue.md#board_mock)
- `breakdown`: One whole split into two to five parts, each a card with a name, a note and up to three small points; an arcade look for retro videos. Actions: show, highlight. [entry](../contracts/web-template-catalogue.md#breakdown)
- `tree`: Anything with a root and branches: an org chart, a file tree, a page's structure, a decision tree. Actions: show, highlight, walk. [entry](../contracts/web-template-catalogue.md#tree)
- `venn`: Two or three overlapping sets and the things in each part; the overlap lit to say what they share. Actions: show, place, highlight. [entry](../contracts/web-template-catalogue.md#venn)
- `matrix`: A 2 x 2 method grid (urgent and important, effort and value, risk and impact) with items placed by their two scores. Not a matrix of numbers: that is written on `chalkboard`. Actions: show, place, move, highlight. [entry](../contracts/web-template-catalogue.md#matrix)
- `compare`: Two things side by side in two panels, up to three points each, a losing point crossed out. [entry](../contracts/template-catalogue.md#compare)
- `versus`: Two contenders face to face, each a card or a playing screen recording, a VS between them and the stake under them; the winner lit and each side's result a tick or a cross. For a face-off at a video's start or its result. Actions: show, play, pause, highlight, result. [entry](../contracts/web-template-catalogue.md#versus)
- `board_path`: The steps of a process as a board-game path: numbered stops on a winding road and a piece for each contender that walks from stop to stop. Actions: show, move. [entry](../contracts/web-template-catalogue.md#board_path)
- `duel_rows`: Two contenders compared row by row on a blue and orange split screen: bars growing out from the middle or tiles (full, partly, broken), the row name on the middle line. Actions: show, reveal, highlight. [entry](../contracts/web-template-catalogue.md#duel_rows)
- `split_title`: A title card on the blue and orange split screen with a white band across the middle: the part and its title. Actions: show. [entry](../contracts/web-template-catalogue.md#split_title)
- `face_off`: Two contenders face to face on a split screen, each half in its own colour with a huge name, a big score that counts up and a bar of segments, a round banner and a VS badge in the middle. For two models given one task. Actions: show, stake, banner, result, highlight. [entry](../contracts/web-template-catalogue.md#face_off)
- `stat_blocks`: Full-screen colour blocks one above the other, each with a label and one to three huge numbers that count up with their unit under them, and a BEST tag on the winner. For measured values read on a phone: speed at three prompt sizes, working time. Actions: show, count, focus, highlight. [entry](../contracts/web-template-catalogue.md#stat_blocks)
- `game_cabinet`: Not chosen for a game's or an app's recording: a recording plays full screen with `screen_recording`, never inside a cabinet or a phone. The tool draws a game on an arcade cabinet round its recording, with stat chips (Build 9 min, Tests 24/24) and a verdict stamp with a face, and cannot be used without a recording. Actions: show, play, pause, point, clear, stamp. [entry](../contracts/web-template-catalogue.md#game_cabinet)
- `arcade_machine`: The one exception to full-screen game recordings, only when the request asks for it: a big upright arcade machine fills the video with its sign lit with the video's words and a game menu on its screen; a select plays that game's recording on the screen while the camera zooms in, a back returns to the menu, a judge lights a game's name green with a check or amber with a cross, and credits show who made the games. Actions: show, highlight, select, back, judge, look, credits. [entry](../contracts/web-template-catalogue.md#arcade_machine)
- `lineup`: Two to five contenders in a row or one at a time full screen, each a card or a playing screen recording with a pip for every thing tried (lit when it worked), a result badge and at the end a rank medal. For several models given one task. Actions: show, play, pause, highlight, result, overview, rank. [entry](../contracts/web-template-catalogue.md#lineup)
- `table`: Several things against several attributes in rows and columns.
- `layer_stack`: Layers on one another: a stack of concepts, the layers of the Earth.
- `text_card`: A definition, a myth and its correction, or a quiz question revealed.
- `cycle`: An idea that goes round: stages that repeat.

## Words and language lessons

When a video needs it: The video teaches words, a grammar rule, a definition or a quiz: vocabulary, a foreign language, a term and its meaning.

- `text_card`: A card of words: a definition with its example, a quote, a myth stamped and corrected, or a quiz question with its answer revealed. Actions: show, author, meaning, example, stamp, fact, think, reveal. [entry](../contracts/web-template-catalogue.md#text_card)
- `chalkboard`: Words, sentences and small word diagrams written by hand on a school board, the board carrying over from scene to scene: the first choice for a language lesson of several scenes.
- `dialogue`: A short spoken exchange between two figures to practise.
- `kinetic_text`: A key phrase said big, word by word.
- `headline`: A few words said big, one phrase per animation.

## Titles, section cards and plain text

When a video needs it: A scene that is words: an opening title, a card between parts, an agenda, one big phrase, a few points. Choose one only when the words are what the viewer must see; a picture that moves teaches more.

- `title`: The opening card: a title with a subtitle, optionally on a photo. The first scene of a video. [entry](../contracts/template-catalogue.md#title)
- `chapter`: A card between the parts of a video: a small label ('Part 2'), the part's name in big type, an optional line under it. Actions: show. [entry](../contracts/web-template-catalogue.md#chapter)
- `agenda`: The video's stops drawn as a route right after the intro, and only there; the program gives it its stops. Actions: show, light. [entry](../contracts/web-template-catalogue.md#agenda)
- `headline`: A few words said big, one phrase at a time (up to six). [entry](../contracts/template-catalogue.md#headline)
- `kinetic_text`: The narration's key phrase on its own, word by word, the important words large. Actions: say. [entry](../contracts/web-template-catalogue.md#kinetic_text)
- `bullets`: Up to six points shown one or two per animation, for points no picture can draw. [entry](../contracts/template-catalogue.md#bullets)
- `number`: One number in large type with what it counts.
- `text_card`: A quote, a definition, a myth or a quiz question.

## Anything else

When a video needs it: No tool above draws what the scene must show. Look at the use cases again first: most pictures already have a tool.

- `custom`: A scene written as code: any shape, line and movement, at most 200 lines, movement in every animation; slower, more often refused and costlier than a tool. Only when no tool draws the idea. [entry](../contracts/template-catalogue.md#custom)
