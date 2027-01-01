// The words a menu of the form shows for an action or a choice, in the words of a person who makes a video and never the contract's code word. A contract's
// own words (`menu_title` of an action, `enum_titles` of a choice) come first; the rest is here, so no menu can show a bare code word.

// an action many tools have
const ACTION_WORDS = {
  show: "Show", highlight: "Light up", fill: "Fill", caption: "Write the caption", play: "Play the recording", pause: "Stop the recording", clear: "Take the marks away",
  result: "Show the result", stamp: "Press the stamp", mark: "Mark", point: "Point", place: "Put in its place", move: "Move", done: "Turn green for good",
  enter: "Come in", say: "Speak", run: "Run", start: "Start", wide: "Show the whole picture", focus: "Go closer", quote: "Show the quotation", overview: "Show everyone",
};

// an action whose word means something of its own in this tool
const TOOL_ACTION_WORDS = {
  agenda: {show: "Draw the route", light: "Light a stop"},
  app_screen: {type: "Type into a box", click: "Press a button", highlight: "Put a ring round"},
  arcade_machine: {highlight: "Move the cursor to a game", select: "Start a game", back: "Back to the menu", judge: "Mark the games good or bad", look: "Move the camera", credits: "Show the credits"},
  atom: {add: "Add an electron", remove: "Take an electron away", nucleus: "Light the nucleus"},
  bar_panels: {show: "Grow the bars", highlight: "Put a ring round"},
  bits: {flip: "Turn bits over", set: "Set a bit", shift: "Slide all bits"},
  board_mock: {drag: "Drag a card to a column", note: "Pin a note"},
  board_path: {show: "Draw the road", move: "Walk to a stop"},
  breakdown: {highlight: "Put a ring round"},
  brush_photo: {circle: "Paint a ring round", underline: "Paint a line under", scribble_note: "Write a word beside", paint_in: "Paint the photo in"},
  clipping_photo: {clip_in: "Bring the clipping in", clip_out: "Take the clipping away"},
  clock: {run: "Let the time run", mark: "Write a label", highlight: "Light the rim"},
  comic_farewell: {remember: "Fade and write the years", show: "Print the next photo"},
  comic_page: {show: "Go to a panel", caption: "Write on the photo", whole: "Show the whole page"},
  comic_photo: {show: "Print a photo", caption: "Write on the photo"},
  comic_quote: {show: "Open the speech balloon"},
  comic_roles: {run: "Run the pictures"},
  conveyor: {start: "Start the belt"},
  cycle: {start: "Put the marker on a stage", advance: "Move the marker on", spin: "Go round the ring"},
  data_structure: {cross_out: "Cross out", compare: "Compare two cells", swap: "Swap two cells", set: "Change a value", point: "Move an arrow", count: "Change the counter",
                   push: "Put on top (push)", pop: "Take off the top (pop)", enqueue: "Join at the back (enqueue)", dequeue: "Leave at the front (dequeue)"},
  depth_photo: {pop: "Bring the person forward", settle: "Back to the flat photo"},
  dialogue: {wave: "Wave", point: "Point to the middle", nod: "Nod"},
  duel_files: {open: "Open a fighter's page", photo: "Bring the next photo", fact: "Show a fact"},
  duel_poster: {show: "Bring a fighter in", clash: "Set the two against each other", turn: "Turn the poster over",
                name: "Bring an invented name in", rule: "Bring the rule in", win: "Make one name the winner"},
  duel_rows: {show: "Show the two sides", reveal: "Grow a row's bars"},
  duel_fight: {name: "Bring a name in", strike: "Strike a blow"},
  duel_strip: {show: "Go to a drawing", label: "Bring the label in", hit: "Land a blow"},
  duel_verdict: {crown: "Show the winner", reason: "Show a reason", turn: "Turn the card", rule: "Show the rule there",
                 result: "Show who wins there"},
  face_off: {show: "Show the two sides", stake: "Show the line at the bottom", banner: "Show the banner", result: "Count up the scores", highlight: "Crown the winner"},
  face_tour: {visit: "Go to a face"},
  film_archive: {visit: "Go to a film"},
  film_cans: {open: "Open a can", close: "Close the can"},
  film_reel: {roll: "Roll to a photo", caption: "Write on a photo", marquee: "Bring the name sign in", rename: "Change the name on the sign"},
  footage_mix: {show: "Show a clip or photo", insert: "Cut in for a few seconds", cut: "Jump to another second", stretch: "Make it last longer", focus: "Go closer to a part", text: "Write over the footage"},
  funnel: {pour: "Pour the dots through"},
  game_cabinet: {point: "Point at a place"},
  gauge: {show: "Show it empty", set: "Move to a value"},
  git_history: {show: "Show commits", head: "Move HEAD", branch: "Start a branch", fast_forward: "Fast-forward a branch", conflict: "Show a conflict"},
  globe: {turn: "Turn to a place", mark: "Set pins", arc: "Fly from place to place"},
  gold_disc_wall: {award: "Light a record"},
  graph_walk: {show: "Draw the graph", visit: "Visit a node", explore: "Follow a line", frontier: "Change the waiting list"},
  hardware_stack: {fill: "Fill with a part", highlight: "Put a ring round", callout: "Write a note with a line"},
  heat_map: {show: "Colour in row by row", sweep: "Colour in column by column", highlight: "Put a frame round"},
  highway_farewell: {remember: "Write the name and the years", show: "Ride on to the next photo"},
  highway_life: {show: "Ride on to a billboard", caption: "Write over the billboard"},
  highway_photo: {show: "Ride on to a billboard", caption: "Write the name over it"},
  highway_quote: {show: "Bring the words onto the screen"},
  highway_roles: {run: "Ride past the signs"},
  hosts: {show: "Turn the studio's lights on", hologram: "Open a picture over the hand", hologram_move: "Float the picture away", hologram_off: "Close the picture"},
  isometric: {send: "Send a packet", alert: "Turn red", recover: "Back to normal"},
  jewel_farewell: {remember: "Darken and write the years", show: "Bring the next photo"},
  jewel_necklace: {show: "Go to a locket", caption: "Write on the photo", whole: "Show the whole necklace"},
  jewel_photo: {show: "Bring a photo in", caption: "Write the name in gold"},
  jewel_quote: {show: "Open the locket"},
  jewel_roles: {run: "Run the stones"},
  kinetic_text: {say: "Fly the words in"},
  laptop_xray: {label: "Write a name or size", fill: "Fill with a part of the file", spill: "Run over", screen: "Change the screen", dial: "Turn the dial"},
  layer_stack: {down: "Send down the left stack", up: "Send up the right stack", send: "Send all the way"},
  lineup: {result: "Show the results", overview: "Show all sides small", rank: "Hand out the medals"},
  lobby_wall: {light: "Light a frame", wide: "Show the whole wall"},
  map: {show: "Show the land", mark: "Set pins", route: "Draw a route", shade: "Colour a country"},
  matrix: {show: "Show the four corners"},
  march_farewell: {remember: "Set the sign down and write the years", join: "Let others raise their signs", sign: "Raise a sign with words"},
  march_quote: {open: "Make room under the photo", print: "Raise the words or print the name"},
  march_rise: {show: "Hold the portrait up", song: "Raise the song", name: "Raise the name"},
  march_walk: {show: "Carry a photo in", place: "Raise the place or name", year: "Raise the year"},
  memorial_fade: {remember: "Fade and write the years"},
  memorial_photo: {remember: "Turn grey and write the years"},
  memory: {push: "Call a function (push)", pop: "Return from it (pop)", point: "Move an arrow", free: "Free an object"},
  mind_map: {highlight: "Put a ring round"},
  number_line: {show: "Draw the line", mark: "Set points", jump: "Jump", shade: "Shade a part", split: "Cut into equal parts", take: "Fill the first parts", compare: "Compare two numbers", zoom: "Open a part larger", clear: "Clear the line"},
  pc_build: {label: "Write a name or size", fill: "Fill with a part", highlight: "Put a ring round", mark: "Hang a tag on a part", setup: "Change to another setup"},
  physics: {release: "Let it fall", push: "Push"},
  pixel_fx: {play: "Play the effect"},
  place_dive: {country: "Turn to the country", city: "Show the nearest city", map: "Fall into the map", zoom: "Fall into a picture", name: "Write the place's name", photo: "Show the photo", rise: "Rise back out"},
  popup_farewell: {remember: "Fold away and write the years", show: "Stand up the next photo"},
  popup_life: {show: "Turn to an event", caption: "Stand up the ribbon", whole: "Show all events on one page"},
  popup_photo: {show: "Turn the card to a photo", caption: "Stand up the ribbon"},
  popup_quote: {show: "Fold the strip open"},
  popup_roles: {run: "Turn the pages"},
  poster_column: {show: "Turn to a photo", place: "Print the place or name", year: "Print the year"},
  poster_fold: {show: "Fold a photo open", place: "Print the place or name", year: "Print the year"},
  poster_print: {ink: "Print the next colour", print: "Print the song or the name"},
  poster_quote: {open: "Draw back to the poster", print: "Print the words"},
  poster_tear: {show: "Tear off to a photo", place: "Print the place or name", year: "Print the year"},
  poster_wall: {paste: "Paste a poster", title: "Print the title and year", foot: "Print the last line", whole: "Show the whole wall"},
  process_path: {highlight: "Put a ring round"},
  racing_bars: {show: "Show the first bars", play: "Run the race"},
  record_crate: {pull: "Pull a sleeve up"},
  results_table: {show: "Show rows"},
  retro_dialogue: {badge: "Show the badges", clear: "Take the badges away", light: "Light a badge"},
  role_run: {run: "Run the pictures"},
  sankey: {show: "Show the boxes", flow: "Let it flow", trace: "Follow a path"},
  score_screen: {highlight: "Put a ring round"},
  screen_recording: {point: "Point at a place", zoom: "Zoom in on a place", clear: "Take marks or words away", title: "Show the title", text: "Write over the recording", next: "Next recording"},
  sea_dawn: {show: "Bring a photo in", dawn: "Let the day come", place: "Write the place or name", year: "Write the year"},
  sea_farewell: {remember: "Turn grey and write the years", wave: "Let a wave take the name"},
  sea_prints: {show: "Go on to a print", title: "Write the title", foot: "Write the last line"},
  sea_sand: {open: "Bring the sand up", print: "Press the words into the sand"},
  sea_shore: {show: "Bring a portrait in", song: "Write the song", name: "Write the name"},
  sea_steps: {show: "Walk to a photo", place: "Write the place or name", year: "Write the year"},
  set_take: {focus: "Pull the picture sharp", slate: "Bring the board up", write: "Write a row", clap: "Clap"},
  sheet_farewell: {remember: "Pale the portrait and write the years", song: "Print the line of the song", strike: "Strike the word out", write: "Write the new word over it"},
  sheet_quote: {open: "Draw back to the whole sheet", write: "Write the words or print the name"},
  sheet_secret: {open: "Draw back to the whole sheet", title: "Print the title", name: "Print the name", reveal: "Bring up a hidden line"},
  cell_farewell: {remember: "Leave the cell and write the years"},
  cell_night: {count: "Scratch the days", pills: "Lay the pills on the blanket", morning: "Let the sun in"},
  cell_quote: {open: "Draw back to the wall", write: "Scratch the words or the name"},
  cell_wall: {open: "Draw back to the wall", name: "Scratch the name", title: "Scratch the title", leave: "Go out to the other cells"},
  hall_doors: {open: "Draw back to the open air", name: "Print the name", doors: "Go to the chained doors"},
  hall_farewell: {remember: "Leave the hall and write the years"},
  hall_quote: {open: "Draw back to the wall", write: "Cut the words into the stone"},
  recital_farewell: {remember: "Print the name and the years", leave: "Draw back over the front row"},
  recital_opening: {name: "Show the programme and print the name", open: "Draw back to the piano"},
  recital_quote: {open: "Draw back to the whole programme", write: "Print the words"},
  recital_seats: {seats: "Go to the couple's front seats", away: "Move the couple to the back", stand: "Push the stool back", back: "Give the couple the front seats again"},
  sketch_strip: {run: "Stop the strip here"},
  sound_bars: {show: "Uncover a portrait", song: "Write the song", name: "Write the name"},
  sound_quote: {open: "Draw the photo up", print: "Write the words"},
  sound_rings: {show: "Spread a photo in rings", place: "Write the place or name", year: "Write the year"},
  sound_string: {show: "Pluck a photo in", place: "Write the place or name", year: "Write the year"},
  sound_wave: {show: "Go to a song", title: "Write the title and year", foot: "Write the last line"},
  split_title: {show: "Bring the title in"},
  spotlight_photo: {light_up: "Light the photo", focus: "Light a part", label: "Write place and year", wide: "Show the whole photo"},
  stage_bar: {bar: "Bring the bar in", print: "Print on the bar"},
  stat_blocks: {count: "Count up", focus: "Put a frame round", highlight: "Give the BEST tag"},
  text_card: {show: "Show the card", author: "Show who said it", meaning: "Show the meaning", example: "Show the example", stamp: "Stamp it a myth", fact: "Show the fact", think: "Give time to think", reveal: "Show the right one"},
  thread_cloth: {show: "Go to a photo", sew: "Sew a thing", tear: "Tear the thread", shake: "Shake the line", fill: "Fill the heart"},
  thread_quote: {sew: "Stitch the words"},
  card_quote: {print: "Bring the words up in ink"},
  card_table: {deal: "Deal a card", join: "Lay a card beside it", lean: "Lean it on the other", leave: "Let it slide away", turn: "Turn it over", look: "Go near to a card", fan: "Deal the empty cards",
               reveal: "Turn the empty cards", dim: "Let the daylight go", light: "Bring the daylight back"},
  boardgame_quote: {write: "Bring the words up on the card"},
  boardgame_trip: {hop: "Hop to a field", rival: "Move the other player", storm: "Let a storm come", calm: "End the storm", show_board: "Show the whole board", show_figure: "Go near to the figure"},
  medal_quote: {write: "Bring the words up on the card"},
  medal_case: {hang: "Hang up medals", melt: "Melt the medals", coins: "Let coins fall"},
  chalk_drawing: {draw: "Draw in chalk", erase: "Wipe away", move: "Move to another place", ring: "Draw a ring round"},
  stage_3d: {show: "Bring things in", hide: "Take things away", turn: "Turn things round", cut: "Cut things open", look: "Go close to something", name: "Write names beside parts"},
  hands_quote: {write: "Bring the words up under the photo"},
  verse_quote: {write: "Bring the words up on the paper"},
  verse_desk: {write: "Write the lines", look: "Go close to the paper", back: "Go back to the desk", face: "Look up from the desk", say: "Let the words rise"},
  verse_book: {rise: "Let the lines rise from the page", close: "Shut the book", dark: "Let the daylight go"},
  wardrobe_quote: {write: "Weave the words into the label"},
  wardrobe_rail: {hang: "Hang up clothes", take: "Take clothes away", pin: "Stick pins into it", look: "Go close to it"},
  musicbox_quote: {write: "Punch the words into the paper"},
  musicbox_works: {open: "Open the lid", apart: "Take the works out", together: "Put the works back", close: "Shut the lid"},
  musicbox_rolls: {start: "Let both rolls run", left: "Show the left name", right: "Show the right name", block: "Shut one track"},
  dust_steps: {dance: "Let the dancer dance", vanish: "Let the dancer vanish", settle: "Let the steps fade", follow: "Let somebody follow the steps", light: "Turn the lamp on",
               rise: "Raise the curtain", near: "Go close to the light"},
  letter_desk: {write: "Write the letter", fold: "Fold it into an aeroplane", fly: "Let it fly off", near: "Go close to the letter"},
  letter_flight: {glide: "Let it fly on", ice: "Let ice grow on it", fall: "Let it spin down", catch: "Catch it over the waves", leave: "Let it fly away"},
  pub_counter: {look: "Go slowly nearer", served: "Serve the two drinks", gone: "Empty the glasses and take the disguise away"},
  lamp_room: {look: "Go slowly nearer", taken: "Take the furniture away", wake: "Open the child's eyes", first: "Hang up the first dress", morning: "Let the day begin"},
  workshop_quote: {write: "Bring the words up on the print"},
  workshop_motorcycle: {stand: "Show the motorcycle", crash: "Let it fall into pieces", helmet: "Go close to the helmet", crush: "Let a truck crush the helmet", pieces: "Show all the pieces",
                        strip: "Take the parts off", build: "Build a new motorcycle", done: "Show the new motorcycle"},
  hands_wall: {show: "Go to a photo", raise_hands: "Bring two hands up", talk: "Let the hands speak", stiffen: "Let the hands stiffen", help: "Let a child's hand help", bird: "Make a bird of two hands",
               raise_hand: "Bring one hand up", one_finger: "Show one finger", two_fingers: "Show two fingers", lower: "Lower the hand", sink: "Let the hands sink", both_one: "Show the same sign with two hands"},
  gramophone_quote: {write: "Bring the words up on the sleeve"},
  gramophone_table: {place: "Put a photo or telegram down", stop: "Stop the record and the music", play: "Let the record play on", show_machine: "Show the whole gramophone", show_record: "Go close to the record"},
  book_quote: {mark: "Underline the words"},
  book_pages: {turn: "Turn to a page", tear: "Tear the page"},
  tour_photos: {stop: "Next photo"},
  train_farewell: {remember: "Put the lamps out and write the years", show: "Bring the next photo"},
  train_life: {show: "Ride to a station", caption: "Write the place on its sign"},
  train_photo: {show: "Bring a photo in", caption: "Write the name on a sign"},
  train_quote: {show: "Slide the ticket up"},
  train_roles: {run: "Roll the train past"},
  transcript_quote: {mark: "Bring the words in"},
  transform_plane: {hide: "Hide", stretch: "Stretch", squeeze: "Squeeze", shear: "Slant (shear)", rotate: "Turn", flip: "Mirror", project: "Press flat (project)", matrix: "Move by a matrix",
                    undo: "Undo the last move", determinant: "Show the area (determinant)", eigen: "Show the arrows that keep their line", eigenvalues: "Write the eigenvalues",
                    equation: "Write the equation", camera: "Move the camera"},
  unit_chart: {fill: "Colour a group", put: "Put a thing in", grow: "Make a thing larger", take_out: "Take a thing out"},
  venn: {show: "Draw the circles", place: "Put in its part"},
  versus: {highlight: "Crown the winner", result: "Show the result"},
  video_shelf: {tip: "Tip a box out"},
  year_ruler: {show: "Run to a year", caption: "Write on the photo", focus: "Go closer to the photo"},
};

// a choice whose code word is no word for a person, whichever box it stands in
const CHOICE_WORDS = {
  "2d": "A plane (two axes)", "3d": "Space (three axes)", "1d": "A line (one axis)", input: "Box to type in", ram: "Main memory", card: "Graphics card", used: "Already taken",
  scatter_clusters: "Groups of dots", regression: "Line through dots", classes: "Two kinds of dots", normal_curve: "Bell curve", point_3d: "Point in space", vectors: "Arrows",
  "nod-yes": "Nod yes", "shake-no": "Shake the head", "two-shot": "Both hosts", linear: "Even", ease: "Smooth", none: "None", dot: "Dots", square: "Squares", row: "Side by side",
  parade: "One after another", fullscreen: "One fills the screen", partly: "Partly", good: "Good: a tick", bad: "Bad: a cross", spot: "A round light", idle: "Stand still",
};

// Give me a code word as a person writes it: "road_trip" is "Road trip".
const sayWord = (word) => {
  const words = String(word).replace(/[_-]+/g, " ").trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
};

// the fixed parts of a tool that an action can name, where the code word alone does not say which part is meant
const PART_WORDS = {
  rocket_launch: "Rocket launch", booster_return: "Booster comes back", orbit_refuel: "Refuel in orbit", transfer_window: "When to fly to Mars", trip: "The trip to Mars", mars_landing: "Landing on Mars",
  faint_grid: "The grid that stays", basis: "The two unit arrows", ghost: "The start shape, faint", eigen: "The arrows that keep their line", determinant: "The area (determinant)",
  between: "The middle sign", stake: "The line at the bottom", marquee: "The sign on top", machine: "The machine", screen: "The screen", desktop: "The cabinet's screen", phone: "The phone",
  whole: "Everything on the stage", x: "Across (x)", y: "Up (y)", z: "To you (z)", both: "Both ways", all: "All ways", diagonal: "The diagonal", anti: "The other diagonal", prev: "Previous (prev)",
};

// Give me the words of a fixed part an action names ("faint_grid"); a pair of axes ("xy") is said as it is.
export function sayPart(name) {
  return PART_WORDS[name] || (/^[xyz]{2}$/.test(name) ? name : sayWord(name));
}

// Give me the words of an action in a menu; `action` is the contract's entry, whose own words win.
export function sayAction(toolName, actionName, action) {
  return action?.menu_title || TOOL_ACTION_WORDS[toolName]?.[actionName] || ACTION_WORDS[actionName] || sayWord(actionName);
}

// an action whose menu words speak of several things ("Light some nodes"), said of the one thing picked on the picture
const WORDS_FOR_ONE = {
  arcade_machine: {judge: "Mark it good or bad"},
  chalk_drawing: {draw: "Draw it in chalk", erase: "Wipe it away", move: "Move it", ring: "Draw a ring round it"},
  stage_3d: {show: "Bring it in", hide: "Take it away", turn: "Turn it round", cut: "Cut it open", look: "Go close to it", name: "Write its name"},
  function_plot: {draw: "Draw it", formula: "Write its formula", roots: "Ring its roots", maxima: "Ring its tops", minima: "Ring its bottoms"},
  gantt: {grow: "Grow its bar", highlight: "Light it up"},
  geometry: {place: "Show it", draw: "Draw it", label: "Write its name", measure: "Write how large it is"},
  globe: {mark: "Set a pin on it"},
  hash_table: {highlight: "Light it up"},
  lineup: {result: "Show its result"},
  linked_list: {highlight: "Light it up", done: "Mark it as done"},
  map: {mark: "Set a pin on it"},
  number_line: {mark: "Set a point on it"},
  svg_drawing: {hide: "Hide it"},
  terminal: {highlight: "Mark it"},
  tree: {highlight: "Light it up"},
};

// Give me the words of an action for the one thing picked on the picture: the menu's own, or their form for one thing.
export function sayActionOnOne(toolName, actionName, action) {
  return actionName === "show" ? "Show it" : WORDS_FOR_ONE[toolName]?.[actionName] ?? sayAction(toolName, actionName, action);
}

// Give me the words of one choice of a box; a number or a word with a space in it is shown as it is.
export function sayChoice(schema, choice) {
  const own = schema.enum_titles?.[choice];
  if (own !== undefined) {
    return String(own);
  }
  return typeof choice === "string" ? CHOICE_WORDS[choice] || sayWord(choice) : String(choice);
}

// What stands in a menu while nothing is chosen in it: the tool then draws the thing its own way.
export const NO_CHOICE_WORDS = "As the tool draws it";
// what stands there for a box that names another thing of the content (the thing above, the arrow's end): there is none
export const NO_THING_WORDS = "None";
