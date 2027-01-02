# Web templates

Each of these draws one kind of picture well. Choose one when the scene is exactly what its "Use for" line names.

- **Its field is `web_data`**: the scene's data in the shape its entry shows (a JSON Schema). Leave every other field
  out. In a shape, an object with `properties` is an object that takes only the fields it lists, unless it says
  `"additionalProperties":true`.
- **Its events use only the actions its entry lists.** The common actions of the templates above (`hide`, `focus`,
  `caption`, `cross_out`) exist here only where an entry lists one.
- **`targets` holds what the action's entry says**: ids from the data, positions as numbers (0 is the first), a value,
  or `null` where the entry says so.
- **No cast members**: leave `on_screen` empty in the shots, and say in `action` what appears.
- **The data's own words are what the viewer reads**: keep labels short, as the limits in the shape say.
- **A caption or label on a picture, in any tool, tells who, where or when** that the picture does not show: never the
  spoken words again, a summary or a mood, and a name only on a picture of that person. Most pictures need none.

## `agenda`

Use for: the agenda scene right after the intro, and only there: the video's stops drawn as a route, never a list. Choose the `look` that fits the subject, and vary it from video to video: `game_map` (a trail with checkpoint flags), `metro` (a line with stations), `road_trip` (a road with signposts), `puzzle` (pieces that fit together), `climb` (camps up a mountain, the summit last), `board_game` (squares and a game piece). With only two stops there is no route: the page draws the two parts as two big numbered cards (stacked in a tall video, side by side in a wide one) whatever the look, and a tall video gets no route strip on top. The program writes `stops` from the planner's agenda and sets `step` for the short returns at the start of each later stop; give `look` and the events.

`web_data` shape:

```json
{"required":["look","stops"],"properties":{"look":{"enum":["game_map","metro","road_trip","puzzle","climb","board_game"]},"stops":{"type":"array","minItems":2,"maxItems":5,"items":{"required":["label"],"properties":{"label":{"type":"string","minLength":1,"maxLength":24}}}},"step":{"type":"integer","minimum":2,"maximum":5}}}
```

Ids:
- stop: stop numbers, 1 to the number of stops, in the order of `stops`

Actions:
- `show` (targets: anything): draws the route and its stops one after another, the marker waiting at the start Event settings, optional: `seconds` (how long it takes, 1.4 s without it), `step` (gap between the stops, 0.3 s without it).
- `light` (targets: [stop number]): lights that stop and its name while its animation names it; the stop lit before goes back to normal Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"agenda","header":"Agenda","web_data":{"look":"metro","stops":[{"label":"Why it matters"},{"label":"How it works"},{"label":"Where it fails"}]},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"light","targets":[1]}]},{"animation":2,"events":[{"action":"light","targets":[2]}]},{"animation":3,"events":[{"action":"light","targets":[3]}]}]}
```

## `app_screen`

Use for: an app as its user sees it: a browser window or a phone where a form is filled in, a button clicked, a chat or a notice shown.

`web_data` shape:

```json
{"required":["device","elements"],"properties":{"device":{"enum":["browser","phone"]},"url":{"type":"string","maxLength":50},"elements":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","kind","text"],"properties":{"id":{"type":"string"},"kind":{"enum":["heading","text","input","button","message","notice"]},"text":{"type":"string","maxLength":80},"placeholder":{"type":"string","maxLength":30},"secret":{"type":"boolean"},"side":{"enum":["left","right"]},"tone":{"enum":["success","error"]},"colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of a button or of a chat message; left out, a button and a message on the right are blue and one on the left is light grey"}}}}}}
```

Ids:
- element: elements[].id

Actions:
- `show` (targets: element ids): the named elements appear in order Event settings, optional: `seconds` (how long it takes, 0.4 s without it), `step` (gap between the elements, 0.5 s without it).
- `type` (targets: one input id): the pointer moves to the field and its text is typed in (dots when secret) Event settings, optional: `seconds` (how long the pointer takes, 0.7 s without it).
- `click` (targets: one button id): the pointer moves to the button and presses it Event settings, optional: `seconds` (how long the pointer takes, 0.7 s without it).
- `highlight` (targets: element ids): rings the named elements; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"app_screen","header":"App screen","web_data":{"device":"browser","url":"shop.example/login","elements":[{"id":"h","kind":"heading","text":"Welcome back"},{"id":"email","kind":"input","placeholder":"Email","text":"sam@example.com"},{"id":"go","kind":"button","text":"Sign in"},{"id":"ok","kind":"notice","tone":"success","text":"Signed in"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["h","email","go"]}]},{"animation":2,"events":[{"action":"type","targets":["email"]}]},{"animation":3,"events":[{"action":"click","targets":["go"]},{"action":"show","targets":["ok"]}]}]}
```

## `arcade_machine`

Use for: THE ONE EXCEPTION to a game's recording playing full screen, for the opening of a video that shows several games built by models, and only when the request asks for the arcade machine: a big upright arcade machine of the early 80s fills the video, its sign lit with the video's own words and its screen a game menu with a blinking cursor; a select moves the cursor to a game, flashes, and that game's recording plays on the screen while the camera zooms in so the film is big; a back returns to the menu and the next game is selected; a judge event lights a game's name on the menu green with a check mark (good) or amber with a cross (bad); a last credits event shows on the screen who made the games. Every other recording of a game or an app uses `screen_recording`, full screen. Wide and tall video.

`web_data` shape:

```json
{"required":["marquee","games"],"properties":{"marquee":{"type":"string","minLength":1,"maxLength":24},"games":{"type":"array","minItems":1,"maxItems":6,"items":{"required":["id","name","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":20},"src":{"type":"string","minLength":1},"clip_start":{"type":"number","minimum":0,"maximum":3600},"speed":{"type":"number","minimum":0.25,"maximum":4},"result":{"enum":["good","bad"]}}}},"credit":{"required":["lines"],"properties":{"lines":{"type":"array","minItems":1,"maxItems":3,"items":{"type":"string","minLength":1,"maxLength":28}},"effect":{"enum":["type","pop","slide"]}}},"colour":{"enum":["orange","cyan","magenta","green","yellow"]},"camera":{"enum":["follow","still"]},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- game: games[].id

Actions:
- `show` (targets: game ids, machine, marquee; none for the machine, the sign and every game's name in turn): brings the named parts in, one after another in the order named: the machine drops in with a bounce and its screen switches on, the sign flickers on with the video's words, a game's name is typed onto the menu letter by letter and the cursor appears with the first name; the machine and the sign no show names are there from the first frame, and in a scene with a show a game no show names stays off the menu, so a scene whose show names only games has the machine and its sign standing and the names coming on the words that say them Event settings, optional: `seconds` (how long a part takes, 0.5 s without it), `step` (gap between the parts, 0.25 s without it).
- `highlight` (targets: one game id): the cursor hops down or up the menu to the named game and the line lights up; nothing is selected yet, so the menu stays Event settings, optional: `seconds` (how long the hop takes, 0.5 s without it).
- `select` (targets: one game id, or none (the next game on the menu)): the cursor hops to the game and its line blinks, then the screen flashes, the menu gives way and the game's recording plays on the screen from its start second until a back, a credits or the next select; the camera zooms in so the film fills the video (unless the camera is still); in a tall video a phone's recording (taller than wide) makes the screen grow to the whole frame, edge to edge; the machine's button is pressed Event settings, optional: `seconds` (how long the select takes, 1.2 s without it).
- `back` (targets: none): the recording stops on the picture it shows, the screen flashes and the menu is back with the cursor where it was (a big phone screen shrinks to the machine's screen first); the camera zooms out to the whole machine Event settings, optional: `seconds` (how long the zoom out takes, 0.9 s without it).
- `judge` (targets: game ids; none for every game that has a result): each named game's name on the menu lights up for good (calm green, a check mark before the name) or bad (amber, a cross before the name), one after another in the order named, as its `result` in the data says, and stays lit for the rest of the scene; a game with no result is never lit, even when named; the line the cursor stands on shows the name dark on the yellow bar and takes its colour when the cursor moves on; the screen, the film and the camera do not change, so it is shown when the menu is on the screen Event settings, optional: `seconds` (how long a name takes to light, 0.4 s without it), `step` (gap between the games, 0.25 s without it).
- `look` (targets: screen or machine): the camera moves onto the screen (big words and film) or back out to the whole machine, with no change on the screen; with no target it moves onto the screen Event settings, optional: `seconds` (how long the move takes, 0.9 s without it).
- `credits` (targets: none): the screen flashes and shows the credit lines of the data, each coming in with the credit's effect, one after another, with a burst of pixels after the last; the film stops; the camera zooms onto the screen and the scene's last seconds zoom out to the whole machine Event settings, optional: `seconds` (how long the switch takes, 0.8 s without it), `step` (gap between the lines, 0.4 s without it).

```json
{"template":"arcade_machine","header":"Arcade machine","web_data":{"marquee":"Game night","games":[{"id":"snake","name":"Snake Rush","src":"sample:screen-recording.mp4","clip_start":0,"speed":1,"result":"good"},{"id":"brick","name":"Brick Smash","src":"sample:screen-recording.mp4","clip_start":3,"speed":1,"result":"bad"},{"id":"moon","name":"Moon Lander","src":"sample:screen-recording.mp4","clip_start":6,"speed":1}],"credit":{"lines":["Made by","Claude Haiku 5.5"],"effect":"type"},"colour":"orange"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"select","targets":["snake"]}]},{"animation":3,"events":[{"action":"back"},{"action":"judge","targets":["snake"]},{"action":"highlight","targets":["brick"]}]},{"animation":4,"events":[{"action":"select","targets":["brick"]}]},{"animation":5,"events":[{"action":"back"},{"action":"judge","targets":["brick"]}]},{"animation":6,"events":[{"action":"select","targets":["moon"]}]},{"animation":7,"events":[{"action":"credits"}]}]}
```

## `atom`

Use for: an atom in the shell model: the nucleus of protons and neutrons, electrons circling on shells, and how an atom gains or loses an electron to become an ion.

`web_data` shape:

```json
{"required":["symbol","name","protons","neutrons","shells"],"properties":{"symbol":{"type":"string","maxLength":3},"name":{"type":"string","maxLength":16},"protons":{"type":"integer","minimum":1,"maximum":36},"neutrons":{"type":"integer","minimum":0,"maximum":50},"shells":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"integer","minimum":0,"maximum":18}}}}
```

Ids:
- shell: shell numbers 1 (the innermost) to the number of shells

Actions:
- `show` (targets: none): the nucleus, then each shell with its electrons, then the symbol and numbers Event settings, optional: `seconds` (how long it takes, 0.5 s without it), `step` (gap between the shells, 0.4 s without it).
- `highlight` (targets: shell numbers): lights the named shells; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `add` (targets: [shell]): an electron flies in and joins the shell; the charge shown changes Event settings, optional: `seconds` (how long it takes, 0.9 s without it).
- `remove` (targets: [shell]): an electron leaves the shell and flies away; the charge shown changes Event settings, optional: `seconds` (how long it takes, 0.9 s without it).
- `nucleus` (targets: none): the nucleus pulses and glows Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"atom","header":"Atom","web_data":{"symbol":"Na","name":"Sodium","protons":11,"neutrons":12,"shells":[2,8,1]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"highlight","targets":[3]}]},{"animation":3,"events":[{"action":"remove","targets":[3]}]}]}
```

## `bar_panels`

Use for: one set of cases measured in two or three ways, such as the speed of a model at four prompt sizes, reading and writing in the same diagram: one row per case with the reading bar over the writing bar, a legend with each measure's colour and unit, grown to their numbers (each number stands whole from the bar's first frame, only the bar grows; a value measured more than once is `[smallest, biggest]`: the bar runs to the biggest, the part from the smallest is hatched, and the number reads `24.8–32.8`), measures that name the same `scale` on one shared scale (so 78 GB and 50 GB are drawn 78 to 50), every other measure on its own (reading and writing speeds stay each readable); an optional `note` says what was held the same (`grouped: false` gives one panel per measure instead). Set `arcade` for the 8-bit look, wide video only.

`web_data` shape:

```json
{"required":["series","cases"],"properties":{"series":{"type":"array","minItems":2,"maxItems":3,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":16},"unit":{"type":"string","maxLength":28},"scale":{"type":"string","maxLength":20,"description":"give two measures the same name here to draw their bars on one scale, as two sizes in GB; leave it empty for a scale of its own, as reading next to writing"},"colour":{"enum":["primary","success","warning","secondary"]}}}},"cases":{"type":"array","minItems":2,"maxItems":6,"items":{"required":["id","title","values"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":24},"values":{"type":"array","minItems":2,"maxItems":3,"description":"a number, or [smallest, biggest] for a value measured more than once: the bar runs to the biggest and the part from the smallest is hatched, and the number reads 24.8–32.8","items":{"anyOf":[{"type":"number","minimum":0},{"type":"array","minItems":2,"maxItems":2,"prefixItems":[{"type":"number","minimum":0},{"type":"number","minimum":0}]}]}}}}},"grouped":{"type":"boolean"},"note":{"type":"string","maxLength":90},"arcade":{"type":"boolean"}}}
```

Ids:
- case: cases[].id

Actions:
- `show` (targets: case ids): the named cases' bars grow in every panel, each with its final number (or range) already beside its end; the first show also brings the panels in Event settings, optional: `seconds` (how long a bar takes, 0.9 s without it), `step` (gap between the cases, 0.4 s without it).
- `highlight` (targets: case ids): rings the named cases' bars; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"bar_panels","header":"Bar panels","web_data":{"series":[{"id":"read","title":"Reading","unit":"tokens a second","scale":"tokens a second","colour":"success"},{"id":"write","title":"Writing","unit":"tokens a second","scale":"tokens a second","colour":"warning"}],"cases":[{"id":"p3","title":"3 pages","values":[167,31]},{"id":"p11","title":"11 pages","values":[642,31]},{"id":"p29","title":"29 pages","values":[934,34]}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["p3","p11","p29"]}]},{"animation":2,"events":[{"action":"highlight","targets":["p29"]}]}]}
```

## `bits`

Use for: binary numbers and bits: a byte as a row of 0 and 1 cells with their place values and the number they make, bits flipped or set, a left or right shift.

`web_data` shape:

```json
{"required":["bits"],"properties":{"bits":{"type":"string","pattern":"^[01]{1,12}$"},"label":{"type":"string","maxLength":14},"show_places":{"type":"boolean"},"show_value":{"type":"boolean"},"place_values_as":{"enum":["numbers","powers"],"description":"the line under each cell when `show_places` is on: the number it stands for (128, 64 ...), or the power of two it is (2^7, 2^6 ...)"},"number_as":{"enum":["decimal","hexadecimal","octal","signed","decimal_and_hexadecimal"],"description":"the number written under the cells, always what the bits hold at that moment: decimal (the default), hexadecimal (0x2D), octal (0o55), signed decimal (two's complement: the left bit counts as minus 2 to the power of the width, so 11111111 is -1), or decimal and hexadecimal together; use it for a lesson on hexadecimal or two's complement"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the picture (the digits, the place values, the number, the name); `large` for a lesson watched on a phone, `small` for 12 bits"},"look":{"description":"how the cells are drawn; leave it out unless the lesson needs it: `one_colour` so a viewer sees which bits are set without reading the digits (a colour for the ones makes flips and shifts visible), `group_size` 4 so a byte reads as two nibbles, `bits_per_row` for 12 bits in rows of 6, `highlight_colour` danger for an error bit, `number_colour` to tell the number from the bits","properties":{"one_colour":{"type":"string","pattern":"<one_colour>"},"highlight_colour":{"type":"string","pattern":"<one_colour>"},"number_colour":{"type":"string","pattern":"<one_colour>"},"cell_size":{"enum":["small","normal","large"]},"bits_per_row":{"enum":["auto","4","6","8","all"]},"group_size":{"enum":["none","4"]}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<one_colour>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- position: bit positions counted from the right, 0 is the lowest bit

Actions:
- `show` (targets: none): the cells appear right to left, then the place values and the number
- `flip` (targets: bit positions): each named bit turns over to the other value
- `set` (targets: [position, 0 or 1]): the bit becomes that value, turning over only if it changes
- `shift` (targets: ["left" or "right", count]): every bit slides that many places; zeros come in at the open end
- `highlight` (targets: bit positions): lights the named bits; the ones lit before go back

```json
{"template":"bits","header":"Bits","web_data":{"bits":"00101101","label":"a byte"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"flip","targets":[1]}]},{"animation":3,"events":[{"action":"shift","targets":["left",1]}]}]}
```

## `board_mock`

Use for: a board page as its user would see it (columns of cards, such as a request board with To approve, Approved and Rejected), to say what a screen is expected to do: cards drop in, a pointer drags a card from one column to another and the cards below close the gap, and a note tag points at a card or a column. For explaining a front end's expectations. Set `arcade` for the 8-bit look. A tall video stands the columns one under the other.

`web_data` shape:

```json
{"required":["columns"],"properties":{"columns":{"type":"array","minItems":2,"maxItems":4,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":20},"colour":{"enum":["primary","success","warning","danger"]},"cards":{"type":"array","maxItems":4,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":26},"note":{"type":"string","maxLength":30}}}}}}},"camera_zoom":{"type":"number","minimum":0,"maximum":2.5,"description":"in a wide video the camera zooms in on the columns each step is about, moves to the next while staying zoomed, and zooms out at the end to hold the whole board a moment; 1.5 when left out"},"arcade":{"type":"boolean"}}}
```

Ids:
- column: columns[].id
- card: columns[].cards[].id

Actions:
- `show` (targets: column ids and card ids): the named columns and cards come in, in the order named; a card shows only when its own id is named (name a column, then its cards) Event settings, optional: `seconds` (how long a part takes, 0.5 s without it), `step` (gap between the parts, 0.3 s without it).
- `drag` (targets: a card id, then the column id it is dropped into): a pointer picks up the card, carries it to the column and drops it there; the cards left behind close the gap Event settings, optional: `seconds` (how long the move takes, 1.6 s without it).
- `note` (targets: a card id or a column id): a tag with the given words points at the card or the column; the tag before goes Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"board_mock","header":"Board mock","web_data":{"columns":[{"id":"todo","title":"To approve","colour":"warning","cards":[{"id":"r1","title":"Laptop","note":"1,800 euros"},{"id":"r2","title":"Chairs","note":"600 euros"}]},{"id":"ok","title":"Approved","colour":"success","cards":[]},{"id":"no","title":"Rejected","colour":"danger","cards":[]}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["todo","r1","r2","ok","no"]}]},{"animation":2,"events":[{"action":"drag","targets":["r1","ok"]},{"action":"note","targets":["ok"],"text":"a manager decides by dragging"}]}]}
```

## `board_path`

Use for: the steps of a process shown as a board-game path: numbered stops joined by a winding road, with one piece for each contender that walks from stop to stop (build, check, repair, score).

`web_data` shape:

```json
{"required":["stops","pieces"],"properties":{"stops":{"type":"array","minItems":2,"maxItems":6,"items":{"required":["id","label"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"label":{"type":"string","minLength":1,"maxLength":14},"note":{"type":"string","maxLength":28}}}},"pieces":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":14},"colour":{"type":"string","maxLength":9,"pattern":"^(primary|success|danger|warning|#[0-9a-fA-F]{6})$"}}}},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- stop: stops[].id
- piece: pieces[].id

Actions:
- `show` (targets: none): the road draws itself from the first stop to the last, the stops pop up along it and the pieces stand on the first stop; a scene with no show has every part there from its first frame Event settings, optional: `seconds` (how long it takes, 1.2 s without it).
- `move` (targets: a piece id, then a stop id): the named piece walks along the road to the named stop; the stop lights when it arrives Event settings, optional: `seconds` (how long it takes, 1 s without it).

```json
{"template":"board_path","header":"Board path","web_data":{"stops":[{"id":"build","label":"Build","note":"the whole app"},{"id":"check","label":"Check","note":"14 requirements"},{"id":"repair","label":"Repair","note":"only the faults"},{"id":"score","label":"Score"}],"pieces":[{"id":"big","name":"27B","colour":"#2563eb"},{"id":"small","name":"Inkling","colour":"#ea580c"}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"move","targets":["big","check"]},{"action":"move","targets":["small","check"]}]}]}
```

## `boardgame_quote`

Use for: the opening of a video that starts on a person's own words, in the board game look: a card of an old board game stands on a table by a window, the person's photo printed on it, and each word comes up under the photo while the voice says it; the board lies behind it. For a person whose story is a journey, a race or a promise with a date. No subtitles are burned over this scene. Tall video only. Needs one photo of the person and a picture of the board as the request's pictures (`resource:<file>`), and the words as they are spoken. For a story with no journey use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words","board"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the card shows a part of it about as wide as high, with the face whole"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"board":{"type":"string","description":"`resource:<file>`: the same picture of the board as in the video's `boardgame_trip` scenes, at least 1600 px on its short side"},"still":{"type":"boolean","description":"true for the card that brings the words back at the end of the video: every word stands on it, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): the person's words come up on the card one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"boardgame_quote","header":"Boardgame quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great.","board":"sample:example-board-game.jpg"},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `boardgame_trip`

Use for: a part of the story of a person whose life turns on a journey, a race or a promise with a date, in the board game look: a real old board game lies on a table by a window, and a paper figure of the person on a wooden foot hops from field to field as the voice tells the way. A blue pawn is the one who races them, a storm darkens the room and rocks the board, and the viewer can go back until the whole way is seen. Subtitles stand under it. Tall video only. Needs a picture of a board that fits the story and a cut-out figure of the person as the request's pictures (`resource:<file>`). For the steps of a process use `board_path`; for a journey on a real map use the map tools.

`web_data` shape:

```json
{"required":["board","figure","fields","starts_on"],"properties":{"board":{"type":"string","description":"`resource:<file>`: the board, free to use, cut at its edges; at least 1600 px on its short side, better 5000, since the viewer goes near its fields"},"figure":{"type":"string","description":"`resource:<file>`: the person whole, cut out with nothing behind them, at least 500 px high; a white edge round them looks like cut card"},"fields":{"type":"array","minItems":2,"maxItems":30,"description":"only the fields a piece stands on, each with the middle of its place on the board's picture","items":{"required":["id","x","y"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"x":{"type":"number","minimum":0,"maximum":100,"description":"where the field's middle lies, in parts of 100 of the picture's width from its left edge"},"y":{"type":"number","minimum":0,"maximum":100,"description":"where the field's middle lies, in parts of 100 of the picture's height from its top edge"}}}},"starts_on":{"type":"string","maxLength":24,"description":"the `id` of the field the figure stands on as the scene opens"}}}
```

Ids:
- field: fields[].id

Actions:
- `hop` (targets: one or more field ids, in the order it hops): the figure hops from field to field, a hop of half a second each, faster from 5 fields on, and the viewer follows it. It must have landed before the next `hop`
- `rival` (targets: one or more field ids, in the order it hops): a blue pawn, the one who races the person, comes to the first field it is given and hops on through the others. The viewer stays with the person's figure, so name fields near it
- `storm` (targets: none): the room goes dark, rain falls, lightning lights the board, it rocks like a ship, and the figure sways, until a `calm` or the scene's end. For a real storm or the hardest hour of the way, at least 2.5 seconds long
- `calm` (targets: none): the rain stops, the sun comes back and the board lies still
- `show_board` (targets: none): the viewer goes back until the whole way is in the picture, and stays there until a `storm` or a `show_figure`. For the promise, the whole distance, and the end
- `show_figure` (targets: none): the viewer goes low and near to the figure, for what the person thinks or says; the next `hop` goes beside it again

```json
{"template":"boardgame_trip","header":"Boardgame trip","web_data":{"board":"sample:example-board-game.jpg","figure":"sample:example-board-figure.png","fields":[{"id":"day-1","x":15.6,"y":5.2},{"id":"day-2","x":25.2,"y":5.2},{"id":"day-3","x":34.7,"y":5.3},{"id":"day-55","x":48.2,"y":24.3},{"id":"day-56","x":57.7,"y":25.6},{"id":"home","x":48.0,"y":55.6}],"starts_on":"day-1"},"animations":[{"animation":1,"events":[{"action":"hop","targets":["day-2","day-3"]}]},{"animation":2,"events":[{"action":"hop","targets":["day-55","day-56"]},{"action":"storm","targets":[],"at":0.4}]},{"animation":3,"events":[{"action":"calm","targets":[]},{"action":"hop","targets":["home"],"at":0.3}]}]}
```

## `book_pages`

Use for: a part of a story told over photos, in the book look: a real old book lies open on a wooden table in the daylight of a window. Each page holds one photo as a print, or two side by side, and under it the sentence the voice reads, in book type. At each `turn` a hand's pull lifts the page, it bends, falls over and the next one lies open; at a `tear` the outer half of the page is torn off, for a parting or a loss (with two photos side by side the one on the right goes). A page may be empty, for a silence or somebody who is gone. No subtitles are burned over this scene: the pages hold the words. Tall video only. One scene can hold a whole story, up to 32 pages. Needs one or more photos as the request's pictures (`resource:<file>`). For a film clip use `footage_mix`; for photos in no book use `footage_mix` or `year_ruler`.

`web_data` shape:

```json
{"required":["pages"],"properties":{"title":{"type":"string","maxLength":40,"description":"the line at the head of each page, the same as in the opening: the name of the person's own book when the words stand in one, else the person's name"},"first_page":{"type":"integer","minimum":1,"maximum":999,"description":"the number printed on the scene's first page; each next page counts on by two, as the right-hand pages of a book do. Left out: 1"},"pages":{"type":"array","minItems":1,"maxItems":32,"description":"the pages in the order the voice tells them; the first lies open from the scene's start","items":{"required":["id"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures; a wide one stands whole, a tall one loses at most a quarter of its height, and the face is kept whole. Leave it out for a page of words alone or an empty page"},"beside":{"required":["src"],"description":"a second picture on the right of the first, for two people of one sentence; when the page tears, this one goes with the torn half","properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures"}}},"text":{"type":"string","maxLength":190,"description":"the words the voice reads while this page lies open, as a book prints them: the same words, a year in figures (1864). Leave it out on an empty page"}}}}}}
```

Ids:
- page: pages[].id

Actions:
- `turn` (targets: one page id): the page before is lifted, bends and falls over in 1.75 seconds, starting a second before the word, so the named page lies nearly open when its word is said. Put it on the first word of the page. Leave three seconds or more between two turns: with two, the page between them lies still for less than a second and nobody sees it, so put two such short sentences on one page. The first page is open from the scene's start; name it in a `turn` of the first animation, since a scene's first animation needs an action
- `tear` (targets: one page id): the outer half of the open page is torn off from the top to the foot in 1.7 seconds and taken away; the next page shows under it. Put it on the word that says who parted or what was lost, at least a second after the page's `turn` and 2.7 seconds before the next one

```json
{"template":"book_pages","header":"Book pages","web_data":{"title":"Ada Example","first_page":3,"pages":[{"id":"start","src":"sample:example-young-tall.jpg","text":"At sixteen, she left home."},{"id":"both","src":"sample:example-later-tall.jpg","beside":{"src":"sample:example-young-tall.jpg"},"text":"Two friends, and then they parted."},{"id":"gone","text":"Nobody heard from her."}]},"animations":[{"animation":1,"events":[{"action":"turn","targets":["start"]}]},{"animation":2,"events":[{"action":"turn","targets":["both"]},{"action":"tear","targets":["both"],"at":0.6}]},{"animation":3,"events":[{"action":"turn","targets":["gone"],"at":0.6}]}]}
```

## `book_quote`

Use for: the opening of a video that starts on a person's own words, in the book look: a real old book lies open on a wooden table in the daylight of a window; its page holds the person's photo as a print and under it the words in large book type, there from the first moment. From `mark` on, a pencil line runs under each word while the voice says it, and one to three words (`marked_words`) are underlined in red. No subtitles are burned over this scene, so the words stand once on the screen. Tall video only. Needs one tall photo of the person as one of the request's pictures (`resource:<file>`) and the words as they are spoken. In any other look use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall photo of the person who said the words; the page prints it with the face whole"},"words":{"type":"string","minLength":2,"maxLength":170,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"title":{"type":"string","maxLength":40,"description":"the line at the head of each page: the name of the person's own book when the words stand in one, else the person's name"},"marked_words":{"type":"array","minItems":1,"maxItems":3,"description":"one to three single words that carry the quotation (very \"happy\" or very \"miserable\"): their pencil line is red. Leave it out when no word does","items":{"type":"string","maxLength":24}},"still":{"type":"boolean","description":"true for the page that brings the words back at the end of the video: it lies there as the reader left it after the opening, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `mark` (targets: none): a pencil line runs under the person's words one by one, as they are spoken, to the scene's last line; it stays to the scene's end. Put it on the quote's first word

```json
{"template":"book_quote","header":"Book quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great.","title":"Ada Example","marked_words":["great"]},"animations":[{"animation":1,"events":[{"action":"mark","targets":[]}]}]}
```

## `braille_note`

Use for: a moment that sets what everybody could read against what was meant for one person alone, in the braille look. On an oak table lies a real old newspaper, and over its lower edge a white sheet that looks empty; the camera reads the news item, comes down to the blank sheet, and as the light sinks low raised dots come up on it; later one lamp lights the note alone. For a secret message, a forbidden love, words for a blind reader. Tall video only. The note is drawn: say so in the description, and never say that its dots are the message's true text.

`web_data` shape:

```json
{"required":["set","start"],"properties":{"set":{"type":"string","enum":["helen-keller"],"description":"the folder of pictures under `assets/braille-note/`. `helen-keller`: the Lowell Sun of 18 November 1916, and `a little island of joy` in braille. Another story draws its own set with `scripts/braille-note/scene.py`"},"start":{"type":"string","enum":["day","risen"],"description":"`day`: daylight, and the sheet looks empty; `risen`: the light is low and the dots stand, for a second scene of the same video"}}}
```

Ids:

Actions:
- `look` (targets: none): nothing new comes: the camera goes on slowly towards the table. For the scene's first words when nothing happens yet
- `read` (targets: none): the camera goes to the news item, which stays in full light while the rest gets darker, in 1.8 seconds. Put it on the word that names the newspapers
- `blank` (targets: none): the camera leaves the news item and comes down to the white sheet, which looks empty, in 2 seconds. Put it on the word that says somebody could not speak, was sent away or said nothing
- `feel` (targets: none): the light sinks low across the table and the raised dots come up on the sheet, line after line, in 4.2 seconds. Put it on the word that names the note
- `lamp` (targets: none): the table goes dark and one warm pool of lamp light stays on the note, in 2.8 seconds. Put it on the word that says what stayed when all was over

```json
{"template":"braille_note","header":"Braille note","web_data":{"set":"helen-keller","start":"day"},"animations":[{"animation":1,"events":[{"action":"read","targets":[]}]},{"animation":2,"events":[{"action":"blank","targets":[]}]},{"animation":3,"events":[{"action":"feel","targets":[]}]}]}
```

## `breakdown`

Use for: one thing split into the parts it is made of: a task into what it tests, a product into its modules, a goal into its steps. The whole stands on top, a line runs down to each part, and each part is a card with a name, a short note and up to three small points. Leave the icons out: a video shows none. Set `arcade` for the 8-bit look (pixel letters, square corners, hard shadows, a level number on each part), wide video only.

`web_data` shape:

```json
{"required":["whole","parts"],"properties":{"whole":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":28},"icon":{"type":"string","maxLength":4},"note":{"type":"string","maxLength":60}}},"parts":{"type":"array","minItems":2,"maxItems":5,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":22},"icon":{"type":"string","maxLength":4},"note":{"type":"string","maxLength":48},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the card's colour (its border, its ground and its points); give each part the colour it has elsewhere in the lesson, or leave it out for one colour after another"},"points":{"type":"array","maxItems":3,"items":{"type":"string","minLength":1,"maxLength":30}}}}},"camera_zoom":{"type":"number","minimum":0,"maximum":2.5,"description":"the camera zooms in on each card as it comes, moves to the next while staying zoomed, and zooms out at the end to hold the whole picture a moment; 1.5 when left out"},"arcade":{"type":"boolean"},"level_numbers":{"type":"boolean","description":"shown when left out; false hides the level number of the arcade look"}}}
```

Ids:
- whole: whole.id
- part: parts[].id

Actions:
- `show` (targets: the whole's id and the parts' ids): the whole pops in; each part's line grows down from it, then its card pops in with its icon and points Event settings, optional: `seconds` (how long a part takes, 0.8 s without it), `step` (gap between the parts, 0.8 s without it).
- `highlight` (targets: part ids): rings the named parts; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"breakdown","header":"Breakdown","web_data":{"whole":{"id":"app","title":"Build an app","note":"a purchase-request app"},"parts":[{"id":"process","title":"The process","note":"many branches","points":["amount","category"]},{"id":"api","title":"The API","note":"the back end"},{"id":"ui","title":"The UI","note":"the pages"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["app","process","api","ui"]}]},{"animation":2,"events":[{"action":"highlight","targets":["process"]}]}]}
```

## `brush_photo`

Use for: one photo that stays on the screen while the voice says more than the photo shows, so the photo is never a still: a brush draws over it at the words, in the look's accent colour, as a hand would, stroke by stroke, a mark taking 0.6 to 1.2 s. `circle` rings a thing in the photo (a face, a sign, a car), `underline` draws a line under a box (a name on a poster, a title card), `scribble_note` writes one short word beside a box, in big hand-writing a phone reads (letters at least 64 px high), only a word the voice does not say at that moment (a year, a place, an age), and `paint_in` brings the photo in at the start by a few broad brush strokes instead of a fade. A mark stays until the next ones replace it: at most 2 marks show at once, and a new word takes the word before it away, so the photo never fills up. Needs the photo as one of the request's pictures (`resource:<file>`) and the box of every thing the marks name, which you read off the photo yourself. Fits a biography's photo told over several sentences, a film still whose title card or face the narration points at, a poster, a sign, a plaque. The photo fills the tall frame as far as the marks let it, pushes in slowly toward the marked things, and is never drawn over 1.25 screen pixels per photo pixel. When the voice moves on to another photo inside the scene (one film after the next in a biography), give `photos` instead of `src`: each photo starts at an animation, comes in by a cut or painted in by the brush, fills the tall frame and pushes in, and each mark is drawn on the photo on screen at its animation. For one group photo toured face by face use `face_tour`; for many whole photos told one after another, each with its year, use `film_reel`; for a portrait with nothing to point at use `picture`.

`web_data` shape:

```json
{"properties":{"src":{"type":"string","description":"the one photo of the whole scene, `resource:<file>`: one of the request's pictures; the boxes of the spots are read off this very picture. Give either `src` (one photo for the scene) or `photos` (several, one after another), never both"},"photos":{"type":"array","minItems":2,"maxItems":6,"description":"use this in place of `src` when the voice moves from one photo to the next inside the scene (from one film to the next, from a young face to an old one): each photo starts at an animation, the first at animation 1, and the photo on screen changes there. Every photo fills the tall frame the way a single photo does and pushes in from its own start. A mark (`circle`, `underline`, `scribble_note`) is drawn on the photo that is on screen at the mark's animation, and goes away when the photo changes. Put a `paint_in` first in the animation where a photo starts to have the brush paint that photo in over the one before; leave it out and the photo is cut in at its animation's start. With `photos`, `keep` is given inside each photo and not at the top","items":{"required":["src","from_animation"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures; the boxes of the spots this photo shows are read off this very picture"},"from_animation":{"type":"integer","minimum":1,"description":"the animation where this photo comes on screen: the first photo's is 1, and each next one's is higher than the one before. A photo stays until the next photo's animation, or the scene's end"},"keep":{"type":"array","minItems":0,"maxItems":3,"description":"boxes of text burned into this photo (a film's credit, a sign) that the camera must keep whole in the frame, as the scene's `keep` does for a single photo. Leave it out when this photo has no such text","items":{"required":["x","y","w","h"],"properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's height"},"w":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's width as a share of the photo's width, the whole line of text"},"h":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's height as a share of the photo's height, with the letters' shadows"}}}},"focus":{"required":["x","y"],"description":"the point of this photo the push-in centres on when no mark and no text to keep fixes where the photo stands: the face or the thing the words are about. A photo wider than the tall frame is shown with this point in the middle. Middle of the photo when left out","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the point's place as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the point's place as a share of the photo's height"}}}}}},"keep":{"type":"array","minItems":0,"maxItems":3,"description":"boxes of text burned into the photo (a film's credit, a sign, a plaque) that the camera must keep whole in the frame, never cut at an edge: the photo is not zoomed past the point where every one of them shows complete, so it may be smaller on the screen. Give the box of the whole line of words. Leave it out when the photo has no such text. For a scene of `photos` give each photo its own `keep` instead","items":{"required":["x","y","w","h"],"properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's height"},"w":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's width as a share of the photo's width, the whole line of text"},"h":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's height as a share of the photo's height, with the letters' shadows"}}}},"spots":{"type":"array","minItems":0,"maxItems":8,"description":"the things in the photo the brush may circle, underline or write beside, each with its box; the events choose which and when. Leave it out for a scene that only paints the photo in. In a scene of `photos` a spot's box is read off the photo that is on screen at the animation of the mark that names it, so give each photo's things their own spots and never name one spot on two photos","items":{"required":["id","x","y","w","h"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"x":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's width: 0 the left edge, 1 the right edge"},"y":{"type":"number","minimum":0,"maximum":1,"description":"where the box starts, as a share of the photo's height: 0 the top edge, 1 the bottom edge"},"w":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's width as a share of the photo's width"},"h":{"type":"number","minimum":0.01,"maximum":1,"description":"the box's height as a share of the photo's height"},"person":{"type":"boolean","description":"true when the box is a person's face, from the hairline down to the chin and from ear to ear: a `circle` then goes round the whole head, with the hair, the ears, the chin and the neck inside the ring, and never across the face. Leave it out for anything that is not a face"},"note":{"type":"string","maxLength":16,"description":"the one short word or number `scribble_note` writes beside this box: a year, a place, an age; never a word the voice says at that moment, since the subtitles show those. Only needed when a `scribble_note` names this spot"}}}}}}
```

Ids:
- spot: spots[].id

Actions:
- `circle` (targets: one spot id): the brush circles the named box, a little more than once, as a hand would. Put it on the words that name the thing: its stroke is drawn while they are said Event settings, optional: `seconds` (how long the stroke takes, 0.95 s without it).
- `underline` (targets: one spot id): the brush draws a line under the named box, a little longer than the box: for a name, a title or a line of words in the photo Event settings, optional: `seconds` (how long the stroke takes, 0.65 s without it).
- `scribble_note` (targets: one spot id): the brush writes the spot's `note` beside its box, in big hand-writing whose letters are at least 64 px high in the tall frame; a new note takes the one before it away. The note says what the voice leaves out (a year, a place, an age), never a word the voice says at that moment Event settings, optional: `seconds` (how long the writing takes, 0.9 s without it).
- `paint_in` (targets: none): the photo is not there at first; 5 broad brush strokes sweep over it from side to side, top to bottom, and leave the photo painted in. Put it on the scene's first event: no mark can come before it. In a scene of `photos`, put it first in the animation where a later photo starts (its `from_animation`): the 5 strokes then paint that photo in over the photo before, which stays under the brush until the painting is done Event settings, optional: `seconds` (how long the painting takes, 1.7 s without it).

```json
{"template":"brush_photo","header":"Brush photo","web_data":{"src":"sample:example-poster.jpg","keep":[{"x":0.16,"y":0.54,"w":0.68,"h":0.09}],"spots":[{"id":"face","x":0.395,"y":0.16,"w":0.115,"h":0.21,"person":true,"note":"age 38"},{"id":"title","x":0.395,"y":0.545,"w":0.14,"h":0.078,"note":"1971"}]},"animations":[{"animation":1,"events":[{"action":"paint_in","targets":[]}]},{"animation":2,"events":[{"action":"circle","targets":["face"]}]},{"animation":3,"events":[{"action":"underline","targets":["title"]}]},{"animation":4,"events":[{"action":"scribble_note","targets":["face"]}]}]}
```

## `card_quote`

Use for: the opening of a video that starts on a person's own words, in the playing card look: the person's court card is thrown on a pale green cloth in the light of a window; it holds their photo over a white field, and there each word comes up out of the paper in ink while the voice says it. No subtitles are burned over this scene, so the words stand once on the screen. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), the head large, and the words as they are spoken. In any other look use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, with no paper rim round it; the card shows a part nearly as wide as it is high, with the face whole"},"words":{"type":"string","minLength":2,"maxLength":170,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"rank":{"type":"string","enum":["K","Q","J","A"],"description":"the person's own card in the whole video: K for a man, Q for a woman, J for somebody young. Left out: K"},"suit":{"type":"string","enum":["spade","heart","diamond","club"],"description":"the same suit the person has on every card of the video. Left out: spade"},"still":{"type":"boolean","description":"true for the card that brings the words back at the end of the video: it lies there with every word printed, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `print` (targets: none): the person's words come up on the card one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"card_quote","header":"Card quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great.","rank":"Q","suit":"heart"},"animations":[{"animation":1,"events":[{"action":"print","targets":[]}]}]}
```

## `card_table`

Use for: a part of a story told over photos, in the playing card look: a pale green cloth in the light of a window, and on it real cards with a photo each. A card is dealt alone (`deal`), a second one is laid beside it (`join`), leans on it (`lean`), leaves (`leave`) or is turned face down or up (`turn`); the camera comes near to one of two (`look`). Up to 14 empty cards are dealt face down as open fans (`fan`) and turned, every one blank (`reveal`), for people who never answered; the daylight goes (`dim`) and comes back (`light`). People are court cards that keep their rank and suit in the whole video; a place or a thing has none. Subtitles stand under the cards. Tall video only. One scene can hold a whole story, up to 32 cards. Needs photos as the request's pictures (`resource:<file>`). For a film clip use `footage_mix`; for photos on no cards use `footage_mix` or `year_ruler`.

`web_data` shape:

```json
{"required":["cards"],"properties":{"cards":{"type":"array","minItems":1,"maxItems":32,"description":"the cards in the order the voice tells them","items":{"required":["id"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures; the card shows a tall part of it, 2 wide to 3 high, with the face whole. Leave it out for a card that is empty"},"rank":{"type":"string","enum":["K","Q","J","A"],"description":"for a person: K for a man, Q for a woman, J for somebody young, the same on every card of that person. Leave it out for a place, a thing or several people"},"suit":{"type":"string","enum":["spade","heart","diamond","club"],"description":"the suit of that person in the whole video; people who belong together share a colour. It shows only beside a rank"},"face_down":{"type":"boolean","description":"true: the card lands with its back up, and a `turn` shows its photo at the word that names it"}}}},"fan_count":{"type":"integer","minimum":2,"maximum":14,"description":"the number the voice says, of people or things that never answered or are missing; up to 7 lie in one open fan, more in two. Only with `fan`"}}}
```

Ids:
- card: cards[].id

Actions:
- `deal` (targets: one card id): whatever lies there is taken away and the card lands in the middle, large, as its word is said. The scene's first card is thrown at the scene's start
- `join` (targets: one card id): the card lands over the lying one and the camera shows both; when two lie there already, the upper one is taken first. A card that left can come back with it
- `lean` (targets: one card id): the upper of two cards slides down in 1.6 seconds until it touches the other and leans on it: for closeness. At least a second after its `join`
- `leave` (targets: one card id): the card slides off the table in 1.7 seconds: for a journey or a parting; the other one stays where it lies
- `turn` (targets: one card id): a card that lies face up is turned face down, slowly: for a death or an end; one that lies face down is turned up and shows its photo
- `look` (targets: one card id): the camera comes near to the card, for a sentence about that person alone; the next `turn`, `lean` or `join` shows both again
- `fan` (targets: none): the table is cleared and `fan_count` cards are dealt face down, one every 0.16 seconds, as one or two open fans. Put it on the first word of the sentence that names the number
- `reveal` (targets: none): the cards of the fan are turned one after the other within 2 seconds, and nothing stands on any. At least 3.5 seconds after a `fan` of 14
- `dim` (targets: none): the light on the table goes down to the last light of an evening in 3 seconds and stays so
- `light` (targets: none): the light on the table is full again after 1.6 seconds

```json
{"template":"card_table","header":"Card table","web_data":{"cards":[{"id":"son","src":"sample:example-young-tall.jpg","rank":"J","suit":"spade"},{"id":"mother","src":"sample:example-later-tall.jpg","rank":"Q","suit":"heart","face_down":true}],"fan_count":5},"animations":[{"animation":1,"events":[{"action":"deal","targets":["son"]},{"action":"join","targets":["mother"],"at":0.6}]},{"animation":2,"events":[{"action":"turn","targets":["mother"],"at":0.2},{"action":"lean","targets":["mother"],"at":0.7}]},{"animation":3,"events":[{"action":"fan","targets":[]},{"action":"reveal","targets":[],"at":0.8}]}]}
```

## `cell_farewell`

Use for: the moment the voice tells that the person the video is about died, in the cell wall look: the camera is close on the print on the wall; at `remember` it draws back through the open door, the cell is empty, its bunk is stripped, the sun stands in it, and the name and the years are scratched under the picture that stayed. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `sheet_farewell`, `march_farewell`, `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait at least 800 px wide; the print shows it with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the video says it"}}}
```

Ids:

Actions:
- `remember` (targets: none): the camera goes from the face back through the open door in about three seconds, then the name and the years are scratched under the picture. Put it on the words of the death

```json
{"template":"cell_farewell","header":"Cell farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]}]}
```

## `cell_night`

Use for: words that tell of somebody's time in a cell, when no photo shows it: the camera looks at an empty bunk while the light of a barred window moves over it from dawn to day; at `count` the days are scratched into the wall one after the other, and at `pills` a glass of pills comes to lie on the blanket. No person is shown. Tall video only. Needs no picture.

`web_data` shape:

```json
{"required":["days"],"properties":{"days":{"type":"integer","minimum":1,"maximum":20,"description":"how many days or nights the voice tells of, one stroke each; they need a `count` event"}}}
```

Ids:

Actions:
- `count` (targets: none): the strokes are scratched into the wall, one for each day, in half a second to three seconds. Put it on the words that say how long it was
- `pills` (targets: none): a brown glass of pills lands on the blanket in half a second, some of them rolled out of it. Put it on the word that names them, only when the voice speaks of pills
- `morning` (targets: none): until this event the cell lies in the pale light before sunrise; then the sun comes through the barred window onto the wall and the bunk in about two and a half seconds. Put it on the words that say the night is over, or that tell of help

```json
{"template":"cell_night","header":"Cell night","web_data":{"days":3},"animations":[{"animation":1,"events":[{"action":"count","targets":[]}]},{"animation":2,"events":[{"action":"pills","targets":[]}]},{"animation":3,"events":[{"action":"morning","targets":[]}]}]}
```

## `cell_quote`

Use for: a person's own words in the cell wall look: the portrait is a print taped to the painted wall of a cell, the camera is close on the face while the narrator leads in to the words and draws back at `open`; at `write` the words are scratched into the wall line by line while the voice speaks them, then the name under the print. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `march_quote`, `sheet_quote`, `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","lines"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, at least 600 px wide; the print shows it with the face whole"},"lines":{"type":"array","minItems":1,"maxItems":5,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks: two to three words to a line, at most 14 letters, so that the letters stay large","items":{"type":"string","maxLength":18}},"who":{"type":"string","maxLength":24,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face to the wall in about two seconds. Put it on the last words before the quotation
- `write` (targets: one of the names words and who): `words`: the lines are scratched one after the other over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name is scratched under the print

```json
{"template":"cell_quote","header":"Cell quote","web_data":{"src":"sample:example-photo.jpg","lines":["I would do","it all again."],"who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"write","targets":["words"]}]},{"animation":3,"events":[{"action":"write","targets":["who"]}]}]}
```

## `cell_wall`

Use for: the opening of a video about somebody who stood by people in prison or people others forgot, in the cell wall look: the portrait is a print taped to the painted wall of a cell in morning light; the camera is close on the face first and draws back at `open`; a name and a title are scratched into the wall under it (`name`, `title`); at `leave` the camera goes out through the door, the door of bars slides shut, and the cells beside and above it are seen with the same person on their walls. It says that others hung the picture there, so never use it as the cell of the person on it. Tall video only. Needs one portrait as the request's picture (`resource:<file>`), and up to eight more for the other cells. Other looks have `march_rise`, `sheet_secret`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a portrait at least 700 px wide; the print shows it with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name, scratched under the print, as the voice says it; it needs its own `name` event"},"title":{"type":"string","maxLength":26,"description":"the song or the work, scratched under the name on one or two lines, as the voice says it; it needs its own `title` event"},"others":{"type":"array","maxItems":8,"description":"other photos of the same person for the cells seen at `leave`, the nearest cells first; cells with no photo show counted days alone","items":{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: another photo of the same person, at least 200 px wide"}}}}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face to the wall in about two seconds. Put it early in the first sentence; left out, it draws back in time for the first words
- `name` (targets: none): the name is scratched into the wall under the print in about a second. Put it on the word that says it
- `title` (targets: none): the title is scratched under the name in one to two and a half seconds. Put it on the words that say it, at least 1.5 seconds after `open`
- `leave` (targets: none): the camera goes back through the open door in about three seconds, the door slides shut, and the cells round it are seen. Put it on the words that tell of the many, once every word on the wall has been read

```json
{"template":"cell_wall","header":"Cell wall","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","title":"Home Again","others":[{"src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"name","targets":[]},{"action":"title","targets":[],"at":0.5}]},{"animation":3,"events":[{"action":"leave","targets":[]}]}]}
```

## `chalk_drawing`

Use for: the one idea behind something, explained with shapes: things are drawn in chalk on a blackboard as the voice names them, moved to another place, ringed, or wiped away with a felt eraser. Each thing is a small drawing of its own, and one drawing can stand there many times (twenty teeth, twelve coins). Choose it when a change of shapes explains the idea better than words: what is there, what is missing, what goes where. For words, formulas and diagrams of words use `chalkboard`; for the real thing use a photo or a film; never for a person's face.

`web_data` shape:

```json
{"required":["drawings"],"properties":{"drawings":{"type":"array","minItems":1,"maxItems":12,"description":"the things on the board. One that no `draw` names stands there from the scene's start","items":{"required":["id","strokes","x","y","size"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"strokes":{"type":"array","minItems":1,"maxItems":30,"description":"the lines of the drawing in the order the hand draws them, each an SVG path in a box of 100 by 100 (0 0 is its top left corner): `M 10 90 C 10 20, 90 20, 90 90`. A few sure lines, the outline first, so that anybody names the thing at once","items":{"type":"string","pattern":"^\\s*M[-+0-9.,eE\\sMmLlHhVvCcSsQqTtAaZz]+$","maxLength":1200}},"x":{"type":"number","minimum":0,"maximum":100,"description":"the middle of the drawing: 0 is the left edge of the part a phone shows, 100 the right one"},"y":{"type":"number","minimum":0,"maximum":100,"description":"the middle of the drawing: 0 is the top, 100 the line over the subtitles"},"size":{"type":"number","minimum":4,"maximum":130,"description":"the side of its box of 100 by 100, in hundredths of the board's width"},"colour":{"type":"string","enum":["white","yellow","pink","blue","green","orange"],"description":"white when left out; one other colour for the one thing that matters"},"shaded":{"type":"boolean","description":"true hatches the inside of the first stroke, which must be a closed shape (ends with Z)"},"copies":{"required":["count","columns"],"description":"the drawing stands there `count` times, in rows of `columns`, the whole block round x and y. An action can name single ones by their `numbers`, counted from 1, row by row; a copy no `draw` ever names stands there from the start","properties":{"count":{"type":"integer","minimum":2,"maximum":40},"columns":{"type":"integer","minimum":1,"maximum":12},"gap":{"type":"number","minimum":0.9,"maximum":3,"description":"from the middle of one to the middle of the next, in sizes of the drawing; 1.15 when left out"}}}}}},"words":{"type":"array","maxItems":6,"description":"a few words beside the drawings, in any language; Arabic is written from the right","items":{"required":["id","text","x","y"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","minLength":1,"maxLength":24},"x":{"type":"number","minimum":0,"maximum":100,"description":"its middle"},"y":{"type":"number","minimum":0,"maximum":100,"description":"its middle"},"size":{"type":"number","minimum":6,"maximum":30,"description":"the height of its letters, in hundredths of the board's width"},"colour":{"type":"string","enum":["white","yellow","pink","blue","green","orange"]}}}}}}
```

Ids:
- drawing: drawings[].id
- word: words[].id

Actions:
- `draw` (targets: ids of drawings and words, in the order they are drawn): the chalk draws each one stroke by stroke; the copies of a drawing come one after the other, row by row. A thing that was wiped away can be drawn again
- `erase` (targets: ids of drawings and words): a felt eraser goes over each one and wipes it off; a pale smear stays, as on a real board
- `move` (targets: ids of drawings and words): each one slides to `x` and `y`, both always given, and stays there; several targets keep their places to each other
- `ring` (targets: ids of drawings and words): one chalk ring is drawn round all of them together, and stays

```json
{"template":"chalk_drawing","header":"Chalk drawing","web_data":{"drawings":[{"id":"coins","strokes":["M 50 8 C 76 8, 92 26, 92 50 C 92 76, 74 92, 50 92 C 24 92, 8 74, 8 50 C 8 24, 26 8, 50 8 Z","M 50 22 C 66 22, 78 34, 78 50 C 78 66, 66 78, 50 78 C 34 78, 22 66, 22 50 C 22 34, 34 22, 50 22"],"x":50,"y":40,"size":17,"copies":{"count":12,"columns":4}}],"words":[{"id":"lost","text":"Spent","x":50,"y":84,"size":14,"colour":"yellow"}]},"animations":[{"animation":1,"events":[{"action":"draw","targets":["coins"],"seconds":2.5}]},{"animation":2,"events":[{"action":"ring","targets":["coins"],"numbers":[9,10,11,12]},{"action":"erase","targets":["coins"],"numbers":[1,2,3,4],"at":0.6}]},{"animation":3,"events":[{"action":"draw","targets":["lost"]}]}]}
```

## `chalkboard`

Use for: a teacher writing on a real school chalkboard, stroke by stroke at a hand's pace: the scene's title, words (each alone, in a chalk box or circle, its meaning written small beneath), arrows between them and a sentence or two with a line under it, every piece in a chalk colour; the board carries over from scene to scene, so what earlier scenes wrote is already on it and a scene writes only what it teaches; for a lesson's words and sentences, a grammar rule, a vocabulary set or a small chain of ideas; a cell may hold a hand-written formula (a fraction, a power, a root, a small matrix, a sum, an integral, a limit, a Greek letter, a comparison sign) for a maths lesson; the board may be several screens wide (`parts`), the camera gliding from one part to the next; a figure with angles and lengths built like a ruler and compass drawing (a triangle, a circle, Pythagoras) is the `geometry` template's.

`web_data` shape:

```json
{"required":["cells"],"properties":{"title_written":{"type":"boolean","description":"true when the teacher writes the scene's title (the header) and its line at the start, as the first scene of a lesson does; false or left out when the title is already on the board"},"underline":{"type":"string","pattern":"<colour2>","description":"the colour of the chalk line under the scene's title (the header); leave it out for no line"},"clean_board":{"type":"boolean","description":"true when this scene starts on a wiped board (a long lesson's next word, after the earlier words filled the board): nothing earlier is on it, and this scene and the ones after it share a board of their own; give `title_written` true with it, since the title is gone too; false or left out to go on writing on the board as the last scene left it"},"writing_speed":{"type":"number","minimum":0.5,"maximum":2,"description":"how fast the chalk writes and draws (0.5 half as fast, 2 twice as fast): slower for a lesson for slow readers, faster for a recap; the program still speeds a scene up when it could not finish otherwise"},"chalk_width":{"type":"number","minimum":0.5,"maximum":2,"description":"multiplies the thickness of every chalk line (0.5 thin, 2 thick); thicker for a small screen, thinner for a long formula"},"camera_glide_seconds":{"type":"number","minimum":1,"maximum":6,"description":"how long the camera glides from one part of a wide board to the next (`parts`); shorter when the animation is short, longer for a calm lesson"},"chalk_dust":{"type":"boolean","description":"false leaves out the specks of chalk dust that fall from the hand, for a cleaner picture"},"board_colour":{"enum":["green","black","blue_grey"],"description":"the board's colour: green (the school board as it is), black, or blue-grey, the same photo in another colour; set it in the first scene of a board, and the later scenes of that board follow"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word, sentence and title on the board (small 0.85, large 1.25 of the usual); the board still shrinks what does not fit; set it in the first scene of a board, and the later scenes of that board follow"},"pointer_colour":{"type":"string","pattern":"<colour2>","description":"the colour of the presenter's pointer dot (a chalk name or #rrggbb); red when left out; change it when red is lost on a pink or orange chalk"},"parts":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","maxLength":20},"description":"a board bigger than the screen: its parts from left to right, each one screen wide, named by you (`[\"rules\", \"plural\"]`); every scene of a video lists the same parts in the same order; a cell or sentence names its part with `part`; left out for a board of one screen"},"part_titles":{"type":"object","maxProperties":4,"additionalProperties":{"type":"string","maxLength":22},"description":"the heading written at the top of each part other than the one the scene starts on (that one carries the scene's title), by part name (`{\"plural\": \"Plural\"}`); a part left out here is headed with its own name"},"starts_on":{"type":"string","maxLength":20,"description":"the part the camera looks at when the scene starts, the one the previous scene ended on; the scene's title is written at the top of it; the first part when left out"},"cells":{"type":"array","maxItems":8,"items":{"required":["id","stage"],"anyOf":[{"required":["text"]},{"required":["math"]},{"required":["chart"]},{"required":["plot"]}],"properties":{"id":{"type":"string"},"text":{"type":"string","maxLength":22,"description":"the word or short phrase, written large; Latin letters (English, German, Turkish, French, Spanish); give `text` or `math`, not both"},"math":{"type":"string","maxLength":90,"description":"a formula instead of a word, written stroke by stroke in a part of LaTeX: `\\frac{a + b}{2}`, `x^{2}`, `a_{1}`, `\\sqrt{x + 4}`, `\\sqrt[3]{8}`, a 2x2 or 3x3 matrix `\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}` (`bmatrix` for square brackets), `\\sum_{i=1}^{n} i`, `\\prod`, `\\int_{0}^{1} x \\, dx`, `\\lim_{x \\to 0}`, the signs`\\times`, `\\div`, `\\cdot`, `\\pm`, `\\le`, `\\ge`, `\\neq`, `\\approx`, `\\infty`, `\\to`, `\\cdots`, `\\ldots`, `90^{\\circ}`, the Greek letters `\\pi`, `\\theta`, `\\alpha`, `\\beta`, `\\gamma`, `\\delta`, `\\epsilon`, `\\zeta`, `\\eta`, `\\kappa`, `\\lambda`, `\\mu`, `\\nu`, `\\rho`, `\\sigma`, `\\tau`, `\\phi`, `\\chi`, `\\psi`, `\\omega`, `\\Gamma`, `\\Delta`, `\\Theta`, `\\Lambda`, `\\Pi`, `\\Sigma`, `\\Phi`, `\\Omega`, `\\partial`, `\\nabla`, `\\oint`, `\\iint`, `f'(x)`, sets and logic `\\in`, `\\notin`, `\\subset`, `\\subseteq`, `\\cup`, `\\cap`, `\\setminus`, `\\emptyset`, `\\forall`, `\\exists`, `\\neg`, `\\Rightarrow`, `\\Leftarrow`, `\\iff`, `\\leftarrow`, `\\mapsto`, `\\equiv`, `\\sim`, `\\mp`, `\\perp`, `\\angle`, tall brackets `\\left( \\frac{1}{n} \\right)^{n}` (also `\\left[`, `\\left|`, `\\left\\{`, `\\left\\|`), `\\binom{n}{k}`, `\\|v\\|`, `\\vec{v}`, `\\hat{x}`, `\\bar{x}`, `\\overline{AB}`, `\\dot{x}`, `\\tilde{x}`, `\\mathbb{R}`, a determinant `\\begin{vmatrix} a & b \\\\ c & d \\end{vmatrix}`, cases `\\begin{cases} x & x \\ge 0 \\\\ -x & x < 0 \\end{cases}`, `\\sin`, `\\log`, `\\det`, and the plain characters 0-9 a-z A-Z + - = < > ( ) [ ] | ! % / . , : (a real minus; `|x|` is an absolute value); the parts nest (`\\frac{x^{2}}{\\sqrt{y}}`); any other command is written as its letters"},"plot":{"description":"a diagram drawn from its pieces, for one no `chart` kind covers: axes with names and ticks, then areas, bars, circles, arcs, points, lines, curves, angles, words and cluster rings; every piece may name its `step` (2, 3 ...), written by an event naming `<cell id>:<step>`, so the voice explains it piece by piece; give `text`, `math`, `chart` or `plot`, one of them","properties":{"axes":{"enum":["2d","3d","1d","none"],"description":"2d: x and y axes crossing at 0; 3d: z up, y to the right, x towards the viewer as in a school book (x is drawn down and to the left, so a step along x undoes part of a step up or right and an arrow can fold onto another: give x the direction with the smallest numbers, and a range about twice its largest value, so its steps stay short); 1d: a number line (points at [x, 0]); none: no axes (a triangle, a graph of nodes, a pie); 2d when left out"},"equal":{"type":"boolean","description":"one unit is as long on x as on y, so a circle stays round; on when there are no axes, off otherwise"},"x":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"description":"the x axis from, to (`[-1, 6]`); from the points with a margin when left out"},"y":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"description":"the y axis from, to"},"z":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"description":"the z axis from, to (3d)"},"labels":{"type":"array","items":{"type":"string","maxLength":12},"maxItems":3,"description":"the axes' names, x then y then z, each read as a formula (`t`, `v(t)`, `\\theta`); x, y, z when left out; an empty name writes none"},"ticks":{"anyOf":[{"type":"boolean"},{"type":"array","items":{"type":"boolean"},"maxItems":3}],"description":"a small mark at each whole number (or every 2, 5, 10 ... so there are at most 6) with its number; `[false, true]` numbers only the y axis; on for 2d, off for 3d when left out"},"areas":{"type":"array","maxItems":4,"description":"a shaded region, hatched in chalk inside its outline: the area under a curve, one side of a line, the shared part of two sets","items":{"required":["through"],"properties":{"through":{"type":"array","minItems":3,"maxItems":80,"items":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"description":"the outline's corners in order"},"colour":"<colour>","step":"<step>"}}},"bars":{"type":"array","maxItems":12,"description":"upright bars standing on the x axis: a bar chart, a histogram","items":{"required":["at","height"],"properties":{"at":{"type":"number","description":"the middle of the bar on x"},"height":{"type":"number"},"width":{"type":"number","description":"0.7 when left out"},"name":{"type":"string","maxLength":12,"description":"written under it"},"value":{"type":"string","maxLength":10,"description":"written on top of it"},"colour":"<colour>","step":"<step>"}}},"circles":{"type":"array","maxItems":10,"description":"circles: a unit circle, a set of a Venn diagram, a node of a network","items":{"required":["centre","radius"],"properties":{"centre":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"radius":{"type":"number"},"name":{"type":"string","maxLength":12},"colour":"<colour>","step":"<step>"}}},"arcs":{"type":"array","maxItems":8,"description":"a piece of a circle from one angle to another, in degrees counted from the x axis anticlockwise; `sector` draws its two radii too (a pie slice)","items":{"required":["centre","radius","from","to"],"properties":{"centre":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"radius":{"type":"number"},"from":{"type":"number"},"to":{"type":"number"},"sector":{"type":"boolean"},"name":{"type":"string","maxLength":12,"description":"written outside its middle, read as a formula (`\\theta`)"},"colour":"<colour>","step":"<step>"}}},"angles":{"type":"array","maxItems":6,"description":"an angle's arc at a corner between two other points; `right` draws the small square of a right angle","items":{"required":["at","from","to"],"properties":{"at":{"anyOf":[{"type":"string"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"from":{"anyOf":[{"type":"string"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"to":{"anyOf":[{"type":"string"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"right":{"type":"boolean"},"name":{"type":"string","maxLength":12,"description":"read as a formula (`\\alpha`, `60^{\\circ}`)"},"colour":"<colour>","step":"<step>"}}},"texts":{"type":"array","maxItems":12,"description":"a word or short formula anywhere on the diagram (a share, an equation, a name), centred on `at`: give it a point in empty space beside the line it names, never on a line, an axis or an arrow's tip, or the line strikes through it","items":{"required":["at","text"],"properties":{"at":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":3},"text":{"type":"string","maxLength":24,"description":"read as a formula"},"size":{"type":"number","description":"against the diagram's writing, 0.6 when left out"},"anchor":{"enum":["centre","left","right"]},"colour":"<colour>","step":"<step>"}}},"guides":{"type":"boolean","description":"3d only: thin lines from each point down to the floor and back to the two floor axes, so its place reads; on when left out"},"points":{"type":"array","maxItems":40,"description":"the points, each a chalk dot","items":{"required":["at"],"properties":{"at":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":3,"description":"where it stands: [x, y], or [x, y, z] in 3d"},"name":{"type":"string","maxLength":12,"description":"its name, written beside it and used by `lines` (`A`, `P_1`)"},"group":{"type":"string","maxLength":12,"description":"the cluster it belongs to; it takes that cluster's chalk"},"open":{"type":"boolean","description":"a ring instead of a dot: an end an interval leaves out"},"colour":"<colour>","step":"<step>"}}},"lines":{"type":"array","maxItems":12,"description":"straight lines through points, in order: a segment, a polygon (repeat the first point to close it) or a vector (`arrow`)","items":{"required":["through"],"properties":{"through":{"type":"array","minItems":2,"maxItems":12,"items":{"anyOf":[{"type":"string"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":3}]},"description":"point names (`[\"A\", \"B\", \"C\", \"A\"]`) or coordinates (`[[0, 0], [3, 2]]`)"},"arrow":{"type":"boolean","description":"an arrow head at its last point: a vector"},"name":{"type":"string","maxLength":20,"description":"written beside its last stretch, read as a formula (`\\vec{a}`, `y = 2x + 1`)"},"colour":"<colour>","step":"<step>"}}},"curves":{"type":"array","maxItems":4,"description":"smooth curves through points: a function's graph (`y = x^2` as about 9 points along it), a fitted line, a path","items":{"required":["through"],"properties":{"through":{"type":"array","minItems":2,"maxItems":40,"items":{"anyOf":[{"type":"string"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":3}]}},"name":{"type":"string","maxLength":16,"description":"written at its end, read as a formula (`y = x^{2}`)"},"colour":"<colour>","step":"<step>"}}},"clusters":{"type":"array","maxItems":6,"description":"groups of points ringed in their own chalk: the clusters of a scatter plot, the classes of a data set","items":{"required":["group"],"properties":{"group":{"type":"string","maxLength":12,"description":"the `group` its points carry"},"name":{"type":"string","maxLength":12,"description":"written beside the ring"},"colour":"<colour>","step":"<step>"}}}}},"chart":{"required":["kind"],"description":"a ready-made diagram: name its `kind` and give its numbers; the board draws it in a teacher's steps: the cell's own id writes step 1, an event naming `<cell id>:2`, `<cell id>:3` ... each next step, one per sentence that explains it. Kinds (fields: steps): bar_chart (names, values: 1 axes, then a bar a step), histogram (values, from, width: 1 axes, 2 bars, 3 the bell curve that fits them; `curve: false` leaves it out), pie_chart (names, values: 1 the circle, then a slice a step with its name and share), line_chart (names, values: 1 axes and names, 2 points, 3 line), scatter_clusters (groups, names: 1 axes, then a group's points a step, then rings round them all), regression (points: 1 axes and points, 2 the best line with its equation, 3 each point's miss), classes (a, b, names: 1 axes, 2 class a, 3 class b, 4 the line between them, 5 a's side shaded), number_line (from, to, points, interval, open: 1 line, 2 points, 3 interval), unit_circle (angle, name: 1 axes and circle, 2 the radius at the angle, 3 its cos and sin), venn (names, shared: a circle a step, then the shared part shaded), network (names, edges, directed, at: 1 nodes, then an edge a step), triangle (at, names, angles, sides: 1 the triangle, 2 its angles with the right angle's square, 3 its sides' names), normal_curve (mean, sd, shade: 1 the axis with mu and sigma, 2 the bell, 3 the shaded share, 4 its percentage), vectors (a, b, names, sum: 1 axes, 2 a, 3 b from a's tip, 4 their sum, 5 the other way round), point_3d (at, name: 1 the 3D axes, 2 the point and where it stands, 3 the arrow to it); give `text`, `math`, `chart` or `plot`, one of them","properties":{"kind":{"enum":["bar_chart","histogram","pie_chart","line_chart","scatter_clusters","regression","classes","number_line","unit_circle","venn","network","triangle","normal_curve","vectors","point_3d"]},"names":{"type":"array","items":{"type":"string","maxLength":12},"maxItems":12,"description":"the bars', slices', groups', sets', nodes' or corners' names, in order, each read as a formula"},"values":{"type":"array","items":{"type":"number"},"maxItems":12,"description":"the bars', slices' or points' numbers, in the order of `names`"},"labels":{"type":"array","items":{"type":"string","maxLength":12},"maxItems":3,"description":"the axes' names (`[\"month\", \"sales\"]`)"},"x":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"y":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"from":{"type":"number","description":"histogram: where the first bar starts; number_line: its left end"},"to":{"type":"number","description":"number_line: its right end"},"width":{"type":"number","description":"histogram: each bar's width"},"curve":{"type":"boolean"},"colour":"<colour>","groups":{"type":"array","maxItems":5,"items":{"type":"array","maxItems":12,"items":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}},"description":"scatter_clusters: each group's points"},"points":{"type":"array","maxItems":20,"items":{"anyOf":[{"type":"number"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},{"required":["at"],"properties":{"at":{"type":"number"},"name":{"type":"string","maxLength":8},"open":{"type":"boolean"}}}]},"description":"regression: the data points `[x, y]`; number_line: the numbers to mark (`3`, or `{\"at\": 3, \"name\": \"a\"}`)"},"a":{"type":"array","maxItems":12,"items":{"anyOf":[{"type":"number"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"description":"classes: class a's points; vectors: the first vector `[3, 1]`"},"b":{"type":"array","maxItems":12,"items":{"anyOf":[{"type":"number"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"description":"classes: class b's points; vectors: the second vector"},"boundary":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2},"description":"classes: two points of the line between them; halfway between the classes when left out"},"interval":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"description":"number_line: the interval's two ends"},"open":{"type":"array","items":{"type":"boolean"},"minItems":2,"maxItems":2,"description":"number_line: whether each end is left out (a ring), `[true, false]` for (a, b]"},"angle":{"type":"number","description":"unit_circle: the angle in degrees"},"name":{"type":"string","maxLength":12,"description":"unit_circle: the angle's name (`\\theta`); point_3d: the point's"},"shared":{"type":"string","maxLength":20,"description":"venn: the shared part's name (`A \\cap B` when left out)"},"edges":{"type":"array","maxItems":12,"items":{"type":"array","minItems":2,"maxItems":3,"items":{"anyOf":[{"type":"string"},{"type":"number"}]}},"description":"network: `[from, to]` or `[from, to, weight]` by the nodes' names"},"directed":{"type":"boolean","description":"network: each edge an arrow"},"at":{"anyOf":[{"type":"array","items":{"anyOf":[{"type":"number"},{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}]},"maxItems":3},{"type":"object","additionalProperties":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2}}],"description":"triangle: its three corners; point_3d: the point `[2, 3, 4]`; network: a node's place by its name (in a ring when left out)"},"angles":{"type":"array","maxItems":3,"items":{"type":"string","maxLength":12},"description":"triangle: each corner's angle name (`\\alpha`, `60^{\\circ}`); the right angle gets its square"},"sides":{"type":"array","maxItems":3,"items":{"type":"string","maxLength":12},"description":"triangle: the sides' names, from corner 1 to 2, 2 to 3, 3 to 1 (`c`, `a`, `b`)"},"mean":{"type":"number"},"sd":{"type":"number"},"shade":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"description":"normal_curve: the shaded stretch, mean minus one sd to mean plus one when left out"},"sum":{"type":"string","maxLength":20,"description":"vectors: the sum's name"},"parallelogram":{"type":"boolean","description":"vectors: draw b then a too (step 5); on when left out"},"vector":{"type":"boolean","description":"point_3d: the arrow to the point; on when left out"}}},"note":{"type":"string","maxLength":28,"description":"its meaning or translation, written small under it"},"frame":{"enum":["none","box","circle"],"description":"a chalk box or circle round the word; none when left out"},"colour":{"type":"string","pattern":"<colour2>","description":"the chalk the word and its frame are written in; white when left out; a colour of your own as `#rrggbb` when the lesson's brand colour is none of the seven names"},"mark":{"type":"string","pattern":"<colour2>","description":"the chalk the `mark` action rings it in; yellow when left out"},"underline":{"type":"string","pattern":"<colour2>","description":"the colour of a chalk line under its word or formula, written with it; none when left out"},"stage":{"type":"integer","minimum":1,"maximum":8,"description":"the step of the board it stands in, counted inside its part: stage 1 first (top of a tall board, left of a wide one); words of one stage stand side by side in a tall board and one under the other in a wide one, but the matrices and formulas of one stage stand side by side in both, at one size"},"part":"<part>","move":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":-1,"maximum":1},"description":"how far a person dragged it from the place the board gives it, across then down, as fractions of the frame's width and height (`[0.1, -0.05]`: a tenth of the width right, a twentieth of the height up); its frame, meaning, ring and arrows go with it; left out, it stands where the board puts it"},"at":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":0,"maximum":1},"description":"where a person put it on its part of the board: the middle of its word, formula or diagram (its meaning is written under it), across then down, as fractions of the frame's width and height (`[0.25, 0.4]`); it then takes no room in the rows, so adding, removing or reordering other things never moves it, and `stage` and `move` are not used; left out, the board places it"},"size":{"type":"number","minimum":0.1,"maximum":3,"description":"only with `at`: how large it is written against the board's usual word, which is 1; the studio keeps here the size a thing had when a person moved it; left out, the board chooses"}}}},"arrows":{"type":"array","maxItems":8,"items":{"required":["from","to"],"properties":{"from":{"type":"string","maxLength":40,"description":"a cell id, or a place in its matrix after a colon: `A:row 1`, `B:column 2`, `C:entry 1 2` (row, then column), `AB:matrix 2 column 1` (the second matrix of a cell that holds two)"},"to":{"type":"string","maxLength":40,"description":"a cell id or a place in its matrix, as `from`; an arrow whose `to` is the same row or column as its `from` is drawn as a soft chalk band behind that row's or column's numbers, its head past the last one; an arrow from or to one entry first rings that entry and leaves (or reaches) the ring, going round the matrix's other numbers, never through them"},"colour":{"type":"string","pattern":"<colour2>","description":"white when left out; yellow when an end names a place in a matrix"}}}},"sentences":{"type":"array","maxItems":6,"items":{"required":["id","text"],"properties":{"id":{"type":"string"},"text":{"type":"string","maxLength":56},"part":"<part>","colour":"<colour>","underline":{"type":"string","pattern":"<colour2>","description":"the colour of the chalk line under it, written with it; none when left out"},"mark":{"type":"string","pattern":"<colour2>","description":"the chalk the `mark` action underlines it in a second time; yellow when left out"},"mark_word":{"type":"string","maxLength":22,"description":"one word of the sentence, written as the sentence writes it (`du` in `Kommst du mit?`): the `mark` action then rings only that word, the one the voice points at, instead of underlining the whole sentence; left out, the whole sentence is marked"},"move":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":-1,"maximum":1},"description":"how far a person dragged it from the place the board gives it, across then down, as fractions of the frame's width and height; its lines go with it; left out, it stands where the board puts it"},"at":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":0,"maximum":1},"description":"where a person put it on its part of the board: the middle of its first line, across then down, as fractions of the frame's width and height; `move` is then not used; left out, the board places it at the foot of its part"},"size":{"type":"number","minimum":0.1,"maximum":3,"description":"only with `at`: how large it is written against the board's usual word, which is 1; the studio keeps here the size it had when a person moved it; left out, the board chooses"}}}},"drawings":{"type":"array","maxItems":12,"description":"chalk lines and strokes a person drew on the board in the studio, with a finger or a mouse; keep them as they are","items":{"required":["id","points"],"properties":{"id":{"type":"string"},"points":{"type":"array","minItems":2,"maxItems":40,"items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":0,"maximum":1}},"description":"the points the chalk runs through, across then down, as fractions of the frame's width and height on its part of the board; two points draw a straight line"},"arrow":{"type":"boolean","description":"a head at its last point; none when left out"},"colour":"<colour>","part":"<part>"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<part>`: `{"type":"string","maxLength":20,"description":"the part of the board it stands on, a name from `parts`; the first part when left out"}`
- `<colour>`: `{"type":"string","pattern":"^(white|yellow|pink|blue|green|orange|soft|#[0-9a-fA-F]{6})$"}`
- `<colour2>`: `"^(white|yellow|pink|blue|green|orange|soft|#[0-9a-fA-F]{6})$"`
- `<step>`: `{"type":["integer","string"]}`

Ids:
- cell: cells[].id
- step: cells[].id:chart|plot
- sentence: sentences[].id
- drawing: drawings[].id
- arrow: arrows[].from->to
- part: parts[]

Actions:
- `write` (targets: cell, sentence or drawing ids, in the order the teacher writes them; a diagram's later steps as `<cell id>:2`, `<cell id>:3` ...): the chalk writes each one at a hand's pace, stroke by stroke: a cell's box or circle, then its word, then its small note and its line; a sentence, then its line; a drawing along its points. Only what an event names is written in this scene: every cell, sentence, drawing and arrow no event names is on the board from the first frame, as an earlier scene left it, and makes no sound
- `arrow` (targets: arrow ids written from->to exactly as the arrow's two ends are written, as `ich->wir` or `A:row 1->A:row 1`): the chalk draws each arrow slowly from its first end to its second, with its head, so the eye follows what it joins; one along a row or down a column runs through that row's or column's entries
- `erase` (targets: arrow ids written from->to, as for `arrow`): the chalk wipes each arrow off the board over half a second: a band along a row or down a column that the next worked step no longer uses is erased before the next band is drawn, so the board shows only the pair the voice is working with; an erased arrow is gone in later scenes too. To show the same row or column again, give it a second arrow whose ends name it another way (`B:matrix 1 column 1` for `B:column 1`)
- `point` (targets: cell or sentence ids, or a place in a cell's matrix as an arrow's end names it (`A:entry 1 2`, `B:column 2`), in the order the voice names them): the presenter's red laser dot, always one small point, glides to each target and, while the voice talks about it, marks it as a teacher's hand does, never resting on a point (a dot in the middle of a matrix does not say the whole matrix is meant): it circles a whole thing, going all the way round its whole box with room to spare (a matrix with its brackets, a formula, a drawing, a row, a column or one entry of a matrix), and underlines one line of text (a word, a sentence) by sweeping to and fro along a line under it, a short glowing trail behind it so the line or the ring reads. The board chooses from the target, so give no `trace` to let a matrix, a formula or a drawing be circled and a word or a sentence underlined; give `trace` (`underline` or `circle`) only to choose the other way (`circle` a word, `underline` a formula). Several targets in one event share the rest of the animation in their order, and the dot goes off when the animation ends. It writes nothing and makes no sound: use it in an animation whose words say "this one", "here" or name a number already on the board, so the viewer looks where the voice is
- `mark` (targets: cell or sentence ids): the chalk rings a cell (or underlines a sentence a second time, or rings only its `mark_word`) in the item's `mark` colour, to point at it. It stays until the scene ends, and in the scenes after it; give `until` (the number of an animation, this one or a later one) to have the chalk wipe it off at the end of that animation, so a scene can point at one word after another
- `go` (targets: one part id: a name listed in `parts`): the camera glides to that part of the board over about 3 s, slow away and slow to rest, after the hand has finished writing; the hand writes nothing until the camera has arrived. A `write`, `arrow` or `mark` of something on another part makes the same glide by itself first, so `go` is for moving the camera without writing (to show a part, or to move on before the next animation's words). At rest the camera drifts a few pixels

```json
{"template":"chalkboard","header":"Chalkboard","web_data":{"underline":"yellow","cells":[{"id":"ich","text":"ich","note":"I","frame":"box","stage":1},{"id":"du","text":"du","note":"you","frame":"box","stage":1},{"id":"wir","text":"wir","note":"we","frame":"circle","colour":"yellow","stage":2}],"arrows":[{"from":"ich","to":"wir"},{"from":"du","to":"wir"}],"sentences":[{"id":"sum","text":"ich + du = wir","underline":"pink"}]},"animations":[{"animation":1,"events":[{"action":"write","targets":["wir"]}]},{"animation":2,"events":[{"action":"write","targets":["sum"]}]},{"animation":3,"events":[{"action":"mark","targets":["wir"]}]}]}
```

## `chapter`

Use for: a card between the parts of a video: a small label ("Part 2"), the part's name in big type, an optional line under it.

`web_data` shape:

```json
{"required":["label","title"],"properties":{"label":{"type":"string","maxLength":24},"title":{"type":"string","maxLength":32},"subtitle":{"type":"string","maxLength":60}}}
```

Ids:

Actions:
- `show` (targets: anything): on the first animation brings the card in; with target "subtitle" brings the subtitle in; a subtitle no show names comes in with the card Event settings, optional: `seconds` (how long it takes, 0.7 s without it), `step` (gap between the parts, 0.15 s without it).

```json
{"template":"chapter","header":"Chapter","web_data":{"label":"Part 2","title":"Partitions","subtitle":"how one topic is split across brokers"},"animations":[{"animation":1,"events":[{"action":"show","targets":["card"]}]},{"animation":2,"events":[{"action":"show","targets":["subtitle"]}]}]}
```

## `clipping_photo`

Use for: the moment the voice quotes a newspaper or a magazine about the person: a photo of the person fills the frame and pushes in slowly, and at the words (`clip_in`) it draws back to a print with a paper edge while a yellowed clipping with torn edges drops in under it (in a wide frame beside it), a little crooked, with the paper's name, the year and the quoted words; `clip_out` slides it away and the photo fills the frame again. Needs a photo of the person as one of the request's pictures (`resource:<file>`), the box of the face, which you read off the photo yourself, and the press's own words. For a quote someone said aloud, with their face, use `text_card` of kind `quote`.

`web_data` shape:

```json
{"required":["src","face","paper","quote"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person"},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo: the photo is placed round it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"paper":{"type":"string","maxLength":32,"description":"the newspaper or the magazine, as the voice names it"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the words were printed, as the voice says it"},"quote":{"type":"string","maxLength":90,"description":"the press's own words, as the voice quotes them, with no quotation marks (the clipping adds them)"}}}
```

Ids:

Actions:
- `clip_in` (targets: none): the photo draws back to a print and the clipping drops in under it, in a wide frame beside it, a little crooked. Put it on the words that name the paper Event settings, optional: `seconds` (how long it takes, 0.9 s without it).
- `clip_out` (targets: none): the clipping slides off the frame and the photo fills the frame again: the words after the quote Event settings, optional: `seconds` (how long it takes, 0.7 s without it).

```json
{"template":"clipping_photo","header":"Clipping photo","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"paper":"The Daily Example","year":1971,"quote":"a newcomer nobody had heard of"},"animations":[{"animation":1,"events":[{"action":"clip_in","targets":[]}]},{"animation":2,"events":[{"action":"clip_out","targets":[]}]}]}
```

## `clock`

Use for: time passing: a clock whose hands run from one time to another (a day in seconds), or a countdown or stopwatch ring that empties or fills with the time in the middle (a timeout, a time to live, a deadline); labels pop up at moments.

`web_data` shape:

```json
{"required":["mode","start"],"properties":{"mode":{"enum":["clock","countdown","stopwatch"]},"start":{"type":["string","number"]},"caption":{"type":"string","maxLength":44}},"allOf":[{"if":{"properties":{"mode":{"const":"clock"}},"additionalProperties":true},"then":{"properties":{"start":{"type":"string","pattern":"^\\d{1,2}:\\d{2}$"}},"additionalProperties":true}},{"if":{"properties":{"mode":{"const":"countdown"}},"additionalProperties":true},"then":{"properties":{"start":{"type":"number"}},"additionalProperties":true}},{"if":{"properties":{"mode":{"const":"stopwatch"}},"additionalProperties":true},"then":{"properties":{"start":{"type":"number"}},"additionalProperties":true}}]}
```

Ids:

Actions:
- `show` (targets: none): the clock or the ring appears at its start time Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `run` (targets: [to]: "17:30" for a clock, seconds for a countdown or stopwatch): the time runs to that value over the animation
- `mark` (targets: [label, at most 24 characters]): a label pops up beside the face and stays Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `highlight` (targets: none): the face's rim lights Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"clock","header":"Clock","web_data":{"mode":"countdown","start":30,"caption":"the session times out"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"run","targets":[0]}]},{"animation":3,"events":[{"action":"mark","targets":["logged out"]}]}]}
```

## `comic_farewell`

Use for: the moment the voice tells that the person the video is about died, in the comic look: the photo fills the tall frame; at the words of the death (`remember`) its print goes back into dots from the bottom up until bare paper is left there, and on the paper stand the name, a yellow bar, the years (born to died) and the place; after that up to two more photos (the funeral, a friend, the grave) may be printed over the first one in the upper part at their `show`, while the name stays. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), with room under the chin. Fits only the death of the video's own person, once in a video; in a light look without comic print use `memorial_fade`, in a dark look `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person that fills the tall frame, the face in its upper part: the print stays whole in the upper two fifths of the frame"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they are printed","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, about as wide as high, at least 550 pixels each way; what it shows stands in its upper three quarters"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the print of the photo that fills the frame goes back into dots from the bottom up while the camera draws back a little, until its lower part is bare paper; then the name, a yellow bar, the years and the place come in on the paper one after the other and stay to the scene's end. Put it on the words of the death; before it the photo fills the frame. The words come in the last third of its seconds, so leave at least 3 seconds of the scene after them Event settings, optional: `seconds` (how long the print takes to go, 3.2 s without it).
- `show` (targets: one photo id): the named photo is printed over the photo before it in the upper part, in growing dots, while the name and the years stay. Put it on the word that starts what the photo shows, after the `remember` has ended; the page refuses one that comes sooner

```json
{"template":"comic_farewell","header":"Comic farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"place":"Lisbon","photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":2,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `comic_page`

Use for: the events of a life or of one part of it in time order, one photo to an event, in the comic look: all events are the panels of one comic page with leaning edges; the camera stands before one panel, whose photo is printed in growing dots while a yellow box slams in with its year; at each `show` it moves to the event's panel, at `caption` a second yellow box slams in with a place or a name, and at `whole` it draws back until the whole page fills the frame, every panel with its year. Tall video only. Needs two to sixteen photos as the request's pictures (`resource:<file>`), each with the year the voice says over it, if it says one; 4, 9 or 16 photos give panels of the frame's own shape, any other number gives some rows wider panels, which take the widest photos. In a light look without comic panels use `year_ruler`, in a dark look `film_reel`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":16,"description":"the photos in time order, one to an event, which is also their reading order on the page; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event, large enough to fill the tall frame; a wide photo is cut tall around its subject first, unless its row has wider panels"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; left out when the voice says no year there, and the panel then has no year"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its second box: one the voice says over this photo or leaves out, never the sentence's own words"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): the camera moves over the page to the named event's panel, its photo is printed in growing dots, and its year slams in at the top of the photo about half a second later. Put it on the word that starts the event. The first event's photo is there from the scene's start; a `show` on it brings its year in at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said)
- `caption` (targets: one frame id): the named event's yellow box slams in low in its panel with its place or name and leaves as the camera moves on. Put it on the word that names the place or the person
- `whole` (targets: none): the camera draws back in about two seconds until the whole comic page fills the frame, each event with its year, and holds it. Use it once, on the scene's last sentence, which sums the events up or leads on from them; leave at least 4 seconds after it

```json
{"template":"comic_page","header":"Comic page","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon"},{"id":"break","src":"sample:example-young.jpg","year":1967},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome"},{"id":"last","src":"sample:example-photo.jpg","year":1980}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]},{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"show","targets":["last"]},{"action":"whole","targets":[]}]}]}
```

## `comic_photo`

Use for: one to six photos that each fill the tall frame in the comic look, the opening on the person's face above all: a photo comes in as dots of ink that grow from the upper left to the lower right until they join and the photo is whole, then it comes slowly closer; the next photo is printed over it the same way at its `show`; a yellow box with an ink edge slams in from the side with a name or a place at its `caption`. Tall video only. Needs photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For a life's events in time order use `comic_page`; for a photo that a part of needs a closer look, `spotlight_photo`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order they are printed; the first is printed as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame (at least 540 x 960); a wide photo is cut tall around its subject first"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the photo's yellow box, as the voice says it; it shows only at its own `caption` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the named photo is printed over the photo before it: dots of ink grow from the upper left to the lower right in about a second until they join. The first photo is printed as the scene starts; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows
- `caption` (targets: one photo id): the named photo's yellow box slams in from the left with its name or place and stays until the next photo is printed; it stands low in the frame, above the subtitles, or higher when a face stands there. Put it on the word that says the name

```json
{"template":"comic_photo","header":"Comic photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `comic_quote`

Use for: the person's own words in the comic look: the photo fills the tall frame while the voice leads into the quote; at `show` it closes into a panel in the lower part, a speech balloon opens above it whose tail runs down beside the face to the mouth, and the words come into the balloon line by line. Tall video only. Needs the exact words and one photo of the person who said them as one of the request's pictures (`resource:<file>`), the face in its upper half, with room beside it. For words with no photo, or in another look, use `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, large enough to fill the tall frame, with some room beside the face for the balloon's tail"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the balloon writes them itself"},"mouth":{"required":["x","y"],"description":"where the person's mouth is on the photo, for the balloon's tail; leave it out when the program finds the face by itself, and give it for a face it does not find (a hat, a profile, a mask)","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"as a share of the photo's width from its left edge"},"y":{"type":"number","minimum":0,"maximum":1,"description":"as a share of the photo's height from its top"}}}}}
```

Ids:

Actions:
- `show` (targets: none): the photo closes from the whole frame into a panel in the lower part, the speech balloon opens above it, and from about 0.7 seconds on the words come in line by line over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the lines take to come in, 2.4 s without it).

```json
{"template":"comic_quote","header":"Comic quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to.","mouth":{"x":0.45,"y":0.32}},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `comic_roles`

Use for: the opening run over a person's best known roles in the comic look, with no words and only the music: each drawing slams in from the side as a panel with leaning edges until one comic page is full, then the last panel, the best known role, opens until it fills the whole frame, and the camera closes in on it slowly to the scene's end. Tall video only. Needs four to eight drawings made for this video as the request's pictures (`resource:<file>`), in the order they land, the best known role last. One animation with empty words; in a light look without comic panels use `role_run`, in a dark look `sketch_strip`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":4,"maxItems":8,"description":"the pictures in the order they land, the best known role last; an even number fills the page's rows evenly","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a drawing of one role made for this video, with no margin round it; a panel is a little taller than wide, and the last drawing opens to the whole tall frame, so draw that one 9:16"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the pictures slam in one after the other in their order, each from its own side, and fill one comic page of two panels a row; in the last sixth of the run's seconds the last panel opens to the whole frame and stays, while the camera closes in on it slowly until the scene ends. With six pictures and 4 seconds one lands about every half second Event settings, optional: `seconds` (how long the whole run takes, 4 s without it).

```json
{"template":"comic_roles","header":"Comic roles","web_data":{"frames":[{"id":"first","src":"sample:example-photo.jpg"},{"id":"second","src":"sample:example-young.jpg"},{"id":"third","src":"sample:example-later.jpg"},{"id":"fourth","src":"sample:example-young.jpg"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `conveyor`

Use for: items flowing through stations on a belt, piling up in front of the slowest one: a bottleneck, a queue, a pipeline.

`web_data` shape:

```json
{"required":["stations"],"properties":{"stations":{"type":"array","minItems":1,"maxItems":5,"items":{"required":["id","label","seconds"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":18},"seconds":{"type":"number","minimum":0.1,"maximum":5,"description":"how long an item stays at this station in the animation, never shown: it only sets which station is the slowest"},"time_label":{"type":"string","maxLength":16,"description":"the station's real time as the story tells it, shown under its name (`3 days`, `8 hours`); leave it out to show none"}}}},"item_every":{"type":"number","minimum":0.2,"maximum":5},"item_count":{"type":"integer","minimum":1,"maximum":30},"item_label":{"type":"string","maxLength":12},"done_label":{"type":"string","maxLength":12}}}
```

Ids:
- station: stations[].id

Actions:
- `start` (targets: none): items start arriving at the belt's left end
- `highlight` (targets: station ids): the named stations glow (the bottleneck); the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"conveyor","header":"Conveyor","web_data":{"stations":[{"id":"build","label":"Build","seconds":0.6},{"id":"test","label":"Test","seconds":1.8}],"item_every":0.7,"item_count":10,"done_label":"shipped"},"animations":[{"animation":1,"events":[{"action":"start"}]},{"animation":2,"events":[{"action":"highlight","targets":["test"]}]}]}
```

## `cycle`

Use for: stages that repeat in a ring (the water cycle, a release cycle, plan-do-check-act, a product's life cycle): each stage joined to the next by an arrow and the last back to the first, a token travelling round and lighting the stage it reaches.

`web_data` shape:

```json
{"required":["stages"],"properties":{"stages":{"type":"array","minItems":3,"maxItems":8,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":14},"note":{"type":"string","maxLength":22},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the stage's border, and of its glow when it is lit; leave it out for the plain border and the accent colour's glow"}}}},"centre":{"type":"string","maxLength":40}}}
```

Ids:
- stage: stages[].id

Actions:
- `show` (targets: stage ids, or none for every stage clockwise from the top): each named stage appears with the arrow leading into it from a stage already shown; the arrow that closes the ring comes last Event settings, optional: `seconds` (how long it takes, 0.35 s without it), `step` (gap between the stages, 0.35 s without it).
- `highlight` (targets: stage ids): lights the named stages; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `start` (targets: [stage id]): the token appears on that stage and lights it Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `advance` (targets: [count] (1 when none)): the token moves on that many stages clockwise and lights the one it stops on
- `spin` (targets: [laps] (1 when none)): the token goes round the whole ring that many times

```json
{"template":"cycle","header":"Cycle","web_data":{"stages":[{"id":"plan","name":"Plan"},{"id":"do","name":"Do"},{"id":"check","name":"Check"},{"id":"act","name":"Act"}],"centre":"Improve a little each lap"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"start","targets":["plan"]}]},{"animation":3,"events":[{"action":"advance","targets":[3]}]}]}
```

## `data_structure`

Use for: an array, a stack or a queue and the steps an algorithm takes on it: a sort's swaps, a binary search's pointers and the half it drops, push and pop, and a counter of the looks or steps taken.

`web_data` shape:

```json
{"required":["kind","values"],"properties":{"kind":{"enum":["array","stack","queue"]},"values":{"type":"array","maxItems":20,"items":{"type":["string","number"]},"description":"an array or a queue holds up to 20 cells, a stack up to 10, pushed cells included; the cells get smaller as there are more, so with 20 cells a value keeps to 4 characters"},"show_indexes":{"type":"boolean"},"index_from":{"type":"integer","minimum":0,"maximum":1,"description":"the number written under the first cell, 0 or 1; only the numbers drawn change, the positions in an action's targets still count from 0"},"show_end_words":{"type":"boolean","description":"false leaves out the words under the first and the last cell of a queue"},"front_word":{"type":"string","maxLength":12,"description":"the word under a queue's first cell, \"front\" when left out; an empty text hides it; change it for a video in another language (\"Anfang\")"},"back_word":{"type":"string","maxLength":12,"description":"the word under a queue's last cell, \"back\" when left out; an empty text hides it; change it for a video in another language (\"Ende\")"},"counters":{"type":"array","maxItems":2,"description":"named numbers at the top right, such as the looks a search has taken","items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":16},"value":{"type":["number","string"]}}}},"counter_place":{"enum":["top_right","top_left","under"],"description":"where the counters are drawn: the top right corner (as before), the top left corner, or in the middle under the cells"},"cell_colours":{"type":"array","maxItems":20,"description":"a colour for each cell from the first frame, in the order of `values` (a cell left out or empty keeps the plain look): colour the cells the lesson is about before the first step, such as a quick sort's pivot in danger and the two halves of a merge in two colours","items":{"type":"string","pattern":"^(|primary|secondary|success|warning|muted|danger|accent|#[0-9a-fA-F]{6})$"}},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the picture (values, numbers, pointer names, counters); the values still shrink to fit their cells; `large` for a lesson watched on a phone"},"look":{"description":"how the cells are drawn; leave it out unless the lesson needs it: `cell_gap` roomy for a few cells, `corners` square for a table of numbers, `done_colour` and `lit_colour` that suit the lesson","properties":{"cell_size":{"enum":["small","normal","large"],"description":"small 80 percent of the cell the frame lets, large 120 percent of the largest cell (still shrunk to fit when the cells would not fit)"},"cell_gap":{"enum":["tight","normal","roomy"],"description":"the gap between two cells as a share of a cell: tight 4 percent, normal 12 percent, roomy 25 percent"},"corners":{"enum":["round","square"],"description":"round: softly rounded cells; square: square corners"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of a cell a `highlight` or `compare` action lights, and of the pointer arrows; the look's highlight colour when left out"},"done_colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour a `done` action fills a cell with (a sorted part, a found value); green when left out"},"cross_colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the line a `cross_out` action draws across a cell; red when left out"},"cross_width":{"enum":["thin","normal","thick"],"description":"thin 4 px, normal 6 px, thick 10 px"}}}},"allOf":[{"if":{"properties":{"kind":{"const":"stack"}},"additionalProperties":true},"then":{"properties":{"values":{"maxItems":10}},"additionalProperties":true}}]}
```

Ids:
- position: cell positions 0, 1, 2 ... as the structure stands at that moment
- counter: counters[].id

Actions:
- `show` (targets: none): the structure appears, cell after cell, with its counters
- `highlight` (targets: cell positions): lights the named cells; the ones lit before go back; a found (done) cell keeps its number readable on its green fill
- `done` (targets: cell positions): fills the named cells green for good, their numbers still readable (a sorted part, a found value)
- `cross_out` (targets: cell positions): draws a red line across each named cell and dims its number, for good: cells ruled out (the half a binary search drops)
- `compare` (targets: [i, j] (array)): both cells flash
- `swap` (targets: [i, j] (array)): the two cells trade places in an arc
- `set` (targets: [i, value] (array)): the cell's value changes
- `point` (targets: [name, i] or [name, null] (array)): a named arrow (low, mid) moves above cell i, or goes away
- `count` (targets: [counter id, value]): the counter shows the new value ("Looks: 3"); after a `point`, when the pointer reaches its cell
- `push` (targets: [value] (stack)): a cell drops onto the top
- `pop` (targets: none (stack)): the top cell leaves
- `enqueue` (targets: [value] (queue)): a cell joins at the back
- `dequeue` (targets: none (queue)): the front cell leaves and the rest move up

```json
{"template":"data_structure","header":"Data structure","web_data":{"kind":"array","values":[2,5,8,12,16,23],"show_indexes":true,"counters":[{"id":"looks","label":"Looks","value":0}]},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"point","targets":["mid",2]}]},{"animation":2,"events":[{"action":"compare","targets":[2]},{"action":"count","targets":["looks",1]}]},{"animation":3,"events":[{"action":"cross_out","targets":[0,1,2]},{"action":"point","targets":["mid",4]}]},{"animation":4,"events":[{"action":"count","targets":["looks",2]},{"action":"done","targets":[4]}]}]}
```

## `depth_photo`

Use for: one photo of a person held while the voice names who the person is or what made them known, with no brush: the photo fills the tall frame, and at the words (`pop`) the background blurs, darkens and drifts back while the person, cut out of the same photo, comes forward with a soft shadow, so the flat photo gains depth; `settle` brings both back to the flat photo. Needs only the photo, among the request's pictures (the program cuts the person out of it by itself), and the box of the face, which you read off the photo yourself. Fits a portrait with some background around the person; for a camera move to a part of the photo use `spotlight_photo`.

`web_data` shape:

```json
{"required":["src","face"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person"},"continued":{"type":"string","maxLength":32,"description":"only in a video whose story goes on in another part: the words that say so, shown at the action `continued` until the end"},"cutout":{"required":["src"],"description":"leave it out: the program cuts the person out of the photo. Only a cut-out you mended by hand goes here, of the photo's own size, its background clear","properties":{"src":{"type":"string","description":"`resource:<file>`: a PNG made from this very photo"}}},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo; the frame stays centred on it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}}}}
```

Ids:

Actions:
- `pop` (targets: none): the background blurs, darkens and grows a little smaller as if further away, while the person comes forward with a soft shadow; after it the two layers drift slowly apart to the scene's end. Put it on the words that name the person or what made them known Event settings, optional: `seconds` (how long it takes, 1.6 s without it).
- `continued` (targets: none): the words of `continued` fade in on a dark plate and stay to the end of the video. Put it on the last words, which say that the story goes on in the next part Event settings, optional: `seconds` (how long the words take, 0.6 s without it).
- `settle` (targets: none): the background comes back sharp and the person goes back into it: the words that leave the person for something else Event settings, optional: `seconds` (how long it takes, 1.2 s without it).

```json
{"template":"depth_photo","header":"Depth photo","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21}},"animations":[{"animation":1,"events":[{"action":"pop","targets":[]}]}]}
```

## `dialogue`

Use for: people talking: one or two flat figures with speech or thought bubbles, waving, pointing, nodding.

`web_data` shape:

```json
{"required":["characters","lines"],"properties":{"characters":{"type":"array","minItems":1,"maxItems":2,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","maxLength":14},"side":{"enum":["left","right"]},"shirt":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$","description":"the person's shirt: a colour of the look or #rrggbb; left out, the first person wears the main colour and the second the second colour"},"hair":{"enum":["short","long","none"]},"skin":{"enum":["light","brown","dark","tan"],"description":"left out, the first person is light and the second brown"},"look":{"enum":["person","hacker","android"],"description":"person is the plain figure; hacker is a hooded figure with a glowing visor; android is a metal figure with glowing eyes; the cyberpunk looks glow in the shirt colour"}}}},"camera_zoom":{"type":"number","minimum":0,"maximum":2.5,"description":"the camera moves to whoever speaks and zooms in on them, and zooms out at the end to hold both people a moment; 1.8 when left out"},"lines":{"type":"array","maxItems":6,"items":{"required":["id","by","text"],"properties":{"id":{"type":"string"},"by":{"type":"string"},"text":{"type":"string","maxLength":70},"kind":{"enum":["say","think"]}}}}}}
```

Ids:
- character: characters[].id
- line: lines[].id

Actions:
- `enter` (targets: character ids): each walks in from its side Event settings, optional: `seconds` (how long it takes, 0.9 s without it), `step` (gap between the people, 0.3 s without it).
- `say` (targets: one line id): the speaker's bubble pops up; the bubble before goes Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `wave` (targets: one character id): the figure waves Event settings, optional: `seconds` (how long it takes, 1.65 s without it).
- `point` (targets: one character id): the figure points toward the middle Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `nod` (targets: one character id): the figure nods Event settings, optional: `seconds` (how long it takes, 0.72 s without it).

```json
{"template":"dialogue","header":"Dialogue","web_data":{"characters":[{"id":"mia","name":"Mia","side":"left"},{"id":"sam","name":"Sam","side":"right"}],"lines":[{"id":"q","by":"mia","text":"Why is the site slow on Mondays?"},{"id":"a","by":"sam","text":"Everyone logs in at nine."}]},"animations":[{"animation":1,"events":[{"action":"enter","targets":["mia","sam"]}]},{"animation":2,"events":[{"action":"say","targets":["q"]}]},{"animation":3,"events":[{"action":"say","targets":["a"]}]}]}
```

## `duel_fight`

Use for: the imagined what-if fight itself: two fighters drawn in 3D stand ready in a loop, at `strike` the clip of one blow fills the frame from the word that names it, with its own camera, slow motion and dust, then the two stand ready again, and a bar at the top moves towards whoever is ahead once a blow has landed. Tall video only. Needs one clip for the two standing ready and one for each blow (`resource:<file>.mp4`), 9:16, of the invented fighters alone, with no words in it.

`web_data` shape:

```json
{"required":["names","stance","moves"],"properties":{"names":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","minLength":1,"maxLength":12}}}},"lead_at_start":{"type":"number","minimum":-1,"maximum":1},"stance":{"required":["src"],"properties":{"src":"<src>"}},"moves":{"type":"array","minItems":1,"maxItems":30,"items":{"required":["id","src","hit_at","done_at"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":"<src>","hit_at":{"type":"number","minimum":0,"maximum":60},"done_at":{"type":"number","minimum":0,"maximum":60},"lead":{"type":"number","minimum":-1,"maximum":1},"sounds":{"type":"array","maxItems":4,"items":{"required":["sound","at"],"properties":{"sound":{"type":"string","enum":["head","body","leg","block","fall"]},"at":{"type":"number","minimum":0,"maximum":60}}}},"stance":{"required":["src"],"properties":{"src":"<src>"}}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<src>`: `{"type":"string","minLength":1}`

Ids:
- move: moves[].id
- fighter: names[].id

Actions:
- `name` (targets: one fighter id): the named fighter's name comes in at the end of the bar. The bar shows no name before this: put it on the word that first says the name
- `strike` (targets: one blow id): the named blow's clip fills the frame and plays once from its start, then the two stand ready again. Put it on the word that names the attack. The words after it must last until the clip's `done_at`, or the scene is refused

```json
{"template":"duel_fight","header":"Duel fight","web_data":{"names":[{"id":"quick","text":"Sparrow"},{"id":"high","text":"Tower"}],"stance":{"src":"sample:footage-clip.mp4"},"moves":[{"id":"jab","src":"sample:screen-recording.mp4","hit_at":0.5,"done_at":1.5,"lead":0.5},{"id":"kick","src":"sample:footage-clip.mp4","hit_at":0.5,"done_at":1.5,"lead":-0.6}]},"animations":[{"animation":1,"events":[{"action":"name","targets":["quick"]}]},{"animation":2,"events":[{"action":"name","targets":["high"]},{"action":"strike","targets":["jab"]}]},{"animation":3,"events":[{"action":"strike","targets":["kick"]}]}]}
```

## `duel_files`

Use for: the real facts of each fighter before an imagined fight, in one scene: a page for each, coming in from the right one after the other, with the name in the fighter's colour, one or two real photos that keep their own shape and are never cut, and up to four fact plates (a label and a value) that slide in as they are said; a third page with the closest real test keeps the colour of neither. Tall video only. Needs free photos as the request's pictures (`resource:<file>`). For the two together use `duel_poster`.

`web_data` shape:

```json
{"required":["tag","pages"],"properties":{"tag":{"type":"string","minLength":1,"maxLength":22},"pages":{"type":"array","minItems":1,"maxItems":4,"description":"the pages in the order they come in","items":{"required":["id","name","side","photos"],"properties":{"id":"<id>","name":{"type":"string","minLength":1,"maxLength":20},"side":{"type":"string","enum":["first","second","evidence"]},"photos":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","src"],"properties":{"id":"<id>","src":{"type":"string","description":"`resource:<file>`: one of the request's pictures"}}}},"facts":{"type":"array","maxItems":4,"items":{"required":["id","label","value"],"properties":{"id":"<id>","label":{"type":"string","maxLength":14},"value":{"type":"string","maxLength":20}}}}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<id>`: `{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24}`

Ids:
- page: pages[].id
- photo: pages[].photos[].id
- fact: pages[].facts[].id

Actions:
- `open` (targets: one page id): the named page slides in and the one before leaves to the left; its first photo stands with it. Put it on the word that names that fighter, the first page on the scene's first word
- `photo` (targets: one photo id): the named photo of the open page rises over the one before. Put it on the words that speak of what it shows
- `fact` (targets: one fact id): the named fact's plate slides in under the photo and stays. Put it on the word that says the value

```json
{"template":"duel_files","header":"Duel files","web_data":{"tag":"Imagined fight","pages":[{"id":"one","name":"Ada Fast","side":"first","photos":[{"id":"a","src":"sample:example-young.jpg"}],"facts":[{"id":"h","label":"Height","value":"170 cm"}]},{"id":"two","name":"Bo Tall","side":"second","photos":[{"id":"b","src":"sample:example-later.jpg"}],"facts":[{"id":"r","label":"Reach","value":"198 cm"}]}]},"animations":[{"animation":1,"events":[{"action":"open","targets":["one"]},{"action":"fact","targets":["h"]}]},{"animation":2,"events":[{"action":"open","targets":["two"]},{"action":"fact","targets":["r"]}]}]}
```

## `duel_poster`

Use for: the opening and the closing question of a what-if fight: two pictures at opposite corners of the tall frame, the first top left and the second bottom right, each frame the shape of its picture so a real photo is never cut, its name beside it in the fighter's colour (teal, ember), a tag at the top (for example `Imagined fight`), and at `clash` a torn seam crosses the middle and VS slams in. Tall video only. Needs two pictures as the request's pictures (`resource:<file>`), each about 3:4 or taller; in the opening two real free photos in fighting poses, in the closing two drawings of the invented fighters. For facts about each fighter use `duel_files`.

`web_data` shape:

```json
{"required":["fighters"],"properties":{"tag":{"type":"string","maxLength":22},"fighters":{"type":"array","minItems":2,"maxItems":2,"description":"the first stands top left, the second bottom right","items":{"required":["id","src","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, about 3:4 or taller"},"name":{"type":"string","minLength":1,"maxLength":18},"note":{"type":"string","maxLength":18}}}},"back":{"required":["src","names"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one drawing of the two invented fighters, 7:9, shown whole across the frame"},"names":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","minLength":1,"maxLength":9}}}},"rule":{"type":"string","maxLength":28}}}}}
```

Ids:
- fighter: fighters[].id
- side_name: back.names[].id

Actions:
- `show` (targets: one fighter id): the named fighter's frame flies in from its side with the name beside it, and stays. Put it on the word that names that fighter, the first one on the scene's first word
- `clash` (targets: none): a torn seam draws across the middle and VS slams in. Put it on the word that sets the two against each other
- `turn` (targets: none): the paper turns over and its other side shows `back`'s drawing alone, so no photo and drawing stand side by side; the tag stays. Put it on the words that leave our world for the imagined one
- `name` (targets: one side name id): the named one of `back.names` comes in, the first one teal on the left, the second ember on the right. Put it, after `turn`, on the word that says the name
- `rule` (targets: none): `back.rule` comes in under the names. Put it, after `turn`, on the words that give the rule
- `win` (targets: one side name id): the named one grows and the other steps back. Put it, after its `name`, on the words that say who wins

```json
{"template":"duel_poster","header":"Duel poster","web_data":{"tag":"Imagined fight","fighters":[{"id":"one","src":"sample:example-young-tall.jpg","name":"Ada Fast","note":"Real photo"},{"id":"two","src":"sample:example-later-tall.jpg","name":"Bo Tall","note":"Real photo"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["one"]},{"action":"show","targets":["two"]}]},{"animation":2,"events":[{"action":"clash","targets":[]}]}]}
```

## `duel_rows`

Use for: two contenders compared row by row on one split screen, the left half blue and the right half orange: each row is a bar growing out from the middle (a number: hours, requirements, faults) or a tile (full, partly or broken); the row's name stands on the middle line.

`web_data` shape:

```json
{"required":["left","right","rows"],"properties":{"left":{"required":["name"],"properties":{"name":{"type":"string","minLength":1,"maxLength":20},"colour":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}}}},"right":{"required":["name"],"properties":{"name":{"type":"string","minLength":1,"maxLength":20},"colour":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}}}},"rows":{"type":"array","minItems":1,"maxItems":14,"items":{"required":["id","label"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"label":{"type":"string","minLength":1,"maxLength":22},"left_value":{"type":"number","minimum":0},"right_value":{"type":"number","minimum":0},"left_text":{"type":"string","maxLength":14},"right_text":{"type":"string","maxLength":14},"left_state":{"enum":["full","partly","broken"]},"right_state":{"enum":["full","partly","broken"]}}}},"look":{"enum":["split","plain"]},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- row: rows[].id

Actions:
- `show` (targets: none): the two halves slide in with the two names; the rows' names stand on the middle line, empty Event settings, optional: `seconds` (how long it takes, 0.7 s without it).
- `reveal` (targets: row ids; none for every row): the named rows' bars grow out from the middle line to their numbers (or their tiles pop up), one row after the other Event settings, optional: `seconds` (how long a row takes, 0.6 s without it), `step` (gap between rows, 0.15 s without it).
- `highlight` (targets: row ids): the named rows' names turn dark and big and the other rows dim; a row lit before goes back

```json
{"template":"duel_rows","header":"Duel rows","web_data":{"left":{"name":"Qwen3.8 27B"},"right":{"name":"Inkling 2 Mini"},"rows":[{"id":"build","label":"First build","left_value":7,"right_value":0,"left_text":"7 of 14","right_text":"0 of 14"},{"id":"round","label":"After round 1","left_value":13,"right_value":6,"left_text":"13 of 14","right_text":"6 of 14"}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"reveal"}]},{"animation":3,"events":[{"action":"highlight","targets":["round"]}]}]}
```

## `duel_strip`

Use for: the drawn what-if fight told beat by beat in one long scene: the poster paper tears open onto a night, each beat is one drawing in a lit frame with a short label under it, at `show` the camera glides down to it, at `label` its label comes in, at `hit` the frame shakes and flashes, and a bar at the top moves towards whoever is ahead after that beat. Tall video only. Needs one drawing for each beat (`resource:<file>`), 7:9, of the invented fighters alone, with no words in it.

`web_data` shape:

```json
{"required":["names","panels"],"properties":{"names":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","minLength":1,"maxLength":12}}}},"panels":{"type":"array","minItems":3,"maxItems":14,"items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, about 896 x 1152"},"label":{"type":"string","maxLength":26},"lead":{"type":"number","minimum":-1,"maximum":1}}}}}}
```

Ids:
- panel: panels[].id
- fighter: names[].id

Actions:
- `name` (targets: one fighter id): the named fighter's name comes in at the end of the bar. The bar shows no name before this: put it on the word that first says the name, and write no fighter's name on a label, so a name never stands twice
- `show` (targets: one beat id): the camera glides down to the named drawing and the bar moves to its `lead`.The first beat's `show` stands on the scene's first word. Put each on the word that starts the beat
- `label` (targets: one beat id): the label under the named drawing comes in. Put it on the word the label repeats or sums up, so it is never read before it is said
- `hit` (targets: one beat id): the frame shakes and flashes once. Put it on the word that names the blow, only where a blow lands

```json
{"template":"duel_strip","header":"Duel strip","web_data":{"names":[{"id":"fast","text":"Fast"},{"id":"tall","text":"Tall"}],"panels":[{"id":"one","src":"sample:example-young-tall.jpg","label":"They meet","lead":0},{"id":"two","src":"sample:example-later-tall.jpg","label":"The reach holds","lead":0.6},{"id":"three","src":"sample:example-young-tall.jpg","label":"Speed answers","lead":-0.4}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["one"]},{"action":"label","targets":["one"]},{"action":"name","targets":["fast"]}]},{"animation":2,"events":[{"action":"name","targets":["tall"]},{"action":"show","targets":["two"]},{"action":"label","targets":["two"]}]},{"animation":3,"events":[{"action":"show","targets":["three"]},{"action":"hit","targets":["three"]}]}]}
```

## `duel_verdict`

Use for: the decision of a what-if fight: at `crown` the winner's drawing swings onto a card in turning light under a title, at each `reason` a reason plate slides in under it, and at `turn` the card turns over to the other fighter under a title that names other rules, with one line saying why. Tall video only. Needs two drawings of the invented fighters (`resource:<file>`), 7:9. For the fight itself use `duel_strip`.

`web_data` shape:

```json
{"required":["title","winner","reasons","other_title","other","other_text"],"properties":{"title":{"type":"string","maxLength":22},"winner":{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`"}}},"reasons":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","maxLength":30}}}},"other_title":{"type":"string","maxLength":22},"other":{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`"}}},"other_rule":{"type":"string","maxLength":22},"other_text":{"type":"string","maxLength":30}}}
```

Ids:
- reason: reasons[].id

Actions:
- `crown` (targets: none): the winner's drawing swings in on its card with the title. Put it on the word that names the winner
- `reason` (targets: one reason id): the named reason's plate slides in under the card. Put it on the words that give that reason
- `turn` (targets: none): the card turns over to the other fighter, the title changes to `other_title` and the reasons leave. Put it on the words that change the rules
- `rule` (targets: none): `other_rule` slides in under the turned card. Put it, after `turn`, on the words that give that rule
- `result` (targets: none): `other_text` comes in under the other fighter. Put it, after `turn`, on the word that says who wins there, so it is never read before it is said

```json
{"template":"duel_verdict","header":"Duel verdict","web_data":{"title":"Fast wins","winner":{"src":"sample:example-young-tall.jpg"},"reasons":[{"id":"legs","text":"Kicks reach further"}],"other_title":"In a ring","other":{"src":"sample:example-later-tall.jpg"},"other_text":"Tall wins"},"animations":[{"animation":1,"events":[{"action":"crown","targets":[]},{"action":"reason","targets":["legs"]}]},{"animation":2,"events":[{"action":"turn","targets":[]},{"action":"result","targets":[]}]}]}
```

## `dust_steps`

Use for: a moment that tells what stays of somebody whose art lives only while it is done, in the empty light look: on the old boards of a stage a filmed dancer dances in the lamp's light and leaves steps in the dust; she vanishes, the light and the steps stay, and smaller steps of a pupil follow them. Or, with `curtain`, the red curtain rises on the empty stage with its pool of light, for a farewell or a stage without the one it waits for. For a dancer, an actor of the stage, a mime or an acrobat. Tall video only. The dance needs a free film of that very person alone before plain black. The stage is drawn: never say that it is a real one.

`web_data` shape:

```json
{"properties":{"clip":{"required":["src","track"],"description":"a clip of the person dancing alone and whole before plain black, its dark parts lifted (`ffmpeg -vf \"format=gray,eq=gamma=2.6,hqdn3d=3:2:4:3\"`); the black turns see-through","properties":{"src":{"type":"string","minLength":1,"description":"`resource:<file>`, the clip"},"start":{"type":"number","minimum":0,"description":"the second of the clip at which she begins; 0 without it"},"track":{"type":"array","minItems":1,"maxItems":40,"description":"where the tip of her standing foot is in the clip's picture, in time order, one entry wherever its way bends: the stage keeps that foot on the boards","items":{"required":["second","x","y"],"properties":{"second":{"type":"number","minimum":0},"x":{"type":"number","minimum":0,"maximum":1,"description":"0 is the picture's left edge, 1 its right edge"},"y":{"type":"number","minimum":0,"maximum":1,"description":"0 is the picture's top, 1 its bottom"}}}}}},"curtain":{"type":"boolean","description":"true when the red curtain is shut as the scene begins; a `rise` event lifts it"}}}
```

Ids:

Actions:
- `dance` (targets: none): the lamp finds her at the end of her steps and she dances as in the clip, a step in the dust wherever she goes. Put it on the first word that speaks of her dancing
- `vanish` (targets: none): she fades in about a second and a half; the light and her steps stay. Put it on the word that says she is gone, before her clip ends
- `settle` (targets: none): the dust settles over her steps, which stay as faint marks. Leave it out when `follow` comes: her steps fade with it
- `follow` (targets: none): smaller steps come along her way, one after the other, four a second. Put it on the word that names the pupil, after `vanish`
- `light` (targets: none): a pool of light comes on the empty boards in about a second. Put it on the word that names the light
- `rise` (targets: none): the red curtain goes up slowly, in about five seconds. Put it on the word that lifts it; it needs `curtain`
- `near` (targets: none): the camera goes slowly towards the light on the boards, in about six seconds. For the last words of the scene

```json
{"template":"dust_steps","header":"Dust steps","web_data":{"curtain":true},"animations":[{"animation":1,"events":[{"action":"light","targets":[]},{"action":"rise","targets":[],"at":0.3}]},{"animation":2,"events":[{"action":"near","targets":[]}]}]}
```

## `face_off`

Use for: two contenders set against each other on one split screen, each half in its own colour with a huge name, a big score that counts up and a bar of segments (one for every thing tried, filled for every one that worked): two models, two products, two teams; a round banner and a VS badge stand in the middle.

`web_data` shape:

```json
{"required":["sides"],"properties":{"sides":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":20},"colour":{"type":"string","maxLength":9,"pattern":"^(primary|success|danger|warning|#[0-9a-fA-F]{6})$"},"note":{"type":"string","maxLength":32},"score":{"type":"integer","minimum":0,"maximum":30},"score_of":{"type":"integer","minimum":1,"maximum":30},"result":{"type":"string","maxLength":28}}}},"banner":{"type":"string","maxLength":28},"stake":{"type":"string","maxLength":60},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- side: sides[].id

Actions:
- `show` (targets: none): the two halves slide in from the left and the right edge, then the banner and the VS badge pop up and the stake comes in; a scene with no show has every part there from its first frame Event settings, optional: `seconds` (how long it takes, 0.7 s without it).
- `stake` (targets: none): the line with what both faced pops up at this animation; a scene with no stake event shows it with the show
- `banner` (targets: none): the banner pops up in the middle at this animation; a scene with no banner event shows it with the show
- `result` (targets: side ids; none for both): each named side's big score counts up from 0 to its score while its bar fills segment by segment, then its words appear under the bar Event settings, optional: `seconds` (how long it takes, 1.2 s without it).
- `highlight` (targets: one side id): the named side grows a little and gets a WINNER ribbon, the other side dims; with equal scores both ribbons say TIE and nobody dims; a side lit before goes back

```json
{"template":"face_off","header":"Face off","web_data":{"sides":[{"id":"big","name":"Qwen3.8 27B","note":"On my PC","score_of":14,"score":13,"result":"requirements work"},{"id":"small","name":"Inkling 2 Mini","note":"On my PC","score_of":14,"score":6,"result":"requirements work"}],"banner":"After the repair prompt","stake":"Build a purchase-request app"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"result"}]},{"animation":3,"events":[{"action":"highlight","targets":["big"]}]}]}
```

## `face_tour`

Use for: one photo of several people (a premiere, a cast on a stage, a team, a band, a family) shown whole and then toured person by person: at the word that names a person the camera zooms in on that face and pans to it, and once it rests there a small name card (the name, and the person's role under it) fades in beside the face, then fades out before the camera moves to the next face, so only one card shows at a time; at the end the camera pulls back to the whole group with no card. The zoom stops where the photo would stop being sharp: the photo is never drawn over 1.25 screen pixels per photo pixel, so a small photo zooms a little or not at all, and then the camera stays on the whole photo and each card shows beside its face there. Needs the photo as one of the request's pictures (`resource:<file>`) and the box of every face, which you read off the photo yourself. Fits a biography's cast photo, a team, a band, a family. For one person's portrait use `picture`; for many photos told one after another use `film_reel`.

`web_data` shape:

```json
{"required":["src","faces"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of several people shown whole; the face boxes are read off this very picture"},"faces":{"type":"array","minItems":1,"maxItems":8,"description":"the people the camera can visit, each with the box of their face in the photo; the events choose the order","items":{"required":["id","name","x","y","w","h"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":24,"description":"the person's name as the narration says it, written on the card; a short name (first and last name, or the last name) keeps the card small"},"role":{"type":"string","minLength":1,"maxLength":32,"description":"optional: who the person is in this photo (a character, a job), written small under the name; leave it out when the name says enough"},"x":{"type":"number","minimum":0,"maximum":1,"description":"where the face box starts, as a share of the photo's width: 0 the left edge, 1 the right edge"},"y":{"type":"number","minimum":0,"maximum":1,"description":"where the face box starts, as a share of the photo's height: 0 the top edge, 1 the bottom edge"},"w":{"type":"number","minimum":0.01,"maximum":1,"description":"the face box's width as a share of the photo's width: the head from ear to ear, hair included"},"h":{"type":"number","minimum":0.01,"maximum":1,"description":"the face box's height as a share of the photo's height: the head from the top of the hair to the chin"}}}}}}
```

Ids:
- face: faces[].id

Actions:
- `visit` (targets: one face id): the camera zooms in on the named face as far as the photo stays sharp (it stays where it is when the photo is too small to zoom) and pans to it, then a small name card fades in beside the face, nearer that face than any other head, so it never reads as a neighbour's name; the card of the face before fades out first, and only then does the camera move. Put it on the words that name the person Event settings, optional: `seconds` (how long the move takes, 1 s without it).
- `overview` (targets: none): the card of the face before fades out and the camera pulls back to the whole group, with no card: the words that sum up the group, or the scene's last words. In a tall video a photo large enough fills the frame's height and the camera walks along the group Event settings, optional: `seconds` (how long the move takes, 1 s without it).

```json
{"template":"face_tour","header":"Face tour","web_data":{"src":"sample:example-group.jpg","faces":[{"id":"left","name":"Michael Caine","role":"Alfred","x":0.115,"y":0.065,"w":0.09,"h":0.15},{"id":"middle","name":"Aaron Eckhart","x":0.365,"y":0.105,"w":0.082,"h":0.19},{"id":"right","name":"Christian Bale","x":0.7925,"y":0.097,"w":0.08,"h":0.19}]},"animations":[{"animation":1,"events":[{"action":"visit","targets":["left"]}]},{"animation":2,"events":[{"action":"visit","targets":["middle"]}]},{"animation":3,"events":[{"action":"visit","targets":["right"]}]},{"animation":4,"events":[{"action":"overview","targets":[]}]}]}
```

## `film_archive`

Use for: the closing scene of a biography, an actor's or a director's life told in the films and plays they made, when only some of the works have a real photo to show: in film black, the person's framed portrait hangs on a dark wall under a brass lamp, and below it stands a dark walnut film-archive cabinet with polished boards edged in gold, warm light under each board and round brushed-steel film cans standing in rows of three, each with a paper label that holds the work's name and its year in big letters. The scene opens on the portrait, then the camera eases down the wall and along the cabinet very slowly, never close to one can: about three cans stand side by side on the screen and every label reads. A can that has a `photo` (a scene of that work or its poster) opens while the camera is on its row: it comes forward, its lid flies off and the photo rises out of its mouth, about as wide as half the frame, then it goes home; a can with no photo never opens and only shows its label. How to drive it with events: put one `visit` with the target `photo` at the start of the first animation (the camera holds the portrait while the question is asked); put a `visit` with a can's id on the words that name that work (the camera eases to that can's row if it is not there, a can with a photo opens, and it goes home when the next event starts); a `wide` pulls the camera back to the portrait and the whole cabinet. A `visit` of a can in the row the camera is already on moves nothing, so one visit for each film named is safe. With no events at all the scene tours itself: the portrait, then each row, a can with a photo opening in turn; but the program wants an event in every animation, so write them. Made for the tall frame (1080 x 1920): nothing shows below row 1500 (the burnt subtitles go there), no title, and the labels are the only writing. Needs 1 to 9 cans, one photo for each can that opens and one for the person, all as pictures of the request (`resource:<file>`); a photo that would have to be enlarged more than 2 times, or whose shape the 4 by 5 picture would crop to less than 45% of it, is refused, and the person's photo is never looked at closer than 1.25 pixels on the screen for one of its own. Fits a closing question like 'which of his films would you watch first?', or a filmography of 3 to 9 works. For a shelf where every can opens use `film_cans`; for a life told photo by photo in years use `film_reel`.

`web_data` shape:

```json
{"required":["cans"],"properties":{"cans":{"type":"array","minItems":1,"maxItems":9,"description":"the cans in the order of the shelf, left to right and top to bottom (3 in a row, up to 3 rows; a row with fewer than 3 stands in the middle of its board); the events choose which the camera visits when. Each carries a paper label with the work's name and its year, and may carry a photo that it opens to show","items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":40,"description":"the name of the film, play or series written on the can's paper label, in capitals; a long name goes on two lines and a short one on one, so it stays readable"},"year":{"type":"string","maxLength":12,"description":"the year of the work, written in red under its name"},"photo":{"type":"string","description":"`resource:<file>`: a scene of the work or its poster, free to use; never a photo of a premiere, a festival or an interview. A can with a photo opens when the camera visits it; a can without one never opens. The photo fills a 4 by 5 picture 546 pixels wide on the screen, cropped round `focus`, never squeezed"},"focus":{"type":"number","minimum":0,"maximum":100,"description":"which part of the can's photo stays in the picture when it is cropped: 0 its top, 50 its middle; left out, 30 (a face near the top)"}}}},"photo":{"type":"string","description":"`resource:<file>`: one photo of the person the video is about, in a walnut frame with a gold lip on the wall above the cabinet, 700 pixels wide in the 1080 wide design (65% of the frame); the scene opens on it and the camera can come back to it (`visit` with the target `photo`). Fills a 4 by 5 picture, cropped round `photo_focus`, never squeezed; it is never looked at closer than 1.25 screen pixels for a photo pixel. Leave it out for a shelf of cans only"},"photo_focus":{"type":"number","minimum":0,"maximum":100,"description":"which part of the person's photo stays in its frame: 0 its top, 50 its middle; left out, 30 (a face near the top)"}}}
```

Ids:
- can: cans[].id

Actions:
- `visit` (targets: one can id, or photo): the camera eases, slowly, to the row of the named can (three cans side by side) or up to the person's portrait, and holds there; it does not move when it is already there. A can that has a `photo` opens when the camera has arrived (it comes forward, its lid flies off and its photo rises out in 1 second, stays up at least 0.6 seconds and until the next event starts, then goes home in 0.6 seconds; after the scene's last event it stays up until the scene fades out); a can with no photo stays shut. The rest of the cabinet dims while a can is open. Put it on the words that name the work, and give an opening can at least 3.5 seconds before the next event that moves the camera (1.6 of them for the move, 2.2 for the opening); the first animation holds the portrait with a `visit` of the target `photo` at 0 Event settings, optional: `seconds` (how long the camera takes to get there, 1.6 s without it).
- `wide` (targets: none): the open can goes home and the camera eases back to the portrait and the whole cabinet, small: the words that sum the works up, or the scene's last words Event settings, optional: `seconds` (how long the camera takes, 1.6 s without it).

```json
{"template":"film_archive","header":"Film archive","web_data":{"photo":"sample:example-photo.jpg","cans":[{"id":"captain","name":"The Voyage","year":"1966","photo":"sample:example-young.jpg"},{"id":"professor","name":"The Professor","year":"1978"},{"id":"king","name":"Kingdom of the North","year":"1991"},{"id":"prince","name":"The Last Prince","year":"2004","photo":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"visit","targets":["photo"]}]},{"animation":2,"events":[{"action":"visit","targets":["captain"]}]},{"animation":3,"events":[{"action":"visit","targets":["prince"]}]},{"animation":4,"events":[{"action":"wide","targets":[]}]}]}
```

## `film_cans`

Use for: the closing scene of a biography, an actor's or a director's life told in the roles or films they made: a dark archive shelf in film black with round brushed-steel film cans lying on its boards, each with a paper label that holds a role (and the production, when you give it) and its year. At an event one can comes forward out of its place and the rest of the shelf dims (`open`); its lid lifts off (or slides away), and the photo of that role rises out of the can's mouth as a big round-cornered picture, about two thirds of the tall frame's width, with a warm light spilling from the can. At the next `open` the photo sinks, the lid comes back and that can goes home while the next one comes forward; `close` puts the open can back with no other opening. Needs one photo for each can as one of the request's pictures (`resource:<file>`): a free photo of the role, or its poster or cover; a photo that would have to be enlarged more than 2 times, or whose shape the 4 by 5 picture would crop to less than 45% of it, is refused. Made for the tall frame (1080 x 1920): the shelf keeps its bottom, from row 1500, dark and empty for the burnt subtitles, writes no title, and the label on each can is the only writing. Fits a closing question like 'which of his roles would you watch first?', a filmography told as a few picked works, a body of work in 2 to 6 pieces. For a life told photo by photo in years use `film_reel`; for one photo with a light on its parts use `spotlight_photo`.

`web_data` shape:

```json
{"required":["cans"],"properties":{"cans":{"type":"array","minItems":1,"maxItems":6,"description":"the cans in the order of the shelf, left to right and top to bottom (2 in a row); the events choose which opens when. Each carries a paper label with its role and year, and the photo of that role inside","items":{"required":["id","role","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"role":{"type":"string","minLength":1,"maxLength":24,"description":"the role (or the film's name) written on the can's paper label, in capitals; a long one is set smaller. Say what the voice does not say at that moment"},"work":{"type":"string","maxLength":22,"description":"the play or film the role is in, written before the year on the label's second line; leave it out when the role says it already"},"year":{"type":"string","maxLength":12,"description":"the year of the role, written in red on the label's second line"},"src":{"type":"string","description":"`resource:<file>` (a picture of the request) or `photo:<words>`: a free photo of the role, or its poster or cover; it fills a 4 by 5 picture 700 x 875 pixels large on the screen, cropped round `focus`, never squeezed"},"focus":{"type":"number","minimum":0,"maximum":100,"description":"which part of the photo stays in the picture when it is cropped: 0 its top, 50 its middle; left out, 30 (a face near the top)"}}}},"lid":{"type":"string","enum":["lift","slide"],"description":"how a can's lid leaves: `lift` flies it up out of the picture, tilting, and it drops back on the can when the can goes home; `slide` pushes it sideways off the left of the picture and back"}}}
```

Ids:
- can: cans[].id

Actions:
- `open` (targets: one can id): the named can leaves its place on the shelf and comes forward to the middle of the frame, growing, while the rest of the shelf dims; then its lid lifts off (or slides away), a warm light spills from its mouth, and the photo of its role rises out as a big round-cornered picture and pushes in slowly. The can that was open goes home at the same moment (the photo sinks, the lid comes back). The can stays open until the next `open` or a `close`, or to the scene's end. Put it on the words that name the role or ask about it, one can for each sentence of about 3 seconds or more Event settings, optional: `seconds` (how long the opening takes, 1.8 s without it).
- `close` (targets: none): the photo of the open can sinks into it, the lid comes back, and the can goes home to its place while the shelf comes back to full light. Put it on the words that leave the roles behind (the scene's last words), when no other can opens next

```json
{"template":"film_cans","header":"Film cans","web_data":{"cans":[{"id":"captain","role":"The Captain","work":"The Voyage","year":"1966","src":"sample:example-young.jpg"},{"id":"professor","role":"The Professor","year":"1978","src":"sample:example-later.jpg"},{"id":"king","role":"The King","work":"Kingdom","year":"1991","src":"sample:example-photo.jpg"}]},"animations":[{"animation":1,"events":[{"action":"open","targets":["captain"]}]},{"animation":2,"events":[{"action":"open","targets":["professor"]}]},{"animation":3,"events":[{"action":"open","targets":["king"]},{"action":"close","targets":[],"at":0.8}]}]}
```

## `film_reel`

Use for: a person's life or a body of work told photo by photo as a strip of 35 mm film under a projector's light, running down a tall frame or across a wide frame (where it rolls sideways and each frame is as wide as its photo can fill): each frame of the strip is one photo filling it (in a tall frame portrait or near-square photos, a landscape photo is refused; in a wide frame landscape photos fill most of the width) with its year printed on it and a short caption, the strip rolls the next frame into the light at the word that names it, only the frame in the light shows its photo (it moves slowly until the next roll) and every other frame is an empty dark cell until its word; a theatre sign with chasing bulbs can drop in over the strip for an honour or a title (a knighthood, an award). Fits a biography, an actor's films, an artist's works in their years. For pictures moving about a place use motion.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":1,"maxItems":30,"items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>` (a picture of the request), `scenery:<2 to 5 plain words>` (a photo of a real place, searched) or `photo:<words>`; the photo fills its frame, cropped round `focus`; a photo whose shape the frame would crop below half of it (a landscape photo in a tall frame) is refused"},"year":{"type":"string","maxLength":12,"description":"the year the photo was taken; the year of the moment the words tell (born 1933) goes in the caption, never on a photo of another year"},"caption":{"type":"string","maxLength":40},"focus":{"type":"number","minimum":0,"maximum":100,"description":"which part of the photo stays in the frame when the frame crops it (the focus): 0 its top, 50 its middle, 20 a face near the top"},"keep":{"required":["x","y","w","h"],"properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1},"w":{"type":"number","minimum":0.01,"maximum":1},"h":{"type":"number","minimum":0.01,"maximum":1}},"description":"the box of the photo the frame never cuts: in a photo of people, one box round every head; else the thing the words name. The photo is placed so the whole box shows, its slow push stops before the box reaches an edge, and a box the frame cannot hold is refused. Give it for every photo of people the frame crops (a photo taller than the frame's shape loses its top and bottom)"},"still":{"type":"boolean","description":"true stops the photo's slow push or pan. Set it for one or two people who already fill the picture, and for any photo with nothing to move towards; leave it out for a landscape, a crowd or a wide view, where the slow move keeps the picture alive"},"fill":{"type":"boolean","description":"changes nothing: every photo fills its frame, cropped round `focus`, and a photo whose shape the frame would crop below half of it is refused; kept so older projects still open"}}}},"marquee":{"required":["name"],"properties":{"top":{"type":"string","maxLength":22},"name":{"type":"string","minLength":1,"maxLength":22},"then":{"type":"string","maxLength":22}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `roll` (targets: one frame id): the strip rolls the named frame into the light, with a blur and a flicker as it runs, and its photo appears as the roll starts, at the word, never before; the frame left behind becomes an empty cell; its year comes in as it stops. A roll on the scene's first words puts that frame in the light from the first moment; with no roll the first frame stands there
- `caption` (targets: frame ids): the named frames' captions come in on their photos; with `text`, a caption already shown changes to these words (a second fact said over the same photo), or a frame with no caption gets them Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `quote` (targets: one frame id): the words of `text` come in over the named frame's photo, in quotation marks on a see-through dark band at the bottom of the photo, above its caption, and stay until the frame rolls away; a second quote on the same photo takes the first one's place. Give it at the animation that speaks the quote, on the photo of the person who said it
- `marquee` (targets: none): the theatre sign drops in over the frame in the light and its bulbs chase round it; it lifts away as the next frame rolls in, so give it at the frame it names
- `rename` (targets: none): the sign's name flips away, its bulbs flash, and its new name flips in where it stood: a person who took a new name, a film retitled

```json
{"template":"film_reel","header":"Film reel","web_data":{"frames":[{"id":"young","src":"sample:example-young-tall.jpg","year":"1956","caption":"First film role","keep":{"x":0.3,"y":0.13,"w":0.4,"h":0.37}},{"id":"star","src":"sample:example-later-tall.jpg","year":"1966","caption":"Alfie","keep":{"x":0.3,"y":0.13,"w":0.4,"h":0.37}}],"marquee":{"top":"Knighted 2000","name":"Sir Michael Caine"}},"animations":[{"animation":1,"events":[{"action":"roll","targets":["young"]},{"action":"caption","targets":["young"]}]},{"animation":2,"events":[{"action":"roll","targets":["star"]},{"action":"caption","targets":["star"]}]},{"animation":3,"events":[{"action":"marquee","targets":[]}]}]}
```

## `flowchart`

Use for: steps, yes/no decisions and loops of a process, laid out top to bottom or left to right; arrows can be coloured (green for yes, red for no), dashed (a path that may not happen) or plain lines with no head, and the look of the chart (the lit step, the travelling dot, the line width, the space between the boxes) is set under `look`.

`web_data` shape:

```json
{"required":["nodes","edges"],"properties":{"direction":{"enum":["down","right"]},"nodes":{"type":"array","minItems":2,"maxItems":10,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":28},"shape":{"enum":["start","step","decision","io","end"]},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"}}}},"edges":{"type":"array","maxItems":14,"items":{"required":["from","to"],"properties":{"from":{"type":"string"},"to":{"type":"string"},"label":{"type":"string","maxLength":12},"colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the arrow's colour, so two ways out of a decision can be told apart (success for the yes arrow, danger for the no arrow); the look's grey when left out"},"dashed":{"type":"boolean","description":"true draws the arrow as a dashed line, for an optional or rare path; a solid line when left out"}}}},"text_size":{"enum":"<text_size>","description":"the size of every word of the chart (the boxes grow with them); `large` for a lesson watched on a phone, `small` for long box texts"},"look":{"description":"how the chart is drawn; leave it out unless the lesson needs it: `directed` false for a plain line between boxes, `lit_colour` danger for an alert step, a larger `dot_size` for a phone, `spacing` roomy for 3 boxes and tight for 10","properties":{"directed":{"type":"boolean","description":"false draws every arrow as a plain line with no head, for a network or a relation that has no direction"},"line_width":{"enum":["thin","normal","thick"],"description":"thin 2 px, normal 3 px, thick 5 px; thick for a lesson watched on a phone"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour a highlighted step is lit in (danger for an alert or a failing step); the look's highlight colour when left out"},"glow":{"type":"boolean","description":"false lights the current step by its colour alone, with no glow round it"},"dot_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the dot a `send` action carries along the arrows; the look's highlight colour when left out"},"dot_size":{"enum":"<text_size>","description":"the size of the travelling dot: small 9 px, normal 14 px, large 22 px"},"hand_drawn":{"enum":["follow","always","never"],"description":"follow: wobbly lines in the whiteboard, chalkboard and blueprint looks only; always: wobbly in every look; never: clean lines in every look"},"spacing":{"enum":["tight","normal","roomy"],"description":"roomy for a chart of 3 boxes that looks lost in the frame, tight for 8 to 10 boxes; the chart is still shrunk to fit the frame"},"box_size":{"enum":"<text_size>","description":"the least size of a box and the room round its words; large for a chart of few short texts"},"boxes":{"enum":["outlined","filled"],"description":"filled lays each box's own colour over it and rounds the arrows' bends, for a polished chart in a finished video; a lit box takes the lit colour"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<text_size>`: `["small","normal","large"]`

Ids:
- node: nodes[].id
- edge: edges[].from->to

Actions:
- `show` (targets: node or edge ids, or none for all): draws each named part in the order named Event settings, optional: `seconds` (how long it takes, 0.8 s without it), `step` (gap between the parts, 0.8 s without it).
- `highlight` (targets: node or edge ids): lights the current step; the step lit before goes back
- `send` (targets: edge ids in order): a dot travels along the named arrows over the animation

```json
{"template":"flowchart","header":"Flowchart","web_data":{"direction":"down","nodes":[{"id":"start","label":"User submits form","shape":"start"},{"id":"check","label":"Password correct?","shape":"decision"},{"id":"session","label":"Create session","style":"success"},{"id":"retry","label":"Show error","style":"warning"}],"edges":[{"from":"start","to":"check"},{"from":"check","to":"session","label":"yes","colour":"success"},{"from":"check","to":"retry","label":"no","colour":"danger","dashed":true},{"from":"retry","to":"start"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start","start->check","check"]}]},{"animation":2,"events":[{"action":"show","targets":["check->session","session","check->retry","retry","retry->start"]}]},{"animation":3,"events":[{"action":"send","targets":["start->check","check->session"]}]}]}
```

## `footage_mix`

Use for: a scene of a video about a place or a thing that is carried by real footage: several clips and photos of it mixed on the narration, each filling the film's place edge to edge. At a word an item takes the screen (`show`) over a short crossfade, a slide or a zoom through, never a hard cut or black; a clip or a photo is cut into the running clip for a few seconds and the running clip comes back where it would be by then (`insert`); a clip jumps on to another of its seconds (`cut`); an item is made to last longer, a clip slowed to fill the time (`stretch`); a photo is shown as if filmed, the camera pushing in, pulling out or moving across it in even light and never standing still, and gliding to one of its boxes (`focus`); short words such as a year or a name come in at their word (`text`). An old film too small to fill the screen is shown whole on a strip of film (`as` film_strip). The clips play without their own sound: the video's music plays. Choose it for the parts of a video about a place where the place itself is shown: its look, its streets, how one gets there. Not for a screen recording of an app or a game, which stays `screen_recording`; not for one photo talked over with lights on its parts, which is `spotlight_photo`; not for a person's life in photos, which is `film_reel`.

`web_data` shape:

```json
{"required":["footage"],"properties":{"footage":{"type":"array","minItems":1,"maxItems":12,"description":"every clip and photo the scene can show, in any order: the events choose when each takes the screen","items":{"required":["id","kind","src"],"properties":{"id":"<id>","kind":{"enum":["clip","photo"]},"src":{"type":"string","minLength":1,"description":"`resource:<file>`: a clip (`.mp4`) or a photo the request gave. It fills the film's place edge to edge, so it is at least half the place's size each way (a tall video's place is 1080 x 1674): a photo that would have to be enlarged more than 2 times is refused, a clip more than 2.7 times (a clip of 720 lines fills a tall frame)"},"clip_start":{"type":"number","minimum":0,"maximum":3600},"clip_end":{"type":"number","minimum":0.1,"maximum":3600,"description":"the last second of the clip the scene uses: a clip still on screen past it is refused, and `stretch` slows the clip so its seconds from where it stands to this one fill the time"},"speed":{"type":"number","minimum":0.4,"maximum":4},"as":{"enum":["full","film_strip"],"description":"a clip only: `film_strip` shows an old film that is too small to fill the frame (480 x 360) whole and sharp, in the lit frame of a strip of 35 mm film whose other frames stand dimmed before and after it, so the strip fills the screen; it needs about 270 pixels across the part shown in a tall video. Never for footage of our own time"},"crop":{"required":["x","y","width","height"],"description":"the part of the clip to keep, as shares; it is cut further to the place's shape round its middle. Left out, the middle of the clip is cut to the place's shape","properties":{"x":{"type":"number","minimum":0,"maximum":0.95},"y":{"type":"number","minimum":0,"maximum":0.95},"width":{"type":"number","minimum":0.05,"maximum":1},"height":{"type":"number","minimum":0.05,"maximum":1}}},"move":{"enum":["push_in","pull_out","across"],"description":"a photo only: the photo's own very small move over its whole time on screen, in even light, never standing still; `across` moves the whole way from its left to its right, so give it only to words that speak of the whole width shown (a long wall, a row of houses, a valley's length)"},"x":{"type":"number","minimum":0,"maximum":1,"description":"a photo only: the point the camera keeps in the middle across, as a share of its width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"a photo only: the point the camera keeps in the middle down, as a share of its height"},"thing":{"type":"string","minLength":1,"description":"a photo only: with it the photo is shown in grey, `colour_thing` brings in the one thing that does not belong there in its one colour, and `natural_colours` gives the whole photo its own colours back. A transparent `.png` of the photo's size that holds the thing alone in its exact shape, made by `scripts/one-colour/make_thing.py`; never a circle round it, and never what holds or carries the thing"},"boxes":{"type":"array","maxItems":6,"description":"a photo only: the parts a `focus` glides to, each box read off the photo","items":{"required":["id","x","y","w","h"],"properties":{"id":"<id>","x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"},"named_by":{"type":"string","maxLength":60,"description":"the words of the sentence spoken at the `focus` that name this part, copied from it word for word; the build refuses a focus without them, since a camera that goes to a thing the voice does not name is a needless move"}}}}}}},"tag":{"description":"how the year, date and name tag looks and where its top left corner stands in a tall frame; the same in every place tool (footage_mix, spotlight_photo, place_dive, screen_recording)","properties":{"look":{"enum":["plate","line","sign","bare"]},"left":{"type":"integer","minimum":0,"maximum":400},"top":{"type":"integer","minimum":0,"maximum":600}}},"texts":{"type":"array","maxItems":8,"items":{"required":["id","text"],"properties":{"id":"<id>","text":{"type":"string","minLength":1,"maxLength":32,"description":"who, where or when the picture does not show (a person's name, a place, a year); never the spoken words again, a summary or a mood, and a name only on a picture of that person"},"place":{"enum":["top_left","bottom","top"],"description":"`top_left` (the default) puts the words in the top left corner, where a year, a date or a name blocks no view; `bottom` and `top` put them at the left of a band low or high in the picture. On a close portrait the top left corner lies on the face: choose `bottom`, under the chin. The build refuses words that lie on a face"},"until":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24,"description":"the id of a later item of `footage`: the words stay over every clip and photo in between and leave as that item comes on the screen; `end` keeps them to the scene's end. Give it to words that hold for several pictures in a row (\"Imagined\" over a what if), never one text for each picture: between two of them the words are gone for a moment"}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<id>`: `{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24}`

Ids:
- item: footage[].id
- box: footage[].boxes[].id
- text: texts[].id

Actions:
- `show` (targets: one item id): the named clip or photo takes the screen over the one before: a crossfade of a quarter second (`how` fade), the new one sliding in as the old one slides out (`slide`), or the old one flying past the camera as it fades (`zoom_through`); never a hard cut and never through black. A clip plays from its `clip_start` the first time, and from where it left the screen when it comes back. The scene's first `show` takes the screen from the scene's first moment. Put it on the words that name what the item shows
- `insert` (targets: one item id): the named clip or photo takes the screen for `seconds`, then the item that was running comes back over the same kind of change; a clip that was running has gone on playing under the insert, so it comes back at the second it would be at by then. Nothing else changes the screen while an insert lasts Event settings, optional: `seconds` (how long the insert lasts, 2 s without it).
- `cut` (targets: one item id: the clip on screen): the clip on the screen jumps on to its second `jump_to` over the short crossfade, and plays on from there
- `stretch` (targets: one item id): counted from the item's `show`: a clip is slowed so its seconds from where it stood then to its `clip_end` last `seconds`, never under 0.4 times its speed (a slower one is refused); a photo's move is made to take `seconds`. Put it in the same animation as the item's `show` Event settings, optional: `seconds` (how long it lasts, 4 s without it).
- `focus` (targets: one box id): the camera glides to the named box of the photo on the screen and closes in on it as far as the photo stays sharp, in even light, and keeps moving slowly after. Put it on the words that name the part Event settings, optional: `seconds` (how long the glide takes, 2 s without it).
- `colour_thing` (targets: one item id: the photo on screen, which has a `thing`): in the photo that stands in grey, the one thing (`thing`) takes its colour and keeps its light and dark; everything else stays grey. Put it on the word that names the thing Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `natural_colours` (targets: one item id: the photo on screen, which has a `thing`): the whole photo goes from grey to its natural colours, and the thing with it. Put it on the word at which one understands what was found Event settings, optional: `seconds` (how long it takes, 1.2 s without it).
- `text` (targets: text ids): each named words come in as a tag (a dark plate with an accent bar, the same tag the other place tools draw) at the word that names them, in the top left corner unless their `place` says otherwise, and go with the item they came in on, or as the item of their `until` comes

```json
{"template":"footage_mix","header":"Footage mix","web_data":{"footage":[{"id":"first-clip","kind":"clip","src":"sample:footage-clip.mp4","clip_start":0},{"id":"region","kind":"photo","src":"sample:example-space-region.jpg","move":"push_in"},{"id":"second-clip","kind":"clip","src":"sample:footage-clip.mp4","clip_start":1}],"texts":[{"id":"where","text":"From above"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["first-clip"]}]},{"animation":2,"events":[{"action":"show","targets":["region"]},{"action":"text","targets":["where"]}]},{"animation":3,"events":[{"action":"show","targets":["second-clip"],"how":"slide"}]}]}
```

## `function_plot`

Use for: a maths or science graph of one to four curves written as formulas in x (a polynomial, sin, cos, tan, exp, ln, a rule in parts) drawn on axes with a grid, then worked on by the teacher: a point running along a curve with its coordinates, the tangent and its slope (also sliding along the curve, to show the slope pass 0 at a top), the area under a curve with its value, the roots, tops and bottoms, a zoom into a part. Choose it for any lesson where the curve IS a formula: slope and derivative, area and integral, solving f(x) = 0, trigonometry (x ticks in multiples of pi), a loss or cost function, a physics graph such as position against time. Choose `scatter` instead for measured points with a fitted line (data, not a formula), `chalkboard` for the working written beside the graph (the derivative's steps), `plot` only when `function_plot` cannot draw the curve, and `physics` for a body moving in a world. Settings in `look` and `text_size` suit the lesson: a larger text and thicker curves for a phone, a different colour for the tangent so it is not mistaken for a curve, `show_numbers` false and the grid off for a quiet picture of a curve's shape, a dashed second curve for the derivative or a prediction.

`web_data` shape:

```json
{"required":["x_range","curves"],"properties":{"x_label":{"type":"string","maxLength":28},"y_label":{"type":"string","maxLength":28},"x_range":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}],"description":"the x values at the left and the right edge of the plot; with x_ticks pi, give 2 pi as 6.2831853 (or more digits): a tick of 2 pi still shows"},"y_range":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}],"description":"the y values at the bottom and the top edge; left out, they are fitted to the curves over the horizontal range (give them when a curve shoots up, such as tan or 1/x)"},"x_ticks":{"enum":["auto","pi"],"description":"`pi` writes the ticks at multiples of pi/2 (pi/2, pi, 3pi/2, 2pi) for a trigonometry lesson; `auto` picks round numbers"},"grid":{"type":"boolean","description":"false starts the scene without the grid; the actions show_grid and hide_grid fade it in or out later"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word on the plot (axis names, numbers, curve names, readouts); `large` for a lesson watched on a phone, `small` for long formulas"},"curves":{"type":"array","minItems":1,"maxItems":4,"items":{"required":["id"],"anyOf":[{"required":["formula"]},{"required":["pieces"]},{"required":["bell"]}],"properties":{"id":{"type":"string"},"label":{"type":"string","maxLength":12},"formula":{"type":"string","maxLength":80,"description":"numbers, x, pi, e, + - * / ^ and brackets; 2x and 3(x+1) mean a product; functions sin cos tan asin acos atan sinh cosh tanh exp ln (natural) log (base 10) log2 sqrt cbrt abs floor ceil round sign min max pow mod atan2, always with brackets, such as sin(x). Give this or `pieces`"},"formula_text":{"type":"string","maxLength":60,"description":"what the Formula action writes after the name; left out, the formula with ^2 as a small 2, pi as the pi sign and * as a dot"},"pieces":{"type":"array","minItems":1,"maxItems":4,"description":"replaces `formula`: each part has its own formula between two x values; an open end is drawn as a ring, a closed end as a dot","items":{"required":["formula"],"properties":{"formula":{"type":"string","maxLength":80},"from":{"type":"number"},"to":{"type":"number"},"from_open":{"type":"boolean"},"to_open":{"type":"boolean"}}}},"bell":{"required":["middle","width"],"description":"replaces `formula`: how values spread round their middle (a normal distribution). `middle` is the mean, `width` the standard deviation, so 68 of 100 values lie within one width of the middle and 95 within two; `total` is the area under the whole curve (100 for shares in percent, 1 for a probability). The Formula action writes 'middle 50, width 15'","properties":{"middle":{"type":"number"},"width":{"type":"number","exclusiveMinimum":0},"total":{"type":"number","exclusiveMinimum":0}}},"domain":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"width":{"type":"number","minimum":2,"maximum":14},"dashed":{"type":"boolean"}}}},"look":{"description":"how the plot is drawn; leave it out unless the lesson needs it: thicker `curve_width` for a phone, another `tangent_colour` so the slope line is not mistaken for a curve, `show_numbers` false and `grid` false for a quiet picture of a curve's shape, `decimals` 1 for a young class, a `grid_opacity` near 0 for a clean graph","properties":{"curve_width":{"type":"number","minimum":2,"maximum":14},"axis_width":{"type":"number","minimum":1,"maximum":8},"grid_width":{"type":"number","minimum":0.5,"maximum":5},"grid_opacity":{"type":"number","minimum":0,"maximum":1},"tangent_width":{"type":"number","minimum":2,"maximum":12},"mark_size":{"type":"number","minimum":8,"maximum":40},"fill_opacity":{"type":"number","minimum":0.05,"maximum":0.8},"decimals":{"type":"integer","minimum":0,"maximum":4,"description":"how many decimals the written values have (coordinates, slope, area); left out, 2 decimals, and 3 when the view is zoomed in to less than 2 units wide"},"show_numbers":{"type":"boolean"},"show_curve_names":{"type":"boolean"},"axis_colour":{"type":"string","pattern":"<axis_colour>"},"grid_colour":{"type":"string","pattern":"<axis_colour>"},"text_colour":{"type":"string","pattern":"<axis_colour>"},"trace_colour":{"type":"string","pattern":"<axis_colour>"},"tangent_colour":{"type":"string","pattern":"<axis_colour>"},"mark_colour":{"type":"string","pattern":"<axis_colour>"},"area_colour":{"type":"string","pattern":"<axis_colour>"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<axis_colour>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- curve: curves[].id

Actions:
- `draw` (targets: curve ids, or none for all): each curve is drawn from left to right by a moving pen, then its short name shows beside it; say the curve's meaning while it is drawn
- `formula` (targets: curve ids, or none for all): the short name grows into 'name = formula', as the teacher writes the rule
- `trace` (targets: [curve id, x from, x to]): a point moves along the curve with its two guide lines to the axes and its (x, y) shown; it stays at the end until a clear action
- `tangent` (targets: [curve id, x]): the tangent line is drawn through that point with its slope written beside it
- `slide` (targets: [curve id, x from, x to]): the tangent moves along the curve and its slope number changes with it, passing 0 at a top or a bottom; for the lesson that the slope is the derivative
- `area` (targets: [curve id, x from, x to]): the area between the curve and the x axis grows from the first x to the second, and its value shows as 'Area = 2.25' (a part below the axis counts as negative)
- `roots` (targets: curve ids, or none for all): a ring appears at each point where the curve crosses y = 0 in the view, with its x written; the view when the animation starts decides what is found
- `maxima` (targets: curve ids, or none for all): a ring appears at the top of each hill in the view, with its (x, y) written
- `minima` (targets: curve ids, or none for all): a ring appears at the bottom of each valley in the view, with its (x, y) written
- `zoom` (targets: [x from, x to]): the view glides to that range, ticks and tags re-placed; drawings made earlier stay and grow with it
- `reset_view` (targets: none): the view glides back to the data's ranges
- `show_grid` (targets: none): the grid fades in
- `hide_grid` (targets: none): the grid fades out
- `clear` (targets: any of: trace, tangent, area, marks; none for all of them): what an earlier trace, tangent, slide, area, or roots, maxima and minima action put on the plot fades out; the curves stay

```json
{"template":"function_plot","header":"Function plot","web_data":{"x_label":"x","y_label":"y","x_range":[-2.6,2.6],"y_range":[-4,4],"grid":true,"curves":[{"id":"f","label":"f(x)","formula":"x^3 - 3x"},{"id":"g","label":"g(x)","formula":"2*sin(x)","formula_text":"2 sin x","dashed":true}]},"animations":[{"animation":1,"events":[{"action":"draw","targets":["f"]}]},{"animation":2,"events":[{"action":"formula","targets":["f"]}]},{"animation":3,"events":[{"action":"draw","targets":["g"]}]},{"animation":4,"events":[{"action":"trace","targets":["f",-2.2,0.6]}]},{"animation":5,"events":[{"action":"clear","targets":["trace"]},{"action":"tangent","targets":["f",0.6]}]},{"animation":6,"events":[{"action":"clear","targets":["tangent"]},{"action":"slide","targets":["f",-1.6,1]}]},{"animation":7,"events":[{"action":"clear"},{"action":"roots","targets":["f"]}]},{"animation":8,"events":[{"action":"maxima","targets":["f"]},{"action":"minima","targets":["f"]}]},{"animation":9,"events":[{"action":"clear","targets":["marks"]},{"action":"area","targets":["f",-1.7320508,0]}]},{"animation":10,"events":[{"action":"zoom","targets":[-1.7,0.3]}]},{"animation":11,"events":[{"action":"hide_grid"}]},{"animation":12,"events":[{"action":"reset_view"},{"action":"show_grid"}]}]}
```

## `funnel`

Use for: a funnel (people dropping out from stage to stage: visitors, sign-ups, buyers; each band as wide as its number against the first (600 of 6,000 is a tenth as wide); dots pouring through, the ones leaving turning red and falling out beside it) or a pyramid (levels stacked with the broadest at the bottom: a test pyramid, a hierarchy of needs, a food pyramid).

`web_data` shape:

```json
{"required":["shape","levels"],"properties":{"shape":{"enum":["funnel","pyramid"]},"levels":{"type":"array","minItems":2,"maxItems":7,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":20},"value":{"type":"number","minimum":0},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|accent|#[0-9a-fA-F]{6})$","description":"the band's colour, so a stage that means something looks like it (success for the ones who paid, muted for the lost levels); by the level's place when left out"}}}},"value_suffix":{"type":"string","maxLength":10},"show_values":{"type":"boolean","description":"false leaves each level's number out of its text, for a funnel that shows only names and `show_rates`"},"show_rates":{"enum":["none","first","previous"],"description":"a third line under a level's number: its share of the first level (\"30%\") or of the level before (\"30% of the level before\"); needs a number on every level; use `previous` for the conversion from step to step, `first` for the overall share that reaches the end"},"rate_decimals":{"type":"integer","minimum":0,"maximum":1},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the funnel (the names, the numbers, the shares); `large` for a lesson watched on a phone, `small` for long level names"},"look":{"description":"how the shape and the pour are drawn; leave it out unless the lesson needs it: `shape_place` centre and `shape_width` wide for short names, `names_place` inside when the bands are wide, a small `band_gap` for a pyramid that must read as one shape, `show_leaving` false so the pour shows only the drop in width; the dot settings are used by the `pour` action, which needs a number on every level","properties":{"shape_width":{"enum":["narrow","normal","wide"]},"shape_place":{"enum":["left","centre"],"description":"left (the default) stands the shape a little left of a wide frame's middle, which leaves room on the right for the names of narrow levels; centre puts it in the middle; a tall frame always puts it in the middle"},"names_place":{"enum":["auto","inside","beside"]},"band_gap":{"type":"number","minimum":0,"maximum":40},"outline_width":{"type":"number","minimum":0,"maximum":12},"dim_strength":{"type":"number","minimum":0.1,"maximum":0.8},"dot_count":{"type":"integer","minimum":10,"maximum":120},"dot_size":{"type":"number","minimum":6,"maximum":20},"dot_colour":{"type":"string","pattern":"^(text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"leaving_colour":{"type":"string","pattern":"^(text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"show_leaving":{"type":"boolean"}}}}}
```

Ids:
- level: levels[].id

Actions:
- `show` (targets: level ids, or none for every level (a funnel from the top, a pyramid from the bottom)): the named levels appear in order; a level not shown yet stays hidden, so show each level in the animation that names it
- `highlight` (targets: level ids): outlines the named levels and dims the other shown ones, their names kept readable
- `pour` (targets: none): funnel whose every level has a value: dots pour in at the top, and at each level the share that does not go on turns red and falls out beside the funnel

```json
{"template":"funnel","header":"Funnel","web_data":{"shape":"funnel","levels":[{"id":"visit","name":"Visited","value":1000},{"id":"cart","name":"Added to cart","value":300},{"id":"paid","name":"Paid","value":90}],"value_suffix":" people"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"pour"}]},{"animation":3,"events":[{"action":"highlight","targets":["cart"]}]}]}
```

## `game_cabinet`

Use for: NOT CHOSEN for a recording of a game or an app: a recording plays full screen with `screen_recording`, never inside a cabinet, a phone or any frame, and this tool cannot be used without a recording. It draws a game on an arcade cabinet with its recording on the screen, a phone beside it, stat chips and a verdict stamp. Wide and tall video.

`web_data` shape:

```json
{"required":["name","desktop"],"properties":{"name":{"type":"string","minLength":1,"maxLength":20},"desktop":{"required":["src"],"properties":{"src":{"type":"string","minLength":1},"clip_start":{"type":"number","minimum":0,"maximum":3600},"speed":{"type":"number","minimum":0.25,"maximum":4}}},"phone":{"required":["src"],"properties":{"colour":{"enum":["sky","coral","pink","mint"]},"src":{"type":"string","minLength":1},"clip_start":{"type":"number","minimum":0,"maximum":3600},"speed":{"type":"number","minimum":0.25,"maximum":4}}},"chips":{"type":"array","maxItems":6,"items":{"required":["id","label","value"],"properties":{"id":"<id>","label":{"type":"string","minLength":1,"maxLength":14},"value":{"type":"string","minLength":1,"maxLength":10},"tone":{"enum":["plain","good","bad","sky","mint","pink","peach"]}}}},"stamps":{"type":"array","maxItems":6,"items":{"required":["id","text","mood"],"properties":{"id":"<id>","text":{"type":"string","minLength":1,"maxLength":28},"mood":{"enum":["good","bad"]}}}},"marks":{"type":"array","maxItems":8,"items":{"required":["id","x","y","width","height"],"properties":{"id":"<id>","on":{"enum":["desktop","phone"]},"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1},"width":{"type":"number","minimum":0.01,"maximum":1},"height":{"type":"number","minimum":0.01,"maximum":1},"shape":{"enum":["circle","arrow"]},"kind":{"enum":["fault","strength"]},"label":{"type":"string","maxLength":32}}}},"look":{"enum":["light","video"]},"colour":{"enum":["coral","sky","mint","tangerine","pink"]},"text_size":{"enum":["small","normal","large"]}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<id>`: `{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24}`

Ids:
- chip: chips[].id
- stamp: stamps[].id
- mark: marks[].id

Actions:
- `show` (targets: chip ids, cabinet, phone; none for the cabinet, the phone and every chip in turn): brings the named parts in, one after another in the order named: the cabinet drops in with a bounce and its marquee lights blink, the phone slides in, a chip pops up like a sticker slapped on and presses one of the cabinet's buttons; a part no show names is there from the first frame, so a scene whose show names only chips has the cabinet and the phone standing at once and the chips coming on the words that name them Event settings, optional: `seconds` (how long a part takes, 0.5 s without it), `step` (gap between the parts, 0.25 s without it).
- `play` (targets: the ids desktop and phone; none for every recording the scene has): plays the named recordings on from where they stand (the first play from their start second) until a pause or the scene's end; at its end a recording stays on its last picture
- `pause` (targets: the ids desktop and phone; none for every recording the scene has): stops the named recordings on the picture they show
- `point` (targets: mark ids): draws each named place's laser-pen circle or arrow on its recording, then its words; the places pointed at before go Event settings, optional: `seconds` (how long it takes, 0.7 s without it).
- `clear` (targets: none): the circles, arrows and words go
- `stamp` (targets: stamp ids): slaps each named verdict stamp on the cabinet's screen, words only: a good one pops in big and bright, hops twice and bursts into stars; a bad one sinks in slowly, wobbles, sighs and settles tilted; a stamp from before leaves and so do the pointed places; several named stamps come one after another

```json
{"template":"game_cabinet","header":"Game cabinet","web_data":{"name":"Snake Rush","desktop":{"src":"sample:screen-recording.mp4","clip_start":0,"speed":1},"phone":{"src":"sample:screen-recording.mp4","clip_start":2,"speed":1},"chips":[{"id":"build","label":"Build","value":"9 min"},{"id":"rounds","label":"Fix rounds","value":"1"},{"id":"tests","label":"Tests","value":"24/24","tone":"good"}],"stamps":[{"id":"wow","text":"Works first time","mood":"good"},{"id":"hmm","text":"Score stays at zero","mood":"bad"}],"marks":[{"id":"score","x":0.04,"y":0.04,"width":0.3,"height":0.12,"kind":"fault","label":"Score never moves"}],"colour":"coral"},"animations":[{"animation":1,"events":[{"action":"show","targets":["cabinet","phone"]},{"action":"play","targets":["desktop","phone"]}]},{"animation":2,"events":[{"action":"show","targets":["build","rounds","tests"],"step":0.4}]},{"animation":3,"events":[{"action":"point","targets":["score"]}]},{"animation":4,"events":[{"action":"stamp","targets":["hmm"]}]},{"animation":5,"events":[{"action":"stamp","targets":["wow"]}]}]}
```

## `gantt`

Use for: a schedule (Gantt chart): tasks as bars over days or weeks, arrows from a task to the ones that wait on it, the critical path lit, a today line, how much of a task is done.

`web_data` shape:

```json
{"required":["span","tasks"],"properties":{"span":{"type":"integer","minimum":3,"maximum":60},"unit":{"type":"string","maxLength":8},"tasks":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","name","start","length"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":18},"start":{"type":"number","minimum":0},"length":{"type":"number","exclusiveMinimum":0},"after":{"type":"array","items":{"type":"string"}},"colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"}}}}}}
```

Ids:
- task: tasks[].id

Actions:
- `show` (targets: none): the task names and the day scale appear Event settings, optional: `seconds` (how long it takes, 0.4 s without it), `step` (gap between the names, 0.12 s without it).
- `grow` (targets: task ids, or none for every task): each bar grows from its first day, in order, with the arrows into it; the day scale comes in with the first growth when no `show` brought it Event settings, optional: `seconds` (how long it takes, 0.6 s without it), `step` (gap between the bars, 0.4 s without it).
- `highlight` (targets: task ids, or none for the critical path): lights the named bars and dims the others. With no task named it lights the critical path, which the page works out from `after` and `length`: every task of the longest chain, start to finish (plan, build, ship in the example). Name tasks only to light some other set Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `today` (targets: [day]): the today line appears at that day, or moves to it Event settings, optional: `seconds` (how long it takes, 1 s without it).
- `progress` (targets: [task id, share from 0 to 1]): that share of the bar darkens: done Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `delay` (targets: [task id, days]): the task runs that many days longer and every task waiting on it, directly or through others, slides later by as much, with its arrows: one late task on the critical path moving the launch. Leave room for it in `span` Event settings, optional: `seconds` (how long it takes, 0.8 s without it).

```json
{"template":"gantt","header":"Gantt","web_data":{"span":10,"unit":"day","tasks":[{"id":"plan","name":"Plan","start":0,"length":2},{"id":"build","name":"Build","start":2,"length":5,"after":["plan"]},{"id":"ship","name":"Ship","start":7,"length":1,"after":["build"]}]},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"grow"}]},{"animation":2,"events":[{"action":"today","targets":[4]},{"action":"progress","targets":["build",0.4]}]},{"animation":3,"events":[{"action":"highlight"}]},{"animation":4,"events":[{"action":"delay","targets":["build",1]}]}]}
```

## `gauge`

Use for: a level on a meter: a dial whose needle moves through coloured zones (load, speed, a score), or progress bars that fill; a dial can be a speedometer (half circle), write its scale, and read 4.7 of 10 with a decimal; bars can each have a colour and a scale of their own and show their share in percent.

`web_data` shape:

```json
{"required":["kind"],"properties":{"kind":{"enum":["dial","bars"]},"min":{"type":"number"},"max":{"type":"number"},"unit":{"type":"string","maxLength":4},"caption":{"type":"string","maxLength":24},"decimals":{"type":"integer","minimum":0,"maximum":3,"description":"how many decimals every number of the meter has (the dial's reading and scale, the bars' numbers); 0 (the default) writes whole numbers; use 1 for a score such as 4.7 of 10, so the reading does not round to 5"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the meter (the reading, the caption, the scale, the bar names and numbers); `large` for a lesson watched on a phone, `small` for long bar names"},"zones":{"type":"array","maxItems":4,"items":{"required":["to","style"],"properties":{"to":{"type":"number"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"}}}},"look":{"description":"how the dial is drawn; leave it out unless the lesson needs it: `show_scale` true so a viewer reads what the needle's place means before the number counts up, `sweep` half for a speedometer, a thinner `arc_width` for a quiet gauge, `show_value` false when the voice says the number","properties":{"show_scale":{"type":"boolean","description":"true writes the lowest and the highest value (with the unit) at the two ends of the arc, and a number at each mark when `show_ticks` is on"},"show_ticks":{"enum":["none","few","many"],"description":"small lines across the arc at equal steps: few (4 steps) or many (10 steps)"},"sweep":{"enum":["three_quarters","half","full"]},"arc_width":{"type":"number","minimum":20,"maximum":90},"needle_style":{"type":"string","pattern":"^(text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"show_value":{"type":"boolean"},"show_caption":{"type":"boolean"}}},"bars":{"type":"array","maxItems":4,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":24},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the bar's fill colour, so bars that mean different things look different (danger for a disk that is nearly full, success for a healthy one); the main colour when left out"},"max":{"type":"number","description":"the value that fills this bar completely; the meter's `max` when left out, so a bar in gigabytes and a bar in percent can share one gauge"}}}},"bar_look":{"description":"how the bars are drawn; leave it out unless the lesson needs it: `show_as` percent when the values are in a unit but the lesson is about how full each bar is","properties":{"bar_thickness":{"enum":["thin","normal","thick"]},"bar_ends":{"enum":["round","square"]},"highlight_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"show_as":{"enum":["value","percent","both"]}}}},"allOf":[{"if":{"properties":{"kind":{"const":"bars"}},"additionalProperties":true},"then":{"required":["bars"],"properties":{"bars":{"minItems":1}},"additionalProperties":true}}]}
```

Ids:
- bar: bars[].id

Actions:
- `show` (targets: bar ids, or none (the dial)): the dial or the bars appear, empty, at the minimum
- `set` (targets: [value] on a dial, [bar id, value] on bars): the needle or the bar moves to the value, its number counting along
- `highlight` (targets: bar ids): the named bars fill in the accent colour

```json
{"template":"gauge","header":"Gauge","web_data":{"kind":"dial","min":0,"max":100,"unit":"%","caption":"CPU load","zones":[{"to":60,"style":"success"},{"to":85,"style":"warning"},{"to":100,"style":"danger"}]},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"set","targets":[35]}]},{"animation":2,"events":[{"action":"set","targets":[92]}]}]}
```

## `geometry`

Use for: a maths teacher's construction on a plane: named points, segments, rays, lines, circles, arcs, angles that read their own degrees, triangles and polygons, squares on the sides, equal-length ticks, parallel marks, a perpendicular, bisectors, a midpoint, and a value written beside a part ('5 cm', 'α = 50°'); each part is drawn as with a ruler or a compass, then labelled, measured, shaded, moved (a point slides and every part tied to it follows, its angles and lengths changing live) or cleared. Choose it for triangles, the angle sum, Pythagoras, the circle (radius, chord, inscribed angle), midpoints and bisectors: a figure with measures or a point that moves. Choose `chalkboard` instead for handwriting: formulas, matrices, a word table or a worked line of text; choose `function_plot` for the graph of a function on axes and `number_line` for numbers on a line.

`web_data` shape:

```json
{"required":["points"],"properties":{"points":{"type":"array","minItems":1,"maxItems":16,"description":"the figure's named points. A free point (`at`) can `move`, a point on a circle (`polar`) can `orbit`, a `midpoint` and a `foot` follow other points","items":{"required":["id"],"anyOf":[{"required":["at"]},{"required":["polar"]},{"required":["midpoint"]},{"required":["foot"]}],"properties":{"id":{"type":"string","maxLength":8},"label":{"type":"string","maxLength":6},"name":{"type":"boolean"},"label_dir":{"type":"number"},"at":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}],"description":"x then y, y pointing up; give the real lengths of the lesson"},"polar":{"type":"array","minItems":3,"maxItems":3,"prefixItems":[{"type":"string"},{"type":"number"},{"type":"number"}],"description":"[centre point id, radius, angle in degrees from the right, anticlockwise]"},"midpoint":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"},"prefixItems":[{"type":"string"},{"type":"string"}]},"foot":{"required":["from","onto"],"properties":{"from":{"type":"string"},"onto":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"},"prefixItems":[{"type":"string"},{"type":"string"}]}}}}}},"parts":{"type":"array","maxItems":24,"description":"the lines, circles, angles and marks of the figure, built on the points and drawn by a `draw` action; list squares and triangles before the lines that bound them","items":{"required":["id","kind"],"properties":{"id":{"type":"string"},"kind":{"enum":["segment","ray","line","circle","arc","angle","polygon","square","perpendicular","bisector","perp_bisector","equal","parallel"],"description":"segment, ray, line: `from` a point `to` another; circle: `centre` and `radius` (or `through`), or `through_three` for the circle through three points; arc: round `centre` from one point to another; angle: corner `at`, a point on each side; polygon: corner `points`; square: `on` a segment; perpendicular: `from` a point `onto` a line; bisector: halves the angle `at` a corner; perp_bisector: on a segment's middle; equal, parallel: mark segments `of` the figure"},"text":{"type":"string","maxLength":16},"style":{"type":"string","pattern":"<style>","description":"a look colour or `#rrggbb`; leave it out to take the kind's colour, and give one only to tell parts apart (the three squares of Pythagoras)"},"dash":{"type":"boolean"},"width":{"type":"number","minimum":2,"maximum":16},"from":{"type":"string","description":"where it starts; angle, arc, bisector: a point on one side; perpendicular: the point it drops from"},"to":{"type":"string","description":"where it ends or a point it passes through; angle, bisector: a point on the other side"},"centre":{"type":"string"},"through_three":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"string"},"prefixItems":[{"type":"string"},{"type":"string"},{"type":"string"}],"description":"three point ids that lie on the circle and not on one line; the circle through them is drawn and the centre is worked out, so `centre`, `radius` and `through` are left out"},"radius":{"type":"number","exclusiveMinimum":0},"through":{"type":"string"},"at":{"type":"string"},"right":{"type":"boolean"},"arcs":{"type":"integer","minimum":1,"maximum":3},"points":{"type":"array","minItems":3,"maxItems":8,"items":{"type":"string"}},"on":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"},"prefixItems":[{"type":"string"},{"type":"string"}]},"away_from":{"type":"string"},"side":{"enum":["left","right"]},"onto":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"string"},"prefixItems":[{"type":"string"},{"type":"string"}]},"foot":{"type":"string","maxLength":4},"meets":{"type":"string","maxLength":4},"midpoint":{"type":"string","maxLength":4},"length":{"type":"number","exclusiveMinimum":0},"marks":{"type":"boolean"},"of":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string"}},"count":{"type":"integer","minimum":1,"maximum":3}}}},"unit":{"enum":["none","cm","m","mm","km"],"description":"the unit written after every length and (squared) after every area; `cm` for a school drawing, `none` for pure numbers or Pythagoras with plain squares"},"decimals":{"type":"integer","minimum":0,"maximum":3,"description":"how many decimals a length or an area shows; leave it out for one decimal at most"},"angle_decimals":{"type":"integer","minimum":0,"maximum":2,"description":"how many decimals an angle shows; leave it out for whole degrees"},"view":{"type":"array","minItems":4,"maxItems":4,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"},{"type":"number"},{"type":"number"}],"description":"x from, x to, y from, y to in the drawing's units; the figure is fixed in that window for the whole scene"},"camera":{"enum":["grow","fixed"],"description":"`grow` (the default) fits the picture to what is on screen and makes room as parts and moved points arrive; `fixed` fits the finished figure from the first frame"},"grid":{"type":"boolean","description":"true for Pythagoras and any lesson that counts squares or reads coordinates"},"grid_step":{"type":"number","exclusiveMinimum":0},"text_size":{"enum":["small","normal","large"],"description":"the size of every name, value and line of words in the figure"},"look":{"description":"how the figure is drawn; leave it out unless the lesson needs it (`show_point_names` false for an exercise where the viewer finds the names, `show_measures` false to keep the numbers for a later animation)","properties":{"line_width":{"type":"number","minimum":2,"maximum":14},"point_size":{"type":"number","minimum":4,"maximum":24},"shade_strength":{"type":"number","minimum":5,"maximum":80},"show_point_names":{"type":"boolean"},"show_labels":{"type":"boolean"},"show_measures":{"type":"boolean"},"line_colour":{"type":"string","pattern":"<style>"},"arc_colour":{"type":"string","pattern":"<style>"},"angle_colour":{"type":"string","pattern":"<style>"},"guide_colour":{"type":"string","pattern":"<style>"},"point_colour":{"type":"string","pattern":"^(accent|text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"highlight_colour":{"type":"string","pattern":"<style>"},"grid_colour":{"type":"string","pattern":"^(text|primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"note_colour":{"type":"string","pattern":"^(accent|text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<style>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- point: points[].id
- foot: parts[].foot
- meets: parts[].meets
- midpoint: parts[].midpoint
- part: parts[].id

Actions:
- `place` (targets: point ids, or none for every point the scene lists): each point pops in with a ring and its name; a point also appears by itself when a Draw reaches it. Place the points the sentence names, then draw
- `draw` (targets: part ids, or none for all, drawn one after another): each part is drawn by a pen as with a ruler or a compass: a line grows from its first point, a circle is swept by a compass arm, an arc or angle sweeps round, a polygon or square goes edge by edge, a perpendicular drops to its right-angle square, ticks and marks pop on their segments. Draw the sides first, then the angles and helper lines the voice names
- `label` (targets: part ids (each needs `text`)): the part's `text` is written beside it, where it touches no line and no other word (a name such as a, b, c, α or ∠APB)
- `measure` (targets: part ids: segment, angle, arc, polygon, square, perpendicular, bisector): what the part is worth now is written beside it: a length (5 cm), an angle's degrees (60°), an area (25), a bisector's half angle; with the part's `text` too it reads `a = 3 cm`; it follows the figure while a point moves
- `highlight` (targets: part or point ids): the part turns thick and takes the highlight colour; a point gets a ring Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `unhighlight` (targets: part or point ids, or none for everything highlighted): what was highlighted goes back to normal
- `move` (targets: [point id, x, y]): the point glides there; every part tied to it follows, angles, lengths and equations changing as they go. Use it to show that a sum or a ratio does not depend on the figure
- `orbit` (targets: [point id, degrees]): the point slides along its circle to that angle; the parts tied to it follow. Use it for the inscribed angle, which stays the same wherever the point goes
- `shade` (targets: part ids: polygon, square, circle, angle, arc): the inside fades in as a tinted fill Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `equation` (targets: [word, word, ...] the words and signs of one line in order; a word that names a part is written as what the part measures): one line is written under the figure: ['angA','+','angB','+','angC','='] writes 50° + 60° + 70° = 180° and ['sqa','+','sqb','=','sqc'] writes 9 + 16 = 25; part ids become what they measure (live), other words are written as they are; angles are rounded so the sum always adds up Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `caption` (targets: [text]): a sentence appears under the figure; it replaces the earlier caption or equation Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `clear` (targets: part or point ids, or none for every part and the line under the figure): those fade out; points stay unless named; a cleared part can be drawn again
- `show_grid` (targets: none): graph paper fades in
- `hide_grid` (targets: none): graph paper fades out

```json
{"template":"geometry","header":"Geometry","web_data":{"points":[{"id":"A","at":[0,0]},{"id":"B","at":[8,0]},{"id":"C","at":[4.7392,5.6479]}],"parts":[{"id":"tri","kind":"polygon","points":["A","B","C"]},{"id":"angA","kind":"angle","at":"A","from":"B","to":"C","text":"α"},{"id":"angB","kind":"angle","at":"B","from":"C","to":"A","text":"β"},{"id":"angC","kind":"angle","at":"C","from":"A","to":"B","text":"γ"}]},"animations":[{"animation":1,"events":[{"action":"place","targets":["A","B","C"]}]},{"animation":2,"events":[{"action":"draw","targets":["tri"]},{"action":"shade","targets":["tri"]}]},{"animation":3,"events":[{"action":"draw","targets":["angA","angB","angC"]}]},{"animation":4,"events":[{"action":"label","targets":["angA","angB","angC"]},{"action":"measure","targets":["angA","angB","angC"]}]},{"animation":5,"events":[{"action":"equation","targets":["angA","+","angB","+","angC","="]}]},{"animation":6,"events":[{"action":"highlight","targets":["angC"]},{"action":"move","targets":["C",6.6108,7.8785]}]},{"animation":7,"events":[{"action":"unhighlight","targets":["angC"]},{"action":"caption","targets":["The three angles always add up to **180°**"]}]}]}
```

## `git_history`

Use for: a git history: commits on one or more branches, a branch made before its first commit, a branch splitting off and being merged back, a fast-forward that only moves a branch's name, a merge stopped by a conflict and the commit that resolves it, where HEAD points, which commit holds a fix or a release.

`web_data` shape:

```json
{"required":["branches","commits"],"properties":{"branches":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","maxLength":14}},"commits":{"type":"array","minItems":1,"maxItems":8,"description":"in the order they were made, left to right; a merge that only fast-forwards is no commit (use the event `fast_forward`), and a merge stopped by a conflict has no commit until it is resolved","items":{"required":["id","branch","message"],"properties":{"id":{"type":"string"},"branch":{"type":"string"},"message":{"type":"string","minLength":1,"maxLength":24},"parents":{"type":"array","maxItems":2,"items":{"type":"string"}}}}}}}
```

Ids:
- commit: commits[].id
- branch: branches[]

Actions:
- `show` (targets: commit ids, or none for all): the commits appear in order, each with its line to its parents; a branch whose name tag is shown moves it to its new commit Event settings, optional: `seconds` (how long it takes, 0.7 s without it), `step` (gap between the commits, 0.4 s without it).
- `head` (targets: one commit id): the HEAD label moves to this commit Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `highlight` (targets: commit ids): lights the named commits; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `done` (targets: commit ids): turns the named commits green for good (a release, the fix) Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `branch` (targets: a branch id, then the commit id it starts from): the branch exists before its first commit: its name appears as a tag on the commit it starts from, and at the left of its lane Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `fast_forward` (targets: a branch id, then a later commit id): the branch's name tag slides forward to that commit and no commit is drawn: a merge with nothing new on the branch merged into Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `conflict` (targets: two commit ids: the tip merged into, then the tip merged): the merge stops: both commits are ringed red and a red "conflict" mark stands in the column after the later one, where the merge commit would go, joined to both by dashed lines; the next commit shown in that column (the merge that resolves it, with both as parents) replaces the mark Event settings, optional: `seconds` (how long it takes, 0.75 s without it).

```json
{"template":"git_history","header":"Git history","web_data":{"branches":["main","search","tidy-up"],"commits":[{"id":"c1","branch":"main","message":"first page"},{"id":"c2","branch":"search","message":"add search box","parents":["c1"]},{"id":"c3","branch":"tidy-up","message":"rename menu","parents":["c2"]},{"id":"c4","branch":"search","message":"rename menu again"},{"id":"c5","branch":"search","message":"keep both names","parents":["c4","c3"]}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["c1"]},{"action":"branch","targets":["main","c1"]},{"action":"branch","targets":["search","c1"]},{"action":"head","targets":["c1"]}]},{"animation":2,"events":[{"action":"show","targets":["c2"]},{"action":"fast_forward","targets":["main","c2"]}]},{"animation":3,"events":[{"action":"show","targets":["c3","c4"]},{"action":"conflict","targets":["c4","c3"]}]},{"animation":4,"events":[{"action":"show","targets":["c5"]},{"action":"head","targets":["c5"]}]}]}
```

## `globe`

Use for: the earth from space: the globe turns to a place, arcs fly between cities.

`web_data` shape:

```json
{"required":["places"],"properties":{"start_lon":{"type":"number","minimum":-180,"maximum":180},"start_lat":{"type":"number","minimum":-60,"maximum":60},"tall_view":{"enum":["follow","whole"],"description":"a tall frame only: `follow` is a close-up whose camera travels with each arc; `whole` draws the globe as wide as the content area and keeps the places shown so far in sight"},"places":{"type":"array","minItems":1,"maxItems":6,"items":{"required":["id","label","lon","lat"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":18},"lon":{"type":"number","minimum":-180,"maximum":180},"lat":{"type":"number","minimum":-90,"maximum":90}}}},"arcs":{"type":"array","maxItems":4,"items":{"required":["id","from","to"],"properties":{"id":{"type":"string"},"from":{"type":"string"},"to":{"type":"string"}}}}}}
```

Ids:
- place: places[].id
- arc: arcs[].id

Actions:
- `turn` (targets: one place id): the globe turns to face that place over the animation, stopping short when a pin shown so far would reach the rim Event settings, optional: `seconds` (how long it takes, 2.5 s without it).
- `mark` (targets: place ids): pins appear with their names; a place at about the same coordinates as an earlier one (home again) shares its pin and adds its name as a second line Event settings, optional: `seconds` (how long it takes, 0.4 s without it), `step` (gap between the pins, 0.25 s without it).
- `arc` (targets: one arc id): an arc rises from one place and lands on the other, a dot riding it and a small head at its end; in a tall frame the camera rides the dot and settles on the place the arc lands on Event settings, optional: `seconds` (how long it takes, 2.2 s without it).

```json
{"template":"globe","header":"Globe","web_data":{"start_lon":10,"start_lat":40,"places":[{"id":"fra","label":"Frankfurt","lon":8.68,"lat":50.11},{"id":"tyo","label":"Tokyo","lon":139.69,"lat":35.69}],"arcs":[{"id":"flight","from":"fra","to":"tyo"}]},"animations":[{"animation":1,"events":[{"action":"mark","targets":["fra","tyo"]}]},{"animation":2,"events":[{"action":"turn","targets":["tyo"]},{"action":"arc","targets":["flight"]}]}]}
```

## `gold_disc_wall`

Use for: a singer's or a band's best known songs or albums, one after the other, any number of them: each is a record on red felt, a gold or platinum record award when its `certified` says it earned one, a plain black record when it earned none, its disc above a brass plate, hung in a zigzag down the wall, three to a part, the parts side by side. Every award hangs dark until its `award`; then the camera is close on it (the disc and its plate fill the frame), a light comes on over the disc, a shine runs across the gold, and the plate is engraved with the work's name and year. For the next work the camera moves down to its award, and sideways when it hangs on the other side or on the next part; at the scene's end it zooms out to the whole wall and holds it. Each disc's paper label is printed with the artist, the work and its year. Nothing turns or plays, as the singer's own recordings are never played. The plates' words take the font of the singer's kind of music (`genre`). Needs no picture: two or more works with their years, and the artist's name.

`web_data` shape:

```json
{"required":["genre","artist","records"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the plates' words take its font"},"artist":{"type":"string","maxLength":24,"description":"the singer's or the band's name as it stands on the records, printed on every disc's label"},"records":{"type":"array","minItems":2,"maxItems":12,"description":"the works in the order the voice names them; three hang on each part of the wall, from the top down, and more than six in two parts","items":{"required":["id","title"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"title":{"type":"string","maxLength":32,"description":"the song's or the album's name, as the voice says it"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the work came out, from the research note"},"certified":{"type":"string","enum":["none","gold","platinum"],"description":"the record award the work really earned, from the research note: a gold or platinum record hangs as that award; a work with none, or none the note holds, hangs as a plain black record"}}}}}}
```

Ids:
- record: records[].id

Actions:
- `award` (targets: one record id): the camera arrives close on the named work's award, the light comes on over its gold disc, a shine runs across it and its plate is engraved with the name and the year; it stays lit. Put it on the word that names the work

```json
{"template":"gold_disc_wall","header":"Gold disc wall","web_data":{"genre":"rock","artist":"The Example Band","records":[{"id":"first","title":"The Long Road Home","year":1975,"certified":"gold"},{"id":"second","title":"Morning Light","year":1977}]},"animations":[{"animation":1,"events":[{"action":"award","targets":["first"]}]},{"animation":2,"events":[{"action":"award","targets":["second"]}]}]}
```

## `gramophone_quote`

Use for: the opening of a video about a singer or a musician that starts on their own words, in the gramophone look: a gramophone plays their record on a table in the sun, and before it stands the record's sleeve with their photo, on which each word comes up while the voice says it. Very limited use: only for a person whose own record is free to use and is the video's music (`musicRecordings`), never for anybody else. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For everybody else use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words","record"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the sleeve shows a part of it about as wide as high, with the face whole"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"record":{"required":["singer","title_lines","year"],"description":"what the record's label says: the very record the video plays","properties":{"singer":{"type":"string","maxLength":24},"title_lines":{"type":"array","minItems":1,"maxItems":2,"items":{"type":"string","maxLength":26},"description":"the title in one or two lines"},"year":{"type":"string","maxLength":12}}},"still":{"type":"boolean","description":"true for the sleeve that brings the words back at the end of the video: every word stands on it, the record turns, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): the person's words come up on the sleeve one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"gramophone_quote","header":"Gramophone quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great.","record":{"singer":"Harry Lauder","title_lines":["Back, Back to Where","the Heather Grows"],"year":"1917"}},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `gramophone_table`

Use for: a part of the story of a singer or a musician, in the gramophone look: a gramophone plays their record on a table in the sun, sleeves with their photos are put down before it, and a telegram can lie down on the still record. When the needle is lifted the video's music stops, and it plays on when the needle goes down, so a blow in the person's life is seen and heard. Very limited use: only for a person whose own record is free to use and is the video's music (`musicRecordings`), never for anybody else. Subtitles stand under it. Tall video only. One scene can hold up to 8 things. Needs photos as the request's pictures (`resource:<file>`). For a film clip or for anybody else use `footage_mix`.

`web_data` shape:

```json
{"required":["record"],"properties":{"record":{"required":["singer","title_lines","year"],"description":"what the record's label says: the very record the video plays","properties":{"singer":{"type":"string","maxLength":24},"title_lines":{"type":"array","minItems":1,"maxItems":2,"items":{"type":"string","maxLength":26},"description":"the title in one or two lines"},"year":{"type":"string","maxLength":12}}},"things":{"type":"array","maxItems":8,"description":"the photos and the telegram in the order the voice tells them","items":{"required":["id","kind"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"kind":{"enum":["photo","telegram"],"description":"photo: a sleeve with the photo is set down before the gramophone. telegram: a paper lies down on the still record"},"src":{"type":"string","description":"`resource:<file>`, for a photo: one of the request's pictures; the sleeve shows a tall part of it, about 2 wide to 3 high, with the face whole"},"name":{"type":"string","maxLength":20,"description":"who is on the photo, when the voice names them here for the first time"},"lines":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","maxLength":26},"description":"for a telegram: its real words as the source has them, up to 4 short lines. Never invented words"}}}},"starts_silent":{"type":"boolean","description":"true when the needle was lifted in an earlier scene and has not gone down since: the scene opens on a still record, with no music"}}}
```

Ids:
- thing: things[].id

Actions:
- `place` (targets: one thing id): what stood there is taken away, and this thing is put down as its word is said, with the viewer close to it. A telegram lies down on the record, so the record must have stopped before. A thing stays at least 2 seconds, and each is placed once
- `stop` (targets: none): the viewer sees the record from near, the needle goes up, the record runs out, and the video's music stops with it, through the scenes that follow, until the next `play`. For the moment the person's life or career breaks off
- `play` (targets: none): the viewer sees the record from near, the needle goes down, the record turns again and the video's music goes on. For the moment the person begins again
- `show_machine` (targets: none): what stood there is taken away and the viewer goes back until the whole gramophone with its horn is in the picture
- `show_record` (targets: none): what stood there is taken away and the viewer goes close to the record and its needle

```json
{"template":"gramophone_table","header":"Gramophone table","web_data":{"record":{"singer":"Harry Lauder","title_lines":["Back, Back to Where","the Heather Grows"],"year":"1917"},"things":[{"id":"young","kind":"photo","src":"sample:example-young-tall.jpg","name":"Harry Lauder"},{"id":"news","kind":"telegram","lines":["COME HOME AT ONCE.","THE SHOW IS YOURS."]}]},"animations":[{"animation":1,"events":[{"action":"place","targets":["young"]}]},{"animation":2,"events":[{"action":"stop","targets":[]},{"action":"place","targets":["news"],"at":0.35}]},{"animation":3,"events":[{"action":"play","targets":[],"at":0.4}]}]}
```

## `graph_walk`

Use for: walking a graph as breadth-first or depth-first search does: the node visited now, the nodes already visited, and the queue or stack of nodes waiting their turn beside the graph.

`web_data` shape:

```json
{"required":["nodes","edges"],"properties":{"direction":{"enum":["down","right"]},"start":{"type":"string","description":"the node the search starts at; the studio works the steps out from it, a model still names every step in the events"},"frontier":{"enum":["queue","stack"],"description":"queue for breadth-first search, stack for depth-first search: the name over the list of waiting nodes"},"directed":{"type":"boolean","description":"false draws plain lines with no arrow heads, for an undirected graph (friends, roads); true for a directed one (links, dependencies)"},"frontier_title":{"type":"string","maxLength":14,"description":"the name written over the waiting list instead of Queue or Stack: To do, Frontier, Warteschlange; leave it out for the usual word"},"show_frontier_hint":{"type":"boolean","description":"false leaves out the line 'next out: top, new in: bottom'; for a quiet panel or when the voice says it"},"current_colour":{"type":"string","pattern":"<current_colour>"},"visited_colour":{"type":"string","pattern":"<current_colour>","description":"the three colours of the walk: now, visited and found; change them so the walk reads at once (a quiet grey for visited, green for found) or to the colours of the lesson"},"found_colour":{"type":"string","pattern":"<current_colour>"},"walk_speed":{"type":"number","minimum":0.5,"maximum":3,"description":"how fast the dot travels and the graph is drawn: below 1 for a slow lesson, above 1 for a long graph in a short animation"},"text_size":{"enum":["small","normal","large"],"description":"the size of the words in the nodes, on the lines and in the waiting list; `large` for a phone, `small` for long node names"},"nodes":{"type":"array","minItems":2,"maxItems":12,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":12},"shape":{"enum":["pill","box","diamond","slanted"],"description":"the node's shape: pill (the default), box, diamond for a decision, slanted for an input or output; give the start and the goal their own shape so they are found at once"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the node's outline colour; mark the start and the goal, or the groups of a graph, by colour"}}}},"edges":{"type":"array","maxItems":20,"items":{"required":["from","to"],"properties":{"from":{"type":"string"},"to":{"type":"string"},"label":{"type":"string","maxLength":8,"description":"a weight or a name written on the line: the distances of a shortest-path lesson, the cost of a road"}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<current_colour>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- node: nodes[].id
- edge: edges[].from->to

Actions:
- `show` (targets: node and edge ids, or none for the whole graph): draws the named parts in order Event settings, optional: `seconds` (how long it takes, 0.8 s without it), `step` (gap between the parts, 0.35 s without it).
- `visit` (targets: one node id): the walk is now at this node (lit); the node before is marked visited
- `explore` (targets: one edge id): a dot travels along the edge Event settings, optional: `seconds` (how long it takes, 1 s without it).
- `frontier` (targets: node ids, the next one out first): the queue or stack panel changes to this list Event settings, optional: `seconds` (how long it takes, 0.45 s without it), `step` (gap between the cards, 0.08 s without it).
- `done` (targets: node ids): turns the named nodes green for good (the goal found)

```json
{"template":"graph_walk","header":"Graph walk","web_data":{"start":"a","frontier":"queue","nodes":[{"id":"a","label":"A"},{"id":"b","label":"B"},{"id":"c","label":"C"}],"edges":[{"from":"a","to":"b"},{"from":"a","to":"c"}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"visit","targets":["a"]},{"action":"frontier","targets":["b","c"]}]},{"animation":3,"events":[{"action":"explore","targets":["a->b"]},{"action":"visit","targets":["b"],"at":0.4},{"action":"frontier","targets":["c"],"at":0.4}]},{"animation":4,"events":[{"action":"explore","targets":["a->c"]},{"action":"visit","targets":["c"],"at":0.4},{"action":"frontier","targets":[],"at":0.4}]}]}
```

## `hall_doors`

Use for: the opening of a video about a performer who was shut out and performed all the same, in the open hall look: the portrait is a framed poster on a wooden stand on the steps of a white marble concert hall; the camera is close on the face, at `open` it draws back over rows of chairs under the open sky, at `name` the name is printed under the portrait, and at `doors` the camera goes to the tall doors beside it, which are shut with a chain and a lock. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `cell_wall`, `march_rise`, `sheet_secret`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a portrait with a clear look, at least 700 px wide; the poster shows it with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name, printed under the portrait as on a concert poster"}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face back over the rows of chairs in about three seconds. Put it on the words that say the person performed outside
- `name` (targets: none): the name comes in on the poster. Put it at the word that says the name
- `doors` (targets: none): the camera goes to the doors beside the picture in about three seconds. Put it on the words that say who was kept out

```json
{"template":"hall_doors","header":"Hall doors","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"name","targets":[]},{"action":"open","targets":[],"at":0.4}]},{"animation":2,"events":[{"action":"doors","targets":[],"at":0.5}]}]}
```

## `hall_farewell`

Use for: the moment the voice tells that the performer the video is about died, in the open hall look: the camera is close on the framed picture on the lit stage of a concert hall; at `remember` it draws back over the rows of red seats and out through the open doors, and the name and the years are cut into the stone over them. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `cell_farewell`, `sheet_farewell`, `march_farewell`, `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait at least 700 px wide; the frame shows it with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the video says it"}}}
```

Ids:

Actions:
- `remember` (targets: none): the camera goes from the face back over the seats and through the open doors in about four seconds, then the name and the years are cut into the stone. Put it on the words of the death

```json
{"template":"hall_farewell","header":"Hall farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]}]}
```

## `hall_quote`

Use for: a person's own words in the open hall look: the portrait stands framed before the white marble wall of a concert hall, the camera is close on the face while the narrator leads in to the words and draws back at `open`; at `write` the words are cut into the stone over the picture line by line while the voice speaks them. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `cell_quote`, `march_quote`, `sheet_quote`, `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","lines"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, at least 700 px wide; the frame shows it with the face whole"},"lines":{"type":"array","minItems":1,"maxItems":6,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks: two to three words to a line, at most 15 letters, so that the letters stay large","items":{"type":"string","maxLength":18}}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face back to the wall in about two and a half seconds. Put it on the last words before the quotation
- `write` (targets: none): the lines are cut one after the other over the time the voice speaks them, so put it at the start of the animation that speaks them

```json
{"template":"hall_quote","header":"Hall quote","web_data":{"src":"sample:example-photo.jpg","lines":["I would do","it all again."]},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"write","targets":[]}]}]}
```

## `hands_quote`

Use for: the opening of a video that starts on a person's own words, in the look of the speaking hands: the person's photo hangs in a wooden frame on the papered wall of a home in the morning sun, and each word comes up under it while the voice says it. For somebody who said much without words (a silent actor, a mime, a dancer, a deaf person or a child of deaf parents). No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For a person whose story has no hands in it use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the frame shows a part of it a little wider than high, with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the frame that brings the words back at the end of the video: every word stands in it, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): the person's words come up under the photo one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"hands_quote","header":"Hands quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `hands_wall`

Use for: a part of the story of a person who said much without words, in the look of the speaking hands: the person's photos hang in wooden frames on the papered wall of a home in the morning sun, the viewer goes along the wall from photo to photo, and under a photo the shadows of hands come up and say what the voice tells: two hands speak and spell a name, they stiffen, a child's hand comes to them, two hands make a bird, one hand shows one or two fingers, a hand sinks. For a silent actor, a mime, a dancer, a deaf person or a child of deaf parents. Subtitles stand under it. Tall video only. Needs one to five photos as the request's pictures (`resource:<file>`). A sentence that says nothing of hands, touching or silence gets a photo and no hand.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":5,"description":"the photos in the order they hang, from left to right, which is the order the viewer sees them; the scene opens at the first","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures; the frame shows a part of it three quarters as wide as high, with the largest face whole"}}}},"spell":{"type":"string","pattern":"^[ABCDFILNOSUVWY]+$","minLength":2,"maxLength":6,"description":"a short name in capital letters that the right hand spells again and again while it talks (`talk`), in the American finger alphabet, which holds these letters here: A B C D F I L N O S U V W Y. Only for a person of a country with that alphabet, and only a name that fits the sentence. Left out, the hands move with no letters"}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the viewer goes along the wall to this photo; hands that are up sink away, and the sun is bright again. Each photo is shown once, and never one the viewer has passed
- `raise_hands` (targets: none): the shadows of two hands come up under the photo and rest there: the hands of somebody the sentence names
- `talk` (targets: none): the two hands speak until the next event: the right one spells the word of `spell`, the left one opens and closes. Hands that are not up yet come up first
- `stiffen` (targets: none): the two hands close halfway, sink a little and stay still, and the sun fades: an illness, old age or fear stops them. It takes 4 seconds
- `help` (targets: none): a smaller hand comes up and is laid at the stiff one, and the sun comes back: somebody helps. Only after `stiffen`
- `bird` (targets: none): two small hands cross at the wrists and beat like a bird's wings until the next event: a child acts out a story
- `raise_hand` (targets: none): the shadow of one hand comes up under the photo and rests low
- `one_finger` (targets: none): one hand raises one finger and holds it; it comes up first when it is not there yet
- `two_fingers` (targets: none): one hand raises two fingers and holds them; it comes up first when it is not there yet
- `lower` (targets: none): the one hand opens and rests low again, before its next sign
- `sink` (targets: none): every hand sinks slowly out of the picture and the sun fades: a death, or a silence
- `both_one` (targets: none): two hands come up beside each other, each with one finger raised, and the sun comes back: two people with the same sign

```json
{"template":"hands_wall","header":"Hands wall","web_data":{"photos":[{"id":"young","src":"sample:example-young-tall.jpg"},{"id":"older","src":"sample:example-later-tall.jpg"}],"spell":"ADA"},"animations":[{"animation":1,"events":[{"action":"raise_hands","targets":[]},{"action":"talk","targets":[],"at":0.4}]},{"animation":2,"events":[{"action":"show","targets":["older"]},{"action":"one_finger","targets":[],"at":0.6}]}]}
```

## `hardware_stack`

Use for: what a machine holds and how much of each memory a model really takes: memory blocks stacked top to bottom (a graphics card's memory, the main memory, the disk), each a chip with one cell per few gigabytes, a big disk as one bar at its real size. Give `parts` for a measured machine: the model, its context (the memory the prompt takes while it works) and anything else, each with the exact gigabytes it takes in each block it sits on (a model split over the card and the main memory is one part with two places), and each block's `used_gb` for what the system and other programs already hold (a disk is never empty). Each part shows its exact size under its block, with a colour key under the stack. Without `parts`, `file` is one file of whole gigabytes that fills the cells block after block. For explaining the hardware a model runs on, never a model that runs elsewhere. Set `arcade` for the 8-bit look, wide video only.

`web_data` shape:

```json
{"required":["blocks"],"properties":{"blocks":{"type":"array","minItems":2,"maxItems":3,"items":{"required":["id","title","gb"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":24},"icon":{"oneOf":[{"const":"gpu"},{"const":"ram"},{"const":"disk"},{"type":"string","maxLength":4,"pattern":"^(?!(gpu|ram|disk)$)"}],"description":"gpu, ram or disk for the drawn graphics card, memory stick or disk"},"gb":{"type":"number","minimum":1,"maximum":2000},"bar":{"type":"boolean"},"used_gb":{"type":"number","minimum":0,"maximum":2000},"used_label":{"type":"string","maxLength":28},"used_kind":{"enum":["already_used","kept_free","model"]},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the block's border, its cells and its size; leave it out for one colour after another"},"note":{"type":"string","maxLength":40},"hide_size":{"type":"boolean"}}}},"file":{"required":["id","title","gb"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":28},"gb":{"type":"integer","minimum":1,"maximum":200}}},"parts":{"type":"array","minItems":1,"maxItems":4,"description":"what the machine holds, each part exactly where `place` says and with exactly those gigabytes, nothing spills over by itself: the model (one part, with a place on every block it is split over), its context as its own part (the memory the prompt takes, which grows with the prompt's length), and anything else. Take every number from a measurement of that machine, one decimal; leave `file` out when `parts` is given","items":{"required":["id","title","kind","place"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":28},"kind":{"type":"string","enum":["model","context","other"]},"measured":{"type":"boolean","description":"false draws the part hatched, in its own colour for unmeasured parts, over the room its block has left (or `share` of it), with its title alone in the label and the colour key and no gigabytes; give its places no `gb`. Never invent a size for a part that was not measured"},"place":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["block"],"properties":{"block":{"type":"string"},"gb":{"type":"number","minimum":0.1,"maximum":2000},"share":{"type":"number","minimum":0.05,"maximum":1}}}}}}},"unit_gb":{"type":"integer","minimum":1,"maximum":16},"camera_zoom":{"type":"number","minimum":0,"maximum":2.5,"description":"the camera zooms in on each memory block as it comes, shows the whole stack for the file, and zooms out at the end, when above 1; left out, the whole stack stays still in the frame"},"arcade":{"type":"boolean"}}}
```

Ids:
- block: blocks[].id
- file: file.id
- part: parts[].id

Actions:
- `show` (targets: block ids): the named blocks come in, their cells one after the other, and what is already used in them (grey) with its words Event settings, optional: `seconds` (how long a block takes, 0.8 s without it), `step` (gap between the blocks, 0.5 s without it).
- `fill` (targets: the file id, or part ids): a part's slices fill on every block it sits on, each as wide as its share of the cell or the bar, its exact size appears under the block and its colour joins the key under the stack; with several parts they fill one after the other. With the file: its name tag comes in and its cells fill the first block, then the next one, a cell for each gigabyte Event settings, optional: `seconds` (how long the filling takes, 2.5 s without it).
- `highlight` (targets: block ids): rings the named blocks; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `callout` (targets: a block id): a thin glowing line draws from the named block, or from one of its cells when `index` is given, to a small framed label with the given `text`: up to 48 characters, with a line break (`\n`) for a second line, so the video can say "this card holds 4 GB" right on the drawing; left out, the label shows the block's name and size; the label stands in free room beside the block, between two blocks or under the stack, never over a block or its words (the stack gets a little smaller to leave that room when the drawing area is full), its box is as narrow as its lines need and a wrapped line breaks into lines of about the same length; it stays until the next animation's callout comes Event settings, optional: `seconds` (how long the label takes to draw in, 0.6 s without it).

```json
{"template":"hardware_stack","header":"Hardware stack","web_data":{"unit_gb":2,"blocks":[{"id":"gpu","title":"Graphics card","icon":"gpu","gb":15.9,"note":"RTX 5060 Ti","used_gb":0.5,"used_label":"Windows"},{"id":"ram","title":"Main memory","icon":"ram","gb":48,"used_gb":6,"used_label":"System and programs"},{"id":"ssd","title":"Disk (SSD)","icon":"disk","gb":1000,"bar":true,"used_gb":651,"used_label":"System and files"}],"parts":[{"id":"model","title":"Model","kind":"model","place":[{"block":"gpu","gb":10.4},{"block":"ram","gb":28.3},{"block":"ssd","gb":78}]},{"id":"context","title":"Context","kind":"context","place":[{"block":"gpu","gb":1.1},{"block":"ram","gb":2.3}]}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["gpu","ram","ssd"]}]},{"animation":2,"events":[{"action":"fill","targets":["model"]}]},{"animation":3,"events":[{"action":"fill","targets":["context"]}]},{"animation":4,"events":[{"action":"callout","targets":["gpu"],"text":"This card holds 15.9 GB\nonly 12 are left for the work"}]}]}
```

## `hash_table`

Use for: how a hash table stores and finds keys: a hash function sends a key to a bucket (an arrow shows which), keys in one bucket form a chain (a collision), a lookup reads the chain to its key or to its end (a missing key), and a full table grows (a resize moves the keys); a scene that goes on from the last one starts with its keys already in place (`start_shown`); `hash_name` renames the function's box for a video in another language, and `look` sets the colours of a found and a missing key and the arrows and turns the bucket numbers, the chain links and the rule on or off.

`web_data` shape:

```json
{"required":["buckets"],"properties":{"buckets":{"type":"integer","minimum":2,"maximum":8},"entries":{"type":"array","maxItems":12,"items":{"type":"array","prefixItems":[{"type":["string","number"]},{"type":"integer","minimum":0}],"minItems":2,"maxItems":2}},"placed_by":{"enum":["hand","letters","letter_sum","number"],"description":"the rule the keys follow: the number of letters, the sum of the letters, or the key's own number, each divided by the number of buckets, the rest is the bucket; `hand` (the default) when the buckets are given key by key. It writes the rule's words when `hash_rule` is left out; every bucket is still given in the data and the events"},"hash_rule":{"type":"string","maxLength":24},"start_shown":{"type":"boolean","description":"true: the hash function, the buckets and `entries` are on screen from the first frame, as the last scene left them; no `show` needed"},"missing_label":{"type":"string","maxLength":16,"description":"the words beside a key a lookup does not find, in the video's language (\"not found\")"},"hash_name":{"type":"string","maxLength":16,"description":"the name written on the hash function's box, \"hash(key)\" when left out; change it for a video in another language or for the function the lesson is about (\"MD5\")"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the table (the boxes grow with them); `large` for a lesson watched on a phone, `small` for long keys"},"look":{"description":"how the table is drawn; leave it out unless the lesson needs it: `show_bucket_numbers` false when the lesson is about chaining and not indexes, `show_rule` false when the lesson talks about hashing in general, a `missing_colour` and a `found_colour` that suit the look","properties":{"found_colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour a key turns when a lookup finds it; green when left out"},"missing_colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the mark a lookup of a missing key leaves, and of a key that is removed; red when left out"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of a lit bucket, of the hash function's box and of the arrow it sends to a bucket; the look's highlight colour when left out"},"arrow_width":{"enum":["thin","normal","thick"],"description":"the width of the arrow from the hash function to a bucket (thin 3 px, normal 5 px, thick 8 px) and of the links in a chain (2, 3 and 5 px); thick for a lesson watched on a phone"},"show_bucket_numbers":{"type":"boolean","description":"false draws the buckets as empty boxes, with no number in them"},"show_chain_links":{"type":"boolean","description":"false leaves out the arrows from a bucket to its first key and from key to key"},"show_rule":{"type":"boolean","description":"false hides the grey line under the hash function's name (the rule that picks the bucket, `hash_rule`)"}}},"resize":{"required":["buckets","entries"],"description":"the table after the `resize` action: more buckets (at most 8) and every key's bucket in it","properties":{"buckets":{"type":"integer","minimum":3,"maximum":8},"entries":{"type":"array","maxItems":12,"items":{"type":"array","prefixItems":[{"type":["string","number"]},{"type":"integer","minimum":0}],"minItems":2,"maxItems":2}},"hash_rule":{"type":"string","maxLength":24}}}}}
```

Ids:
- key: a key's text, as given in entries or a put
- bucket: bucket numbers 0 to buckets - 1

Actions:
- `show` (targets: none): the hash function and the buckets appear, then the starting entries
- `put` (targets: [key, bucket]): the key goes through the hash function, an arrow points at the bucket it picks, and the key joins the end of that bucket's chain
- `get` (targets: [key] for a key in the table; [key, bucket] for a key not in it): the hash function's arrow points at the bucket and the chain is read entry by entry: until the key, which turns green, or to the chain's end, where a red cross with the key and `missing_label` shows until the next step
- `remove` (targets: [key]): the key leaves its chain and the keys after it move up
- `highlight` (targets: bucket numbers): lights every named bucket; the ones lit before go back; a later put or get keeps a lit bucket lit
- `resize` (targets: none): the table grows to `resize.buckets` buckets: the rows spread, the new buckets appear, the rule changes to `resize.hash_rule`, and every key moves to its bucket in `resize.entries`

```json
{"template":"hash_table","header":"Hash table","web_data":{"buckets":4,"entries":[["cat",3],["dog",3]],"placed_by":"letters","hash_rule":"len(key) % 4","start_shown":true,"missing_label":"not found","resize":{"buckets":8,"entries":[["cat",3],["dog",3],["owl",3],["eagle",5]],"hash_rule":"len(key) % 8"}},"animations":[{"animation":1,"events":[{"action":"put","targets":["owl",3]}]},{"animation":2,"events":[{"action":"get","targets":["dog"]},{"action":"get","targets":["eagle",1]}]},{"animation":3,"events":[{"action":"put","targets":["eagle",1]}]},{"animation":4,"events":[{"action":"resize"}]}]}
```

## `heat_map`

Use for: a grid coloured by value (a heat map): busy hours by weekday, errors by service and day, temperature by month and city; a row, a column or one cell framed; the colours (blue to red for a temperature), the ends of the scale (0 to 100) and the legend can be set.

`web_data` shape:

```json
{"required":["rows","columns","values"],"properties":{"rows":{"type":"array","minItems":1,"maxItems":12,"items":{"type":"string","minLength":1,"maxLength":14}},"columns":{"type":"array","minItems":1,"maxItems":16,"items":{"type":"string","minLength":1,"maxLength":12}},"values":{"type":"array","description":"one list of numbers for each row, one number for each column; null leaves a cell empty: it has no number and no colour","items":{"type":"array","items":{"type":["number","null"]}}},"unit":{"type":"string","maxLength":4},"low":{"type":"string","maxLength":14},"high":{"type":"string","maxLength":14},"show_values":{"type":"boolean","description":"left out or true: each cell shows its number, unless the cell is so small that the number would be under 18 px; false: no numbers"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the grid (the names of the rows and columns, the numbers in the cells, the ends of the legend); `large` for a lesson watched on a phone, `small` for long names"},"look":{"description":"how the grid is coloured and drawn; leave it out unless the lesson needs it: `low_colour` blue, `middle_colour` white (or panel colour) and `high_colour` danger for a temperature that is cold, mild and hot; `scale_from` 0 and `scale_to` 100 for percentages, so two heat maps of one video colour 50 the same way; `show_legend` false when the voice explains the colours","properties":{"low_colour":{"type":"string","pattern":"<low_colour>"},"middle_colour":{"type":"string","pattern":"<low_colour>"},"high_colour":{"type":"string","pattern":"<low_colour>"},"middle_value":{"type":"number","description":"the number that is coloured with `middle_colour`; only read when `middle_colour` is set; the middle of the scale when left out"},"scale_from":{"type":"number","description":"the number that gets the lowest colour and is written at the legend's lower end; the grid's smallest number when left out; set it (with `scale_to`) when two heat maps must be coloured by one scale"},"scale_to":{"type":"number","description":"the number that gets the highest colour and is written at the legend's upper end; the grid's largest number when left out"},"show_legend":{"type":"boolean","description":"false leaves out the bar and its two ends, and the grid takes the room"},"cell_gap":{"type":"number","minimum":0,"maximum":20},"cell_corners":{"enum":["round","square"]},"cell_border":{"type":"boolean"},"decimals":{"type":"integer","minimum":0,"maximum":3,"description":"how many decimals every number in the cells has, so 0.5 and 12.25 are written alike; each number keeps its own decimals (at most two) when left out"},"frame_colour":{"type":"string","pattern":"<low_colour>"},"frame_width":{"type":"number","minimum":2,"maximum":12},"show_row_names":{"type":"boolean","description":"false leaves out the row names left of the grid (a highlight can still name a row)"},"show_column_names":{"type":"boolean","description":"false leaves out the column names above the grid (a highlight can still name a column)"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<low_colour>`: `"^(panel|text|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- row: rows[]
- column: columns[]

Actions:
- `show` (targets: none): the labels appear and the cells colour in, row by row
- `sweep` (targets: none): the labels appear and the cells colour in, column by column (in place of show)
- `highlight` (targets: row labels, column labels, or "row|column" for one cell): a frame goes round each; the frames before go

```json
{"template":"heat_map","header":"Heat map","web_data":{"rows":["North","South"],"columns":["Jan","Jul"],"values":[[2,18],[9,27]],"unit":"°"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"highlight","targets":["South|Jul"]}]}]}
```

## `hidden_globe`

Use for: a family that was together in one place and is lost or scattered over the world, in the hidden globe look. A white closet door opens on a big old globe with a red ribbon round it, a present that was hidden there; in a second scene the same globe stands on a table by a winter window, its ribbon untied, with a small paper flag for each member of the family at home: one after the other a flag falls to the table, or goes over the sea to another country. For the last present of somebody who died, a parent left alone, a family that emigrated. Tall video only. The globe is drawn: say so in the description.

`web_data` shape:

```json
{"required":["set","start"],"properties":{"set":{"type":"string","enum":["mark-twain"],"description":"the folder of pictures under `assets/hidden-globe/`. `mark-twain`: Susy's flag falls, Livy's falls, Clara's goes from Connecticut to Berlin, Jean's falls. Another family draws its own set with `scripts/hidden-globe/`"},"start":{"type":"string","enum":["closet","flags"],"description":"`closet`: the closet is shut, the globe behind its door; `flags`: the globe on the table with all its flags at home, for a second scene of the same video"}}}
```

Ids:

Actions:
- `look` (targets: none): nothing new comes: the camera goes on slowly. For the scene's first words when nothing happens yet
- `open` (targets: none): the door swings open and the globe with its ribbon stands there among other presents, in 2.4 seconds. Put it on the word that names the closet or the hiding place. Only in a scene that starts `closet`
- `near` (targets: none): in a scene that starts `closet`: the camera goes near until the globe with its bow fills the width, in 2.6 seconds; put it on the word that names the globe, after `open`. In a scene that starts `flags`: the camera goes down to the table in 2 seconds and then passes slowly along the fallen flags, name after name, in 3.4 seconds; put it after the last `next`, at the sentence that speaks of the ones who are gone
- `next` (targets: none): the next flag of the set leaves its home: one that died falls to the table in about 1.3 seconds, one that moved away goes over the sea in 2 seconds. Put one on each name as it is said, in the order of the set. Only in a scene that starts `flags`

```json
{"template":"hidden_globe","header":"Hidden globe","web_data":{"set":"mark-twain","start":"closet"},"animations":[{"animation":1,"events":[{"action":"look","targets":[]}]},{"animation":2,"events":[{"action":"open","targets":[]}]},{"animation":3,"events":[{"action":"near","targets":[]}]}]}
```

## `highway_farewell`

Use for: the moment the voice tells that the person the video is about died, in the highway look: the viewer stands before a billboard with the person's photo in the last light of the evening; at the words of the death (`remember`) the name rises over it in metal letters and a brass plate with the years (born to died) turns up on its lower edge; up to two more photos (a friend, the grave) may follow on their own billboards at their `show`; in the scene's last 2.6 seconds the ride goes on, and another rider passes and leaves into the dusk. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`). Fits only the death of the video's own person, once in a video; in the jewel case look use `jewel_farewell`, in the comic look `comic_farewell`, in a light look `memorial_fade`, in a dark look `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person, a little taller than wide, at least 500 x 610 pixels, the face in its upper two thirds: the plate stands on the lower part"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they come","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a little taller than wide, at least 500 x 610 pixels"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the name rises over the billboard in metal letters, and half a second later the brass plate with the years turns up on the photo's lower part; both stay until the ride goes on. Put it on the words of the death, and leave at least 6 seconds of the scene after it: about 3 to read, then the ride goes on; in a shorter scene the ride stays
- `show` (targets: one photo id): the ride goes on to the named photo's billboard. Put it on the word that starts what the photo shows, at least 3 seconds after `remember`; the page refuses one that comes sooner

```json
{"template":"highway_farewell","header":"Highway farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":3,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `highway_life`

Use for: the events of a life or of one part of it in time order, one photo to an event, in the highway look: the ride comes up to the first billboard, stops before it, and at each `show` goes on down the desert road to the next event's billboard, fast, past rocks and telephone poles, the viewer's own gloved hands on the grips; the year of the event turns to the rider on a white route shield before the photo, and at `caption` a place or a name rises over it in metal letters. Tall video only. Needs two to eight photos as the request's pictures (`resource:<file>`), each with the year the voice says over it, if it says one. In the comic look use `comic_page`, in the jewel case look `jewel_necklace`, in a light look `year_ruler`, in a dark look `film_reel`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":8,"description":"the photos in time order, one to an event, which is also their order along the road","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event, a little taller than wide, at least 500 x 610 pixels; a wide photo is cut around its subject first"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; left out when the voice says no year there, and the billboard then has no shield"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its metal letters: one the voice says over this photo or leaves out, never the sentence's own words"}}}},"light":{"type":"string","enum":["morning","afternoon","evening"],"description":"the light over the road: morning clear and blue, afternoon warmer, evening a red sky with the lamps lit. Let the day go on from scene to scene"}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): the ride leaves the billboard just before the word and stops before the named event's one about 1.3 seconds after it, where the shield with its year turns to the rider. The ride comes up to the first event as the scene starts; a `show` on it brings its year in at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said). Leave at least 3 seconds between two of them
- `caption` (targets: one frame id): the named event's place or name rises over the billboard's upper edge in metal letters and stays until the ride goes on. Put it on the word that names the place or the person

```json
{"template":"highway_life","header":"Highway life","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon"},{"id":"break","src":"sample:example-young.jpg","year":1967},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"caption","targets":["later"]}]}]}
```

## `highway_photo`

Use for: one to six photos on tall billboards beside a desert road in the highway look, the opening on the person's face above all: the viewer stands before the first billboard while its photo is rolled on in five strips of paper; at each `show` the ride goes on to the next billboard, seen from the motorcycle with both hands on the grips; at `caption` a name or a place rises over the photo in enamelled metal letters. Tall video only. Needs photos as the request's pictures (`resource:<file>`). For a life's events with their years use `highway_life`; in the jewel case look `jewel_photo`, in the comic look `comic_photo`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order of the ride; the first one is pasted up as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a little taller than wide, at least 500 x 610 pixels; a wide photo is cut around its subject first"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the metal letters over the billboard, as the voice says it; it shows only at its own `caption` event"}}}},"light":{"type":"string","enum":["morning","afternoon","evening"],"description":"the light over the road: morning clear and blue, afternoon warmer, evening a red sky with the lamps lit. Let the day go on from scene to scene"}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the ride leaves the billboard just before the word and stops before the named photo's one about 1.3 seconds after it. The first photo is there from the scene's start; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows, at least 3 seconds after the `show` before
- `caption` (targets: one photo id): the named photo's name or place rises over the billboard's upper edge in metal letters within about half a second and stays until the ride goes on. Put it on the word that says the name

```json
{"template":"highway_photo","header":"Highway photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `highway_quote`

Use for: the person's own words in the highway look: at dusk the ride comes up to the lit screen of a drive-in cinema in the desert with the person's photo on it while the voice leads into the quote; at `show` the photo draws up into the screen's upper half, and the words come line by line in warm light under it. Tall video only. Needs the exact words and one photo of the person who said them as one of the request's pictures (`resource:<file>`), with room round the face. In the jewel case look use `jewel_quote`, in the comic look `comic_quote`; for words with no photo, or in another look, `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, a little taller than wide, at least 500 x 610 pixels, with room round the face: once the words stand there, the screen shows a part of it that is wider than high (about 1.6 to 1)"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the screen writes them itself"}}}
```

Ids:

Actions:
- `show` (targets: none): the photo draws up into the screen's upper half in 0.7 seconds, and the words come in line by line under it over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the lines take to come in, 2.4 s without it).

```json
{"template":"highway_quote","header":"Highway quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to."},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `highway_roles`

Use for: the opening run over a person's best known roles in the highway look, with no words and only the music: the viewer sits on a motorcycle on a desert road in the morning, both gloved hands on the grips, and rides past one large yellow road sign after the other, left and right in turn, with the thing of one role on each; then the ride pulls over and stops before the last sign, the best known role. Tall video only. Needs four to eight signs in the order of the ride, each with a real thing the tool has (`thing`) or a drawing made for this video on a clear ground (`src`). One animation with empty words; in the comic look use `comic_roles`, in the jewel case look `jewel_roles`, in a light look `role_run`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":4,"maxItems":8,"description":"the signs in the order the ride passes them, the best known role last; each has either a `thing` or a `src`","items":{"required":["id"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"thing":{"type":"string","enum":["camera","mask","ball","bus","motorcycle"],"description":"a solid thing that stands out of the sign: camera an old photo camera, mask an old gas mask, ball a basketball, bus a city bus, motorcycle a red chopper"},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a PNG of about 1000 x 1000 pixels made for this video, the thing of one role as a flat black shape on a clear (see-through) ground, painted onto the yellow sheet as on a real road sign"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the ride goes past the signs at an even pace, then pulls over in the last third of the run's seconds and stops before the last sign, which then fills the frame's width to the scene's end. With six signs and 4 seconds one goes by about every 0.6 seconds Event settings, optional: `seconds` (how long the whole ride takes, 4 s without it).

```json
{"template":"highway_roles","header":"Highway roles","web_data":{"frames":[{"id":"reporter","thing":"camera"},{"id":"coach","thing":"ball"},{"id":"driver","thing":"bus"},{"id":"biker","thing":"motorcycle"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `hosts`

Use for: the video's two hosts talking to each other and to the viewer in a dark studio with glowing rings: the people Ada (the host: short, a black bun with a yellow pencil through it, a blue top) and Milo (the curious learner: tall, copper curls, big round glasses, a mustard T-shirt), or the robots Bit (small, white with a teal chest, a cyan screen face, one antenna with a pink ball: the cheeky one) and Byte (tall, silver with an orange chest, an amber screen face, two antennas: the proud show-off), or the cyberpunk-retro crew Vex (a street punk: a glowing pink mohawk, a cyan visor, black clothes with neon rings), Nova (a silver comic-book android: big glowing cyan eyes, a cyan crest, a white suit and a red hero's cape) and Pixel (an 80s arcade gamer: an electric-blue bob, big yellow goggles, a yellow jacket). Pick the robots for a topic about AI, robots or computers, or a playful, funny video; pick the cyberpunk-retro crew for a neon, retro-gaming or comic-book video, on the `synthwave`, `arcade` or `comic` stage; pick Ada and Milo for every other topic. Each animation's speaker moves the mouth with the real voice; the hosts can dance (`dance`, and `robot-dance`, the arms snapping from one stiff robot pose to the next on every beat) for a funny opening, a celebration or an ending; and a host can raise a hand and open a glowing hologram that shows the point: a rocket launching, a booster landing, refuelling in orbit, the planets lining up, a ship on its way to Mars, a landing on Mars, Earth or Mars turning. Choose it when the request asks for hosts, presenters, robots or a dialogue that explains, and the script gives the animations to the characters `ada` and `milo` or `bit` and `byte`; never for a scene of numbers, a diagram or a process the hologram shows do not cover.

`web_data` shape:

```json
{"required":["cast"],"properties":{"cast":{"type":"array","minItems":1,"maxItems":3,"uniqueItems":true,"items":{"enum":"<cast>"},"description":"who stands in the studio, left to right; the outer hosts face the middle a little and the camera, a middle host faces the camera. ada and milo are people, bit and byte robots, vex, nova and pixel the cyberpunk-retro crew: keep a group together (ada with milo, bit with byte, vex, nova and pixel)"},"pictures":{"type":"array","maxItems":6,"description":"pictures of the request's own that a hologram can open, named by their id in the event's targets like a show; left out when the shows are enough","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures"}}}},"steps":{"type":"array","maxItems":60,"description":"what a host does from a moment of an animation on: a feeling on the face, a body move, where the eyes look, a head move; each holds until the host's next step changes it. A host with no step looks at the other host, neutral, standing calmly; the speaker of an animation talks with the move `talk` unless a step gives it another move","items":{"required":["animation","who"],"properties":{"animation":{"type":"integer","minimum":1},"who":{"enum":"<cast>"},"start":{"type":"number","minimum":0,"maximum":1,"description":"how far into the animation the step starts, 0 when left out"},"feeling":{"enum":["neutral","happy","sad","surprised","thinking","doubtful","angry"],"description":"the face; follow the animation's mood: calm is neutral, a question or a doubt is thinking or doubtful"},"move":{"enum":["idle","listen","talk","nod-yes","shake-no","fold-arms","wave","point","call-out","dance","robot-dance"],"description":"the body: listen is a relaxed stand, fold-arms a sceptical one, nod-yes a nod with a thumbs-up; dance a happy dance on the spot, robot-dance the same steps with the arms snapping between stiff robot poses on every beat (funniest on the robots bit and byte); a dance is for a funny moment, a celebration or an ending, never while the host explains"},"look":{"enum":["camera","ada","milo","bit","byte","vex","nova","pixel"],"description":"where the eyes and head turn: the viewer or the other host"},"head":{"enum":["nod","shake","tilt"],"description":"a head move for the rest of this animation"}}}},"shots":{"type":"array","maxItems":20,"description":"the camera: from each shot's animation on it frames the shot's size; a two-shot of both when left out","items":{"required":["animation","size"],"allOf":[{"if":{"properties":{"size":{"const":"medium"}},"additionalProperties":true},"then":{"required":["on"]}},{"if":{"properties":{"size":{"const":"close"}},"additionalProperties":true},"then":{"required":["on"]}}],"properties":{"animation":{"type":"integer","minimum":1},"start":{"type":"number","minimum":0,"maximum":1},"size":{"enum":["two-shot","medium","close"],"description":"two-shot: both hosts from the waist up, a hologram between them; medium: one host from the waist up with the hologram in their hand; close: one host's head and shoulders"},"on":{"enum":"<cast>","description":"whom a medium or close shot frames"}}}},"dance_beat_seconds":{"type":"number","minimum":0.3,"maximum":1.2,"description":"the seconds between two snaps of `robot-dance`'s arms, counted from the scene's start; 0.5 (120 beats a minute) when left out. Give it only when the scene's music and its beat are known (60 divided by the music's beats a minute)"},"studio_look":{"enum":["studio","synthwave","arcade","comic"],"description":"the stage the hosts stand on; `studio` when left out. `synthwave` is the 80s retro-cyberpunk look: magenta and cyan lights, a grid floor rolling toward the camera, a striped sun on the horizon, scan lines over the picture"}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<cast>`: `["ada","milo","bit","byte","vex","nova","pixel"]`

Ids:
- host: cast[]
- picture: pictures[].id

Actions:
- `show` (targets: none): the studio's lights come up: the rings and the floating lights glow in behind the hosts; give it in animation 1 Event settings, optional: `seconds` (how long it takes, 0.9 s without it).
- `hologram` (targets: one show of the list below, or one picture id): the host named in `from` raises a hand and a glowing hologram opens above it, playing the show until the next hologram event; `text` (up to 32 characters, optional) is a label under it. Shows: rocket_launch (a steel rocket on its booster lifts off and climbs), booster_return (the booster comes back and lands by its tower), orbit_refuel (a ship circles Earth, a tanker docks with it and fuel flows across), transfer_window (the Sun and the orbits of Earth and Mars; the planets move until they line up and the path between them lights up), trip (a ship travels the curved path from Earth's orbit to Mars), mars_landing (a ship comes down tail first and lands on Mars), earth, mars, rocket (each turning) Event settings, optional: `seconds` (how long it takes, 0.45 s without it).
- `hologram_move` (targets: none): the open hologram floats to `to`: the other host's hand (`ada`, `milo`, `bit` or `byte`, one of the cast) or `middle`, between the two hosts and larger Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `hologram_off` (targets: none): the hologram folds into the hand and the hand comes down Event settings, optional: `seconds` (how long it takes, 0.35 s without it).

```json
{"template":"hosts","header":"Hosts","web_data":{"cast":["ada","milo"],"steps":[{"animation":1,"who":"milo","feeling":"thinking","look":"ada"},{"animation":1,"who":"ada","feeling":"happy","look":"milo"},{"animation":2,"who":"ada","look":"camera"},{"animation":2,"who":"milo","feeling":"surprised","start":0.5},{"animation":3,"who":"milo","feeling":"happy","move":"nod-yes","head":"nod"}],"shots":[{"animation":1,"size":"two-shot"},{"animation":2,"size":"medium","on":"ada"},{"animation":3,"size":"two-shot"}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"hologram","targets":["rocket_launch"],"from":"ada","text":"Starship"}]},{"animation":3,"events":[{"action":"hologram_move","to":"middle"},{"action":"hologram_off","at":0.8}]}]}
```

## `isometric`

Use for: a system in 3D: laptops, phones, routers, servers, databases and clouds on tiles, joined by links, a packet travelling, a device under attack; a person is never drawn here, their device stands for them ("Your laptop").

`web_data` shape:

```json
{"required":["tiles"],"properties":{"tiles":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","label","object"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":16},"object":{"enum":["laptop","phone","router","server","database","cloud"]},"column":{"type":"integer","minimum":0,"maximum":5,"description":"leave the column and the row empty and the tile stands in a line with the others"},"row":{"type":"integer","minimum":0,"maximum":3,"description":"leave the column and the row empty and the tile stands in a line with the others"}}}},"links":{"type":"array","maxItems":10,"items":{"required":["from","to"],"properties":{"from":{"type":"string"},"to":{"type":"string"}}}}}}
```

Ids:
- tile: tiles[].id
- link: links[].from->to

Actions:
- `show` (targets: tile and link ids): a tile rises, a link draws, in the order named Event settings, optional: `seconds` (how long it takes, 0.6 s without it), `step` (gap between the parts, 0.5 s without it).
- `send` (targets: link ids in order): a glowing packet travels along them
- `highlight` (targets: tile ids): their tiles glow; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `alert` (targets: tile ids): their tiles turn red (an attack, a failure) Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `recover` (targets: tile ids): their tiles go back to normal Event settings, optional: `seconds` (how long it takes, 0.5 s without it).

```json
{"template":"isometric","header":"Isometric","web_data":{"tiles":[{"id":"laptop","label":"Your laptop","object":"laptop"},{"id":"server","label":"Web server","object":"server"}],"links":[{"from":"laptop","to":"server"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["laptop","laptop->server","server"]}]},{"animation":2,"events":[{"action":"send","targets":["laptop->server"]}]}]}
```

## `jewel_farewell`

Use for: the moment the voice tells that the person the video is about died, in the jewel case look: the photo fills the tall frame; at the words of the death (`remember`) its facets go dark one after the other from the bottom up while the face stays in the light, and on the dark facets the name, the years (born to died) and the place are uncovered in gold; after that up to two more photos (the funeral, a friend, the grave) may come out of their facets in the upper part at their `show`, while the name stays. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), with room under the chin. Fits only the death of the video's own person, once in a video; in the comic look use `comic_farewell`, in a light look `memorial_fade`, in a dark look with no jewels `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person that fills the tall frame, the face in its upper part: the photo stays in the light in the upper half of the frame"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they come","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a little taller than wide, at least 550 x 660 pixels; what it shows stands in its upper three quarters"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the facets of the photo that fills the frame go dark one after the other from the bottom up while the camera draws back a little, until the lower part is dark; then a light uncovers the name, the years and the place in gold, one after the other, and they stay to the scene's end. Put it on the words of the death; before it the photo fills the frame. The words come in the last third of its seconds, so leave at least 3 seconds of the scene after them Event settings, optional: `seconds` (how long the facets take to go dark, 3.2 s without it).
- `show` (targets: one photo id): the named photo comes over the photo before it in the upper part, out of its facets, while the name and the years stay. Put it on the word that starts what the photo shows, after the `remember` has ended; the page refuses one that comes sooner

```json
{"template":"jewel_farewell","header":"Jewel farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"place":"Lisbon","photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":2,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `jewel_necklace`

Use for: the events of a life or of one part of it in time order, one photo to an event, in the jewel case look: every event is a locket on one gold necklace, in time order down the left side, over the pendant and up the right side; the camera stands before one locket, whose photo comes together out of facets while a gold plate opens with its year; at each `show` it follows the chain to the event's locket, at `caption` a second plate opens with a place or a name, and at `whole` it draws back until the whole necklace with its pearls fills the frame, every locket with its year. Tall video only. Needs two to nine photos as the request's pictures (`resource:<file>`), each with the year the voice says over it, if it says one; with an odd number the middle event hangs in the large pendant. In a light look use `year_ruler`, in the comic look `comic_page`, in a dark look with no jewels `film_reel`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":9,"description":"the photos in time order, one to an event, which is also their order along the chain; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event of at least 480 x 660 pixels, a little taller than wide; a wide photo is cut around its subject first"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; left out when the voice says no year there, and the locket then has no year"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its second plate: one the voice says over this photo or leaves out, never the sentence's own words"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): the camera follows the chain to the named event's locket, its photo comes together out of facets, and the plate with its year opens at the locket's top a little later. Put it on the word that starts the event. The first event's photo is there from the scene's start; a `show` on it brings its year in at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said)
- `caption` (targets: one frame id): the named event's second gold plate opens low on its photo with its place or name and leaves as the camera moves on. Put it on the word that names the place or the person
- `whole` (targets: none): the camera draws back in about two seconds until the whole necklace fills the frame, each event with its year, and holds it while its stones and pearls glint. Use it once, on the scene's last sentence, which sums the events up or leads on from them; leave at least 4 seconds after it

```json
{"template":"jewel_necklace","header":"Jewel necklace","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon"},{"id":"break","src":"sample:example-young.jpg","year":1967},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]},{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"whole","targets":[]}]}]}
```

## `jewel_photo`

Use for: one to six photos that each fill the tall frame in the jewel case look, the opening on the person's face above all: a photo comes together out of large facets, each showing a turned-away piece of it that settles into its place, then it comes slowly closer; the next photo comes over it the same way at its `show`; a name or a place is uncovered in gold letters by a light that runs over them at its `caption`. Tall video only. Needs photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For a life's events in time order use `jewel_necklace`; for a photo that a part of needs a closer look, `spotlight_photo`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order they come; the first comes as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame (at least 540 x 960); a wide photo is cut tall around its subject first"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the photo's gold letters, as the voice says it; it shows only at its own `caption` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the named photo comes over the photo before it: its facets turn and settle in about two seconds until the photo is whole. The first photo comes as the scene starts; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows
- `caption` (targets: one photo id): a light runs from left to right and uncovers the named photo's name or place in gold letters, over a darker band of the photo, and they stay until the next photo comes; they stand low in the frame, above the subtitles, or higher when a face stands there. Put it on the word that says the name

```json
{"template":"jewel_photo","header":"Jewel photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `jewel_quote`

Use for: the person's own words in the jewel case look: the photo comes together in one large locket while the voice leads into the quote; at `show` the locket opens downward on its hinges, the photo in its upper half, and the words come line by line onto the gold plate of the lower half. Tall video only. Needs the exact words and one photo of the person who said them as one of the request's pictures (`resource:<file>`), the face in its upper half. In the comic look use `comic_quote`; for words with no photo, or in another look, `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, at least 500 x 700 pixels, a little taller than wide, with room round the face: the open locket shows a part of it that is a little wider than high"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the plate writes them itself"}}}
```

Ids:

Actions:
- `show` (targets: none): the locket draws up into the upper part and opens downward on its hinges, and from about 0.8 seconds on the words come in line by line on the gold plate over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the lines take to come in, 2.4 s without it).

```json
{"template":"jewel_quote","header":"Jewel quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to."},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `jewel_roles`

Use for: the opening run over a person's best known roles in the jewel case look, with no words and only the music: one cut stone after the other lands on dark violet velvet in its gold setting, each in a colour of its own with the gold sign of one role in it, then the last stone, the best known role, opens until it fills the whole frame, and the camera closes in on its sign slowly to the scene's end. Tall video only. Needs four to eight signs made for this video as the request's pictures (`resource:<file>`), each on a clear ground, in the order they land, the best known role last. One animation with empty words; in a light look without stones use `role_run`, in the comic look `comic_roles`, in a dark look `sketch_strip`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":4,"maxItems":8,"description":"the signs in the order their stones land, the best known role last; an even number fills the case's rows evenly","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a PNG of about 700 x 700 pixels with the sign of one role in gold on a clear (see-through) ground, made for this video; a picture with no clear ground fills its stone instead"},"stone":{"type":"string","enum":["ruby","sapphire","topaz","amethyst","diamond","emerald"],"description":"the stone's colour: ruby red, sapphire blue, topaz orange, amethyst violet, diamond grey, emerald green; left out, each stone takes the next colour of this list"},"cut":{"type":"string","enum":["cushion","oval","emerald","round","hexagon"],"description":"the stone's shape: cushion is a soft box, emerald a box with its corners cut off; left out, each stone takes the next shape"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the stones land one after the other in their order, turning a little as they fall, two in a row, until the case is full; in the last fifth of the run's seconds the last stone opens to the whole frame and stays, while the camera closes in on its sign slowly until the scene ends. With six stones and 4 seconds one lands about every half second Event settings, optional: `seconds` (how long the whole run takes, 4 s without it).

```json
{"template":"jewel_roles","header":"Jewel roles","web_data":{"frames":[{"id":"first","src":"sample:example-photo.jpg"},{"id":"second","src":"sample:example-young.jpg"},{"id":"third","src":"sample:example-later.jpg"},{"id":"fourth","src":"sample:example-young.jpg","stone":"emerald"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `kinetic_text`

Use for: the narration's key phrase on its own, word by word, the important words large in the accent colour.

`web_data` shape:

```json
{"required":["phrases"],"properties":{"phrases":{"type":"array","minItems":1,"maxItems":4,"items":{"required":["id","text"],"properties":{"id":{"type":"string"},"text":{"type":"string","minLength":1,"maxLength":60,"description":"**word** is strong (large, accent), *word* is soft (small, muted)"}}}}}}
```

Ids:
- phrase: phrases[].id

Actions:
- `say` (targets: one phrase id): the phrase before leaves, then this one's words fly in one after another Event settings, optional: `seconds` (how long it takes, 0.35 s without it), `step` (gap between the words, 0.22 s without it).

```json
{"template":"kinetic_text","header":"Kinetic text","web_data":{"phrases":[{"id":"p1","text":"Every record is **copied** to *three* brokers"},{"id":"p2","text":"One broker fails, **nothing is lost**"}]},"animations":[{"animation":1,"events":[{"action":"say","targets":["p1"]}]},{"animation":2,"events":[{"action":"say","targets":["p2"]}]}]}
```

## `lamp_room`

Use for: a moment that tells of a parent who kept a home going alone, in the lamplight look. By day: a furnished room whose cabinet, chairs and table are taken one after the other, until only the lamp stands on the floor. Seen from a child's bed at night: the eyes open, the lamp is still on and cloth lies on the table; then a small dress of that cloth hangs on the wall, and in the morning two. For a mother or a father who worked at night for the children. Tall video only. It is a drawn room: never say that it is the person's real one.

`web_data` shape:

```json
{"required":["view"],"properties":{"view":{"type":"string","enum":["day","bed"],"description":"`day`: the furnished room by day, for the furniture that is taken; `bed`: the same room at night, seen from a child's bed"}}}
```

Ids:

Actions:
- `look` (targets: none): nothing new comes: the camera goes on slowly towards the lamp. For the scene's first words when nothing happens yet
- `taken` (targets: none): view `day`: the cabinet with its clock, then the chairs, then the table are gone, in 2.4 seconds, and the lamp stands on the bare floor. Put it on the word that says so
- `wake` (targets: none): view `bed`: the picture is dark, then two eyes open in 1.9 seconds and see the lamp still on. Put it on the scene's first word
- `first` (targets: none): view `bed`: a small dress of the cloth hangs on the wall and less cloth lies on the table, in 1.2 seconds. Put it on the word that says what is sewn
- `morning` (targets: none): view `bed`: the second dress hangs there, daylight fills the room and the lamp is still on, in 2.4 seconds. Put it after `first`

```json
{"template":"lamp_room","header":"Lamp room","web_data":{"view":"bed"},"animations":[{"animation":1,"events":[{"action":"wake","targets":[]}]},{"animation":2,"events":[{"action":"first","targets":[]}]},{"animation":3,"events":[{"action":"morning","targets":[]}]}]}
```

## `laptop_xray`

Use for: a scene about one laptop running a model: an open laptop seen from the front, its screen above and its keyboard below; the keys turn see-through and show the graphics card (its memory as a gauge), the main memory as one bar and optionally the processor. The model arrives from outside as a file block, is shown too big for the card, and splits: its pieces fly into the card and into main memory at their measured gigabytes. A `spill` shows a card overfilling, its pieces falling into main memory and the speed dropping. The laptop's own screen shows a list of lines typed in, a big number with its unit (a speed), a moving picture (a haystack of scrolling lines with one found, a small app being built, a phone game) or a stamp (a result, a placeholder), so trials can play on it; a scene can start with the laptop already open and filled; a dial on the laptop's side turns between settings and the speed on the screen follows. Wide and tall video. Use it for the opening of a video about a laptop and for each trial run on it; for a desktop PC with several cards use `pc_build`. Take every number from a measurement of that machine, one decimal.

`web_data` shape:

```json
{"required":["model","blocks"],"properties":{"start":{"enum":["opening","filled"]},"model":{"required":["title","gb"],"properties":{"title":{"type":"string","minLength":1,"maxLength":32},"gb":"<gb>","note":{"type":"string","maxLength":32}}},"blocks":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","title","kind"],"allOf":[{"if":{"properties":{"kind":{"const":"card"}},"additionalProperties":true},"then":{"required":["gb"]}},{"if":{"properties":{"kind":{"const":"ram"}},"additionalProperties":true},"then":{"required":["gb"]}}],"properties":{"id":{"type":"string"},"title":"<title>","kind":{"enum":["card","ram","cpu"]},"gb":{"type":"number","minimum":0.5,"maximum":2000}}}},"parts":{"type":"array","maxItems":6,"items":{"required":["id","title","place"],"properties":{"id":{"type":"string"},"title":"<title>","tint":{"enum":["accent","teal","blue","orange","violet","rose","slate"]},"placed":{"type":"boolean"},"place":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["block","gb"],"properties":{"block":{"type":"string"},"gb":"<gb>"}}}}}},"spills":{"type":"array","maxItems":3,"items":{"required":["id","part","from","to","gb"],"properties":{"id":{"type":"string"},"part":{"type":"string"},"from":{"type":"string"},"to":{"type":"string"},"gb":"<gb>","title":{"type":"string","maxLength":24},"speed":{"required":["value"],"properties":{"value":"<value>"}}}}},"screens":{"type":"array","maxItems":6,"items":{"required":["id"],"properties":{"id":{"type":"string"},"title":{"type":"string","maxLength":32},"kind":{"enum":["text","haystack","app","phone_game"]},"haystack":{"required":["needle"],"properties":{"needle":{"type":"string","minLength":1,"maxLength":40},"found":{"type":"boolean"},"pending":{"type":"boolean"},"found_words":{"type":"string","maxLength":20},"missing_words":{"type":"string","maxLength":20}}},"app":{"required":["backend","frontend","steps"],"properties":{"backend":{"type":"string","minLength":1,"maxLength":24,"pattern":"^\\S+( \\S+){0,3}$"},"frontend":{"type":"string","minLength":1,"maxLength":24,"pattern":"^\\S+( \\S+){0,3}$"},"steps":{"type":"array","minItems":2,"maxItems":4,"items":{"type":"string","minLength":1,"maxLength":28,"pattern":"^\\S+( \\S+){0,3}$"}}}},"phone_game":{"properties":{"score_label":{"type":"string","maxLength":12},"show_score":{"type":"boolean"}}},"lines":{"type":"array","maxItems":6,"items":{"type":"string","minLength":1,"maxLength":40}},"number":{"required":["value","unit"],"properties":{"value":"<value>","unit":{"type":"string","minLength":1,"maxLength":32},"decimals":{"type":"integer","minimum":0,"maximum":3}}}}}},"stamps":{"type":"array","maxItems":3,"items":{"required":["id","text","tone"],"properties":{"id":{"type":"string"},"text":{"type":"string","minLength":1,"maxLength":20},"tone":{"enum":["pending","pass","fail"]}}}},"dials":{"type":"array","maxItems":1,"items":{"required":["id","title","positions"],"properties":{"id":{"type":"string"},"title":"<title>","start":{"type":"string"},"positions":{"type":"array","minItems":2,"maxItems":3,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":24},"speed":{"required":["value"],"properties":{"value":"<value>"}}}}}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<gb>`: `{"type":"number","minimum":0.1,"maximum":2000}`
- `<title>`: `{"type":"string","minLength":1,"maxLength":24}`
- `<value>`: `{"type":"number","minimum":0}`

Ids:
- block: blocks[].id
- part: parts[].id
- spill: spills[].id
- screen: screens[].id
- stamp: stamps[].id
- dial: dials[].id
- position: dials[].positions[].id

Actions:
- `show` (targets: block ids, `model`, the dial's id; none for all): the first block named makes the keys see-through: a scan line sweeps across the deck and the board opens under it; each block slides in, its words waiting for `label`. `model` brings the file in from outside the frame with the card's size marked on its bar. The dial slides in from the side with its positions Event settings, optional: `seconds` (how long a part takes, 0.6 s without it), `step` (gap between the parts, 0.35 s without it).
- `label` (targets: a block id or `model`): the name, the size, or both come in; for `model` the size also brings the card's size over the file's bar Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `fill` (targets: part ids): the part's share of the file's bar turns to its colour and drains away while pieces fly from it into each block it sits on, and its share grows there with its size in the block's key; with several parts they fill one after the other Event settings, optional: `seconds` (how long a part takes, 2.2 s without it).
- `spill` (targets: one spill id): the card's rim turns red and a heap of pieces rises over the end of its gauge; the pieces fall into the other block and its share grows there, its key naming the final size at once; if the spill names a speed, the big number on the screen shows that value (no values between) Event settings, optional: `seconds` (how long the spill takes, 2.6 s without it).
- `screen` (targets: one screen id): the screen before it fades out, then the laptop's screen fades to that screen: its title, then its lines typed one after another across the animation's time, or its big number (the value shown at once, fading in), or its moving picture (the haystack scrolling to the needle, the app lighting its steps, the phone game running)
- `stamp` (targets: one stamp id): the stamp lands on the screen showing now and stays until the screen changes; a `screen` event must come before it. The stamp wears the theme's accent (a pending one) and shrinks as far as it must to stand at least 40 px below the text of its screen
- `dial` (targets: one position id): the knob turns to the position and its chip lights; when the position has a speed, the big number on the screen moves to it (the screen with a number is shown if it is not up)
- `highlight` (targets: block ids, `model`, the dial's id or `screen`; none to lift it): rings the named parts and dims the rest a little (to 70%), which stay readable; the ringed ones before go back; the ring and the dimming end when the next event of the scene starts, or for the scene's last 3 seconds when no event follows; with no target everything is clear again Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"laptop_xray","header":"Laptop xray","web_data":{"model":{"title":"Qwen3.6 35B A3B","gb":11.7,"note":"ByteShape 2.69 bits"},"blocks":[{"id":"gpu","title":"RTX A2000","kind":"card","gb":4},{"id":"cpu","title":"Core i7","kind":"cpu"},{"id":"ram","title":"Main memory","kind":"ram","gb":32}],"parts":[{"id":"oncard","title":"On the card","place":[{"block":"gpu","gb":2.6}]},{"id":"inram","title":"In main memory","place":[{"block":"ram","gb":9.1}]}],"spills":[{"id":"longer","part":"oncard","from":"gpu","to":"ram","gb":1.4,"title":"Fell over","speed":{"value":12.1}}],"screens":[{"id":"speed","number":{"value":36.2,"unit":"tokens a second"}},{"id":"trial","title":"Needle in a haystack","lines":["Read 40,000 words","Find the hidden fact","Answer in one line"]},{"id":"search","title":"Needle in a haystack","kind":"haystack","haystack":{"needle":"The secret code is 4172","found_words":"Found it"}},{"id":"build","title":"Build an app","kind":"app","app":{"backend":"Recipe server","frontend":"Web page","steps":["Sign in","Pick a recipe","Shopping list"]}},{"id":"game","title":"Build a game","kind":"phone_game","phone_game":{"score_label":"Score"}}],"stamps":[{"id":"pending","text":"Result pending","tone":"pending"}],"dials":[{"id":"power","title":"Power mode","start":"saving","positions":[{"id":"saving","label":"Power saving"},{"id":"best","label":"Best performance","speed":{"value":36.2}}]}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["gpu","cpu","ram","model"]},{"action":"label","targets":["gpu"]},{"action":"label","targets":["cpu"]},{"action":"label","targets":["ram"]},{"action":"label","targets":["model"]}]},{"animation":2,"events":[{"action":"fill","targets":["oncard","inram"]},{"action":"screen","targets":["speed"]}]},{"animation":3,"events":[{"action":"spill","targets":["longer"]},{"action":"screen","targets":["trial"]},{"action":"stamp","targets":["pending"]}]},{"animation":4,"events":[{"action":"show","targets":["power"]},{"action":"dial","targets":["best"]}]},{"animation":5,"events":[{"action":"screen","targets":["search"]}]},{"animation":6,"events":[{"action":"screen","targets":["build"]}]},{"animation":7,"events":[{"action":"screen","targets":["game"]}]}]}
```

## `layer_stack`

Use for: layers stacked on one another (the OSI or TCP/IP model, a software stack, the layers of the Earth) and a packet passing through them: going down it gains one header per layer, going up it loses them; two stacks joined by a wire show a sender and a receiver.

`web_data` shape:

```json
{"required":["layers"],"properties":{"layers":{"type":"array","minItems":2,"maxItems":7,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":16},"note":{"type":"string","maxLength":22},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|accent|#[0-9a-fA-F]{6})$","description":"the colour of the layer's edge and of the header a packet gains there; leave it out for one colour after another"}}}},"pair":{"type":"boolean"},"labels":{"description":"whose stack it is, a name above each stack: one name for one stack, two for a pair","type":"array","minItems":1,"maxItems":2,"items":{"type":"string","maxLength":14}}},"allOf":[{"if":{"required":["pair"],"properties":{"pair":{"const":true}},"additionalProperties":true},"then":{"properties":{"labels":{"minItems":2}},"additionalProperties":true},"else":{"properties":{"labels":{"maxItems":1}},"additionalProperties":true}}]}
```

Ids:
- layer: layers[].id

Actions:
- `show` (targets: layer ids, or none for every layer top first): the named layers appear in order, in both stacks, with each stack's label above it Event settings, optional: `seconds` (how long each layer takes, 0.35 s without it), `step` (gap between the layers, 0.15 s without it).
- `highlight` (targets: layer ids): lights the named layers; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).
- `down` (targets: [packet text, at most 12 characters], or [packet text, layer id]): a packet goes down the (left) stack and gains one coloured header per layer; with a layer id it stops at that layer, and the next `down` of the same text goes on from there, so each animation can show one layer's step
- `up` (targets: [packet text, at most 12 characters], or [packet text, layer id]): a packet comes up the (right) stack from the bottom and loses its headers; with a layer id it stops at that layer, and the next `up` of the same text goes on from there; an `up` of the same text right after a `down` that reached the bottom goes on from the bottom (along the wire in a pair)
- `send` (targets: [packet text, at most 12 characters]): pair only: down the left stack, along the wire, up the right stack

```json
{"template":"layer_stack","header":"Layer stack","web_data":{"layers":[{"id":"app","name":"Application","note":"HTTP: GET /home"},{"id":"transport","name":"Transport","note":"TCP: port 443"},{"id":"internet","name":"Internet","note":"IP: 10.0.0.7"},{"id":"link","name":"Link","note":"Ethernet frame"}],"labels":["Phone"]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"down","targets":["GET /home","transport"]}]},{"animation":3,"events":[{"action":"down","targets":["GET /home","internet"]}]},{"animation":4,"events":[{"action":"down","targets":["GET /home"]}]}]}
```

## `letter_desk`

Use for: a moment that tells of a letter somebody wrote before they set out, in the flying letter look: the sheet lies on an old desk, the ink runs along its lines, then the sheet lifts, folds itself into a paper aeroplane and flies out of the picture. Or, with `creased`, the old letter lies there with its folds and the camera goes slowly nearer, for a letter that was kept. For a flyer, a sailor, a traveller or a soldier whose real letter the sources hold. Tall video only. The sheet and the hand are drawn: never say that it is the real letter. Its words are the letter's own, word for word.

`web_data` shape:

```json
{"required":["lines"],"properties":{"lines":{"type":"array","minItems":2,"maxItems":11,"description":"the words that stand on the sheet, one entry for each written line, word for word from the letter; the longest line sets the size of the hand","items":{"type":"string","minLength":1,"maxLength":34}},"already":{"type":"integer","minimum":0,"maximum":10,"description":"how many of the lines stand on the sheet as the scene begins; a `write` event writes the others. Leave it out when the whole letter stands there"},"creased":{"type":"boolean","description":"true for the kept letter: two creases run across the sheet, as after years in its envelope"}}}
```

Ids:

Actions:
- `write` (targets: none): the ink writes the lines that are still missing, in time with the animation's words. It needs `already`. Put it on the first word that is read from the letter
- `fold` (targets: none): the sheet lifts off the desk and folds itself into a paper aeroplane, in 3.7 seconds. Put it on the word that says the writer sets out
- `fly` (targets: none): the folded letter flies up and out of the picture in a second and a half, at least 3.4 seconds after `fold`. For the last words of the scene
- `near` (targets: none): the camera goes slowly nearer to the sheet until the scene ends. For the kept letter

```json
{"template":"letter_desk","header":"Letter desk","web_data":{"lines":["Dear Anna,","the ship leaves tonight.","Keep my chair by the window.","Yours, Tom"],"already":1},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]},{"animation":2,"events":[{"action":"fold","targets":[]}]},{"animation":3,"events":[{"action":"fly","targets":[],"at":0.5}]}]}
```

## `letter_flight`

Use for: a moment that tells of a dangerous crossing in the flying letter look: the letter from the desk, now a paper aeroplane, flies over the open sea with its ink still to be read on the wings. In the storm it takes ice, spins down and is caught just over the waves; in the evening it flies away until only the sea is left, for somebody who never came back. For a flyer, a sailor or a traveller over the sea. Tall video only. It stands for the journey: never say that the real aeroplane or ship is seen.

`web_data` shape:

```json
{"required":["lines","sky"],"properties":{"lines":{"type":"array","minItems":2,"maxItems":11,"description":"the words that stand on the sheet, the same as in the scene at the desk","items":{"type":"string","minLength":1,"maxLength":34}},"sky":{"type":"string","enum":["morning","evening","storm"],"description":"`morning`: blue with a few clouds; `evening`: the last light, for a leaving; `storm`: dark, with rain and high waves, for a fall"}}}
```

Ids:

Actions:
- `glide` (targets: none): nothing new comes: the aeroplane flies on over the sea and the camera goes with it. For the scene's first words when nothing happens to it yet
- `ice` (targets: none): frost grows over the wings from their front edges in 2.6 seconds and the flight grows rough. Put it on the word that names the ice
- `fall` (targets: none): it tips over its nose and spins down towards the waves until `catch`, which comes 1.4 to 5 seconds later
- `catch` (targets: none): it comes out of the fall just over the waves and flies on. Put it on the word that says it was saved
- `leave` (targets: none): it flies ahead, grows small and is lost in the haze; the sea stays empty. Put it at least 3 seconds before the scene ends

```json
{"template":"letter_flight","header":"Letter flight","web_data":{"lines":["Dear Anna,","the ship leaves tonight.","Keep my chair by the window.","Yours, Tom"],"sky":"storm"},"animations":[{"animation":1,"events":[{"action":"ice","targets":[]}]},{"animation":2,"events":[{"action":"fall","targets":[]}]},{"animation":3,"events":[{"action":"catch","targets":[]}]}]}
```

## `lineup`

Use for: two to five contenders set against each other at once, side by side or one after another full screen (parade, slideshow): several models given one task, several products, several teams; each is a column with its name, a card or a screen recording that plays, a row of pips (one for every thing tried, lit for every one that worked), its result badge and, at the end, a rank medal by its score; the task they were all given stands under them. For two contenders facing each other with a VS between them use versus.

`web_data` shape:

```json
{"required":["sides"],"properties":{"sides":{"type":"array","minItems":2,"maxItems":5,"items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":24},"note":{"type":"string","maxLength":32},"src":{"type":"string"},"clip_start":{"type":"number","minimum":0},"speed":{"type":"number","minimum":0.25,"maximum":4},"score":{"type":"integer","minimum":0,"maximum":30},"score_of":{"type":"integer","minimum":1,"maximum":30},"result":{"type":"string","maxLength":24},"result_kind":{"enum":["good","bad"]}}}},"arcade":{"type":"boolean"},"big_score":{"type":"boolean"},"layout":{"enum":["row","parade","slideshow","fullscreen"]},"stake":{"type":"string","maxLength":60},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- side: sides[].id

Actions:
- `show` (targets: side ids, stake; none for all of them): brings the named parts in, one after another in the order named; with no target the sides from left to right, then the stake; a scene with no show has every part there from its first frame. In a parade the named side slides in from the right while the one on show slides out to the left; the first side is on show from the start Event settings, optional: `seconds` (how long a part takes, 0.6 s without it), `step` (gap between the parts, 0.2 s without it).
- `play` (targets: side ids; none for every side with a recording): plays the named sides' recordings on from where they stand, until a pause
- `pause` (targets: side ids; none for every side with a recording): stops the named sides' recordings on the picture they show
- `highlight` (targets: side ids): lights the named sides in the accent colour and dims the others; a side lit before goes back
- `result` (targets: side ids; none for all): lights each named side's pips one by one up to its score, then puts its result badge on
- `overview` (targets: none): at the end of a parade or slideshow, every side shrinks into a small square of one screen with its name under it, up to 3 in a row; a row layout already shows all sides, so it does nothing there
- `rank` (targets: none): puts a medal with its place on every side that has a score, by that score: the last place first, the winner last; in a parade the place stands in each side's name chip at the bottom

```json
{"template":"lineup","header":"Lineup","web_data":{"sides":[{"id":"haiku","name":"Claude Haiku","note":"In the cloud","score_of":14,"score":13,"result":"13 of 14 work","result_kind":"good"},{"id":"qwen","name":"Qwen3.6 IQ3_XXS","note":"On my PC","score_of":14,"score":6,"result":"6 of 14 work","result_kind":"bad"},{"id":"gemma","name":"Gemma 4","note":"On my PC","score_of":14,"score":0,"result":"0 of 14 work","result_kind":"bad"}],"stake":"Build a purchase-request app"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"result"}]},{"animation":3,"events":[{"action":"rank"},{"action":"highlight","targets":["haiku"]}]}]}
```

## `linked_list`

Use for: a linked list and how it changes: walking it node by node, inserting or removing a node and re-linking its neighbours, a head or current pointer; `kind` draws a singly linked list (every node points on), a doubly linked list (every node also points back) or a circular list (the last node points to the first), `end_marker_text` changes the word after the last node for a video in another language, and `look` sets the size of the nodes, the width and dashes of the arrows and a colour for each pointer's name (give head and current different colours so two pointers on one node can be told apart).

`web_data` shape:

```json
{"required":["values"],"properties":{"values":{"type":"array","minItems":1,"maxItems":7,"items":{"type":["string","number"]}},"kind":{"enum":["singly","doubly","circular"],"description":"singly: every node points to the next one (the end marker after the last); doubly: every node also points back to the one before it, with a prev box beside the next box; circular: instead of the end marker an arrow runs from the last node back to the first"},"show_null":{"type":"boolean"},"end_marker_text":{"type":"string","maxLength":8,"description":"the word drawn after the last node when the end marker shows, \"null\" when left out; change it for a video in another language (\"nil\", \"Ende\")"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the list (values, pointer names and the end marker); `large` for a lesson watched on a phone"},"look":{"description":"how the list is drawn; leave it out unless the lesson needs it: `show_next_field` false for a lesson about values and not links, `pointer_colours` so head and current differ, `link_dashed` for a link that is about to change","properties":{"show_next_field":{"type":"boolean","description":"false draws one plain box per value, with the arrow leaving its side; no next or prev box"},"node_size":{"enum":["small","normal","large"],"description":"the size of every node: small 80 percent, normal, large 125 percent; the list still wraps to fit the frame"},"link_width":{"enum":["thin","normal","thick"],"description":"thin 2 px, normal 4 px, thick 6 px; thick for a lesson watched on a phone"},"link_dashed":{"type":"boolean","description":"true draws every arrow between the nodes as a dashed line; solid when left out"},"pointer_colours":{"description":"a colour for the arrows named head, current and prev, so two pointers on one node can be told apart; the look's highlight colour for a pointer left out","properties":{"head":{"type":"string","pattern":"<head>"},"current":{"type":"string","pattern":"<head>"},"prev":{"type":"string","pattern":"<head>"}}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<head>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- position: node positions 0 (the head), 1, 2 ... as the list stands at that moment

Actions:
- `show` (targets: none): the nodes appear one after another, each linked to the next
- `highlight` (targets: node positions): lights the named nodes; the ones lit before go back
- `done` (targets: node positions): turns the named nodes green for good (a found value)
- `point` (targets: [name, i] or [name, null]): a named arrow (head, current, prev) moves above node i, or goes away
- `insert` (targets: [i, value]): a new node rises into place i, the nodes after it move right, and the links are re-made
- `remove` (targets: [i]): node i drops out, its neighbours link to each other, and the rest move left; a pointer on it moves on to the node that takes its place

```json
{"template":"linked_list","header":"Linked list","web_data":{"values":[3,7,12,20],"show_null":true},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"point","targets":["head",0]}]},{"animation":2,"events":[{"action":"insert","targets":[2,9]}]},{"animation":3,"events":[{"action":"remove","targets":[1]}]}]}
```

## `lobby_wall`

Use for: the closing scene of a biography when the narrator asks the viewer which of the person's roles to watch first: a cinema lobby with gold frames hung on a deep red velvet wall, one role in each frame (a free photo of the role, or its poster or cover), and under it a small brass sign with the role, its year and a big number (1, 2, 3, 4) the viewer answers with in the comments. A warm picture light over a frame comes on at the words that name it (`light`), the camera follows it a little and the frame stands out while every other frame stays dim; `wide` lights all frames evenly for the last words. Two to four frames: four fill the tall screen in two rows, and the bottom of the frame (from row 1500) stays free for the subtitles. It writes no title and nothing the voice says at that moment: the signs hold the role and the year, so let the voice say the question, not the names. Needs each photo as one of the request's pictures (`resource:<file>`) of at least 600 pixels on its short side; each is cropped to its frame round a place you read off the picture. For roles told one after another in time use `film_reel`; for one photo with parts to point at use `spotlight_photo`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":4,"description":"the frames in reading order: left to right, then the next row; four frames hang in two rows of two, three have the last one in the middle of its row. Each shows one role of the person","items":{"required":["id","src","role"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a free photo or drawing of the role, or its poster or cover; it fills the frame, cropped round `focus_x` and `focus_y`, and a photo that would have to be enlarged more than 2 times to fill it is refused"},"role":{"type":"string","minLength":1,"maxLength":14,"description":"the role's name as the viewer knows it, short enough for the sign at a size a phone reads (14 letters or fewer, spaces included)"},"year":{"type":"string","maxLength":12,"description":"the year of the role, under its name on the sign"},"number":{"type":"integer","minimum":1,"maximum":9,"description":"the number the viewer writes in the comments to choose this role; leave it out for a wall nobody answers by number"},"focus_x":{"type":"number","minimum":0,"maximum":100,"description":"which place of the photo, in percent of its width from the left, the frame keeps in its middle when it crops the photo: 0 the left edge, 50 the middle, 30 a face left of centre"},"focus_y":{"type":"number","minimum":0,"maximum":100,"description":"which place of the photo, in percent of its height from the top, the frame keeps in its middle when it crops the photo: 0 the top edge, 50 the middle, 30 a face high in the photo"},"zoom":{"type":"number","minimum":1,"maximum":6,"description":"1 fills the frame with as much of the photo as fits; a larger number crops tighter round the place in view (a face in a wide photo), as far as the photo stays sharp"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `light` (targets: one frame id): the named frame's brass picture light warms up and throws a soft cone over the photo, the frame and its sign grow a little and brighten, and the camera glides a little towards it; the frame lit before goes dim again. Put it on the words that name the role. Before the first `light` every frame stands dim Event settings, optional: `seconds` (how long the light takes, 0.9 s without it).
- `wide` (targets: none): all the frames are lit evenly and the camera draws back to show the whole wall, the numbers and the signs: the words that ask the viewer to choose, or the scene's last words Event settings, optional: `seconds` (how long the move takes, 1.2 s without it).

```json
{"template":"lobby_wall","header":"Lobby wall","web_data":{"frames":[{"id":"first","src":"sample:example-young.jpg","role":"First role","year":"1966","number":1,"focus_x":45,"focus_y":30,"zoom":1.2},{"id":"second","src":"sample:example-later.jpg","role":"Big break","year":"1979","number":2,"focus_x":45,"focus_y":30,"zoom":1.2},{"id":"third","src":"sample:example-photo.jpg","role":"The stage","year":"1995","number":3,"focus_x":45,"focus_y":30,"zoom":1.2},{"id":"fourth","src":"sample:example-group.jpg","role":"Latest role","year":"2013","number":4,"focus_x":45,"focus_y":30,"zoom":1.2}]},"animations":[{"animation":1,"events":[{"action":"light","targets":["first"]},{"action":"light","targets":["second"]}]},{"animation":2,"events":[{"action":"light","targets":["third"]},{"action":"light","targets":["fourth"]}]},{"animation":3,"events":[{"action":"wide","targets":[]}]}]}
```

## `map`

Use for: places on a flat world map: pins with names, routes drawn between them, countries shaded.

`web_data` shape:

```json
{"required":["places"],"properties":{"view":{"oneOf":[{"const":"world"},{"type":"array","minItems":4,"maxItems":4,"prefixItems":[{"type":"number","minimum":-180,"maximum":180},{"type":"number","minimum":-90,"maximum":90},{"type":"number","minimum":-180,"maximum":180},{"type":"number","minimum":-90,"maximum":90}],"description":"[west, south, east, north] in degrees"}]},"places":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","label","lon","lat"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":18},"lon":{"type":"number","minimum":-180,"maximum":180},"lat":{"type":"number","minimum":-90,"maximum":90}}}},"routes":{"type":"array","maxItems":6,"items":{"required":["id","from","to"],"properties":{"id":{"type":"string"},"from":{"type":"string"},"to":{"type":"string"},"via":{"type":"array","maxItems":6,"description":"[lon, lat] points the route bends through, drawn with no pin: a sea route round a coast, a road over a pass; never give such a point as a place","items":{"type":"array","minItems":2,"maxItems":2,"prefixItems":[{"type":"number","minimum":-180,"maximum":180},{"type":"number","minimum":-90,"maximum":90}]}},"src":{"type":"string","description":"what travels the route instead of a dot: `object:<words>` (`object:ship`, `object:articulated lorry`, `object:airplane`)"}}}},"rivers":{"type":"array","maxItems":4,"description":"rivers the narration names, drawn in water blue with their name from the first frame; a river outside the view is not drawn","items":{"required":["name"],"properties":{"name":{"type":"string","description":"the river's English name as Natural Earth has it (Saale, Rhine, Nile)"},"label":{"type":"string","maxLength":18,"description":"the name shown, when it differs (in the video's language)"}}}},"shades":{"type":"array","maxItems":8,"items":{"required":["country"],"properties":{"country":{"type":"string","description":"a Natural Earth country name"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"}}}}}}
```

Ids:
- place: places[].id
- route: routes[].id
- country: shades[].country

Actions:
- `show` (targets: none): nothing more: the land is shown from the first frame
- `mark` (targets: place ids): pins drop in with their names Event settings, optional: `seconds` (how long a pin takes, 0.45 s without it), `step` (gap between the pins, 0.4 s without it).
- `route` (targets: one route id): the route is drawn and a dot travels it Event settings, optional: `seconds` (how long it takes, 2.2 s without it).
- `shade` (targets: country names): the named countries fill with their colour Event settings, optional: `seconds` (how long a country takes, 0.6 s without it), `step` (gap between the countries, 0 s without it).
- `highlight` (targets: place ids): their pins pulse Event settings, optional: `seconds` (how long one swell takes, 0.3 s without it).

```json
{"template":"map","header":"Map","web_data":{"places":[{"id":"fra","label":"Frankfurt","lon":8.68,"lat":50.11},{"id":"nyc","label":"New York","lon":-74.0,"lat":40.71}],"routes":[{"id":"atlantic","from":"fra","to":"nyc"}],"shades":[{"country":"Germany","style":"primary"}]},"animations":[{"animation":1,"events":[{"action":"mark","targets":["fra","nyc"]},{"action":"shade","targets":["Germany"]}]},{"animation":2,"events":[{"action":"route","targets":["atlantic"]}]}]}
```

## `march_farewell`

Use for: the moment the voice tells that the person the video is about died, in the march look: the person's photo is a sign held up before a wide morning sky; at `remember` it is set down against a low wall, stands still and loses its colours, and the name and the years are printed on its foot; at `join` other people's signs are raised behind the wall and stay up, and at `sign` one with words of what the person left. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait of at least 500 x 500 px; every face is kept whole"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"signs":{"type":"array","maxItems":2,"description":"what the person left, in the voice's own words: at most two signs, the second one wider","items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","maxLength":18,"description":"words the voice says in this scene; it needs its own `sign` event"}}}}}}
```

Ids:
- sign: signs[].id

Actions:
- `remember` (targets: none): the sign is lowered and leaned against the wall in under two seconds, while its colours drain away; the name and the years are then printed on its foot, and it moves no more. Put it on the words of the death
- `join` (targets: none): nine signs seen from behind are raised one after the other in about two seconds and are carried on. Put it on the first words of what stays of the person
- `sign` (targets: one sign id): the named sign is raised above the person's photo in a second and stays. Put it on the word that says it

```json
{"template":"march_farewell","header":"March farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019,"signs":[{"id":"song","text":"Home Again"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":2,"events":[{"action":"join","targets":[]}]},{"animation":3,"events":[{"action":"sign","targets":["song"]}]}]}
```

## `march_quote`

Use for: a person's own words in the march look: the person's photo is one large sign before a brick wall while the narrator leads in to the words; at `open` its carrier steps back with it; at `print` each part of the words is a sign of its own that is raised as the voice speaks it, until they stand under each other, then the name is printed under the photo. Tall video only. Needs one photo as the request's picture (`resource:<file>`). Other looks have `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","lines"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, at least 950 x 1100 px; every face is kept whole"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the sign's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"lines":{"type":"array","minItems":1,"maxItems":5,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks, cut where a speaker would take a breath: two to four words to a sign","items":{"type":"string","maxLength":26}},"who":{"type":"string","maxLength":30,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the photo's carrier steps back in under two seconds, so it stands smaller in the upper half with room for the words under it. Put it on the last words before the quotation
- `print` (targets: one of the names words and who): `words`: one sign after the other is raised over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name is printed on the white foot of the photo

```json
{"template":"march_quote","header":"March quote","web_data":{"src":"sample:example-photo.jpg","lines":["I would do","it all again."],"who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"print","targets":["words"]}]},{"animation":3,"events":[{"action":"print","targets":["who"]}]}]}
```

## `march_rise`

Use for: the opening of a video about somebody who stood up for others, in the march look: the portrait is a large printed card on a wooden lath, held up before a brick wall in low sun and carried along; the song (`song`) and the name (`name`) are signs in block letters that are raised under it at their words and stay. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `sound_bars`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, at least 950 x 970 px; every face is kept whole"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the sign's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"song":{"type":"string","maxLength":22,"description":"the best-known song or work; it needs its own `song` event"},"name":{"type":"string","maxLength":22,"description":"the person's name; it needs its own `name` event"}}}
```

Ids:

Actions:
- `show` (targets: none): nothing moves: the portrait is held up from the scene's start. Put it in the first animation when no word comes there, since a scene's first animation needs an action
- `song` (targets: none): a red sign with the song in large letters is raised from below in under a second and stays. Put it on the word that says it
- `name` (targets: none): a yellow sign with the name is raised under the song in under a second and stays. Put it on the word that says it

```json
{"template":"march_rise","header":"March rise","web_data":{"src":"sample:example-young.jpg","song":"Home Again","name":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"song","targets":[]}]},{"animation":2,"events":[{"action":"name","targets":[]}]}]}
```

## `march_walk`

Use for: a part of a life told in photos, in the march look: each photo is a large printed card on a wooden lath before a brick wall; at each `show` its carrier goes on to the left and the next one comes in from the right; a place and a year are smaller signs raised under their photo (`place`, `year`). Tall video only. Needs one to eight photos as the request's pictures (`resource:<file>`). Other looks have `sound_rings`, `poster_fold`, and in the dark `tour_photos`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":8,"description":"the photos in the order the voice tells them; the first is held up from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, at least 700 px wide and tall"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the sign's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the sign before it is carried out to the left while the named photo comes in from the right, in a little over a second. Put it on the word the photo belongs to. The first photo is there by itself; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `place` (targets: one photo id): a sign with the named photo's place is raised under it in under a second, and goes on with its photo. Put it on the word that says it
- `year` (targets: one photo id): a sign with the named photo's year is raised under it in under a second, and goes on with its photo. Put it on the first word of the year

```json
{"template":"march_walk","header":"March walk","web_data":{"photos":[{"id":"home","src":"sample:example-young.jpg","place":"Rome","year":1931},{"id":"later","src":"sample:example-photo.jpg","year":1958}]},"animations":[{"animation":1,"events":[{"action":"year","targets":["home"]}]},{"animation":2,"events":[{"action":"place","targets":["home"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"year","targets":["later"],"at":0.7}]}]}
```

## `matrix`

Use for: a 2 x 2 matrix: two axes, four named quadrants (urgent and important, effort and value, risk and impact) and items placed by where they score on both axes; an item can move to another quadrant. Not a matrix of numbers: a matrix that bends the plane (linear algebra) is `transform_plane`.

`web_data` shape:

```json
{"required":["x_axis","y_axis"],"properties":{"x_axis":{"required":["low","high"],"properties":{"name":{"type":"string","maxLength":14},"low":{"type":"string","maxLength":16},"high":{"type":"string","maxLength":16}}},"y_axis":{"required":["low","high"],"properties":{"name":{"type":"string","maxLength":12},"low":{"type":"string","maxLength":16},"high":{"type":"string","maxLength":16}}},"quadrants":{"properties":{"top_left":{"type":"string","maxLength":16},"top_right":{"type":"string","maxLength":16},"bottom_left":{"type":"string","maxLength":16},"bottom_right":{"type":"string","maxLength":16}}},"items":{"type":"array","maxItems":8,"items":{"required":["id","text","x","y"],"properties":{"id":{"type":"string"},"text":{"type":"string","minLength":1,"maxLength":28},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the item's dot colour, so items can be told apart (a risk matrix: danger for the risks that matter, success for the safe ones); the highlight colour of the look when left out"},"x":{"type":"number","minimum":0.05,"maximum":0.95},"y":{"type":"number","minimum":0.08,"maximum":0.92}}}},"quadrant_styles":{"description":"a colour laid over a corner's fill, at 18 percent, so the corners say something by colour (success for the good corner, danger for the bad one); a corner left out has none","properties":{"top_left":{"type":"string","pattern":"<top_left>"},"top_right":{"type":"string","pattern":"<top_left>"},"bottom_left":{"type":"string","pattern":"<top_left>"},"bottom_right":{"type":"string","pattern":"<top_left>"}}},"dot_size":{"type":"number","minimum":10,"maximum":50,"description":"the size of every item's dot in pixels (22 wide, 30 tall); larger for a lesson watched on a phone, smaller for 8 items that crowd one corner"},"show_border":{"type":"boolean","description":"false draws the corners without their border lines, for a matrix told apart by `quadrant_styles` colours"},"show_axis_words":{"type":"boolean","description":"false leaves out both axes' names and end words, for a plain grid whose corners say everything"},"highlight_scale":{"type":"number","minimum":1,"maximum":2,"description":"how much a highlighted item grows (1 = not at all, 2 = double); more when the lit item must be found at once"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the matrix; `large` for a lesson watched on a phone, `small` for long item names"}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<top_left>`: `"^(none|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- item: items[].id
- quadrant: quadrants{}

Actions:
- `show` (targets: none): the four quadrants, the axis ends and the quadrant names appear Event settings, optional: `seconds` (how long it takes, 0.35 s without it), `step` (gap between the parts, 0.12 s without it).
- `place` (targets: item ids, or none for every item): each item drops onto its place Event settings, optional: `seconds` (how long it takes, 0.4 s without it), `step` (gap between the items, 0.35 s without it).
- `move` (targets: [item id, x, y] with x and y from 0.05 to 0.95): the item slides to its new place Event settings, optional: `seconds` (how long it takes, 1 s without it).
- `highlight` (targets: quadrant ids (top_left, top_right, bottom_left, bottom_right; only quadrants given a name in the data) or item ids): lights the named quadrants or items; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"matrix","header":"Matrix","web_data":{"x_axis":{"name":"Effort","low":"Small","high":"Large"},"y_axis":{"name":"Value","low":"Low","high":"High"},"quadrants":{"top_left":"Quick wins","top_right":"Big bets","bottom_left":"Fill-ins","bottom_right":"Money pits"},"items":[{"id":"cache","text":"Add a cache","x":0.2,"y":0.8}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"place"}]},{"animation":3,"events":[{"action":"highlight","targets":["top_left"]}]}]}
```

## `medal_case`

Use for: a part of the story of a person who won medals or prizes, in the medal look: an open show case of dark wood and blue velvet stands on a table in the sun, and gold medals on silk ribbons are hung up in it as the voice tells of the successes. At their word the medals leave their ribbons, fall into a melting pot, turn red and run together, and silver coins fall on the table: for a person who gave up what they had won. Subtitles stand under it. Tall video only. Needs no picture: the medals are drawn. For real photos of an award use `footage_mix`.

`web_data` shape:

```json
{"required":["name","medals"],"properties":{"name":{"type":"string","minLength":2,"maxLength":20,"description":"the person's name, struck round the upper edge of every medal; one name on all of them. No year: a drawn medal claims none"},"medals":{"type":"array","minItems":1,"maxItems":6,"description":"the medals in the order they hang: 3 beside each other in the upper row, then 3 in the lower one. A medal that no `hang` names hangs there from the scene's start","items":{"required":["id","sign","silk"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"sign":{"type":"string","enum":["laurel","star","target","rifles"],"description":"the relief in the middle: a wreath round a 1, a star, a shooting target, or two crossed rifles for a marksman"},"silk":{"type":"string","enum":["red","green","blue","white"],"description":"the colour of its silk; give medals beside each other different ones"}}}},"coin":{"type":"string","minLength":2,"maxLength":14,"description":"what the coins are called, struck round their upper edge, for example `One dollar`. Only for a scene with `coins`"}}}
```

Ids:
- medal: medals[].id

Actions:
- `hang` (targets: one or more medal ids, in the order they are hung up): each medal comes in and is hung on its pin, a third of a second after the one before, and swings until it is still. The viewer stands near the row the first ones go to, and goes back once to the whole case when the other row gets one
- `melt` (targets: none): a melting pot stands before the case; all medals leave their ribbons one after the other, fall into it, turn red, sink and run together into liquid gold. It takes about 5 seconds, so put it on the first words that tell of it
- `coins` (targets: none): six silver coins fall on the table before the pot, one after the other: what the gold brought. It comes once the medals have melted

```json
{"template":"medal_case","header":"Medal case","web_data":{"name":"Ada Example","medals":[{"id":"first","sign":"target","silk":"red"},{"id":"second","sign":"star","silk":"green"},{"id":"third","sign":"laurel","silk":"blue"},{"id":"fourth","sign":"laurel","silk":"white"}]},"animations":[{"animation":1,"events":[{"action":"hang","targets":["first","second"]},{"action":"hang","targets":["third"],"at":0.6}]},{"animation":2,"events":[{"action":"hang","targets":["fourth"]}]}]}
```

## `medal_quote`

Use for: the opening of a video that starts on a person's own words, in the medal look: an open show case of dark wood and blue velvet stands on a table in the sun, the person's photo hangs in it as a print, and each word comes up on the card under it while the voice says it. For a person who won medals or prizes and what they did with them. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For a person whose story has no medals use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the print shows a part of it a little higher than wide, with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the card that brings the words back at the end of the video: every word stands on it, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): the person's words come up on the card one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"medal_quote","header":"Medal quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `memorial_fade`

Use for: the moment the voice tells that the person the video is about died, in a video with a light look: the colour photo fills the tall frame; at the words of the death (`remember`) its colour drains away while the camera draws back, the lower part of the photo pales into light paper of the photo's own tone, and on that paper the name, a thin line in the accent colour, the years (born to died) and the place rise in one after the other. Needs one photo of the person as one of the request's pictures (`resource:<file>`), tall or cut tall, with the face in its upper third, and the box of the face, which you read off the photo yourself. Fits only the death of the video's own person, once in a video; in a dark look use `memorial_photo`, which frames the portrait on a dark wall.

`web_data` shape:

```json
{"required":["src","face","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person that fills the tall frame; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo, from hairline to chin and ear to ear; the photo is placed so the face rests in the upper part of the frame, clear of the paper","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"}}}
```

Ids:

Actions:
- `remember` (targets: none): the colour photo that fills the frame drains to black and white while the camera draws back a little; light paper of the photo's own tone rises softly over its lower part; then the name, a thin line, the years and the place rise in on the paper one after the other, and stay to the scene's end. Put it on the words of the death; before it the photo fills the frame in colour, still Event settings, optional: `seconds` (how long the colour and the paper take, 3.2 s without it).

```json
{"template":"memorial_fade","header":"Memorial fade","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"name":"Ada Example","born":1931,"died":2019,"place":"Lisbon"},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]}]}
```

## `memorial_photo`

Use for: the moment the voice tells that the person the video is about died: at the words of the death the colour photo that fills the tall frame drains to black and white and draws back into a framed portrait on a dark wall (`remember`), and under it the name, a thin line, the years (born to died) and the place rise in one line after the other, as on a memorial page. Needs one photo of the person as one of the request's pictures (`resource:<file>`) and the box of the face, which you read off the photo yourself. Fits only the death of the video's own person, once in a video, never a birth, an honour or another person's death; for a date or a place beside a living person use `spotlight_photo`'s `label`.

`web_data` shape:

```json
{"required":["src","face","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo, from hairline to chin and ear to ear; the portrait is cut around it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene (a year on the screen is a year the voice says over it)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"}}}
```

Ids:

Actions:
- `remember` (targets: none): the colour photo that fills the frame around the face drains to black and white and draws back into a framed print of the head and shoulders on a dark wall; then the name, a thin line, the years and the place rise in under it one after the other, and stay to the scene's end. Put it on the words of the death; before it the photo fills the frame around the face, still Event settings, optional: `seconds` (how long the photo takes to draw back, 2.6 s without it).

```json
{"template":"memorial_photo","header":"Memorial photo","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"name":"Ada Example","born":1931,"died":2019,"place":"Lisbon"},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]}]}
```

## `memory`

Use for: how a program uses memory: stack frames of function calls with their variables, objects on the heap, pointers from variables to objects, a call returning, an object freed; colour the object two pointers share (aliasing) or an object that is leaked, set the names above the two areas for a video in another language, and under `areas` hide the stack for a lesson on objects only, or the heap for a lesson on calls only.

`web_data` shape:

```json
{"required":["frames","objects"],"properties":{"frames":{"type":"array","minItems":1,"maxItems":4,"items":{"required":["id","name","slots"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":16},"style":{"type":"string","pattern":"<style>","description":"the colour of the frame's border, so the call a lesson is about stands out; the look's main colour when left out"},"slots":{"type":"array","maxItems":4,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":12},"value":{"type":["string","number"]},"points_to":{"type":"string"},"arrow_colour":{"type":"string","pattern":"<style>","description":"the colour of the arrow from this variable to its object, so two pointers to one object can be told apart (aliasing); the look's grey when left out"}}}}}}},"objects":{"type":"array","maxItems":5,"items":{"required":["id","text"],"properties":{"id":{"type":"string"},"text":{"type":"string","minLength":1,"maxLength":22},"style":{"type":"string","pattern":"<style>","description":"the colour of the object's border: the object two pointers share (aliasing), or one that is leaked; the look's main colour when left out"}}}},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the picture (the frames, variables, objects and area titles); `large` for a lesson watched on a phone"},"areas":{"description":"the stack and the heap: leave it out unless the lesson needs it: `show_stack` false for a lesson on objects only, `show_heap` false for a lesson on calls only, `stack_width` wide for a long variable name, `heap_side` left when the arrows read better that way, `stack_grows` bottom to draw the newest frame at the bottom","properties":{"show_stack":{"type":"boolean","description":"false draws no stack: its title, frames and arrows are left out and the heap takes the room"},"show_heap":{"type":"boolean","description":"false draws no heap: its title, objects and arrows are left out and the stack takes the room"},"stack_title":{"type":"string","maxLength":16,"description":"the name written above the stack, \"Stack\" when left out; an empty text hides it; change it for a video in another language (\"Stapel\")"},"heap_title":{"type":"string","maxLength":16,"description":"the name written above the objects, \"Heap\" when left out; an empty text hides it; change it for a video in another language (\"Halde\")"},"stack_width":{"enum":["narrow","normal","wide"],"description":"the width of the stack: narrow 80 percent, wide 130 percent (still shrunk to fit the frame)"},"heap_width":{"enum":["narrow","normal","wide"],"description":"the width of the objects: narrow 80 percent, wide 130 percent (still shrunk to fit the frame)"},"heap_side":{"enum":["right","left"],"description":"which side of the stack the heap stands on in a wide picture; a tall picture that stacks the two areas keeps the heap below"},"stack_grows":{"enum":["top","bottom"],"description":"top: frames pile up from the bottom, the newest on top (as stacks are drawn); bottom: the first frame is at the top and each pushed frame goes below it"}}},"look":{"description":"how the memory is drawn; leave it out unless the lesson needs it: `lit_colour` for the part you talk about, `freed_colour` for an object that is freed, `object_shape` oval for values, `line_width` thick for a lesson watched on a phone","properties":{"object_shape":{"enum":["rounded","oval","square"],"description":"rounded: a box with rounded corners; oval: an ellipse; square: a box with square corners"},"line_width":{"enum":["thin","normal","thick"],"description":"thin 2 px, normal 4 px, thick 6 px; thick for a lesson watched on a phone"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour a highlighted frame, variable or object is lit in; the look's highlight colour when left out"},"freed_colour":{"type":"string","pattern":"<style>","description":"the colour an object turns while a `free` action fades it away; red when left out"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<style>`: `"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- frame: frames[].id
- slot: frames[].slots[].id
- object: objects[].id

Actions:
- `show` (targets: frame and object ids, or none for all): the named parts appear in order
- `push` (targets: one frame id): the next frame in the listed order is pushed onto the top of the stack
- `pop` (targets: none): the top frame leaves, its arrows with it
- `point` (targets: [slot id, object id or null]): the slot's arrow moves to another object, or is cut (null)
- `free` (targets: one object id): the object is freed and fades away
- `highlight` (targets: frame, slot or object ids): lights the named parts; the ones lit before go back

```json
{"template":"memory","header":"Memory","web_data":{"frames":[{"id":"main","name":"main","slots":[{"id":"count","name":"count","value":3},{"id":"user","name":"user","points_to":"u1"}]},{"id":"greet","name":"greet","slots":[{"id":"who","name":"who","points_to":"u1","arrow_colour":"warning"}]}],"objects":[{"id":"u1","text":"User(\"Ana\")","style":"success"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["main","u1"]}]},{"animation":2,"events":[{"action":"push","targets":["greet"]}]},{"animation":3,"events":[{"action":"pop"}]}]}
```

## `mind_map`

Use for: one idea in the centre with the parts it is made of around it, and each part's own ideas beyond it.

`web_data` shape:

```json
{"required":["centre"],"properties":{"centre":{"required":["id","label","children"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":20},"children":{"type":"array","minItems":2,"maxItems":6,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":20},"colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the branch and its smaller branches; by its place around the centre when left out"},"children":{"type":"array","maxItems":4,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":16}}}}}}}}}}}
```

Ids:
- node: centre..id

Actions:
- `show` (targets: idea ids): each branch grows out from its parent, then its label appears Event settings, optional: `seconds` (how long an idea takes, 0.8 s without it), `step` (gap between the ideas, 0.8 s without it).
- `highlight` (targets: idea ids): rings the named ideas; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"mind_map","header":"Mind map","web_data":{"centre":{"id":"web","label":"A web page","children":[{"id":"html","label":"HTML","children":[{"id":"tags","label":"tags"}]},{"id":"css","label":"CSS","children":[{"id":"layout","label":"layout"}]},{"id":"js","label":"JavaScript","children":[{"id":"clicks","label":"clicks"}]}]}},"animations":[{"animation":1,"events":[{"action":"show","targets":["web","html","css","js"]}]},{"animation":2,"events":[{"action":"show","targets":["tags","layout","clicks"]},{"action":"highlight","targets":["js"]}]}]}
```

## `motion`

Use for: objects that move about the frame, on a plain background or on photos of real places: pictures, drawn SVG pieces or cut-out people standing in a place (they usually just appear there) or walking along the ground when the story has them go, things travelling from one place to another, flying along a curve, saying or thinking a short word in a bubble, growing or pulsing when they are named; a story told by things moving (a trader carries goods across a border). Choose it over a word-only scene whenever the narration names who or what goes where. A moving picture never passes over a text (another object's label, the title): bend its path around it with `via`, or the scene is refused Movement is never an animation event: hop, move, say, appear, pulse, shake and the rest are `moves` in `web_data`, and an animation's events are only `show` and `highlight`. A picture whose last move ends on a text covers that text until the scene ends: end it at another place. The scene's title stands at the top left (x 81 to about 1000, y 40 to 100): keep every picture and its name inside x 100 to 1820 and y 150 to 960..

`web_data` shape:

```json
{"required":["objects"],"properties":{"background":{"properties":{"color":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}},"top":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}},"bottom":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}},"ground":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","colour":{}},"ground_y":{"type":"number"}}},"sceneries":{"type":"array","maxItems":8,"description":"pictures behind the objects: the first shows from the start, each next one fades in at its animation over the one before while the same objects stay (a trip through several places), or one picture for the whole scene","items":{"required":["src","animation"],"properties":{"src":{"type":"string","description":"`scenery:<2 to 5 plain words>`: a whole photo of a place, searched, its credit kept for the video's description (`scenery:busy fish market`); a place is searched on Wikimedia Commons first, so name the real place (`scenery:Lisbon harbour`); a picture the owner gave is `resource:<file name>`"},"animation":{"type":"integer","minimum":1},"zoom":{"enum":["in","out","none"],"description":"a slow push in (the default) or out over its time"}}}},"look":{"enum":["clean","sticker","paper"],"description":"clean: objects as they are; sticker: a white outline and a shadow round every object, so cut-outs sit on a photo; paper: that, the photos faded like print, and every move in stop-motion steps, which makes rough cut-outs look made on purpose (best with people)"},"objects":{"type":"array","minItems":1,"maxItems":12,"items":{"required":["id","src","width","height","x","y"],"properties":{"id":{"type":"string"},"src":{"type":"string","description":"what the object looks like, tried in this order: `object:<1 or 2 everyday words>` (a 3D picture from the library of 1,600 things: food, vehicles, buildings, animals, weather, tools; `object:chocolate bar`), for a person `object:<who> <tone> skin` (who: man technologist, woman technologist, technologist, man office worker, woman office worker, office worker; tone: light, medium-light, medium, medium-dark, dark; `object:woman technologist dark skin`); several people (a team, colleagues, a class) are each a different person, never one picture repeated: change the who and the tone; a person is a 3D person picture, a `photo:` of a person or a talking avatar face, never a drawn `person:` figure; then `photo:<2 to 4 plain words>` (a photo searched and its subject cut out, its credit kept for the video's description; a photo whose subject cannot be cut out of its background is refused as `CUTOUT_FAILED`: name the thing with other plain words, or use `object:` or `make:` instead) for a real named thing no library holds, then `make:<1 to 4 plain words>` (a picture an image model makes on a green screen and the program cuts out, credited with the model: `make:salt shaker`, `make:container ship`) for a common thing no library holds; an `object:` the library lacks is made the same way; never `icon:`: the videos draw no icons. A thing that is words in real life is drawn by the program as the real thing, with your words, never as an icon: `screen:ad {\"brand\": \"Stride\", \"headline\": \"Run lighter\", \"picture\": \"object:running shoe\", \"offer\": \"-20% this week\", \"button\": \"Shop now\"}` (brand, offer optional), `screen:shop {\"title\": \"Stride shoes\", \"address\": \"stride-shoes.com\", \"device\": \"browser\", \"tiles\": [{\"picture\": \"object:running shoe\", \"label\": \"Trail runner\", \"price\": \"59 EUR\"}], \"button\": \"Add to cart\"}` (a web shop page; 1 to 4 tiles; device browser or phone), `screen:chat {\"title\": \"Mia\", \"messages\": [{\"from\": \"them\", \"text\": \"Did it arrive?\"}, {\"from\": \"me\", \"text\": \"Yes, today!\"}]}` (a text chat on a phone, 1 to 6 messages), `screen:receipt {\"title\": \"Corner Cafe\", \"lines\": [{\"item\": \"Coffee\", \"amount\": \"3.20\"}], \"total\": \"3.20 EUR\", \"note\": \"Thank you\"}` (a receipt or bill, 1 to 8 lines), `screen:signup {\"title\": \"Create account\", \"fields\": [{\"label\": \"Username\", \"value\": \"anna_92\"}, {\"label\": \"Password\", \"value\": \"••••••••\"}], \"button\": \"Sign up\"}` (a sign-up form on a phone; 1 to 4 fields, each a label and an example value), or plain words for a shop page filled from the object library (`screen:online shoe shop`); size the object to the screen: about 600 x 600 for an ad, 900 x 520 for a browser page, 380 x 620 for a phone; a file the owner gave is `resource:<file name>` exactly as the request lists it, and when it is a screen recording (`resource:<name>.mp4`) the object plays it inside its box, without sound, from the recording's start (or from `clip_start`) for the scene's time, and keeps its last picture when the recording ends before the scene does: place and size it exactly like a screenshot of the same step (the box keeps the recording's own shape, so give it that shape), and give it `faces: \"none\"`"},"width":{"type":"number","minimum":40,"maximum":1600,"description":"how wide the picture is, in pixels: at most 1600 in a wide frame (1920 x 1080); in a tall frame (1080 x 1920) at most the frame's own width, 1080"},"height":{"type":"number","minimum":40,"maximum":900,"description":"how high the picture is, in pixels: at most 900 in a wide frame (1920 x 1080); in a tall frame (1080 x 1920) at most the frame's own height, 1920, so a photo of a person can fill most of it"},"x":{"type":"number"},"y":{"type":"number"},"label":{"type":"string","maxLength":20,"description":"the thing's name, shown just under what its picture shows; it travels with the thing, and fades while the thing is inside a bigger thing that shows (a drop gone into the sea, a cloud or the soil)"},"visible":{"type":"boolean"},"faces":{"enum":["right","left","none"],"description":"the way the picture's front points, right when left out (every library picture faces right): a move or hop the other way mirrors the picture; `left` for a picture drawn facing left, `none` for one that must never be mirrored (a sign, a word, a logo)"},"clip_start":{"type":"number","minimum":0,"maximum":3600,"description":"only for a `resource:<name>.mp4` screen recording: the second of the recording where the scene shows it from, 0 when left out; use it when the recording is longer than the scene and the scene's words talk about a later part (the recording's length is in the owner's request); a recording that ends before the scene does keeps its last picture"},"props":{"type":"array","maxItems":4,"description":"comic props the object wears (a crown, laser eyes, a bodybuilder's body); not used: the videos carry no jokes","items":{"required":["src","on"],"properties":{"src":{"type":"string","description":"`prop:<name>` of a file in `assets/props/` (not used: the videos carry no jokes)"},"on":{"enum":["head","above","eyes","nose","body","behind","beside","under"]},"animation":{"type":"integer","minimum":1,"description":"the animation it pops on in; from the start when left out"},"scale":{"type":"number","minimum":0.3,"maximum":3}}}}}}},"moves":{"type":"array","maxItems":40,"items":{"required":["object","animation"],"properties":{"object":{"type":["string","array"],"items":{"type":"string"}},"animation":{"type":"integer","minimum":1},"kind":{"enum":["move","hop","say","think","appear","vanish","bob","shake","pulse","spin","label"],"description":"label: the object's label changes to `text` at the move's start, the old one fading out (a price that rises from 50 to 80, a count that falls), so a change of amount is shown by its number; appear: shows the object in its place at once, the usual way a person comes in (hidden with `visible: false`, then `appear`); move (default): to `to` at an even pace, for a person only when the story has them go; hop: 70 px jumps, only for a thing that really jumps (a frog, a ball), never a person or a carried thing, so keep the 70 px over its path free of names; say: a speech bubble with `text` above the object for the move's length; think: a cloud with small circles down to the head, holding `text`, `src` (`object:light bulb` for an idea) or both; keep the room above a speaker or thinker free of names and labels"},"text":{"type":"string","maxLength":28,"description":"the words of a `say` bubble or `think` cloud, in the video's language: a short reaction, never a sentence the narration already says"},"src":{"type":"string","description":"the picture in a `think` cloud, named like an object's `src` (`object:`, `photo:` or `make:`)"},"trail":{"type":"boolean","description":"a move or a hop leaves a dotted line behind it, drawn as the object goes, so the path stays readable; it fades out when the move's animation ends"},"to":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"number","minimum":40,"maximum":1880},{"type":"number","minimum":40,"maximum":1880}],"description":"where the move ends, inside the frame the scene's brief names: x and y from 40 to the frame's width and height less 40 (1880 and 1040 in a wide frame; only `from` may lie outside)"},"from":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"number"},{"type":"number"}]},"via":{"type":"array","maxItems":4,"items":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"number"},{"type":"number"}]}},"scale":{"type":"number","minimum":0.2,"maximum":3},"rotate":{"type":"number"},"start":{"type":"number","minimum":0,"maximum":1,"description":"when the move begins, as a share of its animation (0 to 1, never seconds): 0.4 begins 40% of the way through the animation; 0 when left out"},"length":{"type":"number","minimum":0.05,"maximum":1,"description":"how long the move takes, as a share of its animation (0.05 to 1, never seconds): 0.5 takes half the animation; nine tenths of what is left of the animation after `start` when left out"},"ease":{"enum":["smooth","linear","bounce","spring"],"description":"the move's pace, from what the thing is: smooth (the default: a gentle start and stop, for a carried or sent thing), linear (a steady speed, for a vehicle, a signal or a person walking), bounce (lands and rebounds, only for a hard elastic landing such as a ball), spring (overshoots and settles, for a thing that snaps into place)"},"stagger":{"type":"number","minimum":0,"maximum":2}}}}}}
```

Ids:
- object: objects[].id

Actions:
- `show` (targets: object ids, or none for every object): the named objects appear in place at the animation (objects with visible false start hidden) Event settings, optional: `seconds` (how long an object takes, 0.4 s without it), `step` (gap between the objects, 0.15 s without it).
- `highlight` (targets: object ids): the named objects glow in the look's accent colour, often a hard red like a laser: only for a part the narration calls strong, powerful or dangerous, at most once in a scene, never to mark what moved or what an animation names; the ones lit before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"motion","header":"Motion","web_data":{"look":"paper","sceneries":[{"src":"scenery:small coffee shop counter","animation":1},{"src":"scenery:city park bench","animation":3,"zoom":"out"}],"objects":[{"id":"barista","src":"photo:barista","width":300,"height":450,"x":500,"y":700,"visible":false},{"id":"cup","src":"object:hot beverage","width":160,"height":160,"x":700,"y":640,"visible":false},{"id":"guest","src":"photo:man waiting","width":300,"height":450,"x":1450,"y":700}],"moves":[{"object":"barista","animation":1,"kind":"appear"},{"object":"cup","animation":2,"kind":"appear"},{"object":"cup","animation":2,"start":0.4,"to":[1300,640],"via":[[950,420]],"trail":true},{"object":"guest","animation":2,"start":0.8,"kind":"say","text":"Thanks!"},{"object":"guest","animation":3,"kind":"pulse"},{"object":"barista","animation":3,"kind":"think","src":"object:light bulb","text":"An idea!"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["barista"]}]},{"animation":2,"events":[{"action":"show","targets":["cup"]}]},{"animation":3,"events":[{"action":"show","targets":["guest"]}]}]}
```

## `mushroom_stone`

Use for: a moment that tells of somebody who grew strong unseen while something heavy lay on them, in the mushroom look. In an old paved yard a stone lies flat; its edge stirs and something pale shows under it; a mushroom lifts the stone and opens in the sun; then a ring of mushrooms of every age stands in a wide meadow, the old stone in the grass between them. For quiet work that nobody asked for and that broke through. Tall video only. It is a drawn yard: never say that it is a real place of the person.

`web_data` shape:

```json
{"required":["start"],"properties":{"start":{"type":"string","enum":["closed","stirred"],"description":"`closed`: the stone lies flat and nothing shows; `stirred`: its edge is already a little up, for the second scene of a video whose first one ended there"}}}
```

Ids:

Actions:
- `look` (targets: none): nothing new comes: the camera goes on slowly towards the stone. For the scene's first words when nothing happens yet
- `stir` (targets: none): the front edge of the stone comes up a little and the pale top of a mushroom shows under it, in 2.6 seconds. Put it on the word that says something began unseen
- `rise` (targets: none): the mushroom grows and lifts the stone with its cap, in 3.4 seconds. Put it on the word that says what the person did against the weight
- `open` (targets: none): the cap opens, the stone stands up behind it, a small mushroom comes beside it and the sun is out, in 3 seconds. Put it on the word that says it worked
- `meadow` (targets: none): the yard gives way to a wide meadow with mushrooms of every age round the old stone, in 2.2 seconds. Put it after `open`, on the word that says what grew from it

```json
{"template":"mushroom_stone","header":"Mushroom stone","web_data":{"start":"stirred"},"animations":[{"animation":1,"events":[{"action":"rise","targets":[]}]},{"animation":2,"events":[{"action":"open","targets":[]}]},{"animation":3,"events":[{"action":"meadow","targets":[]}]}]}
```

## `musicbox_quote`

Use for: the opening of a video that starts on a person's own words, in the music box look: a polished music box stands open, the person's portrait shines in its lid, the brass works turn under it, and on the strip of music paper that hangs out of the box each word is punched in the moment the voice says it. For a person who was looked at for their beauty or their fame and had a clever mind nobody asked about. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For a person whose story has nothing to do with what is hidden inside use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the lid shows an almost square part of it with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the paper that brings the words back at the end of the video: every word stands on it, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): each of the person's words is punched into the paper as it is spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"musicbox_quote","header":"Musicbox quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `musicbox_rolls`

Use for: how two things far apart do the same at the same moment, in the music box look: two wooden frames stand side by side, each with the same punched paper roll; where a hole passes the brass bar the lamp above its track lights up, the same one in both frames, and a red clip can shut one track while the others play on. For a signal that jumps between channels, a secret code both sides know, player pianos, or two people in step. Tall video only. Needs no picture.

`web_data` shape:

```json
{"properties":{"left":{"type":"string","minLength":1,"maxLength":14,"description":"one or two words on a brass plate over the left frame, shown by a `left` event at the word that names it"},"right":{"type":"string","minLength":1,"maxLength":14,"description":"one or two words on a brass plate over the right frame, shown by a `right` event at the word that names it"}}}
```

Ids:

Actions:
- `start` (targets: none): both rolls start together, and with each hole the same lamp lights up on both sides, to the scene's end. Put it on the first word about the rolls or their start
- `left` (targets: none): the brass plate with the text of `left` comes in over the left frame and stays. Put it on the word that says the name
- `right` (targets: none): the brass plate with the text of `right` comes in over the right frame and stays. Put it on the word that says the name
- `block` (targets: none): an iron clip with a red band shuts the middle track on both sides: its lamp stays dark, and the others play on. Put it on the word that blocks the channel, at least a second after `start`

```json
{"template":"musicbox_rolls","header":"Musicbox rolls","web_data":{"left":"Ship","right":"Torpedo"},"animations":[{"animation":1,"events":[{"action":"start","targets":[]}]},{"animation":2,"events":[{"action":"left","targets":[],"at":0.3},{"action":"right","targets":[],"at":0.6}]},{"animation":3,"events":[{"action":"block","targets":[]}]}]}
```

## `musicbox_works`

Use for: a moment in which somebody looks inside a thing to know how it works, in the music box look: a polished box with a star in its lid stands shut on a table; the lid opens on the turning works, six parts are taken out and laid on the table, and they go back until the works turn again. For a child who takes things apart, a watchmaker, an inventor, an engineer, or a secret mechanism. Tall video only. Needs no picture. It is a drawn box: never say that it is the person's own one. For things of a story with photos of their own use a photo tool.

`web_data` shape:

```json
{"properties":{"open":{"type":"boolean","description":"true when the lid stands open and the works turn as the scene begins; without it the box is shut, and an `open` event lifts its lid"}}}
```

Ids:

Actions:
- `open` (targets: none): the lid goes up in about a second and the works turn. Put it on the word that names the box or its inside
- `apart` (targets: none): six parts leave the box one after the other in about two seconds and lie on the table: the fan, the comb, two wheels, the spring and the cylinder. Put it on the word that takes the thing apart, at least a second after `open`
- `together` (targets: none): the parts go back into the box in about two seconds, and the works turn again. Put it on the word that puts the thing together, at least 2.2 seconds after `apart`
- `close` (targets: none): the lid goes down over the works in about a second, once they are all in the box

```json
{"template":"musicbox_works","header":"Musicbox works","web_data":{},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"apart","targets":[]}]},{"animation":3,"events":[{"action":"together","targets":[],"at":0.3}]}]}
```

## `number_line`

Use for: a number line for a maths lesson: a line with ticks and numbers over a range (whole numbers, negative numbers, decimals, fractions) on which the teacher marks points, jumps from number to number with an arc and its size (adding and taking away, +4 then -3), shades an interval, the solution of an inequality, with open or closed ends (x > 2, -1 <= x < 4), splits a unit into equal parts and takes some of them (3 of 4 parts is 3/4), compares two numbers (which is bigger, -3 < 2) and zooms in between two numbers to show the decimals between them (2 and 3, then 2.4 and 2.5). Choose it for arithmetic with signs, ordering numbers, inequalities and their solution sets, fractions and decimals as places on a line, and the idea that there is always another number between two numbers. In a tall frame the line stands upright and fills the frame. Choose `chalkboard` instead for a written sum or equation, `unit_chart` for counts of things, `function_plot` for a graph of a formula, and `bits` for a binary number. Settings suit the lesson: `denominator` for a fractions lesson, `step` 0.1 for decimals, `label_every` 2 or `show_numbers` false when the voice names the numbers, a larger `text_size` and `dot_size` for a phone.

`web_data` shape:

```json
{"required":["range"],"properties":{"range":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"number"},{"type":"number"}],"description":"the numbers at the first and the last tick, `[-5, 5]`; the first is smaller than the second"},"step":{"type":"number","exclusiveMinimum":0,"description":"1, 0.5, 0.1 ...; from the range when left out (about 10 ticks); gives 1 to 60 ticks"},"denominator":{"type":"integer","minimum":2,"maximum":12,"description":"ticks every 1/denominator and numbers written as fractions (`4` gives 1/4, 2/4, 3/4, 1 ...); instead of `step`"},"decimals":{"type":"integer","minimum":0,"maximum":4,"description":"how many decimals every number of the line has; from the step when left out"},"label_every":{"type":"integer","minimum":1,"description":"only every n-th tick gets its number, counted from 0; from how much room the line has when left out (a crowded line skips some)"},"caption":{"type":"string","maxLength":48,"description":"a line of words under the drawing, shown by the caption action; **words** in it are written large in the highlight colour"},"direction":{"enum":["auto","horizontal","upright"],"description":"`auto` draws the line across a wide frame and upright in a tall frame (so it fills the tall frame); `horizontal` and `upright` force one"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word on the line (numbers, names of points, sizes of jumps, notes, caption); `large` for a lesson watched on a phone, `small` for a line with many numbers"},"look":{"description":"how the line is drawn; leave it out unless the lesson needs it: a thicker `line_width` and a bigger `dot_size` for a phone, `show_numbers` false when the voice names the numbers, `show_arrows` false for a line that is a segment, a higher `arc_height` when many jumps share a line, a stronger `shade_strength` for an interval to read from far away","properties":{"line_width":{"type":"number","minimum":3,"maximum":16},"dot_size":{"type":"number","minimum":8,"maximum":30},"arc_height":{"type":"number","minimum":0.4,"maximum":2},"shade_strength":{"type":"number","minimum":0,"maximum":0.6},"show_numbers":{"type":"boolean"},"show_arrows":{"type":"boolean"},"line_colour":{"type":"string","pattern":"<line_colour>"},"number_colour":{"type":"string","pattern":"<line_colour>"}}},"points":{"type":"array","maxItems":12,"items":{"required":["id","at"],"properties":{"id":{"type":"string"},"at":{"type":"number"},"label":{"type":"string","maxLength":12,"description":"`a`, `x`; written `a = -3` when its number is not written on the line; the number itself when left out and the line does not write it; the name stands above the point, or beside it where a jump's arc leaves or lands"},"style":{"type":"string","pattern":"<line_colour>"},"open":{"type":"boolean"},"on":{"type":"string"}}}},"jumps":{"type":"array","maxItems":8,"items":{"required":["id"],"anyOf":[{"required":["by"]},{"required":["to"]}],"properties":{"id":{"type":"string"},"from":{"type":"number","description":"where the jump before it ended when left out; the first jump of a line needs it"},"by":{"type":"number","description":"positive jumps to the right, negative to the left; give `by` or `to`"},"to":{"type":"number"},"label":{"type":"string","maxLength":12},"style":"<style>","on":{"type":"string"}}}},"intervals":{"type":"array","maxItems":6,"description":"each interval needs a `from`, a `to` or both","items":{"required":["id"],"properties":{"id":{"type":"string"},"from":{"type":["number","null"],"description":"null for an interval that runs on to the left (x < 4)"},"to":{"type":["number","null"],"description":"null for an interval that runs on to the right (x > 2)"},"closed":{"type":"array","items":{"type":"boolean"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"boolean"},{"type":"boolean"}],"description":"`[true, false]` for -1 <= x < 4: a closed end is a dot, an open end a ring; both open when left out"},"variable":{"type":"string","maxLength":3},"label":{"type":"string","maxLength":20,"description":"the inequality written from its ends (`-1 <= x < 4`) when left out"},"style":"<style>","on":{"type":"string"}}}},"splits":{"type":"array","maxItems":3,"items":{"required":["id","from","to","parts"],"properties":{"id":{"type":"string"},"from":{"type":"number"},"to":{"type":"number"},"parts":{"type":"integer","minimum":2,"maximum":12},"style":"<style>","on":{"type":"string"}}}},"zooms":{"type":"array","maxItems":3,"items":{"required":["id","from","to"],"properties":{"id":{"type":"string","description":"also the name of the new line: a point, jump, interval or split with `on` set to it is drawn there"},"from":{"type":"number"},"to":{"type":"number"},"step":{"type":"number"},"denominator":{"type":"integer","minimum":2,"maximum":12},"of":{"type":"string","description":"the zoom before it, or the main line when it is the first"}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<style>`: `{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"}`
- `<line_colour>`: `"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- point: points[].id
- jump: jumps[].id
- interval: intervals[].id
- split: splits[].id
- zoom: zooms[].id
- line: zooms[].id

Actions:
- `show` (targets: none, or line ids): the line grows from its middle with an arrow at both ends, its ticks and numbers follow; the main line when no target is given; always the first action of a scene
- `mark` (targets: point ids): each point drops onto its number, its name beside it, and the number written under the line lights up in the point's colour; do not mark a point at a jump's landing number just to light it, the jump lights it
- `jump` (targets: jump ids): an arc is drawn from the start number to the landing number with an arrow head and its size (+3, -2) on top; the landing number lights up. Jumps in a row start where the one before ended; an arc inside another stands lower, and two that only partly overlap cross at a clear angle
- `shade` (targets: interval ids): the interval is shaded from its left end to its right end, a closed end gets a dot, an open end a ring, an end that runs on gets an arrow head; its inequality is written under the line
- `split` (targets: one split id): the unit between its two numbers is drawn as a bar above the line and divided into equal parts; each division gets a tick on the line and its fraction under it
- `take` (targets: [split id, parts]): the first parts of the bar are filled one after another, the fraction they make (3 over 4) is written over them and the line's point for it lights up
- `compare` (targets: two point ids): both points are marked (when they are not yet), a ring is drawn round the bigger one, an arrow runs along the line under the numbers from the smaller to the bigger, and the comparison (-3 < 2) is written on it
- `zoom` (targets: one zoom id): the part between the zoom's two numbers is lit on the line above, its other numbers dim, two dotted lines open from it to a new line under it that shows only that part, with its own ticks and numbers; zooms can follow one another, up to three
- `clear` (targets: none, or ids of what was drawn): what the ids drew fades out and lit numbers go back to normal; with no target everything drawn since the line was shown goes, the lines and their numbers stay
- `caption` (targets: none): the caption appears under the drawing

```json
{"template":"number_line","header":"Number line","web_data":{"range":[-5,5],"caption":"Every number in the **shaded part**","points":[{"id":"a","at":-3,"label":"a"},{"id":"b","at":2,"label":"b","style":"success"}],"jumps":[{"id":"up5","from":-3,"by":5}],"intervals":[{"id":"between","from":-1,"to":4,"closed":[true,false]}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"mark","targets":["a","b"]}]},{"animation":3,"events":[{"action":"jump","targets":["up5"]}]},{"animation":4,"events":[{"action":"clear"},{"action":"compare","targets":["a","b"]}]},{"animation":5,"events":[{"action":"clear"},{"action":"shade","targets":["between"]},{"action":"caption","at":0.7}]}]}
```

## `pc_build`

Use for: where a local model lives inside one PC, drawn as the real parts filling the frame: the model's file as a cartridge on the left, each graphics card with spinning fans and a memory gauge, the main memory as one bar; a part (the model, its context, its working memory) flies out of the cartridge as glowing blocks and fills each card and the main memory at its measured gigabytes, and a `setup` moves every bar to another measured setup (a larger context, more experts in main memory) so the viewer sees what the setting changed. Take every number from a measurement of that machine, one decimal.

`web_data` shape:

```json
{"required":["model","blocks"],"properties":{"model":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":32},"note":{"type":"string","maxLength":28}}},"blocks":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","title","kind","gb"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":24},"kind":{"enum":["card","ram"]},"gb":{"type":"number","minimum":1,"maximum":2000},"sticks":{"type":"integer","minimum":1,"maximum":4},"stick_gb":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"number","minimum":1,"maximum":512}}}}},"parts":{"type":"array","maxItems":8,"items":{"required":["id","title","kind","place"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":24},"kind":{"enum":["model","context","other","used"]},"place":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["block","gb"],"properties":{"block":{"type":"string"},"gb":{"type":"number","minimum":0.1,"maximum":2000}}}}}}},"setups":{"type":"array","maxItems":4,"items":{"required":["id","parts"],"properties":{"id":{"type":"string"},"parts":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["part","block","gb"],"properties":{"part":{"type":"string"},"block":{"type":"string"},"gb":{"type":"number","minimum":0.1,"maximum":2000}}}}}}}}}
```

Ids:
- model: model.id
- block: blocks[].id
- part: parts[].id
- setup: setups[].id

Actions:
- `show` (targets: block ids and the model's id, none for all): the board appears, then the named parts' bodies come in one after another: the cartridge drops in and its name comes in with the voice; a block slides in with its fans turning, its name and size waiting for `label` Event settings, optional: `seconds` (how long a part takes, 0.6 s without it), `step` (gap between the parts, 0.35 s without it).
- `label` (targets: a block id): the block's name, its size, or both come in Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `fill` (targets: part ids): glowing blocks fly from the cartridge to every block the part sits on, and its share grows there with its size inside and in the block's key; with several parts they fill one after the other Event settings, optional: `seconds` (how long a part takes, 2.5 s without it).
- `highlight` (targets: block ids or the model's id): rings the named parts and veils the rest in the board's colour, still readable; the ones ringed before go back; every veil lifts for the scene's last 3 seconds Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `mark` (targets: a block id or the model's id): a tag with the given `text` pops up and stays to the scene's end: a block's tags line up in its top line, the model's stack under the cartridge Event settings, optional: `seconds` (how long it takes, 0.45 s without it).
- `setup` (targets: one setup id): every bar slides and resizes to the setup's gigabytes at once, its size in words changing halfway; a part too short to hold its name keeps only its size, or hides it Event settings, optional: `seconds` (how long the move takes, 1.6 s without it).

```json
{"template":"pc_build","header":"Pc build","web_data":{"model":{"title":"Qwen4-35B-A3B UD-Q4_K_XL","note":"30.1 GB","id":"qwen"},"blocks":[{"id":"gpu1","title":"RTX 5060 Ti","kind":"card","gb":16},{"id":"ram","title":"Main memory","kind":"ram","gb":48}],"parts":[{"id":"model","title":"Model","kind":"model","place":[{"block":"gpu1","gb":11.0},{"block":"ram","gb":19.1}]}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"label","targets":["gpu1"]}]},{"animation":3,"events":[{"action":"fill","targets":["model"]}]},{"animation":4,"events":[{"action":"mark","targets":["ram"],"text":"Experts in main memory"}]}]}
```

## `physics`

Use for: real motion: balls and boxes that fall, roll down ramps, collide and swing, worked out by a physics engine. Positions are pixels on a 1920 x 1080 world whose floor is at y 960; in a tall video the world is one tall panel, sky above and the ground at the bottom, as wide as the bodies, ramps and pendulums need at their start, with walls at its two sides: keep them close together, so they are large, and let them start high above the floor, so they use the sky.

`web_data` shape:

```json
{"required":["bodies"],"properties":{"gravity":{"type":"number","minimum":0,"maximum":3,"description":"1 is Earth's gravity; 0.17 the Moon's, 0.38 Mars's, 0 floating in space; a lesson on another world sets it"},"air_drag":{"type":"number","minimum":0,"maximum":0.2,"description":"how much the air slows every body: 0 in a vacuum (a feather falls like a hammer), 0.05 or more for a light body in air"},"walls":{"type":"boolean","description":"false takes away the two side walls, so bodies roll or fly out of the picture"},"floor":{"type":"boolean","description":"false takes the floor away (and its line), so a body falls out of the picture: a free fall, a dropped object leaving the scene"},"speed":{"type":"number","minimum":0.1,"maximum":3,"description":"1 is real time; below 1 the whole motion runs in slow motion (0.3 for a collision), above 1 faster"},"label_size":{"type":"number","minimum":14,"maximum":60,"description":"the size of the words on the bodies in pixels; larger for a phone or a long word"},"show_strings":{"type":"boolean","description":"false hides the strings of the pendulums, leaving a bare ball that swings"},"text_size":{"enum":["small","normal","large"],"description":"multiplies the size of the words on the bodies: `large` for a lesson watched on a phone"},"bodies":{"type":"array","minItems":1,"maxItems":12,"items":{"required":["id","shape","x","y","size"],"properties":{"id":{"type":"string"},"shape":{"enum":["ball","box"]},"x":{"type":"number","minimum":100,"maximum":1820},"y":{"type":"number","minimum":140,"maximum":950},"size":{"type":"number","minimum":30,"maximum":220},"label":{"type":"string","maxLength":8},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"mass":{"type":"number","exclusiveMinimum":0},"bounce":{"type":"number","minimum":0,"maximum":1},"friction":{"type":"number","minimum":0,"maximum":1,"description":"friction of this body: 0 slides like ice, 0.05 ordinary, 0.5 or more grips like rubber; set it for a lesson on friction"},"fill":{"enum":["pale","solid","outline"]},"outline":{"type":"number","minimum":1,"maximum":14},"trail":{"type":"boolean","description":"true draws a faint dotted path of where the body has been; for a projectile, a roll down a ramp or a swing"},"held":{"type":"boolean"}}}},"ramps":{"type":"array","maxItems":4,"items":{"required":["x","y","length","angle"],"properties":{"x":{"type":"number","minimum":100,"maximum":1820},"y":{"type":"number","minimum":140,"maximum":950},"length":{"type":"number","minimum":100,"maximum":1600},"angle":{"type":"number","minimum":-60,"maximum":60},"friction":{"type":"number","minimum":0,"maximum":1,"description":"friction of the ramp: 0 slides like ice, 0.5 or more makes a ball grip and a box stop"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"thickness":{"type":"number","minimum":4,"maximum":40}}}},"pendulums":{"type":"array","maxItems":4,"items":{"required":["id","pivot","body"],"properties":{"id":{"type":"string"},"pivot":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number","minimum":0,"maximum":1920},{"type":"number","minimum":0,"maximum":1080}]},"body":{"type":"string"}}}},"tall_view":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number","minimum":0,"maximum":1920},{"type":"number","minimum":0,"maximum":1920}],"description":"the left and right side of the part of the world a tall video shows, in the world's pixels; leave it out: the page fits it to the bodies, ramps and pendulums"}}}
```

Ids:
- body: bodies[].id

Actions:
- `release` (targets: body ids): held bodies start to fall
- `push` (targets: [body id, vx, vy]): the body gets that speed, in pixels per frame; a held body is let go
- `highlight` (targets: body ids): their outline turns the accent colour Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"physics","header":"Physics","web_data":{"ramps":[{"x":650,"y":600,"length":600,"angle":40}],"bodies":[{"id":"ball","shape":"ball","x":470,"y":250,"size":110,"label":"1 kg","held":true},{"id":"box","shape":"box","x":980,"y":900,"size":110,"mass":20},{"id":"bob","shape":"ball","x":1230,"y":140,"size":80,"style":"secondary"}],"pendulums":[{"id":"swing","pivot":[1000,140],"body":"bob"}]},"animations":[{"animation":1,"events":[{"action":"highlight","targets":["ball"]}]},{"animation":2,"events":[{"action":"release","targets":["ball"]}]}]}
```

## `pie`

Use for: how a whole splits into shares, as a pie chart or a donut chart with a figure in its centre; the hole, the first slice's angle, the gaps, the order and what each label says (percent, number, name) can be set.

`web_data` shape:

```json
{"required":["slices"],"properties":{"donut":{"type":"boolean"},"hole_size":{"type":"number","minimum":20,"maximum":85,"description":"a donut's hole as a percent of the pie's radius (55 by default); a larger hole makes a thin ring and leaves room for a long figure in the centre"},"centre":{"required":["value"],"properties":{"value":{"type":"string","maxLength":10},"caption":{"type":"string","maxLength":20}}},"unit":{"type":"string","maxLength":6,"description":"the unit written after a slice's size when a label shows the number (`label_shows` number_and_name, number or all): a word of letters (people, EUR) stands after a space, a symbol (%) hugs the number"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the pie (the labels, the figure in the centre); `large` for a lesson watched on a phone, `small` for long slice names"},"look":{"description":"how the slices are drawn; leave it out unless the lesson needs it: `start_angle` 270 to start the biggest slice at 9 o'clock, `order` biggest_first for unsorted data, a larger `slice_gap` for clear gaps, a larger `pull_distance` for a highlight that must be seen from far","properties":{"start_angle":{"type":"number","minimum":0,"maximum":359},"slice_gap":{"type":"number","minimum":0,"maximum":20},"pull_distance":{"type":"number","minimum":10,"maximum":100},"order":{"enum":["as_written","biggest_first"]}}},"labels":{"description":"what each label says and where it stands; leave it out unless the lesson needs it: `label_shows` number_and_name when the sizes are people, euros or hours and not shares, name when the voice speaks the numbers, `label_place` inside for a big pie with few slices; `label_place` has no effect in a tall picture, whose labels are a list under the pie","properties":{"label_shows":{"enum":["percent_and_name","number_and_name","name","percent","number","all"]},"percent_decimals":{"type":"integer","minimum":0,"maximum":2},"label_place":{"enum":["outside","inside"]},"show_leader_lines":{"type":"boolean"}}},"slices":{"type":"array","minItems":2,"maxItems":6,"items":{"required":["id","label","value"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":24},"value":{"type":"number","exclusiveMinimum":0},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"pulled_out":{"type":"boolean","description":"true when the slice stands pulled out from the centre from the first frame (the first `highlight` sends it back, like any slice pulled out before); left out, the slice sits in the pie until a `highlight` pulls it out"}}}}}}
```

Ids:
- slice: slices[].id

Actions:
- `show` (targets: slice ids, or none for all): each share sweeps in, its percentage and name after it
- `highlight` (targets: slice ids): pulls the named shares out from the centre; the ones pulled before go back

```json
{"template":"pie","header":"Pie","web_data":{"donut":true,"centre":{"value":"48,000","caption":"visits a month"},"slices":[{"id":"search","label":"Search","value":52},{"id":"social","label":"Social","value":21},{"id":"direct","label":"Direct","value":27}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"highlight","targets":["search"]}]}]}
```

## `pixel_fx`

Use for: retro pixel-art effects drawn from code on a small 8-bit canvas, for arcade, game and cyberpunk videos or any scene that wants a game-like beat: `countdown` (3, 2, 1, GO! for a start, a race or a deadline), `level_up` (LEVEL UP! with a pillar of light, for a milestone reached), `combo` (an x5 COMBO counter that rockets in, for things that stack up), `achievement` (a toast with a gold medal, for a goal met), `coin_collect` (coins flying into a counter, for a reward or a cost), `confetti` (party poppers, for a celebration) and the two screen transitions `crt_off` (the picture squeezes into a line and a dot and switches on again, like an old TV) and `glitch_wipe` (torn black bands with magenta and cyan ghosts, for a cyberpunk cut). Every effect is a named entry of `effects`, and an event plays it by id. The scene is drawn on a starry night sky (`backdrop` `grid` draws a neon floor in perspective, `none` keeps the look's own background), and `crt: true` lays scanlines, a vignette and a slight glow over the whole page. `ramp` picks the colours of one effect, or of the whole scene: neon, cyber, matrix, night, gold, fire, ice or candy. The effects add emphasis to a point the narration makes: they explain nothing, so put the content in another tool and use this one for the beat around it. The words are 3 x 5 and 5 x 7 pixel capitals: letters, digits and ! ? . , : + - / % only. Wide and tall video.

`web_data` shape:

```json
{"required":["effects"],"properties":{"effects":{"type":"array","minItems":1,"maxItems":12,"items":{"required":["id","effect"],"properties":{"id":{"type":"string"},"effect":{"enum":["countdown","level_up","combo","achievement","coin_collect","confetti","crt_off","glitch_wipe"]},"text":{"type":"string","minLength":1,"maxLength":12,"pattern":"^[A-Za-z0-9 !?.,:+/%'()=#_-]+$"},"detail":{"type":"string","minLength":1,"maxLength":12,"pattern":"^[A-Za-z0-9 !?.,:+/%'()=#_-]+$"},"number":{"type":"integer","minimum":1,"maximum":99},"ramp":{"enum":["neon","cyber","matrix","night","gold","fire","ice","candy"]},"part":{"enum":["both","out","in"]},"hold":{"type":"boolean"},"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}}},"ramp":{"enum":["neon","cyber","matrix","night","gold","fire","ice","candy"]},"backdrop":{"enum":["night","grid","none"]},"crt":{"type":"boolean"},"scale":{"type":"number","minimum":1,"maximum":2.5}}}
```

Ids:
- effect: effects[].id

Actions:
- `play` (targets: effect ids): each named effect starts at this event, one after the other with a small gap; a simulated effect runs its own length (a countdown 3.1 seconds, a level up 3.2, a combo 1.5, a toast 2.4, coins 2.5, confetti 3.4, a screen transition 2 or 1.8, half of that for one part) and may run on into the next animation; a countdown, a level up, a combo and a toast stay on screen in their last state after that until the scene ends (a level up's title stands still while new fireworks keep bursting round it; unless Stay on screen is off), or until a glitch wipe or an old-TV switch-off played later makes the screen dark Event settings, optional: `step` (gap between the effects, 0.3 s without it).

```json
{"template":"pixel_fx","header":"Pixel fx","web_data":{"effects":[{"id":"count","effect":"countdown","ramp":"neon","hold":false},{"id":"level","effect":"level_up","ramp":"gold","text":"LEVEL UP!","x":0.5,"y":0.62},{"id":"medal","effect":"achievement","ramp":"gold","text":"FIRST WIN","detail":"UNLOCKED","x":0.5,"y":0.14},{"id":"party","effect":"confetti","x":0.5,"y":0.7},{"id":"wipe","effect":"glitch_wipe","ramp":"cyber","part":"both"}],"ramp":"neon","backdrop":"night","crt":true},"animations":[{"animation":1,"events":[{"action":"play","targets":["count"]}]},{"animation":2,"events":[{"action":"play","targets":["level","medal"],"step":0.5}]},{"animation":3,"events":[{"action":"play","targets":["wipe"]}]},{"animation":4,"events":[{"action":"play","targets":["party"]}]}]}
```

## `place_dive`

Use for: the moment a video shows where a place is, in one continuous fall from space: the earth, drawn from NASA's photo map, turns to the place and a marker lands on it with the country's name (`country`); the camera falls into the map of the land round it (`map`); then on into real pictures from space you give, from the widest to the closest, each taking over from the one before while both show the same ground at the same size (`zoom`); the place's name comes in as a tag in the top left corner (`name`); and the place's own photo comes up last and drifts slowly (`photo`). The camera never stands still. Each picture from space needs the ground width it shows in km and where the place stands in it, and must be large enough: a picture is never enlarged more than 2 times, so the scene is refused when the next picture shows too little ground for the one before (give one between them, or a sharper one). Fits the "where it is" part of a video about a place (a town, an island, a lake, a building). For a route between places use `map`; for places far apart on the earth use `globe`.

`web_data` shape:

```json
{"required":["name","lat","lon"],"properties":{"name":{"type":"string","minLength":1,"maxLength":28,"description":"written on the tag in the top left corner at the `name` step"},"country":{"type":"string","maxLength":28,"description":"written beside the marker on the earth at the `country` step; left empty, the marker lands with no name"},"lat":{"type":"number","minimum":-85,"maximum":85,"description":"the place's latitude in degrees, north positive: the point every picture zooms toward"},"lon":{"type":"number","minimum":-180,"maximum":180,"description":"the place's longitude in degrees, east positive"},"pictures":{"type":"array","minItems":0,"maxItems":5,"description":"give them whenever they can be found: with none the fall ends on the drawn map (600 km across the frame). Real pictures from above, north up, ordered from the one that shows the most ground to the closest: a satellite picture of the region, then of the place. No picture is enlarged more than 2 times, so each must show at least as many km across as the one before shows in half a frame's width at its full sharpness: the one before's km divided by its width in pixels, times 540 in a tall frame or 960 in a wide one (a 1320 px picture 330 km wide: the next at least 135 km wide in a tall frame)","items":{"required":["id","src","width_km"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: a picture of the request, taken from straight above with north up (a satellite picture, a photo from a space station)"},"width_km":{"type":"number","minimum":0.05,"maximum":6000,"description":"how many kilometres of ground the picture shows from its left edge to its right, as its source gives it"},"x":{"type":"number","minimum":0.01,"maximum":0.99,"description":"where the place stands across the picture, as a share of its width: 0.5 its middle"},"y":{"type":"number","minimum":0.01,"maximum":0.99,"description":"where the place stands down the picture, as a share of its height: 0.5 its middle"}}}},"tag":{"description":"how the year, date and name tag looks and where its top left corner stands in a tall frame; the same in every place tool (footage_mix, spotlight_photo, place_dive, screen_recording)","properties":{"look":{"enum":["plate","line","sign","bare"]},"left":{"type":"integer","minimum":0,"maximum":400},"top":{"type":"integer","minimum":0,"maximum":600}}},"city":{"required":["name","lat","lon"],"description":"a city the viewer knows near the place, shown at the `city` step as a dot with its name, joined to the place by a dashed line; it must be at least about 220 km away in a straight line, or it cannot stand apart from the place's marker on the earth before the earth's picture would blur (a city 97 km away stood 40 px from the marker, and 90 px are needed)","properties":{"name":{"type":"string","minLength":1,"maxLength":28},"lat":{"type":"number","minimum":-85,"maximum":85},"lon":{"type":"number","minimum":-180,"maximum":180}}},"photo":{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: a photo of the place on the ground; it fills the frame, so it must be at least half the frame's size each way"},"x":{"type":"number","minimum":0,"maximum":1,"description":"which part of the photo stays in the frame across, as a share of its width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"which part of the photo stays in the frame down, as a share of its height"}}}}}
```

Ids:
- picture: pictures[].id

Actions:
- `country` (targets: none): the earth, turned away and turning slowly, turns to face the place; the marker lands on it and the country's name slides out under it. Put it on the word that names the country; without it the earth faces the place from the first moment Event settings, optional: `seconds` (how long the turn takes, 2.4 s without it).
- `city` (targets: none): after the `country` step, the camera closes in until the scene's `city` stands beside the place (as close as the earth's photo stays sharp); a dot lands on the city with its name, a dashed line joins it to the place, and the country's name goes. The city goes as the next move starts. A city thousands of kilometres away fits too: the earth then starts smaller. Put it on the word that names the city, in the sentence that says how far it is Event settings, optional: `seconds` (how long the move takes, 1.4 s without it).
- `map` (targets: none): the camera falls from the earth into a map of the land round the place, about three times the ground of the first picture across the frame, the marker pinning the place and the country's name going. Put it on the words that name the region or the nearest city. A place in open sea (an atoll, a small island far from land) has no map round it: there this step moves nothing, so leave it out and let the first `zoom` cross the sea Event settings, optional: `seconds` (how long the fall takes, 2.4 s without it).
- `zoom` (targets: one picture id): the camera zooms on toward the place, and the named picture from space comes up over the map or the picture before it while both show the same ground at the same size; the marker goes as the first picture comes. Give every picture its own zoom, in their order, at the words that name what it shows Event settings, optional: `seconds` (how long the zoom takes, 1.8 s without it).
- `name` (targets: none): the place's name comes in as a tag in the top left corner (a dark plate with an accent bar, the same tag the other place tools draw), and stays to the scene's end. Put it on the word that names the place
- `photo` (targets: none): the place's own photo comes up over the last picture from space and drifts slowly to the scene's end. Put it on the words that tell what the place looks like on the ground
- `rise` (targets: none): the fall played backwards, for a closing scene: the scene opens on the closest picture from space, and from this step on the camera rises out through each wider picture to the whole earth, the marker pinning the place, then holds the earth still for the scene's last 2 seconds. A scene with `rise` has no other step and no photo at the end

```json
{"template":"place_dive","header":"Place dive","web_data":{"name":"Santorini","country":"Greece","lat":36.4,"lon":25.43,"pictures":[{"id":"region","src":"sample:example-space-region.jpg","width_km":150},{"id":"island","src":"sample:example-space-place.jpg","width_km":60}]},"animations":[{"animation":1,"events":[{"action":"country","targets":[]}]},{"animation":2,"events":[{"action":"map","targets":[]},{"action":"zoom","targets":["region"]}]},{"animation":3,"events":[{"action":"zoom","targets":["island"]},{"action":"name","targets":[]}]}]}
```

## `poker_bet`

Use for: a fight of the person against somebody far stronger in the poker table look, where the person puts everything at risk (an actor against a film studio, a singer against a record company): near the viewer the person's photo as a card leaning on chips, with four small stacks beside it; far across the felt the rival's five tall towers, and a brass plate with the rival's name at `rival`. The rival takes a stack (`take`), the person pushes one into the middle (`raise`), then all the others (`allin`), and at last the rival's towers fall one after the other (`win`). Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`). Fits only a fight a source tells, never real gambling.

`web_data` shape:

```json
{"required":["src","rival"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person at the time of the fight, taller than wide (about 5 to 7), at least 500 x 700 pixels, the face large"},"rival":{"type":"string","maxLength":18,"description":"the rival's name for the brass plate before the towers, as the voice says it"}}}
```

Ids:

Actions:
- `rival` (targets: none): the brass plate with the rival's name rises before the towers within 0.6 seconds and stays. Put it on the word that names the rival
- `take` (targets: none): the rival's hand reaches over and draws one of the person's stacks to its own side. Put it on the words that say what the rival took away (the pay, a part)
- `raise` (targets: none): the person's hand pushes one stack into the middle. Put it on the words that say the person answered (a lawsuit, a walk-out)
- `allin` (targets: none): the person's hand pushes the stacks on the left into the middle: nothing is kept back. Put it on the words that say what the person risked
- `win` (targets: none): the rival's hand strikes the first tower, and the five towers fall one after the other in about 1.7 seconds; the chips lie scattered to the scene's end. Put it on the words that say the person won

```json
{"template":"poker_bet","header":"Poker bet","web_data":{"src":"sample:example-young.jpg","rival":"Example Studio"},"animations":[{"animation":1,"events":[{"action":"rival","targets":[]}]},{"animation":2,"events":[{"action":"take","targets":[]}]},{"animation":3,"events":[{"action":"allin","targets":[]}]},{"animation":4,"events":[{"action":"win","targets":[]}]}]}
```

## `poker_farewell`

Use for: the moment the voice tells that the person the video is about died, in the poker table look: their photo stands as a large card on the green felt; at the words of the death (`remember`) the lamp goes down until only a small pool of light is left on the card, and a brass plate with the name and the years (born to died) slides up before it; up to two more photos (the family, the grave) may follow on their own cards at their `show`. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`). Fits only the death of the video's own person, once in a video; in the highway look use `highway_farewell`, in the jewel case look `jewel_farewell`, in a light look `memorial_fade`, in a dark look `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person, taller than wide (about 5 to 7), at least 500 x 700 pixels, the face in its upper two thirds: the plate stands before the lower part"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they come","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, taller than wide (about 5 to 7), at least 500 x 700 pixels"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the lamp goes down over 3.5 seconds, and the brass plate with the name and the years slides up before the card within 0.6 seconds; it stays until the eye goes on. Put it on the words of the death, and leave at least 3 seconds after it
- `show` (targets: one photo id): the hand puts the named photo's card down in the small light, and the eye goes there. Put it on the word that starts what the photo shows, at least 3 seconds after `remember`; the page refuses one that comes sooner

```json
{"template":"poker_farewell","header":"Poker farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":3,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `poker_photo`

Use for: one to three photos as large playing cards on a worn poker table in the poker table look, the opening on the person's face above all: a gloved hand puts the first photo's card down between stacks of clay chips as the scene starts; at each `show` the hand puts down the next card and the eye goes there; at `caption` a brass plate with a name or a place slides up before the card. Tall video only. Needs photos as the request's pictures (`resource:<file>`). In the highway look use `highway_photo`, in the jewel case look `jewel_photo`, in the comic look `comic_photo`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":3,"description":"the photos in the order they are put down; the first one comes as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, taller than wide (about 5 to 7), at least 500 x 700 pixels, the face in its upper two thirds when it has a caption: the plate stands before its lower edge"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the brass plate before the card, as the voice says it; it shows only at its own `caption` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the hand puts the named photo's card down and the eye goes there within about 1.3 seconds. The first photo is there from the scene's start; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows, at least 2.6 seconds after the `show` before
- `caption` (targets: one photo id): a brass plate with the named photo's name or place slides up before the card within 0.6 seconds and stays until the eye goes on. Put it on the word that says the name

```json
{"template":"poker_photo","header":"Poker photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `poker_place`

Use for: the lucky chance of a life in the poker table look: somebody leaves, the person takes the free place, and everything follows from it (a parking space before an agent's door, a part another actor gave up, a seat that came free). Seen from above, two rows of cards lie along a lane on the green felt; the person's card comes along the lane, another player's hand takes one card out of its row, the person's card goes into the gap and turns over: it is their photo. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`). Fits only a story with a free place in it, once in a video.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person at about the age of the story, taller than wide (about 5 to 7), at least 500 x 700 pixels"},"row":{"type":"string","enum":["cars","cards"],"description":"cars: cards with a car of the 1950s seen from above, parked along a street; cards: plain number cards, for a part, a seat or any other place that came free"},"leaver":{"type":"string","enum":["woman","man"],"description":"whose hand takes the card out of the row: the one who left the place in the story"}}}
```

Ids:

Actions:
- `come` (targets: none): the person's card, the Ace of Hearts, comes along the lane between the rows and stops before the place, 2.2 seconds. Put it on the words that bring the person there
- `leave` (targets: none): the other player's hand takes one card out of the row and up the lane, 1.95 seconds; a gap is left. Put it on the words that say who left, at least 2.2 seconds after `come`
- `take` (targets: none): the person's card goes into the gap in 2 seconds while the eye comes closer. Put it on the words that say the person took the place, at least 1.5 seconds after `leave`
- `turn` (targets: none): the hand turns the card over in 0.75 seconds: it is the person's photo, which then fills the frame's width to the scene's end. Put it on the words that say what came of it, at least 2 seconds after `take`

```json
{"template":"poker_place","header":"Poker place","web_data":{"src":"sample:example-young.jpg","row":"cars","leaver":"woman"},"animations":[{"animation":1,"events":[{"action":"come","targets":[]}]},{"animation":2,"events":[{"action":"leave","targets":[]}]},{"animation":3,"events":[{"action":"take","targets":[]}]},{"animation":4,"events":[{"action":"turn","targets":[]}]}]}
```

## `poker_quote`

Use for: the person's own words in the poker table look: their photo stands as a large card on two stacks of clay chips while the voice leads into the quote; at `show` a gloved hand puts a wide card before it, and the words are printed on it line by line. Tall video only. Needs the exact words and one photo of the person who said them as one of the request's pictures (`resource:<file>`), the face in its upper half. For a quotation video's playing cards use `card_quote`; in the highway look `highway_quote`, in the jewel case look `jewel_quote`; for words with no photo, or in another look, `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, taller than wide (about 5 to 7), at least 500 x 700 pixels, the face in its upper half: the words' card covers about its lowest quarter"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the card writes them itself"}}}
```

Ids:

Actions:
- `show` (targets: none): the hand puts the words' card down before the photo, and the words are printed on it line by line over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the lines take to come in, 2.4 s without it).

```json
{"template":"poker_quote","header":"Poker quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to."},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `poker_roles`

Use for: the opening run over a person's best known roles in the poker table look, with no words and only the music: under the lamp of an old saloon a gloved hand deals one court card after the other onto worn green felt, each with an engraving of the thing or the place of one role on both of its ends; the eye goes from card to card and stays over the last one, the best known role, which is the King of Spades. Tall video only. Needs four to seven pictures as the request's pictures (`resource:<file>`), drawn for this video or old photos of the thing, with no person's face. One animation with empty words; in the highway look use `highway_roles`, in the comic look `comic_roles`, in the jewel case look `jewel_roles`, in a light look `role_run`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":4,"maxItems":7,"description":"the cards in the order the hand deals them, the best known role last","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the thing or the place of one role, clear light against dark, about 1000 x 900 pixels or larger; the card shows its middle, a little wider than high, as a copperplate engraving"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the hand deals the cards at an even pace over the run's seconds, and the eye goes along with each; the last card then fills the frame to the scene's end. With five cards and 5 seconds one comes about every 1.1 seconds Event settings, optional: `seconds` (how long the whole deal takes, 5 s without it).

```json
{"template":"poker_roles","header":"Poker roles","web_data":{"frames":[{"id":"reporter","src":"sample:example-photo.jpg"},{"id":"driver","src":"sample:example-young.jpg"},{"id":"prisoner","src":"sample:example-later.jpg"},{"id":"gambler","src":"sample:example-photo.jpg"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `popup_farewell`

Use for: the moment the voice tells that the person the video is about died, in the pop-up book look: the person stands on an evening page between paper trees under the moon; at the words of the death (`remember`) the trees and the hills fold away, and a paper sign with the name, the years (born to died) and the place stands up before them; after that up to two more photos (the funeral, a friend, the grave) may stand up as cards in the person's place at their `show`, while the sign stays. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), whole or cut out, with room under the chin. Fits only the death of the video's own person, once in a video; in the comic look use `comic_farewell`, in the jewel case look `jewel_farewell`, in a light look `memorial_fade`, in a dark look `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person cut out on a clear (see-through) ground as a PNG of at least 420 x 480 pixels, who then stands on the page as a paper figure, or a whole photo of at least 400 x 450 pixels, which stands there as a card"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they come","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a little taller than wide, at least 400 x 450 pixels; what it shows stands in its upper three quarters"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the paper trees fold away, then the hills behind them, until the person stands alone under the moon; then a sign with the name, the years and the place stands up before them and stays to the scene's end. Put it on the words of the death; before it the person stands between the trees. The sign comes in the last third of its seconds, so leave at least 3 seconds of the scene after it Event settings, optional: `seconds` (how long the scenery takes to fold away, 3.2 s without it).
- `show` (targets: one photo id): the paper that stands there folds down and the named photo stands up in its place as a card, while the sign stays. Put it on the word that starts what the photo shows, after the `remember` has ended; the page refuses one that comes sooner

```json
{"template":"popup_farewell","header":"Popup farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"place":"Lisbon","photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":2,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `popup_life`

Use for: the events of a life or of one part of it in time order, one photo to an event, in the pop-up book look: at each `show` a page falls towards the viewer and lies down as the ground, paper scenery stands up on it (a street, a desert town, the sea, a stage), the person stands in it as a cut-out paper figure or as a photo card, and the year stands up on a paper sign; at `caption` a ribbon with a place or a name stands up, and at `whole` the last page falls with every event on it as a small card. Tall video only. Needs two to nine photos as the request's pictures (`resource:<file>`), each with the year the voice says over it, if it says one. In a light look use `year_ruler`, in the comic look `comic_page`, in the jewel case look `jewel_necklace`, in a dark look `film_reel`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":9,"description":"the photos in time order, one to an event; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person of this event cut out on a clear (see-through) ground as a PNG of at least 430 x 520 pixels, who then stands in the scenery as a paper figure, or a whole photo of at least 400 x 490 pixels, a little taller than wide, which stands there as a card"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; left out when the voice says no year there, and the page then has no year"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its ribbon: one the voice says over this photo or leaves out, never the sentence's own words"},"scenery":{"type":"string","enum":["space","west","city","night","sea","sky","country","snow","stage"],"description":"the paper scenery of this event's page: space is a strange planet, west a desert town, city a street by day, night a street by night, sea waves, sky mountains and clouds, country hills and a fence, snow white mountains, stage a theatre with red curtains; left out, each page takes the next one"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): a page falls towards the viewer in about 0.7 seconds, the page before folds away under it, and the named event stands up on it with its scenery; the sign with its year stands up right after. Put it on the word that starts the event. The first event's page is there from the scene's start; a `show` on it brings its year in at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said)
- `caption` (targets: one frame id): a paper ribbon with the named event's place or name stands up at the page's front edge and leaves with its page. Put it on the word that names the place or the person
- `whole` (targets: none): the last page falls, and every event stands up on it as a small card, in rows and in time order, each with its year. Use it once, on the scene's last sentence, which sums the events up or leads on from them; leave at least 3 seconds after it

```json
{"template":"popup_life","header":"Popup life","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon","scenery":"sea"},{"id":"break","src":"sample:example-young.jpg","year":1967,"scenery":"stage"},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome","scenery":"city"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]},{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"whole","targets":[]}]}]}
```

## `popup_photo`

Use for: one to six photos in the pop-up book look, the opening on the person's face above all: a page falls, and on it stands one large photo card before paper sun rays; at each `show` a paper tab beside the card is pulled and the card's slats turn over one after the other until the next photo stands there; a name or a place stands up on a paper ribbon at its `caption`. Made for a turn from one side of a person to the other: the serious face, then the laughing one. Tall video only. Needs photos as the request's pictures (`resource:<file>`), whole photos or people cut out on a clear ground. For a life's events in time order use `popup_life`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order they come; the first stands on the page as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of at least 430 x 500 pixels, a little taller than wide, or a person cut out on a clear (see-through) ground as a PNG, who then stands on dotted paper"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the photo's ribbon, as the voice says it; it shows only at its own `caption` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the paper tab beside the card slides out and the card's ten slats turn over from the top down until the named photo stands there, in about 0.9 seconds. The first photo stands there as the scene starts; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows
- `caption` (targets: one photo id): a paper ribbon with the named photo's name or place stands up before the card's lower edge and stays until the next photo comes. Put it on the word that says the name

```json
{"template":"popup_photo","header":"Popup photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `popup_quote`

Use for: the person's own words in the pop-up book look: the photo stands on its page as one tall card while the voice leads into the quote; at `show` the card draws up, and a strip of paper folds open downward under it, one fold for each line of the words. Tall video only. Needs the exact words and one whole photo of the person who said them as one of the request's pictures (`resource:<file>`), the face in its upper half. In the comic look use `comic_quote`, in the jewel case look `jewel_quote`; for words with no photo, or in another look, `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, at least 430 x 580 pixels, taller than wide, with room round the face: once the strip hangs under it, the card shows a part of it that is wider than high"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the strip writes them itself"}}}
```

Ids:

Actions:
- `show` (targets: none): the photo card draws up into the upper half, and from about half a second on the paper strip folds open under it, one fold for each line of the words, over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the strip takes to fold open, 3 s without it).

```json
{"template":"popup_quote","header":"Popup quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to."},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `popup_roles`

Use for: the opening run over a person's best known roles in the pop-up book look, with no words and only the music: one page after the other falls towards the viewer and lies down as the ground, paper scenery stands up on it, and one paper thing of the role does something in it (it flies, rolls over, loops, drives in); the last page, the best known role, stays to the scene's end. Tall video only. Needs three to eight paper things made for this video as the request's pictures (`resource:<file>`), each on a clear ground, the best known role last. One animation with empty words; in a light look with film stills use `role_run`, in the comic look `comic_roles`, in the jewel case look `jewel_roles`, in a dark look `sketch_strip`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":3,"maxItems":8,"description":"the roles in the order their pages fall, the best known role last","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a PNG of about 900 x 600 pixels with one thing of the role as a flat paper cut-out on a clear (see-through) ground, made for this video; a picture with no clear ground stands on its page as a card instead"},"scenery":{"type":"string","enum":["space","west","city","night","sea","sky","country","snow","stage"],"description":"the paper scenery of the page: space is a strange planet, west a desert town, city a street by day, night a street by night, sea waves, sky mountains and clouds, country hills and a fence, snow white mountains, stage a theatre with red curtains; left out, each page takes the next one"},"act":{"type":"string","enum":["fly","roll","loop","drive","jump","shake"],"description":"what the thing does on its page: fly hovers in the air, roll turns upside down and stays so, loop flies one full circle, drive comes in from the left, jump hops, shake trembles; left out, each page takes the next one"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the pages fall one after the other in their order, each in about 0.7 seconds, its scenery stands up and its thing acts; the first is almost down as the scene starts, and the last one stays while its thing goes on moving. With four pages and 6 seconds one falls every 1.5 seconds Event settings, optional: `seconds` (how long the whole run takes, 6 s without it).

```json
{"template":"popup_roles","header":"Popup roles","web_data":{"frames":[{"id":"first","src":"sample:example-photo.jpg","scenery":"space"},{"id":"second","src":"sample:example-young.jpg","scenery":"sea"},{"id":"third","src":"sample:example-later.jpg","scenery":"night","act":"shake"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `poster_column`

Use for: a part of a life told over photos that fill the frame, in the concert-poster look: the photos are posters round an advertising column in the street, and at each `show` the column turns until the next one stands in front, flat and filling the frame; a place and a year are printed in poster letters under the face at their words and leave again (`place`, `year`). The calmest of the poster tools: fits several people, a family, a wedding, a loss. Tall video only. Needs one to six photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For the same in a dark look use `footage_mix`; the other poster tools change their photos in another way (`poster_fold`, `poster_tear`), so two scenes in a row never look alike.

`web_data` shape:

```json
{"required":["photos"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"tint":{"type":"string","enum":["natural","sun","rose","lagoon","sea","peach","plum"],"description":"the two inks a black and white photo is printed in, another pair for each photo that follows; `natural`, or left out, for a colour photo"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the column turns to the left in a little more than a second until the named photo stands in front. Put it on the word the photo belongs to. The first photo comes by itself at the scene's start; name it in a `show` of the first animation when no word is printed on it there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place or name is printed in cream letters under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year is printed in yellow, under its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"poster_column","header":"Poster column","web_data":{"genre":"pop","photos":[{"id":"cousin","src":"sample:example-photo.jpg","tint":"sun"},{"id":"brother","src":"sample:example-young.jpg","tint":"lagoon","place":"Carl"},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["cousin"]}]},{"animation":2,"events":[{"action":"show","targets":["brother"]},{"action":"place","targets":["brother"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `poster_fold`

Use for: a part of a life told over photos that fill the frame, in the concert-poster look: each photo is printed in two inks or in its own colours and folds open from the top down over the one before, like the poster out of a record's sleeve, its creases flattening away (`show`); a place and a year are printed in poster letters under the face at their words and leave again (`place`, `year`). Tall video only. Needs one to six photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For the same in a dark look use `footage_mix`; the other poster tools change their photos in another way (`poster_tear`, `poster_column`), so two scenes in a row never look alike.

`web_data` shape:

```json
{"required":["photos"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"tint":{"type":"string","enum":["natural","sun","rose","lagoon","sea","peach","plum"],"description":"the two inks a black and white photo is printed in, another pair for each photo that follows; `natural`, or left out, for a colour photo"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the named photo folds open from the top down over the one before it, in a little more than a second. Put it on the word the photo belongs to. The first photo folds open by itself at the scene's start; name it in a `show` of the first animation when no word is printed on it there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place is printed in cream letters under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year is printed in yellow, under its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"poster_fold","header":"Poster fold","web_data":{"genre":"pop","photos":[{"id":"home","src":"sample:example-photo.jpg","tint":"sun","place":"Lisbon","year":1941},{"id":"young","src":"sample:example-young.jpg","tint":"rose"},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"place","targets":["home"]},{"action":"year","targets":["home"]}]},{"animation":2,"events":[{"action":"show","targets":["young"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `poster_print`

Use for: the opening of a singer's or a band's story in the concert-poster look: the portrait fills the tall frame, from the first second printed in one ink; at each `ink` a further colour is pulled down over the paper, and the last pull (`photo`) leaves the photo in its own colours; under the chin the best-known song and then the name are printed in large poster letters (`print`). Tall video only. Needs one tall portrait with the face in its upper half, as the request's picture (`resource:<file>`), and the box of the face, which you read off the portrait. In a dark look use `stage_bar`.

`web_data` shape:

```json
{"required":["src","face","song","name"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall colour portrait of the singer, the face in its upper half; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the singer's face in the portrait, from hairline to chin and ear to ear; the words stand under its lower edge and never cover it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"song":{"type":"string","maxLength":36,"description":"the song the singer is best known for, as the voice names it"},"name":{"type":"string","maxLength":30,"description":"the singer's or the band's name, as the voice says it"}}}
```

Ids:

Actions:
- `ink` (targets: one of the inks yellow, blue and photo): `yellow` and `blue`: that ink is pulled down over the whole frame in a second and a half and stays; `photo`: the last pull leaves the portrait in its own colours. Use them in this order, one at the start of each sentence, `photo` on the sentence that says the name
- `print` (targets: one of the names song and name): `song`: the song is printed under the chin in large letters, one line after the other; `name`: the name is printed under it in yellow. Put each on the word of the voice that says it

```json
{"template":"poster_print","header":"Poster print","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"genre":"pop","song":"The Long Road Home","name":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"ink","targets":["yellow"]},{"action":"print","targets":["song"]}]},{"animation":2,"events":[{"action":"ink","targets":["blue"]}]},{"animation":3,"events":[{"action":"ink","targets":["photo"]},{"action":"print","targets":["name"]}]}]}
```

## `poster_quote`

Use for: a person's own words in the concert-poster look: the photo fills the frame while the narrator leads in to the words; at `open` the camera draws back until the photo stands across the top of a poster and coloured paper comes up under it; at `print` the words are printed there line by line as the voice speaks them, then who said them. Fits a photo of two people best: the camera starts at one and draws back to both. Tall video only. Needs one photo as the request's picture (`resource:<file>`), wide or tall. In a dark look use `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, alone or with the one they speak of; a wide photo of two people works best"},"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"tint":{"type":"string","enum":["natural","sun","rose","lagoon","sea","peach","plum"],"description":"the two inks a black and white photo is printed in; `natural`, or left out, for a colour photo"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle while the photo still fills the frame, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"paper":{"type":"string","enum":["coral","navy","teal","plum"],"description":"the paper the words are printed on; left out: coral"},"words":{"type":"string","maxLength":140,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks"},"who":{"type":"string","maxLength":30,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the camera draws back from the full photo in a little more than a second until it stands whole across the top, and coloured paper comes up under it. Put it on the last words before the quotation
- `print` (targets: one of the names words and who): `words`: the words are printed line by line over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name is printed under them in yellow

```json
{"template":"poster_quote","header":"Poster quote","web_data":{"src":"sample:example-photo.jpg","genre":"pop","paper":"coral","words":"I would do it all again.","who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"print","targets":["words"]}]},{"animation":3,"events":[{"action":"print","targets":["who"]}]}]}
```

## `poster_tear`

Use for: a part of a life told over photos that fill the frame, in the concert-poster look: the photos are posters pasted over each other, and at each `show` the one on top is torn off along a ragged white edge, the next one under it; a place and a year are printed in poster letters under the face at their words and leave again (`place`, `year`). Fits a change, a break or years that follow each other fast. Tall video only. Needs one to six photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For the same in a dark look use `footage_mix`; the other poster tools change their photos in another way (`poster_fold`, `poster_column`), so two scenes in a row never look alike.

`web_data` shape:

```json
{"required":["photos"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"tint":{"type":"string","enum":["natural","sun","rose","lagoon","sea","peach","plum"],"description":"the two inks a black and white photo is printed in, another pair for each photo that follows; `natural`, or left out, for a colour photo"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the photo on top is torn off from the top down in about a second, and the named photo is under it. Put it on the word the photo belongs to. The first photo comes by itself at the scene's start; name it in a `show` of the first animation when no word is printed on it there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place is printed in cream letters under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year is printed in yellow, under its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"poster_tear","header":"Poster tear","web_data":{"genre":"pop","photos":[{"id":"start","src":"sample:example-photo.jpg","tint":"sea"},{"id":"band","src":"sample:example-young.jpg","tint":"peach","year":1961},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["band"]},{"action":"year","targets":["band"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `poster_wall`

Use for: a singer's best-known songs in the concert-poster look: each song is a coloured poster with a photo, rolled down on a light plaster wall at the words that start it (`paste`); its title and year are printed at the title's word (`title`), a last line such as who the record named or a number one at its own word (`foot`); the camera goes from one poster to the next and at the end out to all of them (`whole`). Tall video only. Needs one photo to a song as the request's pictures (`resource:<file>`), two to six posters. In a dark look, or to show gold and platinum records, use `gold_disc_wall`.

`web_data` shape:

```json
{"required":["posters"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the poster letters take its font. The same one in every scene of the video; left out: pop"},"posters":{"type":"array","minItems":2,"maxItems":6,"description":"the songs in the order the voice names them, then posters that hang on the wall from the start (`hangs`)","items":{"required":["id","src","title"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the singer or the band in the time of the song; it is shown as a square"},"title":{"type":"string","maxLength":32,"description":"the song's title, as the voice names it"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the song's own year"},"foot":{"type":"string","maxLength":24,"description":"a few words the voice says about the song: who the record named, a number one, an award"},"paper":{"type":"string","enum":["yellow","teal","coral","peach","blue","cream"],"description":"the poster's paper, another one for each poster; left out: the next one of the list"},"tint":{"type":"string","enum":["natural","sun","rose","lagoon","sea","peach","plum"],"description":"the two inks a black and white photo is printed in; `natural`, or left out, for a colour photo"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the square's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"hangs":{"type":"boolean","description":"true for a poster of a song the video named in an earlier scene: it hangs on the wall from the start, is never pasted, and is seen when the camera draws back"}}}}}}
```

Ids:
- poster: posters[].id

Actions:
- `paste` (targets: one poster id): the camera goes to the named poster's place and the poster is rolled down there in about a second, its title still missing. Put it on the first word of the song's sentence
- `title` (targets: one poster id): the song's title and its year are printed on the named poster. Put it on the word that names the song
- `foot` (targets: one poster id): the named poster's last line is printed at its foot. Put it on the words that say it
- `whole` (targets: none): the camera draws back in about a second until all posters stand in the frame, and holds. Use it once, after the last song's words; leave at least 2 seconds after it

```json
{"template":"poster_wall","header":"Poster wall","web_data":{"genre":"pop","posters":[{"id":"rain","src":"sample:example-young.jpg","tint":"sun","title":"Summer Rain","year":1965,"foot":"Ada Example"},{"id":"home","src":"sample:example-later.jpg","title":"Home","year":1988,"foot":"Number one"},{"id":"road","src":"sample:example-photo.jpg","title":"The Long Road","hangs":true},{"id":"band","src":"sample:example-young.jpg","tint":"sea","title":"The Examples","hangs":true}]},"animations":[{"animation":1,"events":[{"action":"paste","targets":["rain"]},{"action":"title","targets":["rain"]}]},{"animation":2,"events":[{"action":"foot","targets":["rain"]},{"action":"paste","targets":["home"]}]},{"animation":3,"events":[{"action":"title","targets":["home"]},{"action":"foot","targets":["home"]},{"action":"whole","targets":[]}]}]}
```

## `process_path`

Use for: a process: the main path across the screen as big cards, and under any step the side paths that leave it (a rejection, a request sent back, a dispute), each with a word on its arrow and a colour for good, warning or bad. No icons: a video shows none. For explaining a business process to a viewer, where a plain flowchart would look small and grey. Set `arcade` for the 8-bit look (pixel letters, square corners, hard shadows), wide video only.

`web_data` shape:

```json
{"required":["steps"],"properties":{"steps":{"type":"array","minItems":3,"maxItems":6,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":18},"icon":{"type":"string","maxLength":4},"note":{"type":"string","maxLength":30},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the step's own colour (its border and its ground); mark the one step the lesson is about, leave the others out"}}}},"branches":{"type":"array","maxItems":5,"items":{"required":["id","from","title"],"properties":{"id":{"type":"string"},"from":{"type":"string"},"title":{"type":"string","minLength":1,"maxLength":20},"icon":{"type":"string","maxLength":4},"label":{"type":"string","maxLength":14},"kind":{"enum":["good","warning","bad"]}}}},"camera_zoom":{"type":"number","minimum":0,"maximum":2.5,"description":"the camera zooms in on each step as it comes, moves to the next block while staying zoomed, and zooms out at the end to hold the whole picture a moment; 1.5 when left out"},"arcade":{"type":"boolean"}}}
```

Ids:
- step: steps[].id
- branch: branches[].id

Actions:
- `show` (targets: step ids and branch ids): each step comes in after the arrow that leads to it; a branch's arrow grows down from its step, then its card comes in Event settings, optional: `seconds` (how long a part takes, 0.8 s without it), `step` (gap between the parts, 0.8 s without it).
- `highlight` (targets: step ids and branch ids): rings the named parts; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"process_path","header":"Process path","web_data":{"steps":[{"id":"ask","title":"Request","note":"a person asks to buy"},{"id":"approve","title":"Approval","note":"by amount"},{"id":"order","title":"Order"},{"id":"paid","title":"Paid"}],"branches":[{"id":"reject","from":"approve","title":"Rejected","label":"no","kind":"bad"},{"id":"back","from":"approve","title":"Sent back","label":"changes","kind":"warning"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["ask","approve","order","paid"]}]},{"animation":2,"events":[{"action":"show","targets":["reject","back"]}]}]}
```

## `pub_counter`

Use for: a moment that tells of somebody famous who was in a bar in disguise, and of whom nothing is left but what one person tells. View `hiding`: a black leather cap and mirrored sunglasses lie on the counter of a pub at night, and at `served` a beer and a white wine stand beside them. View `leaving`: the same counter seen from the side, and at `gone` both glasses are empty and the cap and the sunglasses are not there any more. Nobody is drawn. Tall video only. It is a drawn pub: never say that it is the real one.

`web_data` shape:

```json
{"required":["view"],"properties":{"view":{"type":"string","enum":["hiding","leaving"],"description":"`hiding`: the disguise lies on the counter, and the drinks come; `leaving`: the glasses are full, then empty, and the disguise is gone"}}}
```

Ids:

Actions:
- `look` (targets: none): nothing new comes: the camera goes on slowly towards the things on the counter. For the scene's first words when nothing happens yet
- `served` (targets: none): view `hiding`: a beer and a white wine stand beside the cap, in 1 second. Put it on the word that says what is ordered
- `gone` (targets: none): view `leaving`: both glasses are empty and the cap and the sunglasses are gone, in 1.6 seconds. Put it on the word that says they left

```json
{"template":"pub_counter","header":"Pub counter","web_data":{"view":"hiding"},"animations":[{"animation":1,"events":[{"action":"look","targets":[]}]},{"animation":2,"events":[{"action":"served","targets":[]}]}]}
```

## `racing_bars`

Use for: a ranking that changes over time (racing bars): one bar per item, largest first; the periods (years) run by, bars grow and shrink and overtake one another, the period's name large in the corner; all periods share one bar scale, and a value that falls is seen falling, and values keep the decimals the data gives (at most two).

`web_data` shape:

```json
{"required":["items","periods"],"properties":{"items":{"type":"array","minItems":2,"maxItems":12,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":16},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the bar's colour, which a viewer follows through the race; set it on every item when the list's order may change, or when a colour means something (success for the winner, danger for the one that falls); by the item's place in the list when left out"}}}},"periods":{"type":"array","minItems":2,"maxItems":30,"items":{"required":["label","values"],"properties":{"label":{"type":["string","number"]},"values":{"type":"object","additionalProperties":{"type":"number"}}}}},"unit":{"type":"string","maxLength":6},"top":{"type":"integer","minimum":2,"maximum":10},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the race (the names, the numbers, the period's name); `large` for a lesson watched on a phone or a race of few bars, `small` for 10 or more bars or long names"},"look":{"description":"how the bars and the extras are drawn; leave it out unless the lesson needs it: `bar_thickness` thin for 8 or more bars, `show_period` false when the periods are not years or the voice names them, `show_values` false when the lesson is about the ranking and not the numbers, `value_decimals` 1 for rates","properties":{"bar_thickness":{"enum":["thin","normal","thick"]},"row_gap":{"type":"number","minimum":0,"maximum":60},"show_values":{"type":"boolean"},"value_decimals":{"type":"integer","minimum":0,"maximum":2},"show_period":{"type":"boolean"},"period_size":{"enum":["small","normal","large"]},"highlight_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"highlight_glow":{"type":"boolean"}}}}}
```

Ids:
- item: items[].id
- period: periods[].label

Actions:
- `show` (targets: none): the bars of the first period appear
- `play` (targets: [from period label, to period label], or none for the current period to the last): the periods run by over the animation; bars grow, shrink and change places
- `highlight` (targets: item ids): lights the named bars; the ones lit before go back

```json
{"template":"racing_bars","header":"Racing bars","web_data":{"items":[{"id":"a","name":"Apples"},{"id":"b","name":"Bananas"}],"periods":[{"label":2000,"values":{"a":5,"b":3}},{"label":2020,"values":{"a":4,"b":9}}],"unit":" t"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"play"}]},{"animation":3,"events":[{"action":"highlight","targets":["b"]}]}]}
```

## `recital_farewell`

Use for: the moment the voice tells that the musician the video is about died, in the front row look: the camera is close on the photo on a recital's programme; at `remember` it draws back to the whole sheet, and the name and the years are printed under the photo; at `leave` it goes on back over the room, where the hat and the red handbag of the couple lie on the front row. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `hall_farewell`, `cell_farewell`, `sheet_farewell`, `march_farewell`, `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait at least 700 px wide; the programme shows it in black and white with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the video says it"}}}
```

Ids:

Actions:
- `remember` (targets: none): the camera goes from the face back to the whole sheet in about two seconds, then the name and the years are printed. Put it on the words of the death
- `leave` (targets: none): the camera goes back over the room to the piano and the couple's two front seats in about three and a half seconds. Put it on the words that say what the person left behind

```json
{"template":"recital_farewell","header":"Recital farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":3,"events":[{"action":"leave","targets":[],"at":0.2}]}]}
```

## `recital_opening`

Use for: the opening of a video about a musician who stood up for their own people in front of a full room, in the front row look: the portrait is printed on a recital's programme; the camera is close on the face, at `name` it draws back to the whole sheet and the name is printed under the photo, and at `open` it goes on back to the upright piano the programme stands on and over the front row, where a man's hat and a woman's red handbag lie on two chairs. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `hall_doors`, `cell_wall`, `march_rise`, `sheet_secret`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["src","name"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a portrait with a clear look, at least 700 px wide; the programme shows it in black and white with the face whole"},"name":{"type":"string","maxLength":22,"description":"the person's name, printed under the portrait on the programme"}}}
```

Ids:

Actions:
- `name` (targets: none): the camera draws back from the face to the whole sheet in about a second and a half, and the name is printed under the photo. Put it at the word that says the name
- `open` (targets: none): the camera goes from the programme back over the front row in about three seconds. Put it on the words that say what the person wanted to be

```json
{"template":"recital_opening","header":"Recital opening","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"name","targets":[]}]},{"animation":2,"events":[{"action":"open","targets":[],"at":0.2}]}]}
```

## `recital_quote`

Use for: a person's own words in the front row look: the portrait is printed on a recital's programme on an upright piano, the camera is close on the face while the narrator leads in to the words and draws back to the whole sheet at `open`; at `write` the words are printed under the photo line by line while the voice speaks them. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `hall_quote`, `cell_quote`, `march_quote`, `sheet_quote`, `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","lines"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, at least 700 px wide; the programme shows it in black and white with the face whole"},"lines":{"type":"array","minItems":1,"maxItems":4,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks: two to four words to a line, so that the letters stay large","items":{"type":"string","maxLength":20}}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face back to the whole sheet in about two seconds. Put it on the last words before the quotation
- `write` (targets: none): the lines are printed one after the other over the time the voice speaks them, so put it at the start of the animation that speaks them

```json
{"template":"recital_quote","header":"Recital quote","web_data":{"src":"sample:example-photo.jpg","lines":["I would do","it all again."]},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"write","targets":[]}]}]}
```

## `recital_seats`

Use for: a moment when somebody's own people are sent to the back of a room and get their seats back, in the front row look: the room is seen from the piano, a couple's brown hat and red handbag lie on two chairs of the front row; at `away` other guests' coats lie there and the couple's things lie on two chairs alone at the back wall, at `stand` the pianist's stool is pushed back, and at `back` the hat and the bag are in front again. Nobody is drawn. For a story with no photo of the moment. Tall video only, once in a video.

`web_data` shape:

```json
{"properties":{}}
```

Ids:

Actions:
- `seats` (targets: none): the camera goes to the hat and the red bag on the front row. Put it at the word that names the people who sit there
- `away` (targets: none): other guests' coats lie on the two front seats, and the camera goes down the room to the couple's hat and bag at the back wall. Put it at the word that says they had to move
- `stand` (targets: none): the camera comes back to the piano, and the stool is pushed back. Put it at the word that says somebody stood up
- `back` (targets: none): the hat and the bag lie on the front row again, and the camera goes to them. Put it at the word that says they got their seats back

```json
{"template":"recital_seats","header":"Recital seats","web_data":{},"animations":[{"animation":1,"events":[{"action":"seats","targets":[],"at":0.1}]},{"animation":2,"events":[{"action":"away","targets":[]}]},{"animation":3,"events":[{"action":"back","targets":[]}]}]}
```

## `record_crate`

Use for: a singer's best known songs or albums, one after the other: the sleeves stand in a wooden crate with only their top edges showing; at each `pull` the named sleeve is pulled up out of the crate with the work's name and year printed on it, the photo of a real record slides a little out of it, and the sleeve pulled before sinks back. Every sleeve is plain, in one colour: no real cover is shown, and nothing turns or plays, as the singer's own recordings are never played. The sleeves' words take the font of the singer's kind of music (`genre`). Needs no picture: two to six works with their years.

`web_data` shape:

```json
{"required":["genre","records"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the sleeves' words take its font"},"records":{"type":"array","minItems":2,"maxItems":6,"description":"the works in the order they stand in the crate, the first at the front","items":{"required":["id","title"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"title":{"type":"string","maxLength":32,"description":"the song's or the album's name, as the voice says it"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the work came out, from the research note"},"colour":{"type":"string","enum":["red","blue","green","orange","violet","teal"],"description":"the sleeve's one colour; left out, the sleeves take the colours in turn"}}}}}}
```

Ids:
- record: records[].id

Actions:
- `pull` (targets: one record id): the named sleeve is pulled up out of the crate with its name and year, the record slides a little out of it, and the sleeve pulled before sinks back. Put it on the word that names the work

```json
{"template":"record_crate","header":"Record crate","web_data":{"genre":"rock","records":[{"id":"first","title":"The Long Road Home","year":1975},{"id":"second","title":"Morning Light","year":1977}]},"animations":[{"animation":1,"events":[{"action":"pull","targets":["first"]}]},{"animation":2,"events":[{"action":"pull","targets":["second"]}]}]}
```

## `request_response`

Use for: messages between two to five parties over time, like a sequence chart (a client, a server, a database): each message is a card that travels from its sender to its receiver, and its answer comes back; with no list of parties, one call to an API between a client and a server.

`web_data` shape:

```json
{"anyOf":[{"required":["client","server","exchanges"]},{"required":["parties","messages"]}],"properties":{"client":{"required":["label"],"properties":{"label":"<label>"},"additionalProperties":true},"server":{"required":["label"],"properties":{"label":"<label>"},"additionalProperties":true},"exchanges":{"type":"array","minItems":1,"maxItems":2,"items":{"required":["id","request","response"],"properties":{"id":{"type":"string"},"request":{"required":["path"],"properties":{"method":{"type":"string","minLength":1,"maxLength":7},"path":{"type":"string","minLength":1,"maxLength":30},"body":{"type":"object"}},"additionalProperties":true},"response":{"required":["status"],"properties":{"status":{"type":"integer"},"text":{"type":"string","maxLength":20},"body":{"type":"object"}},"additionalProperties":true}}}},"parties":{"description":"who takes part, from left to right; with this list, `messages` replaces the client, the server and the requests and answers","type":"array","minItems":2,"maxItems":5,"items":{"required":["id","label"],"properties":{"id":{"type":"string","minLength":1},"label":"<label>","icon":{"type":"string","enum":["laptop","phone","person","server","database","cloud"],"description":"the party's picture; a laptop for the first party and a server for the others when left out"}}}},"messages":{"description":"the messages in the order they are sent, from the top of the picture down; each goes from one party to another, so any party can send to any other. Its answer, when it has one, comes back from the receiver to the sender","type":"array","minItems":1,"maxItems":8,"items":{"required":["id","from","to","request"],"properties":{"id":{"type":"string"},"from":{"type":"string","description":"the `id` of the party that sends it"},"to":{"type":"string","description":"the `id` of the party that receives it, another party than the sender"},"request":{"required":["path"],"properties":{"method":{"type":"string","minLength":1,"maxLength":7},"path":{"type":"string","minLength":1,"maxLength":30},"body":{"type":"object"}},"additionalProperties":true},"response":{"required":["status"],"properties":{"status":{"type":"integer"},"text":{"type":"string","maxLength":20},"body":{"type":"object"}},"additionalProperties":true}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<label>`: `{"type":"string","minLength":1,"maxLength":16}`

Ids:
- party: parties[].id
- exchange: exchanges[].id
- card: exchanges[].id.request|response
- message: messages[].id
- message_card: messages[].id.request|response

Actions:
- `send` (targets: one exchange id or message id): the request card travels from the client to the server (from the sender to the receiver of a message) Event settings, optional: `seconds` (how long it travels, 1.8 s without it).
- `reply` (targets: one exchange id or message id): the response card travels back to the client (to the sender of a message, which must have a response) Event settings, optional: `seconds` (how long it travels, 1.8 s without it).
- `highlight` (targets: <exchange id or message id>.request or <exchange id or message id>.response): rings that card Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"request_response","header":"Request response","web_data":{"client":{"label":"Browser"},"server":{"label":"Shop API"},"exchanges":[{"id":"order","request":{"method":"POST","path":"/orders","body":{"item":"mug"}},"response":{"status":201,"text":"Created","body":{"id":481}}}]},"animations":[{"animation":1,"events":[{"action":"send","targets":["order"]}]},{"animation":2,"events":[{"action":"reply","targets":["order"]}]}]}
```

## `results_table`

Use for: results in rows and columns, up to eight rows and six columns: a ranking of contenders, a score card, the marks of one contender per stage, good and bad points side by side; the rows come in one by one, a row can be lit up (the winner) and a row flagged (a failure).

`web_data` shape:

```json
{"required":["columns","rows"],"properties":{"columns":{"type":"array","minItems":2,"maxItems":6,"items":{"type":"string","minLength":1,"maxLength":24}},"rows":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","cells"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"cells":{"type":"array","minItems":1,"maxItems":6,"items":{"type":"string","maxLength":48}},"flagged":{"type":"boolean"}}}},"note":{"type":"string","maxLength":110},"text_size":{"enum":["small","normal","large"]},"arcade":{"type":"boolean"}}}
```

Ids:
- row: rows[].id

Actions:
- `show` (targets: row ids, or none (the column titles and every row)): with no target the column titles come in and then every row not named by another show, one after another; with row ids those rows come in Event settings, optional: `seconds` (how long a row takes, 0.45 s without it), `step` (gap between rows, 0.18 s without it).
- `highlight` (targets: row ids): lights the named rows in the accent colour; rows lit before go back

```json
{"template":"results_table","header":"Results table","web_data":{"columns":["Model","Works","Partly","Broken"],"rows":[{"id":"haiku","cells":["Claude Haiku","13","1","0"]},{"id":"hotrod-q2","cells":["HotRod Q2","12","2","0"]},{"id":"qwen-xxs","cells":["Qwen3.6 IQ3_XXS","0","7","7"],"flagged":true}],"note":"Branches of the app out of 14, after the build"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"highlight","targets":["haiku"]}]}]}
```

## `retro_dialogue`

Use for: two people talking in the look of a retro game's dialogue screen: each in a framed portrait (a hooded hacker, an android or a plain person), the one who speaks steps out of its frame and its mouth moves while the line is spoken, and the words are typed in a box under them with the speaker's name on a tab. For explaining something through a short question and answer; wide video only, always in the arcade look.

`web_data` shape:

```json
{"required":["characters","lines"],"properties":{"characters":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","maxLength":14},"look":{"enum":["person","hacker","android"]},"shirt":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"}}}},"lines":{"type":"array","minItems":1,"maxItems":8,"items":{"required":["id","by","text"],"properties":{"id":{"type":"string"},"by":{"type":"string"},"text":{"type":"string","maxLength":80}}}},"layout":{"enum":["frames","call","novel"]},"badges":{"type":"array","maxItems":4,"items":{"required":["id","title"],"properties":{"id":{"type":"string"},"title":{"type":"string","maxLength":16},"icon":{"type":"string","maxLength":4}}}}}}
```

Ids:
- character: characters[].id
- line: lines[].id
- badge: badges[].id

Actions:
- `enter` (targets: character ids): the framed portraits pop in Event settings, optional: `seconds` (how long it takes, 0.6 s without it), `step` (gap between the people, 0.3 s without it).
- `say` (targets: one line id): the speaker steps out of its frame, its mouth moves and the words are typed in the box
- `badge` (targets: badge ids): the use-case badges pop in one by one Event settings, optional: `seconds` (how long one takes, 0.5 s without it), `step` (gap between the badges, 0.4 s without it).
- `clear` (targets: badge ids): the use-case badges fade out, so only the two people stay on the screen Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `light` (targets: one badge id): lights that badge and dims the others

```json
{"template":"retro_dialogue","header":"Retro dialogue","web_data":{"characters":[{"id":"mia","name":"Mia","look":"hacker"},{"id":"sam","name":"Sam","look":"android"}],"lines":[{"id":"q","by":"mia","text":"Why is the site slow on Mondays?"},{"id":"a","by":"sam","text":"Everyone logs in at nine."}]},"animations":[{"animation":1,"events":[{"action":"enter","targets":["mia","sam"]}]},{"animation":2,"events":[{"action":"say","targets":["q"]}]},{"animation":3,"events":[{"action":"say","targets":["a"]}]}]}
```

## `role_run`

Use for: the opening run over a person's best known roles in a video with a light look, with no words and only the music: each picture fills the whole frame, and the next one pushes it out upwards like film running through a camera's gate, every picture for the same short time; the run rests on the last picture, the best known role, and the camera closes in on it slowly to the scene's end. Needs three to eight pictures drawn for this video in the frame's shape (tall for a tall video), each as one of the request's pictures (`resource:<file>`), in the order they pass, the best known role last. One animation with empty words; in a dark look use `sketch_strip`, a film strip of small frames.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":3,"maxItems":8,"description":"the pictures in the order they pass, the best known role last","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a drawing of one role made for this video, in the frame's shape and with no margin round it"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the pictures pass in their order, each filling the frame (one too small for that stands whole on a paper frame) for the same share of the run's seconds and then pushed out upwards by the next; the last picture stays, and the camera closes in on it slowly until the scene ends. With six pictures and 4 seconds each one is on screen for about two thirds of a second Event settings, optional: `seconds` (how long the whole run takes, 4 s without it).

```json
{"template":"role_run","header":"Role run","web_data":{"frames":[{"id":"first","src":"sample:example-photo.jpg"},{"id":"second","src":"sample:example-photo.jpg"},{"id":"third","src":"sample:example-photo.jpg"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `sankey`

Use for: amounts that split and join (a Sankey diagram): where a budget goes, where energy is lost, where users come from; each band as thick as its amount, bands filling column by column, one path traced through.

`web_data` shape:

```json
{"required":["nodes","links"],"properties":{"nodes":{"type":"array","minItems":2,"maxItems":12,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":18},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|accent|#[0-9a-fA-F]{6})$","description":"the box's colour, and the colour of the flows that leave it (or reach it, with `flow_colour` into): success for savings, danger for a loss, muted for waste; by the box's place when left out"}}}},"links":{"type":"array","minItems":1,"maxItems":16,"items":{"required":["from","to","value"],"properties":{"from":{"type":"string"},"to":{"type":"string"},"value":{"type":"number","exclusiveMinimum":0}}}},"unit":{"type":"string","maxLength":8},"flow_colour":{"enum":["from","into","grey"],"description":"which colour a flow takes: of the box it leaves (the default), of the box it reaches (a budget: each expense's flow in the expense's colour), or one quiet grey for every flow"},"flow_strength":{"type":"number","minimum":0.2,"maximum":0.9,"description":"how strong the flows' colour is (0.5 by default); a highlighted flow is 0.3 stronger and the faded ones about a quarter of it"},"show_flow_values":{"type":"boolean","description":"true writes each flow's amount (with the unit) at the middle of its band, coming in when the band fills; use it when a viewer must read the amount of a flow and not only its thickness"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the diagram (the boxes' names and amounts, the amounts on the flows); `large` for a lesson watched on a phone, `small` for 10 or more boxes"},"look":{"description":"how the boxes and their labels are drawn; leave it out unless the lesson needs it: `show_amounts` false when the flows carry the amounts or the voice says them, `label_backing` false for a quiet picture, `align` left so every source stands on the left, `sort_boxes` largest_first so the biggest box of a column stands on top, a larger `box_gap` for 12 boxes that crowd","properties":{"box_width":{"type":"number","minimum":10,"maximum":80},"box_gap":{"type":"number","minimum":10,"maximum":80},"show_amounts":{"type":"boolean"},"label_backing":{"type":"boolean"},"align":{"enum":["justify","left","right","centre"]},"sort_boxes":{"enum":["layout","largest_first"]}}}}}
```

Ids:
- node: nodes[].id

Actions:
- `show` (targets: none): every node and its label appears, column by column
- `flow` (targets: node ids, or none for every band): the bands leaving the named nodes fill from left to right
- `highlight` (targets: node ids): the bands touching the named nodes stay; the others fade
- `trace` (targets: node ids along one path, in order): only the bands between them stay lit

```json
{"template":"sankey","header":"Sankey","web_data":{"nodes":[{"id":"pay","name":"Salary"},{"id":"rent","name":"Rent"},{"id":"food","name":"Food"},{"id":"save","name":"Savings"}],"links":[{"from":"pay","to":"rent","value":1200},{"from":"pay","to":"food","value":500},{"from":"pay","to":"save","value":300}],"unit":"EUR"},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"flow"}]},{"animation":3,"events":[{"action":"highlight","targets":["save"]}]}]}
```

## `scatter`

Use for: how one quantity goes with another (dots on two axes, a trend line), or how values spread (a bell curve): a scatter plot of data points, a correlation, a regression line, a normal distribution.

`web_data` shape:

```json
{"required":["x_label","y_label","groups"],"properties":{"x_label":{"type":"string","maxLength":28},"y_label":{"type":"string","maxLength":28},"x_range":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]},"y_range":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]},"groups":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["id","points"],"properties":{"id":{"type":"string"},"label":{"type":"string","maxLength":20,"description":"the group's name in the legend; give it whenever there are two or more groups"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"points":{"type":"array","maxItems":80,"items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]}}}}},"trend":{"required":["from","to"],"description":"leave it out: the least squares line of all dots is drawn; give it only when the lesson needs a line that is not the fit of these dots","properties":{"from":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]},"to":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"prefixItems":[{"type":"number"},{"type":"number"}]}},"additionalProperties":true},"curve":{"required":["mean","deviation","height"],"properties":{"mean":{"type":"number"},"deviation":{"type":"number","exclusiveMinimum":0},"height":{"type":"number"}},"additionalProperties":true},"show_legend":{"type":"boolean","description":"a dot in the group's colour and its `label`, above the plot at the right, coming in with the group's `show`; give every group a `label` whenever the plot has two or three groups, so the viewer can tell the colours apart; false for one group or when the voice names the groups"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word on the plot; `large` for a lesson watched on a phone or a plot with few numbers, `small` for long axis names"},"look":{"description":"how the plot is drawn; leave it out unless the lesson needs it: a smaller `dot_size` for 40 or more points, `show_grid` and `show_numbers` false for a quiet picture about the shape of the data, a `dashed` trend line for a prediction","properties":{"dot_size":{"type":"number","minimum":4,"maximum":30},"show_grid":{"type":"boolean"},"show_numbers":{"type":"boolean"},"line_width":{"type":"number","minimum":2,"maximum":14},"line_style":{"enum":["solid","dashed"]},"trend_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"curve_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|#[0-9a-fA-F]{6})$"},"fill_curve":{"type":"boolean"}}}}}
```

Ids:
- group: groups[].id

Actions:
- `show` (targets: group ids, or none for all): their dots pop in left to right Event settings, optional: `seconds` (how long it takes, 0.3 s without it), `step` (gap between the dots, 0.05 s without it).
- `trend` (targets: none): the trend line is drawn over the dots Event settings, optional: `seconds` (how long it takes, 1.5 s without it).
- `curve` (targets: none): the bell curve is drawn Event settings, optional: `seconds` (how long it takes, 1.5 s without it).
- `highlight` (targets: one group id): the other groups fade back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `note` (targets: [x, y, text]): a ring and a short note appear at that point Event settings, optional: `seconds` (how long it takes, 0.5 s without it).

```json
{"template":"scatter","header":"Scatter","web_data":{"x_label":"Hours of practice","y_label":"Test score","x_range":[0,100],"y_range":[0,100],"groups":[{"id":"students","points":[[10,35],[30,48],[50,60],[70,74],[90,88]]}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"trend"}]},{"animation":3,"events":[{"action":"note","targets":[90,88,"practice pays off"]}]}]}
```

## `scene_3d`

Use for: people doing everyday things in a 3D place: a street with cars and a zebra crossing, a park, a beach; up to six people from a ready-made cast, each walking, running, jumping, waving, nodding, shaking their head, sitting or reaching out at its animation, with cars that drive past and a camera that frames whom each shot names. Choose it when the narration tells a small story of people in a place (someone crosses a road, two friends meet, a child runs to a parent); never for a system, a diagram, numbers or a process with no people, and never for a person speaking: no one here laughs, cries, dances or talks; a feeling or a conversation goes to `motion` or `dialogue`.

`web_data` shape:

```json
{"required":["place","people"],"properties":{"place":{"enum":["street","park","beach"],"description":"street: a road along x with two lanes, at z -4.4 and z -7.8, a zebra crossing at x 0, a pavement in front from z -2 to 4.5 where people stand; park: grass, trees behind, people anywhere from z -3 to 4; beach: a photo of a real beach as sky and sand, people anywhere from z -3 to 4"},"light":{"enum":["day","sunset","overcast"],"description":"day when left out"},"people":{"type":"array","minItems":1,"maxItems":6,"items":{"required":["id","model","x","z"],"properties":{"id":{"type":"string"},"model":{"enum":["man-a","man-c","woman-b","woman-d"],"description":"man-a: a man in a green shirt and glasses; man-c: a police officer in a blue cap; woman-b: a woman in a yellow top with her hair in buns; woman-d: a woman in a purple suit"},"name":{"type":"string","minLength":1,"maxLength":16,"description":"shown above the head while the whole name is inside the frame"},"x":{"type":"number","minimum":-20,"maximum":20,"description":"metres across: negative is left, 0 the middle"},"z":{"type":"number","minimum":-10,"maximum":6,"description":"metres deep: larger is nearer the front"},"facing":{"type":"number","minimum":-180,"maximum":180,"description":"degrees: 0 faces the front, 90 faces right, -90 left; 0 when left out"},"visible":{"type":"boolean","description":"false: hidden until a `show` names it"}}}},"objects":{"type":"array","maxItems":12,"items":{"required":["id","model","x","z"],"properties":{"id":{"type":"string"},"model":{"enum":["car-sedan","car-taxi","car-suv","van","police-car","bench","sofa","tree","tree-oak","tree-round","bush","bush-large","flowers","street-light","traffic-light","street-sign","cone","dumpster"]},"label":{"type":"string","maxLength":16},"x":{"type":"number","minimum":-45,"maximum":45},"z":{"type":"number","minimum":-20,"maximum":6},"facing":{"type":"number","minimum":-180,"maximum":180,"description":"a car drives toward its facing: 90 to the right, -90 to the left"},"visible":{"type":"boolean"}}}},"moves":{"type":"array","maxItems":40,"description":"what each person does from a moment of an animation until their next move; a person with no move stands idle","items":{"required":["who","animation","do"],"properties":{"who":{"type":"string","minLength":1,"description":"a person's id, or a car's id for `drive`"},"animation":{"type":"integer","minimum":1},"do":{"enum":["idle","walk","run","jump","fall","crouch","sit","pick-up","nod-yes","shake-no","reach","wave","drive"],"description":"drive is for a car only; walk, run and drive take `to`"},"start":{"type":"number","minimum":0,"maximum":1,"description":"how far into the animation the move starts, 0 when left out"},"to":{"type":"array","items":{"type":"number"},"minItems":2,"maxItems":2,"prefixItems":[{"type":"number"},{"type":"number"}],"description":"[x, z] where a walk, a run or a drive arrives by its animation's end"},"facing":{"type":"number","minimum":-180,"maximum":180},"toward":{"type":"string","description":"the id of a person or thing to turn and face"}}}},"shots":{"type":"array","maxItems":10,"description":"the camera: from each shot's animation on, it glides to frame whom the shot names; one wide shot of everyone when left out","items":{"required":["animation"],"properties":{"animation":{"type":"integer","minimum":1},"start":{"type":"number","minimum":0,"maximum":1},"on":{"type":"array","items":{"type":"string"},"description":"ids to keep in the frame; every person when left out"},"size":{"enum":["wide","medium","close"]},"side":{"enum":["front","left","right"]}}}}}}
```

Ids:
- person: people[].id
- object: objects[].id

Actions:
- `show` (targets: person and object ids, or none for everything hidden): the named people and things (those with visible false) grow into place at the event Event settings, optional: `seconds` (how long one takes to grow, 0.4 s without it), `step` (gap between the people, 0 s without it).
- `highlight` (targets: person and object ids): a ring glows on the ground under each; the ones lit before go dark Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"scene_3d","header":"Scene 3d","web_data":{"place":"park","light":"day","people":[{"id":"lena","model":"woman-d","name":"Lena","x":2,"z":1,"facing":-30},{"id":"omar","model":"man-a","name":"Omar","x":-8,"z":2,"facing":90}],"objects":[{"id":"bench","model":"bench","x":4,"z":-1,"facing":0}],"moves":[{"who":"lena","animation":1,"do":"wave","facing":-35},{"who":"omar","animation":1,"start":0.2,"do":"walk","to":[-1,1.5]},{"who":"omar","animation":2,"do":"nod-yes","toward":"lena"},{"who":"lena","animation":2,"do":"jump"}],"shots":[{"animation":1,"size":"wide"},{"animation":2,"on":["lena","omar"],"size":"medium","side":"left"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["lena","omar"]}]},{"animation":2,"events":[{"action":"highlight","targets":["lena"]}]}]}
```

## `score_screen`

Use for: the end of a comparison: two to four contenders side by side (three games, two models) with up to five rows (the build minutes, the fix round, the faults fixed, the checklist), each row giving each side its value, a small bar and a BEST tag on the better one, and a banner that types the one-line result under them. For a video's closing summary of two models, two products or two teams; wide and tall video. `skin` `arcade` (the default) draws it as an 8-bit arcade score board, for a speed test, a game or a duel; `skin` `rpg_menu` draws it as the menu of an old role-playing game (framed blue windows, status bars, a pointing hand on the ringed row, the banner as a dialogue box), for a quest, a character or party comparison, or any retro-game video where the arcade board does not fit; either skin goes well on the `neon` or `dark` look.

`web_data` shape:

```json
{"required":["players","rows"],"properties":{"skin":{"enum":["arcade","rpg_menu"]},"players":{"type":"array","minItems":2,"maxItems":4,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":26},"note":{"type":"string","maxLength":34}}}},"rows":{"type":"array","minItems":1,"maxItems":5,"items":{"required":["id","label","values"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":24},"values":{"type":"array","minItems":2,"maxItems":4,"items":{"anyOf":[{"required":["text"]},{"required":["range"]}],"properties":{"text":{"type":"string","minLength":1,"maxLength":14},"range":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":0}},"fill_from":{"type":"number","minimum":0,"maximum":1},"fill":{"type":"number","minimum":0,"maximum":1},"best":{"type":"boolean"}}}}}}},"banner":{"required":["id","text"],"properties":{"id":{"type":"string"},"text":{"type":"string","maxLength":90}}}}}
```

Ids:
- player: players[].id
- row: rows[].id
- banner: banner.id

Actions:
- `show` (targets: player ids, row ids and the banner's id): the players come in, then each row with its bars filling; the banner starts typing with the event and is typed within 1.5 s Event settings, optional: `seconds` (how long one row takes, 0.9 s without it), `step` (gap between the rows, 0.5 s without it).
- `highlight` (targets: row ids): rings the named rows; the ones ringed before go back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"score_screen","header":"Score screen","web_data":{"players":[{"id":"a","name":"Model A"},{"id":"b","name":"Model B"}],"rows":[{"id":"score","label":"Score","values":[{"text":"14 / 14","fill":1,"best":true},{"text":"12 / 14","fill":0.86}]}],"banner":{"id":"result","text":"Model A wins on score."}},"animations":[{"animation":1,"events":[{"action":"show","targets":["a","b","score","result"]}]}]}
```

## `screen_recording`

Use for: a screen recording of an app or a website (a walk filmed with the mouse) played in the scene: it plays and stops on the narration, a place on the screen is pointed at like with a laser pen, a circle round it or an arrow to it (red for a fault, the accent colour for a strength), with a few words on the place saying what it is, and the view zooms onto a place so its words can be read; one recording a scene, a PC one wide or a phone one tall. The only tool for a recording of a game or an app: full screen, edge to edge, never in a cabinet, a phone, a browser window or any frame, and no second film beside it; several recordings in one scene (a montage) follow each other full screen, each coming in over the one before (in a wide video sliding in from its side, in a Short after a short dip through black in the film's own place); words may lie over it, each in at its word, and the scene's title comes in at its word (in a Short in a strip of its own above the film); a game's recording can play with its own sound (`film_sound`) in place of the background music; the other screen's recording shows only a fault seen on it, cropped and zoomed to fill the video.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","minLength":1},"recording_width":{"type":"integer","minimum":200,"maximum":4000},"recording_height":{"type":"integer","minimum":200,"maximum":4000},"layout":{"enum":["framed","full","tv"],"description":"full: the whole video; in a wide video the title lies over it on a soft dark band, in a Short it stands in a strip above it and the burnt captions keep a strip under it. tv: an interview or a film clip plays on a TV standing in a dark room; a clip that plays from the scene's first second starts with its volume shown going up, a clip that stood paused first starts with its play button pressed in the middle of the screen and its sound at once, and both go down in volume before the scene ends"},"film_under_captions":{"type":"boolean","description":"full layout in a Short only: true lets the film run on to the frame's bottom under the burnt captions, with no caption strip, for footage of a place or a thing whose picture holds no words the captions could hide; left out, the captions keep a solid strip under the film, as a recording of an app needs"},"clip_start":{"type":"number","minimum":0,"maximum":3600},"clip_end":{"type":"number","minimum":0.1,"maximum":3600,"description":"the last second of the recording the scene uses: a scene that would show the recording past it is refused by name, so start it earlier (`clip_start`), slow it (`speed`), bring the next clip in earlier (`next`) or end the scene sooner"},"speed":{"type":"number","minimum":0.25,"maximum":4},"film_sound":{"type":"boolean"},"film_sound_level_db":{"type":"number","minimum":-20,"maximum":10},"crop":{"required":["x","y","width","height"],"properties":{"x":{"type":"number","minimum":0,"maximum":0.95},"y":{"type":"number","minimum":0,"maximum":0.95},"width":{"type":"number","minimum":0.05,"maximum":1},"height":{"type":"number","minimum":0.05,"maximum":1}},"description":"the part of the recording shown: cuts away the empty screen round an app, or, in a clip of a person speaking to a hall or a room, the part round the speaker over every second played, so the speaker fills the screen and is not a small figure in a wide shot; enlarged at most about 1.5 times so the film stays sharp; marks are then shares of this part"},"marks":{"type":"array","maxItems":6,"items":{"required":["id"],"anyOf":[{"required":["x","y","width","height"]},{"required":["find"]}],"properties":{"id":"<id>","find":{"type":"string","minLength":1,"maxLength":80,"pattern":"\\S"},"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1},"width":{"type":"number","minimum":0.01,"maximum":1},"height":{"type":"number","minimum":0.01,"maximum":1},"shape":{"enum":["circle","arrow"]},"kind":{"enum":["fault","strength"]},"label":{"type":"string","maxLength":60}}}},"clips":{"type":"array","maxItems":6,"items":{"required":["id","src"],"properties":{"id":"<id>","src":{"type":"string","minLength":1},"from":{"enum":["right","left","up","down"]},"clip_start":{"type":"number","minimum":0,"maximum":3600},"speed":{"type":"number","minimum":0.25,"maximum":4},"crop":{"required":["x","y","width","height"],"properties":{"x":{"type":"number","minimum":0,"maximum":0.95},"y":{"type":"number","minimum":0,"maximum":0.95},"width":{"type":"number","minimum":0.05,"maximum":1},"height":{"type":"number","minimum":0.05,"maximum":1}}}}}},"texts":{"type":"array","maxItems":8,"items":{"required":["id","text"],"properties":{"id":"<id>","text":{"type":"string","minLength":1,"maxLength":60},"place":{"enum":["bottom","top","middle","top_left","top_right","bottom_left","bottom_right"],"description":"`top_left` draws the words as the tag every place tool shares (a dark plate with an accent bar, 120 px from the left and from the top of a tall frame), whatever its `look` and `effect`: use it for a year, a date or a name"},"effect":{"enum":["pop","slide","type"]},"look":{"enum":["plate","underline","glass","film_title"],"description":"film_title comes in as one thin line that grows from its middle and splits into a rule above and a rule below, opening a space where the words then appear; at a clear event the words fade, the rules close into one line and that line shrinks to nothing; its effect is not used"}}}},"text_size":{"enum":["small","normal","large"]},"tag":{"description":"how the words placed `top_left` look and where their top left corner stands in a tall frame: the year, date and name tag of every place tool (footage_mix, spotlight_photo, place_dive, screen_recording)","properties":{"look":{"enum":["plate","line","sign","bare"]},"left":{"type":"integer","minimum":0,"maximum":400},"top":{"type":"integer","minimum":0,"maximum":600}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<id>`: `{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24}`

Ids:
- mark: marks[].id
- clip: clips[].id
- text: texts[].id

Actions:
- `play` (targets: none): the recording plays on from where it stands (the first play from the scene's start second) until a pause or the scene's end; at its end it stays on its last picture
- `pause` (targets: none): the recording stops on the picture it shows
- `point` (targets: mark ids): draws each named place's laser-pen circle or arrow, then its words on the place; the places pointed at before go, unless `keep` is set: a film of a place keeps every place the voice names on screen until the scene ends Event settings, optional: `seconds` (how long it takes, 0.7 s without it).
- `zoom` (targets: one mark id, or none (back to the whole recording)): the view moves in until the named place fills most of the frame, so its words can be read; a place with no circle or arrow on it (the part of the screen a walk happens in) fills almost all of it; with no target it moves back out; a scene whose last zoom left the view moved in zooms back out to the whole recording by itself and holds it still for its last 2 seconds; in a Short (a tall video) a zoom does not move the film in, since the film stands whole in its band and a zoom would cut it by the strips and the frame: point at the place with a circle or an arrow instead Event settings, optional: `seconds` (how long the zoom takes, 0.9 s without it).
- `clear` (targets: none, or text ids): with no target, the circles, arrows and their words go; with text ids, those words over the recording go
- `title` (targets: none): the scene's title comes in at the word that names it: in a wide video over the recording on a soft dark band; in a tall video (a Short) in a solid strip of its own above the recording, where it stays to the scene's end, so it never lies on the recording's own top bar (score, timer); in the full-screen layout the title is not there before this event, so a scene without it shows no title, and in a Short a scene without it has no title strip, so the recording stands higher Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `text` (targets: text ids): each named words come in over the recording with their effect (pop, slide or type-on) at the word that names them, and stay Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `next` (targets: clip ids, or none (the next clip not shown yet)): the named recording comes in over the one showing, filling the film's place, and plays from its start second on: in a wide video it slides in from its side; in a tall video (a Short) it never moves, the film showing goes dark and the clip comes up in its place (the clip's `from` is not used), so a half-cut film or two screens over each other are never in view; on a TV (`layout` tv) it comes up the same way on the TV's own screen. A `pause` after it holds the named recording on its picture, and the next `play` lets it go on: to introduce a person's clip, give `next` and `pause` together at the sentence that leads in, and `play` at the sentence that carries its sound Event settings, optional: `seconds` (how long the change takes, 0.6 s without it).

```json
{"template":"screen_recording","header":"Screen recording","web_data":{"src":"sample:screen-recording.mp4","clip_start":0,"speed":1,"marks":[{"id":"title-box","x":0.74,"y":0.18,"width":0.255,"height":0.09,"shape":"circle","kind":"strength","label":"The title counts its letters"},{"id":"make","x":0.88,"y":0.012,"width":0.083,"height":0.035,"shape":"arrow","kind":"fault","label":"Make sits far from the scenes"}],"texts":[{"id":"verdict","text":"Clear at first sight","place":"bottom_left","effect":"slide"}]},"animations":[{"animation":1,"events":[{"action":"title"},{"action":"play"}]},{"animation":2,"events":[{"action":"point","targets":["title-box"]},{"action":"zoom","targets":["title-box"]}]},{"animation":3,"events":[{"action":"zoom"},{"action":"point","targets":["make"]},{"action":"text","targets":["verdict"]}]}]}
```

## `sea_dawn`

Use for: a part of a story that goes from a night, a fear or hard work into the light, in the sea-and-daylight look: a photo marked `night` fills the frame in blue moonlight, and at its `dawn` the morning light climbs over it from below with rays of sun until it stands in its own colours; at each `show` a line of sunlight crosses the frame and leaves the next photo; a place and a year come up at their words and leave again (`place`, `year`). Fits work at night, a flight, a danger that ends well, a song about the morning. Tall video only. Needs one to eight photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For a part of the story with no night use `sea_steps`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":8,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"night":{"type":"boolean","description":"true for a photo that stands in blue moonlight until its `dawn`; only where the words speak of a night"},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): a line of sunlight crosses the frame from below and leaves the named photo behind it in about a second. Put it on the word the photo belongs to. The first photo stands there by itself; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `dawn` (targets: one photo id): the morning light climbs over the named photo from its lower edge in about three seconds, until it stands in its own colours. Only for a photo marked `night`; put it on the word that brings the morning, the help or the good end
- `place` (targets: one photo id): the named photo's place comes up in foam-white letters under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year comes up in the colour of sunlight, with its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"sea_dawn","header":"Sea dawn","web_data":{"photos":[{"id":"harbour","src":"sample:example-photo.jpg","night":true},{"id":"later","src":"sample:example-later.jpg","place":"Lisbon","year":1947}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["harbour"]}]},{"animation":2,"events":[{"action":"dawn","targets":["harbour"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"place","targets":["later"],"at":0.4},{"action":"year","targets":["later"],"at":0.6}]}]}
```

## `sea_farewell`

Use for: the moment the voice tells that the person the video is about died, in the sea-and-daylight look: the photo lies large on the sand of a beach in its colours; at `remember` the camera draws back while the colours drain away, and the name and the years are pressed into the sand under it; at `wave` one wave runs up, takes the name along and runs back, and the photograph stays above dark wet sand. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait of at least 500 x 700 px; every face is kept whole"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"}}}
```

Ids:

Actions:
- `remember` (targets: none): the camera draws back from the photo in about two seconds, while its colours drain away; the name and the years are then pressed into the sand under it. Put it on the words of the death
- `wave` (targets: none): one wave runs up over the name in under two seconds and back in about three; the photograph stays dry, and the sand under it is dark and wet with a last trace of the letters. Put it at least 5.5 seconds after `remember`, on the words of what stays of the person, and let the scene go on for at least 5 seconds

```json
{"template":"sea_farewell","header":"Sea farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":3,"events":[{"action":"wave","targets":[]}]}]}
```

## `sea_prints`

Use for: a singer's best-known songs or works, or two or three moments with a title each, in the sea-and-daylight look: a printed photograph with a white border lies on pale sand, and its title is pressed into the sand under it letter after letter (`title`), then a smaller line (`foot`); at each `show` the camera goes on over the sand to the next print beside it. Shows no record award. Tall video only. Needs one to five photos as the request's pictures (`resource:<file>`). Other looks have `sound_wave`, `poster_wall`, and in the dark `gold_disc_wall`, which shows gold records.

`web_data` shape:

```json
{"required":["prints"],"properties":{"prints":{"type":"array","minItems":1,"maxItems":5,"description":"the prints in the order the voice tells them; the first lies on the sand from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, at least 800 px wide and 960 px tall"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the print's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"title":{"type":"string","maxLength":30,"description":"the song, the work or the name the voice says over this print; it needs its own `title` event"},"foot":{"type":"string","maxLength":26,"description":"a year or a few words the voice says; it needs its own `foot` event"}}}}}}
```

Ids:
- print: prints[].id

Actions:
- `show` (targets: one print id): the camera goes on over the sand to the named print in a little over a second. The first print lies there by itself; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `title` (targets: one print id): the named print's title is pressed into the sand under it letter after letter in about a second and stays with its print. Put it on the word that says it
- `foot` (targets: one print id): the named print's smaller line is pressed into the sand under its title and stays with its print. Put it on its word

```json
{"template":"sea_prints","header":"Sea prints","web_data":{"prints":[{"id":"first","src":"sample:example-young.jpg","title":"Home Again","foot":"1962"},{"id":"second","src":"sample:example-later.jpg","title":"The Long Road","foot":"1964"}]},"animations":[{"animation":1,"events":[{"action":"title","targets":["first"]}]},{"animation":2,"events":[{"action":"foot","targets":["first"]}]},{"animation":3,"events":[{"action":"show","targets":["second"]},{"action":"title","targets":["second"],"at":0.6},{"action":"foot","targets":["second"],"at":0.8}]}]}
```

## `sea_sand`

Use for: a person's own words in the sea-and-daylight look: the photo fills the frame while the narrator leads in to the words; at `open` the sand of a beach comes up from the lower edge and buries the photo's lower part; at `print` the words are pressed into the sand letter after letter as the voice speaks them, then who said them. Tall video only. Needs one photo as the request's picture (`resource:<file>`). Other looks have `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, alone or with the one they speak of"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle while the photo still fills the frame, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"words":{"type":"string","maxLength":120,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks"},"who":{"type":"string","maxLength":30,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the photo draws back in about two seconds until it stands in the upper half, and dry sand comes up over its lower edge. Put it on the last words before the quotation
- `print` (targets: one of the names words and who): `words`: the words are pressed letter after letter over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name is pressed smaller under them

```json
{"template":"sea_sand","header":"Sea sand","web_data":{"src":"sample:example-photo.jpg","words":"I would do it all again.","who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"print","targets":["words"]}]},{"animation":3,"events":[{"action":"print","targets":["who"]}]}]}
```

## `sea_shore`

Use for: a singer's opening in the sea-and-daylight look: the portrait stands large in the sand of a beach from the first moment, while one wave runs back and leaves the sand under it smooth, dark and wet; into it the song (`song`) and the name (`name`) are pressed at their words and stay; at each `show` the next portrait comes softly in the first one's place. Tall video only. Needs one to three portraits as the request's pictures (`resource:<file>`), each face in the upper half. Other looks have `sound_bars`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":3,"description":"the portraits in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame, the chin above its middle"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"song":{"type":"string","maxLength":22,"description":"the best-known song, said over this portrait; it needs its own `song` event"},"name":{"type":"string","maxLength":22,"description":"the singer's name, said over this portrait; it needs its own `name` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one portrait id): the named portrait comes softly in the place of the one before it, in a second; the words in the sand stay. The first portrait stands there by itself; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `song` (targets: one portrait id): the song is pressed in large letters into the sand the wave has left, letter after letter, and stays to the scene's end. Put it on the word that says it
- `name` (targets: one portrait id): the name is pressed into the sand under the song, smaller, and stays. Put it on the word that says it

```json
{"template":"sea_shore","header":"Sea shore","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg","song":"Home Again"},{"id":"later","src":"sample:example-photo.jpg","name":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"song","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"name","targets":["later"]}]}]}
```

## `sea_steps`

Use for: a part of a life told as a walk, in the sea-and-daylight look: large photographs lie one behind the other on the sand of a beach, and at each `show` bare footprints go on beside them, step after step, while the camera follows them to the next one; a place and a year are pressed into the sand under their photograph (`place`, `year`). Fits a beginning, a family, a meeting, a journey, the later years. Tall video only. Needs one to eight photos as the request's pictures (`resource:<file>`). For a night or a danger that ends well use `sea_dawn`, for songs or works with a title `sea_prints`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":8,"description":"the photos in the order the voice tells them; the first lies on the sand from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, at least 720 px wide and 1020 px tall"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the photograph's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): bare footprints go on over the sand and the camera follows them to the named photo in about two seconds. Put it on the word the photo belongs to. The first photo lies there by itself; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place is pressed into the sand under it letter after letter in about a second, and stays with its photo. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year is pressed into the sand, smaller under its place or alone in larger numerals, and stays with its photo. Put it on the first word of the year

```json
{"template":"sea_steps","header":"Sea steps","web_data":{"photos":[{"id":"start","src":"sample:example-photo.jpg","year":1947},{"id":"band","src":"sample:example-young.jpg","place":"Lisbon"},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"year","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["band"]},{"action":"place","targets":["band"],"at":0.7}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `set_take`

Use for: the opening on one photo of an actor, in a film set's own things: the photo fills the tall frame inside a camera viewfinder's corner marks with a red lamp, soft at first; the focus pulls sharp (`focus`); a white clapperboard comes up under the chin (`slate`), a marker writes one row at each sentence's own word (`write`), and the board claps and drops away (`clap`). Needs one tall photo of the person as one of the request's pictures (`resource:<file>`), with at least a third of the frame's height free under the chin, and the box of the face, which you read off the photo. The rows hold what the voice says in this scene and nothing else: the best known role, the surprising fact, the name. Leave `focus` out to show the photo sharp from the first frame, and give `slate` at the second sentence to let the photo stand whole and uncovered through the first.

`web_data` shape:

```json
{"required":["src","face","rows"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall photo of the person that fills the frame; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo, from hairline to chin and ear to ear; the board comes up under its lower edge and never covers it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"rows":{"type":"array","minItems":1,"maxItems":3,"description":"the board's rows from top to bottom: each a small printed label and the words the marker writes after it at the row's `write`","items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"label":{"type":"string","maxLength":14,"description":"the small printed word at the row's start, as on a clapperboard (\"Known as\", \"As a boy\", \"Name\")"},"text":{"type":"string","maxLength":34,"description":"what the marker writes: a few words the voice says in this scene, in the voice's own words"},"big":{"type":"boolean","description":"writes this row large; give it to one row, the person's name"}}}}}}
```

Ids:
- row: rows[].id

Actions:
- `focus` (targets: none): the photo, soft and a little larger from the scene's start, pulls sharp as a hand turns a lens: it passes the face, comes back and rests. Put it on the first word of the scene; without it the photo is sharp from the first frame Event settings, optional: `seconds` (how long the focus takes, 1.1 s without it).
- `slate` (targets: none): the white clapperboard is pushed up into the frame under the chin, its arm open and its rows still empty after their printed labels; it stays, held a little crooked and swaying, until `clap`
- `write` (targets: one row id): the marker writes the named row's words after its label, in half a second. Put it on the word of the voice that the row holds
- `clap` (targets: none): the arm snaps shut with a short flash, the board stays a moment, then drops out of the frame, and the viewfinder's corner marks and lamp go; the photo stays to the scene's end

```json
{"template":"set_take","header":"Set take","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"rows":[{"id":"role","label":"Known as","text":"the ship's captain"},{"id":"name","label":"Name","text":"Ada Example","big":true}]},"animations":[{"animation":1,"events":[{"action":"focus","targets":[]},{"action":"slate","targets":[]},{"action":"write","targets":["role"]}]},{"animation":2,"events":[{"action":"write","targets":["name"]},{"action":"clap","targets":[]}]}]}
```

## `sheet_farewell`

Use for: the moment the voice tells that the singer the video is about died, in the sheet music look: the portrait is printed on a sheet of music; at `remember` the camera draws back, the portrait pales, and the name and the years are printed under it; at `song` a line of their song is printed under the notes, at `strike` a hand strikes one word of it out and at `write` writes another one over it. Tall video only, once in a video. Needs one photo of the person as the request's picture (`resource:<file>`), a calm portrait. Other light looks have `march_farewell`, `memorial_fade`, dark ones `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a calm portrait at least 1000 px wide; the sheet prints it with the face whole"},"name":{"type":"string","maxLength":28,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it"},"song":{"required":["text"],"description":"a short line of the person's song, or what it says, printed under the notes at `song`; with `out` and `in`, a hand changes one word of it as the person did","properties":{"text":{"type":"string","maxLength":26,"description":"the line as it was first sung, three to five words"},"out":{"type":"string","maxLength":12,"description":"one word of `text`, written as it stands there; it needs a `strike` event"},"in":{"type":"string","maxLength":12,"description":"the word the person sang in its place; it needs a `write` event"}}}}}
```

Ids:

Actions:
- `remember` (targets: none): the camera draws back from the face to the whole sheet, the portrait pales, and the name and the years are printed under it, all in about two and a half seconds. Put it on the words of the death
- `song` (targets: none): the line is printed under the notes in half a second. Put it on the word that names the song
- `strike` (targets: none): a line of ink goes through the word `out` in half a second. Put it on the words that say it was changed
- `write` (targets: none): the word `in` is written over the struck one in under a second. Put it on the words that say the new line

```json
{"template":"sheet_farewell","header":"Sheet farewell","web_data":{"src":"sample:example-later.jpg","name":"Ada Example","born":1931,"died":2019,"song":{"text":"my home and you","out":"and","in":"is"}},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":2,"events":[{"action":"song","targets":[]}]},{"animation":3,"events":[{"action":"strike","targets":[]},{"action":"write","targets":[],"at":0.4}]}]}
```

## `sheet_quote`

Use for: a singer's or musician's own words in the sheet music look: the portrait is printed on a sheet of music, the camera is close on the face while the narrator leads in to the words and draws back at `open`; at `write` the words are written in blue ink between the staves while the voice speaks them, then the name is printed under the portrait. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `march_quote`, `sound_quote`, `poster_quote`, and in the dark `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","lines"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, at least 1000 px wide; the sheet prints it with the face whole"},"lines":{"type":"array","minItems":1,"maxItems":5,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks, cut where a speaker would take a breath: three to five words to a line","items":{"type":"string","maxLength":28}},"who":{"type":"string","maxLength":30,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the camera goes from the face to the whole sheet in about two seconds. Put it on the last words before the quotation
- `write` (targets: one of the names words and who): `words`: the lines are written one after the other over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name is printed under the portrait

```json
{"template":"sheet_quote","header":"Sheet quote","web_data":{"src":"sample:example-photo.jpg","lines":["I would do","it all again."],"who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"write","targets":["words"]}]},{"animation":3,"events":[{"action":"write","targets":["who"]}]}]}
```

## `sheet_secret`

Use for: a singer or musician who hid something, in the sheet music look: a printed sheet of music lies on a wooden table in daylight with the person's portrait on it; the camera is close on the face first and draws back at `open`; a title and a name are printed onto the sheet (`title`, `name`), and at `reveal` warmth goes over the space between two staves and brown handwriting comes up that was not there before. For the opening, and once more for the moment the secret is told. Tall video only. Needs one portrait as the request's picture (`resource:<file>`). Other looks have `march_rise`, `poster_print`, and in the dark `stage_bar`.

`web_data` shape:

```json
{"required":["src","secrets"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a portrait at least 1000 px wide; the sheet prints it with the face whole"},"title":{"type":"string","maxLength":24,"description":"the song, as the voice says it; it needs its own `title` event"},"name":{"type":"string","maxLength":28,"description":"the person's name under the portrait, as the voice says it; it needs its own `name` event"},"secrets":{"type":"array","minItems":1,"maxItems":3,"description":"what was hidden, one line between two staves each, in the order the voice says them: short words the voice says in this scene","items":{"required":["id","text"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"text":{"type":"string","maxLength":24,"description":"the hidden words as a hand wrote them; they need their own `reveal` event"}}}}}}
```

Ids:
- secret: secrets[].id

Actions:
- `open` (targets: none): the camera goes from the face to the whole sheet in about two seconds. Put it early in the first sentence; left out, it draws back in time for the first words on the sheet
- `title` (targets: none): the title is printed at the head of the sheet in half a second. Put it on the words that say it, at least 1.5 seconds after `open`
- `name` (targets: none): the name is printed under the portrait in half a second. Put it on the word that says it
- `reveal` (targets: one hidden line's id): a warm light goes along the space between two staves in about a second and a half, and the named line comes up in brown handwriting behind it and stays. Put it on the first word that says it

```json
{"template":"sheet_secret","header":"Sheet secret","web_data":{"src":"sample:example-photo.jpg","title":"Home Again","name":"Ada Example","secrets":[{"id":"secret","text":"the airfields"}]},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"title","targets":[]},{"action":"name","targets":[],"at":0.5}]},{"animation":3,"events":[{"action":"reveal","targets":["secret"]}]}]}
```

## `sketch_strip`

Use for: the opening of a biography, or the moment right after it, that runs over the person's best known roles and scenes as sketches: a film strip of all the sketches runs up the frame and slows to stop on one (`run`). Needs three to twenty sketches among the request's pictures (`resource:<file>`), drawn for the video by the image model with every person seen from the back and generic scenes: the prompts never name the person, a character, a film, a ship, a uniform or a logo. For photos told one after another in time use `film_reel`.

`web_data` shape:

```json
{"required":["sketches"],"properties":{"look":{"type":"string","enum":["paper","negative"],"description":"`paper` shows each picture as it is; `negative` shows each as a frame of colour negative film held up to a bright light: light and dark turned around, the film's amber colour, soft, with little detail, so any picture reads as a memory"},"old_film":{"type":"boolean","description":"lays the wear of an old projected film over the whole scene: moving grain, thin scratches running down, dust specks, a warm light that flickers and now and then flares, and darker edges"},"sketches":{"type":"array","minItems":3,"maxItems":20,"description":"the sketches in the order the strip shows them","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a sketch drawn for this video; it is cut to a square round `focus_x` and `focus_y`, with every face the program finds on it whole"},"focus_x":{"type":"number","minimum":0,"maximum":100,"description":"percent of the sketch's width that stays in the middle of its film frame: 0 its left edge, 50 its middle"},"focus_y":{"type":"number","minimum":0,"maximum":100,"description":"percent of the sketch's height that stays in the middle of its film frame: 0 its top, 20 a face near the top"}}}}}}
```

Ids:
- sketch: sketches[].id

Actions:
- `run` (targets: one sketch id): a film strip of the sketches in a loop fills the middle of the frame and moves up at a pace the eye can follow (about two sketches a second, so a longer run passes more sketches, never faster), slowing to stop with the named sketch in the middle; it stays until the scene ends Event settings, optional: `seconds` (how long until it stops, 3 s without it).

```json
{"template":"sketch_strip","header":"Sketch strip","web_data":{"sketches":[{"id":"one","src":"sample:example-photo.jpg"},{"id":"two","src":"sample:example-photo.jpg"},{"id":"three","src":"sample:example-photo.jpg"},{"id":"four","src":"sample:example-photo.jpg"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":["three"]}]}]}
```

## `sound_bars`

Use for: the opening of a singer's or a band's story in the sound-picture look: the portrait fills the tall frame, cut into eighteen columns whose outer ones rise and fall a little with the voice while the face stands still; at `show` the columns uncover the next portrait from the top down; the best-known song and then the name jump up under the chin letter by letter (`song`, `name`). Also for a short scene that shows the person at two or three ages. Tall video only. Needs one to four tall portraits as the request's pictures (`resource:<file>`), the face in the upper half of each. In the concert-poster look use `poster_print`, in a dark look `stage_bar`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":4,"description":"the portraits in the order they are shown; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a portrait large enough to fill the tall frame, the face in its upper half"},"tint":{"type":"string","enum":["natural","violet","blue","teal","rose","lilac"],"description":"the clear colour that takes the place of the photo's black, for a black and white photo or a dark one from a stage; `natural`, or left out, for a colour photo in daylight"},"stage_light":{"type":"boolean","description":"true for a photo under stage light of a single colour (all red, all green): it is printed from its light alone, in `tint`"},"aim":{"required":["x","y"],"description":"the point of the portrait wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"song":{"type":"string","maxLength":22,"description":"the song the singer is best known for, on the portrait shown while the voice names it; it needs its own `song` event"},"name":{"type":"string","maxLength":22,"description":"the singer's or the band's name, on the portrait shown while the voice says it; it needs its own `name` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one portrait id): the columns uncover the named portrait from the top down in about a second and a half, the middle ones first. Put it at the start of the sentence it belongs to. The first portrait stands there by itself from the scene's start; name it in a `show` of the first animation when no word comes there
- `song` (targets: one portrait id): the song's title comes up under the chin of the named portrait, one letter after the other, and stays until the next portrait. Put it on the word that names the song
- `name` (targets: one portrait id): the name comes up under the chin of the named portrait in lemon yellow, one letter after the other, and stays. Put it on the word that says it

```json
{"template":"sound_bars","header":"Sound bars","web_data":{"photos":[{"id":"today","src":"sample:example-photo.jpg","song":"Summer Rain"},{"id":"young","src":"sample:example-young.jpg","tint":"violet"},{"id":"later","src":"sample:example-later.jpg","name":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"song","targets":["today"]}]},{"animation":2,"events":[{"action":"show","targets":["young"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"name","targets":["later"]}]}]}
```

## `sound_quote`

Use for: a person's own words in the sound-picture look: the photo fills the frame while the narrator leads in to the words; at `open` its lower edge is drawn up in twelve round columns, uneven like a sound and moving a little with the voice, over a clear coloured page; at `print` the words jump up there line by line as the voice speaks them, then who said them. Tall video only. Needs one photo as the request's picture (`resource:<file>`), wide or tall. In the concert-poster look use `poster_quote`, in a dark look `text_card` of kind quote.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words, alone or with the one they speak of"},"tint":{"type":"string","enum":["natural","violet","blue","teal","rose","lilac"],"description":"the clear colour that takes the place of the photo's black, for a black and white photo or a dark one from a stage; `natural`, or left out, for a colour photo in daylight"},"stage_light":{"type":"boolean","description":"true for a photo under stage light of a single colour (all red, all green): it is printed from its light alone, in `tint`"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle while the photo still fills the frame, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"page":{"type":"string","enum":["mint","lemon","sky","lilac"],"description":"the colours of the page the words stand on; left out: mint to lilac"},"words":{"type":"string","maxLength":120,"description":"the person's own words, exactly as the source gives them and as the voice speaks them, with no quotation marks"},"who":{"type":"string","maxLength":30,"description":"the name of the person who said the words"}}}
```

Ids:

Actions:
- `open` (targets: none): the photo draws back in a little more than a second until it stands across the top, its lower edge in round columns, and the coloured page comes free under it. Put it on the last words before the quotation
- `print` (targets: one of the names words and who): `words`: the words come up line by line over the time the voice speaks them, so put it at the start of the animation that speaks them; `who`: the name comes up under them in lemon yellow

```json
{"template":"sound_quote","header":"Sound quote","web_data":{"src":"sample:example-photo.jpg","page":"mint","words":"I would do it all again.","who":"Ada Example"},"animations":[{"animation":1,"events":[{"action":"open","targets":[]}]},{"animation":2,"events":[{"action":"print","targets":["words"]}]},{"animation":3,"events":[{"action":"print","targets":["who"]}]}]}
```

## `sound_rings`

Use for: a part of a life told over photos that fill the frame, in the sound-picture look: at each `show` the next photo runs out in rings from the face it shows, as a sound does in water, and the photo before it is gone; a place and a year stand curved on a ring under the face at their words and leave again (`place`, `year`). The calmest of the sound tools: fits a beginning, a family, a loss. Tall video only. Needs one to eight photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. The other sound tools change their photos in another way (`sound_string`, `sound_bars`), so two scenes in a row never look alike; for the same in a dark look use `footage_mix`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":8,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"tint":{"type":"string","enum":["natural","violet","blue","teal","rose","lilac"],"description":"the clear colour that takes the place of the photo's black, for a black and white photo or a dark one from a stage; another one for each photo that follows; `natural`, or left out, for a colour photo in daylight"},"stage_light":{"type":"boolean","description":"true for a photo under stage light of a single colour (all red, all green): it is printed from its light alone, in `tint`"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): the named photo runs out in rings over the one before it in about a second. Put it on the word the photo belongs to. The first photo comes by itself at the scene's start; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place comes up in white letters, curved like a ring, under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year comes up in lemon yellow, with its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"sound_rings","header":"Sound rings","web_data":{"photos":[{"id":"start","src":"sample:example-photo.jpg","tint":"violet","year":1947},{"id":"band","src":"sample:example-young.jpg","tint":"rose","place":"Lisbon"},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"year","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["band"]},{"action":"place","targets":["band"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `sound_string`

Use for: a part of a life told over photos that fill the frame, in the sound-picture look: at each `show` a plucked string in three colours runs across the frame, still swinging, and the next photo stands behind it, once from the right and once from the left; a place, a name and a year come up letter by letter under the face at their words and leave again (`place`, `year`). Fits a band that comes together, a break, or years that follow each other fast. Tall video only. Needs one to eight photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. The other sound tools change their photos in another way (`sound_rings`, `sound_bars`), so two scenes in a row never look alike; for the same in a dark look use `footage_mix`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":8,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"tint":{"type":"string","enum":["natural","violet","blue","teal","rose","lilac"],"description":"the clear colour that takes the place of the photo's black, for a black and white photo or a dark one from a stage; another one for each photo that follows; `natural`, or left out, for a colour photo in daylight"},"stage_light":{"type":"boolean","description":"true for a photo under stage light of a single colour (all red, all green): it is printed from its light alone, in `tint`"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"place":{"type":"string","maxLength":22,"description":"a place or a name the voice says over this photo; it needs its own `place` event"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; it needs its own `year` event"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): a swinging string runs across the frame in about a second and the named photo stands behind it. Put it on the word the photo belongs to. The first photo comes by itself at the scene's start; name it in a `show` of the first animation when no word comes there, since a scene's first animation needs an action
- `place` (targets: one photo id): the named photo's place or name comes up in white, one letter after the other, under the face, or over it when the face stands low, and leaves after about 3 seconds. Put it on the word that says it
- `year` (targets: one photo id): the named photo's year comes up in lemon yellow, under its place or alone in large numerals, and leaves after about 3 seconds. Put it on the first word of the year

```json
{"template":"sound_string","header":"Sound string","web_data":{"photos":[{"id":"start","src":"sample:example-photo.jpg","tint":"teal"},{"id":"band","src":"sample:example-young.jpg","tint":"rose","year":1961},{"id":"later","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["band"]},{"action":"year","targets":["band"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]}]}]}
```

## `sound_wave`

Use for: a singer's best-known songs in the sound-picture look: at `show` a photo of the song's time opens in twelve round columns, in the shape of a sound wave on a clear coloured page, their ends moving a little with the voice; the title jumps up under it letter by letter with its year (`title`), and a last line such as who wrote it or a number one at its own word (`foot`); the next song slides in with orange columns running past. Shows no record award. Tall video only. Needs one photo to a song as the request's pictures (`resource:<file>`), one to five songs. In the concert-poster look use `poster_wall`; to show gold and platinum records use `gold_disc_wall`.

`web_data` shape:

```json
{"required":["songs"],"properties":{"songs":{"type":"array","minItems":1,"maxItems":5,"description":"the songs in the order the voice names them","items":{"required":["id","src","title"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the singer or the band in the time of the song; it is shown nearly square, 1080 x 1140"},"title":{"type":"string","maxLength":32,"description":"the song's title, as the voice names it"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the song's own year"},"foot":{"type":"string","maxLength":20,"description":"a few words the voice says about the song: who wrote it, a number one, an award; it needs its own `foot` event"},"tint":{"type":"string","enum":["natural","violet","blue","teal","rose","lilac"],"description":"the clear colour that takes the place of the photo's black, for a black and white photo or a dark one from a stage; `natural`, or left out, for a colour photo in daylight"},"stage_light":{"type":"boolean","description":"true for a photo under stage light of a single colour (all red, all green): it is printed from its light alone, in `tint`"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the picture's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"page":{"type":"string","enum":["mint","lemon","sky","lilac"],"description":"the colours of the page, another one for each song; left out: the next one of the list"}}}}}}
```

Ids:
- song: songs[].id

Actions:
- `show` (targets: one song id): the page slides to the named song in about a second and its photo opens in the shape of a sound wave. Put it on the first word of the song's sentence. The first song opens at the scene's start when no `show` names it
- `title` (targets: one song id): the song's title comes up under the photo letter by letter, then its year. Put it on the word that names the song
- `foot` (targets: one song id): the named song's last line comes up beside its year. Put it on the words that say it

```json
{"template":"sound_wave","header":"Sound wave","web_data":{"songs":[{"id":"rain","src":"sample:example-young.jpg","tint":"violet","title":"Summer Rain","year":1965,"foot":"Number one"},{"id":"home","src":"sample:example-later.jpg","title":"Home","year":1988}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["rain"]},{"action":"title","targets":["rain"]}]},{"animation":2,"events":[{"action":"foot","targets":["rain"]}]},{"animation":3,"events":[{"action":"show","targets":["home"]},{"action":"title","targets":["home"]}]}]}
```

## `split_title`

Use for: a card between the parts of a video on the split screen of two contenders: the two halves in their colours, a white band across the middle with the part's number and its title in big type.

`web_data` shape:

```json
{"required":["title"],"properties":{"part":{"type":"string","maxLength":24},"title":{"type":"string","minLength":1,"maxLength":32},"line":{"type":"string","maxLength":60},"left_colour":{"type":"string","maxLength":9,"pattern":"^(primary|success|danger|warning|#[0-9a-fA-F]{6})?$"},"right_colour":{"type":"string","maxLength":9,"pattern":"^(primary|success|danger|warning|#[0-9a-fA-F]{6})?$"}}}
```

Ids:

Actions:
- `show` (targets: none): the two halves slide in, then the white band with the title grows across the middle Event settings, optional: `seconds` (how long it takes, 0.7 s without it).

```json
{"template":"split_title","header":"Split title","web_data":{"part":"Part 2","title":"The full detail","line":"What each model built, and how its app behaves"},"animations":[{"animation":1,"events":[{"action":"show"}]}]}
```

## `spotlight_photo`

Use for: one photo that stays on the screen while the voice says more than the photo shows, with no brush: the photo fills the tall frame and comes up out of the dark as a projector's lamp warms (`light_up`), then at the words that name a part of it (a face, a medal, a sign, a hand) the camera glides towards that part and a soft round light falls on it while the rest of the photo dims (`focus`); a documentary caption with a place and a year rises in a band low in the frame, or high when the face fills the low band (`label`); `wide` brings the camera back to the whole photo in even light. The photo never stands still: it pushes in slowly the whole time. The tool finds the faces itself: on a portrait whose face already fills the picture it never zooms in, only the light moves and the photo slowly draws back, so choose a photo that shows the chest or more when the scene is to zoom. It always covers the whole frame, never over a copy of itself: a photo that would have to be enlarged more than 2 times to cover it is refused, so choose a photo at least half the frame's size in both directions; past 1.25 screen pixels per photo pixel the camera does not zoom closer. Needs the photo as one of the request's pictures (`resource:<file>`) and the box of each part you focus on, which you read off the photo yourself. Fits the opening of a biography on the person's face, a portrait held while the voice tells who the person is, a photo of a place or a thing with two or three details the words name. For a group photo toured name by name use `face_tour`; for photos told one after another in time use `film_reel`; for a hand drawing on the photo use `brush_photo`.

`web_data` shape:

```json
{"properties":{"src":{"type":"string","description":"the one photo of the whole scene, `resource:<file>`: one of the request's pictures; the spot boxes are read off this very picture. Give either `src` (one photo for the scene) or `photos` (several, one after another)"},"photos":{"type":"array","minItems":2,"maxItems":6,"description":"use this in place of `src` to show several photos of the person one after another, each moving (several of the newest photos at a biography's opening): each photo starts at an animation, the first at animation 1, and comes up over the one before in a soft crossfade. Every photo fills the tall frame the way a single photo does, pushes in from its own start, and the camera starts wide on it. A spot's box is read off the photo that is on screen at the spot's `focus` or `label`","items":{"required":["src","from_animation"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures; the boxes of the spots shown on it are read off this very picture"},"thing":{"type":"string","minLength":1,"description":"with it this photo is shown in grey, `colour_thing` brings in the one thing that does not belong there in its one colour, and `natural_colours` gives the whole photo its own colours back, as in `footage_mix`. Made by `scripts/one-colour/make_thing.py`. It goes with `light` `none`"},"from_animation":{"type":"integer","minimum":1}}}},"light":{"enum":["spot","none"],"description":"`spot`: at a `focus` a soft round light falls on the part and the rest of the photo dims. `none`: the photo stays in full even light the whole time and a `focus` only moves the camera, a slow glide and push towards the part, like filmed footage of a place; give it no `light_up` then"},"tag":{"description":"how the year, date and name tag looks and where its top left corner stands in a tall frame; the same in every place tool (footage_mix, spotlight_photo, place_dive, screen_recording)","properties":{"look":{"enum":["plate","line","sign","bare"]},"left":{"type":"integer","minimum":0,"maximum":400},"top":{"type":"integer","minimum":0,"maximum":600}}},"spots":{"type":"array","maxItems":6,"description":"the parts of the photo the camera and the light can move to, each with its box in the photo; the events choose the order","items":{"required":["id","x","y","w","h"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"},"named_by":{"type":"string","maxLength":60,"description":"the words of the sentence spoken at the `focus` that name this part, copied from it word for word; the build refuses a focus without them unless the box is a face (`person`), since a camera that goes to a thing the voice does not name is a needless move"},"person":{"type":"boolean","description":"true when the box is a face: a card never stands on it"},"note":{"type":"string","maxLength":28,"description":"the few words a `label` event shows as a caption: `place, year` sets the place in small spaced capitals over the year in large numerals (\"Los Angeles, 2026\"); words with no comma show as one large line"}}}}}}
```

Ids:
- spot: spots[].id

Actions:
- `light_up` (targets: none): the photo comes up from black to full light, as a projector's lamp warms, while the camera already pushes in. Put it on the scene's first words; without it the photo is on from the first moment Event settings, optional: `seconds` (how long it takes, 1.4 s without it).
- `focus` (targets: one spot id): the camera glides towards the named box and closes in on it as far as the photo stays sharp, and a soft round light falls on it while the rest of the photo dims (with `light` `none` the photo stays in even light and only the camera moves); on a photo whose face already fills the picture only the light moves, and for a part of a face the camera stays on the whole face. Put it on the words that name the part Event settings, optional: `seconds` (how long the move takes, 1.2 s without it).
- `label` (targets: one spot id): the spot's `note` rises in as a documentary caption, a thin gold line, then the place in small spaced capitals and the year large, over a soft dark gradient, at the frame's left in the low band above the subtitles, or in the high band when the spot's box fills the low band more; it stays while the camera stays close, and a new caption takes the one before it away. With `place` `top_left` the note comes in instead as a tag in the top left corner (a dark plate with an accent bar, the same tag the other place tools draw), on one line as written, and goes the same way. A caption that would cover a face is set smaller, down to about half its size, until it stands clear. The build refuses one that still lies on a face: give the spot the whole face's box, so the caption takes the band the face leaves free, or choose `top_left` when the face stands low. Put it where the voice does not say the card's words
- `quote` (targets: none): the words of `text` come in over the photo on screen, in quotation marks on a see-through dark band at the bottom of the frame, and stay until the next photo comes or the next quote takes their place. Give it at the animation that speaks the quote, on the photo of the person who said it
- `colour_thing` (targets: none: it is the photo on screen, which has a `thing`): in the photo that stands in grey, the one thing (`thing`) takes its colour and keeps its light and dark; everything else stays grey. Put it on the word that names the thing Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `natural_colours` (targets: none: it is the photo on screen, which has a `thing`): the whole photo goes from grey to its natural colours, and the thing with it. Put it on the word at which one understands what was found Event settings, optional: `seconds` (how long it takes, 1.2 s without it).
- `wide` (targets: none): the card goes and the camera pulls back to the whole photo in even light: the words that sum the photo up, or the scene's last words Event settings, optional: `seconds` (how long the move takes, 1.2 s without it).

```json
{"template":"spotlight_photo","header":"Spotlight photo","web_data":{"src":"sample:example-poster.jpg","spots":[{"id":"face","x":0.395,"y":0.16,"w":0.115,"h":0.21,"person":true,"note":"age 38"},{"id":"title","x":0.16,"y":0.545,"w":0.385,"h":0.078,"note":"1971"}]},"animations":[{"animation":1,"events":[{"action":"light_up","targets":[]}]},{"animation":2,"events":[{"action":"focus","targets":["face"]},{"action":"label","targets":["face"]}]},{"animation":3,"events":[{"action":"focus","targets":["title"]}]},{"animation":4,"events":[{"action":"wide","targets":[]}]}]}
```

## `stage_3d`

Use for: what no camera can show of a real thing: a scanned skull or fossil that turns, a planet, a pill, a pipe or a rock that is cut open, a close look at the one part the voice names. The things are free 3D model files of the project (`resource:<file>.stl` or `.glb`) or simple shapes with a surface of bone, stone, metal, glass, flesh or clay, in the light of a photo studio. Choose it when one must go round a thing, into it or close to it; take a real photo or film when one shows the same. For people and cars in a street use `scene_3d`, for shapes that explain an idea on a board use `chalk_drawing`, for a map of the earth use `place_dive`. Never a person's face, and never a shape in the place of a thing people know by its look: find a free model of it.

`web_data` shape:

```json
{"required":["objects"],"properties":{"objects":{"type":"array","minItems":1,"maxItems":12,"description":"the things on the stage. One that no `show` names stands there from the scene's start. Things in the same place lie inside each other: the layers of a planet are balls of falling size at one place, and `cut` opens the outer ones","items":{"required":["id","size"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","minLength":1,"description":"a free 3D model of the real thing, `resource:<file>.glb` or `resource:<file>.stl`; its licence is credited like a photo's. Left out when `shape` is given"},"shape":{"type":"string","enum":["ball","box","cylinder","cone","capsule","ring","rock","turned","tube"],"description":"used when there is no `src`: `turned` is an outline turned round its upright axis (`profile`), `tube` runs along `points`"},"profile":{"type":"array","minItems":2,"maxItems":60,"description":"for `turned`: points [distance from the axis, height] from the foot to the top, in any unit; a distance of 0 closes it","items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":-1000,"maximum":1000}}},"points":{"type":"array","minItems":2,"maxItems":40,"description":"for `tube`: places [right, up, towards the viewer] it runs through, in any unit","items":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"number","minimum":-1000,"maximum":1000}}},"thick":{"type":"number","minimum":0.1,"maximum":500,"description":"for `tube`, in the unit of its `points`; 10 when left out"},"size":{"type":"number","minimum":0.1,"maximum":1000,"description":"in any unit, the same for all things: the viewer stands back until the whole stage is seen"},"wide":{"type":"number","minimum":0.05,"maximum":20,"description":"its breadth times this; 1 when left out"},"deep":{"type":"number","minimum":0.05,"maximum":20,"description":"its depth times this; 1 when left out"},"x":{"type":"number","minimum":-1000,"maximum":1000,"description":"its middle; 0 when left out"},"y":{"type":"number","minimum":-1000,"maximum":1000,"description":"its middle; 0 when left out"},"z":{"type":"number","minimum":-1000,"maximum":1000,"description":"its middle; 0 when left out"},"tilt":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"number","minimum":-360,"maximum":360},"description":"degrees it is turned round the axes right, up and towards the viewer before it is placed: a scan often lies on its side"},"material":{"type":"string","enum":["bone","tooth","stone","metal","gold","glass","flesh","clay","plastic","glow"],"description":"its surface; a model with pictures of its own keeps them when this is left out, one without them is bone, a shape is plastic"},"colour":{"type":"string","pattern":"^#[0-9a-fA-F]{6}$","description":"in place of the surface's own, for example to tell layers apart"}}}},"parts":{"type":"array","maxItems":6,"description":"places on the things, which `name` writes a name beside and `look` goes close to. At most three names in one scene","items":{"required":["id","of","text","at"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"of":{"type":"string","maxLength":24},"text":{"type":"string","minLength":1,"maxLength":28},"at":{"type":"array","minItems":3,"maxItems":3,"items":{"type":"number","minimum":-1,"maximum":1},"description":"right, up and towards the viewer, each from -1 to 1: 0 is the middle of the thing, 1 the edge of its box. It turns with the thing"}}}},"backdrop":{"type":"string","enum":["light","dark","blue"],"description":"a pale studio when left out; `dark` for a thing that is pale or glows, `blue` for what lies in water or the sky"},"stands":{"type":"boolean","description":"false lets the things float, such as a planet or a cell"},"tag":{"description":"how the date tag looks and where its top left corner stands in a tall frame, as in the photo tools; with the look `bare` the names beside the parts stand without a plate too","properties":{"look":{"enum":["plate","line","sign","bare"]},"left":{"type":"integer","minimum":0,"maximum":400},"top":{"type":"integer","minimum":0,"maximum":600}}},"when":{"type":"string","minLength":1,"maxLength":32,"description":"the month and the year, or the year, the voice says in this scene (`June 2026`): `when` shows it as the photo tools' tag in the top left corner. Never a part's name: a date belongs to no place on a thing"}}}
```

Ids:
- object: objects[].id
- part: parts[].id

Actions:
- `show` (targets: ids of objects): each one grows to its size in its place
- `hide` (targets: ids of objects): each one shrinks away
- `turn` (targets: ids of objects): each one turns round its upright axis and stays so
- `cut` (targets: ids of objects): a cut runs from the front to the middle of each one, its front half goes, and the cut face shows; a thing inside it that is not named stays whole
- `look` (targets: one id of an object or a part, or `whole` for the whole stage): the viewer goes there and stays; what it looks at stands in the middle of the picture
- `name` (targets: ids of parts): a line runs from each part to its name, which follows it and stays
- `when` (targets: none): the words of `when` come in as a tag in the top left corner, the same tag the photo tools draw, and stay to the scene's end. Put it on the words that say the date

```json
{"template":"stage_3d","header":"Stage 3d","web_data":{"objects":[{"id":"crust","shape":"ball","size":100,"material":"stone","colour":"#4f7f8c"},{"id":"mantle","shape":"ball","size":90,"material":"stone","colour":"#b5532f"},{"id":"core","shape":"ball","size":46,"material":"glow"}],"parts":[{"id":"shell","of":"crust","text":"Crust","at":[0,0.95,0]},{"id":"heart","of":"core","text":"Hot core","at":[0.3,0.1,0.9]}],"backdrop":"dark","stands":false},"animations":[{"animation":1,"events":[{"action":"turn","targets":["crust"],"degrees":120,"seconds":5}]},{"animation":2,"events":[{"action":"cut","targets":["crust","mantle"]},{"action":"name","targets":["shell"],"at":0.6}]},{"animation":3,"events":[{"action":"look","targets":["core"],"near":1.4},{"action":"name","targets":["heart"],"at":0.5}]}]}
```

## `stage_bar`

Use for: the opening of a singer's or a band's story on one portrait: the photo fills the tall frame and drifts slowly; under the chin a dark bar runs across the whole width (`bar`), its upper edge in the colour of the kind of music; on its left a small window shows the singer on stage, the camera travelling across one stage photo after the other; on its right the song the singer is best known for prints at its word, with a small line above it (`print` song), then an ornament of the kind of music and the name (`print` name). The words take the font, the ornament and the colours of the singer's kind of music (`genre`): rock, metal (with a skull), pop, soul, country or hip-hop. Needs one tall portrait with the face in its upper half and one to four photos of the singer on stage, all as the request's pictures (`resource:<file>`), and the box of the face, which you read off the portrait.

`web_data` shape:

```json
{"required":["src","face","genre","song","name","shots"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall portrait of the singer that fills the frame, the face in its upper half; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the singer's face in the portrait, from hairline to chin and ear to ear; the bar comes in under its lower edge and never covers it","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the words take its font, its ornament and its colours (metal has a skull, pop a heart, country a star)"},"kicker":{"type":"string","maxLength":24,"description":"a few small words above the song, in the colour of the kind of music"},"song":{"type":"string","maxLength":36,"description":"the song the singer is best known for, as the voice names it"},"name":{"type":"string","maxLength":30,"description":"the singer's or the band's name, as the voice says it"},"shots":{"type":"array","minItems":1,"maxItems":4,"description":"photos of the singer on stage, shown one after the other in the small window from `bar` to the scene's end, each sharing the time evenly","items":{"required":["src","from","to"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the singer performing; never the portrait itself"},"from":{"required":["x","y"],"description":"the point of the stage photo the window's camera starts on, in shares of its width and height","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"to":{"required":["x","y"],"description":"the point the window's camera travels to; end on the singer's face or hands","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}}}}}}}
```

Ids:

Actions:
- `bar` (targets: none): the dark bar slides in from the left across the whole width under the chin, its window already showing the first stage photo; the window's camera starts travelling. Put it on the first word that names the song
- `print` (targets: one of the names song and name): `song`: the small line and the song slide in beside the window; `name`: the ornament of the kind of music pops up and the name slides in under it. Put each on the word of the voice that says it

```json
{"template":"stage_bar","header":"Stage bar","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"genre":"rock","kicker":"Known for","song":"The Long Road Home","name":"Ada Example","shots":[{"src":"sample:example-young.jpg","from":{"x":0.4,"y":0.3},"to":{"x":0.5,"y":0.25}},{"src":"sample:example-later.jpg","from":{"x":0.6,"y":0.4},"to":{"x":0.45,"y":0.3}}]},"animations":[{"animation":1,"events":[{"action":"bar","targets":[]},{"action":"print","targets":["song"]}]},{"animation":2,"events":[{"action":"print","targets":["name"]}]}]}
```

## `stat_blocks`

Use for: measured values that must be read on a phone: a few colour blocks fill the whole screen one above the other (side by side in a wide frame), each with its label and one to three huge numbers that count up, the unit written under every number, the scene's title on top and a BEST tag on the block that wins: the speed of one model at three prompt sizes, the working time of two models, any 2 to 5 groups of 1 to 3 numbers (a wide frame fits five blocks with one number each best). The scene's title is written once at the top, with the blocks under it, so the viewer knows what the numbers are for; a heading in the data takes its place. Use it instead of a bar chart when the numbers matter more than the bars' lengths.

`web_data` shape:

```json
{"required":["blocks"],"properties":{"heading":{"type":"string","maxLength":40},"colour":{"type":"string","maxLength":9},"blocks":{"type":"array","minItems":2,"maxItems":5,"items":{"required":["id","numbers"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"label":{"type":"string","maxLength":36},"colour":{"type":"string","maxLength":9},"numbers":{"type":"array","minItems":1,"maxItems":3,"items":{"required":["unit"],"properties":{"value":{"type":"number"},"decimals":{"type":"integer","minimum":0,"maximum":3},"text":{"type":"string","maxLength":14,"description":"written in place of `value`: a number with its sign or unit (`45%`, `€5M`) counts up as `value` does, a text with no number or more than one (`5 h 35 min`) stands still"},"unit":{"type":"string","minLength":1,"maxLength":34}}}}}}},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- block: blocks[].id

Actions:
- `show` (targets: none): a heading, when the data gives one, drops in, and the blocks slide in one after another (from alternate sides in a tall frame, from below in a wide one); a scene with no show has every part there from its first frame Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `count` (targets: block ids; none for all): the numbers of each named block count up from 0 to their value Event settings, optional: `seconds` (how long it takes, 1.2 s without it).
- `focus` (targets: block ids): a frame in the scene's word colour (white, or near black when the scene's lightest block is too pale for white words) moves to the number being spoken about (or the block's whole row of numbers) and the other numbers dim
- `highlight` (targets: one block id): the named block gets a BEST tag and the other blocks dim; a block lit before goes back

```json
{"template":"stat_blocks","header":"Stat blocks","web_data":{"heading":"Speed of Qwen3.8 27B","colour":"#2563eb","blocks":[{"id":"short","label":"1,000 tokens in the prompt","numbers":[{"value":715,"unit":"tokens a second reading"},{"value":19.9,"unit":"tokens a second writing"}]},{"id":"long","label":"37,000 tokens in the prompt","numbers":[{"value":1286,"unit":"tokens a second reading"},{"value":17.7,"unit":"tokens a second writing"}]},{"id":"full","label":"133,000 tokens in the prompt","numbers":[{"value":909,"unit":"tokens a second reading"},{"value":13,"unit":"tokens a second writing"}]}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"count"}]},{"animation":3,"events":[{"action":"highlight","targets":["long"]}]}]}
```

## `state_machine`

Use for: the states something can be in (an order, a connection, a traffic light) and the events that move it from one to the next; mark the state the machine begins in with `kind` start (a traffic light begins in Red) and a state it ends in with `kind` end, give a state another shape, colour or dash a move that is rare, and set the look of the chart under `look`.

`web_data` shape:

```json
{"required":["states","transitions"],"properties":{"direction":{"enum":["right","down"]},"states":{"type":"array","minItems":2,"maxItems":8,"items":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","minLength":1,"maxLength":20},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"shape":{"enum":["start","step","decision","io"],"description":"the shape the state is drawn in; rounded when left out. A diamond for a state that decides (a choice), a box for a state that is plain work, a slanted box for a state that waits for input or hands output"},"kind":{"enum":["none","start","end"],"description":"start draws a small filled dot with an arrow into the state (a traffic light begins in Red, an order in New); end draws a double border round the state (Shipped, Closed); a machine has one start and may have several ends"}}}},"transitions":{"type":"array","maxItems":12,"items":{"required":["from","to","event"],"properties":{"from":{"type":"string"},"to":{"type":"string"},"event":{"type":"string","maxLength":14},"colour":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the move's arrow, so the failing way and the good way can be told apart; the look's grey when left out"},"dashed":{"type":"boolean","description":"true draws the move as a dashed line, for a rare or optional move; a solid line when left out"}}}},"text_size":{"enum":"<text_size>","description":"the size of every word of the chart (the states grow with them); `large` for a lesson watched on a phone, `small` for long state names"},"look":{"description":"how the chart is drawn; leave it out unless the lesson needs it: `lit_colour` danger for an alert state, a larger `dot_size` for a phone, `spacing` roomy for 3 states and tight for 8","properties":{"line_width":{"enum":["thin","normal","thick"],"description":"thin 2 px, normal 3 px, thick 5 px; thick for a lesson watched on a phone"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour the state the thing is in is lit in (danger for an error state); the look's highlight colour when left out"},"glow":{"type":"boolean","description":"false lights the current state by its colour alone, with no glow round it"},"dot_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the dot a `transition` action carries along the move; the look's highlight colour when left out"},"dot_size":{"enum":"<text_size>","description":"the size of the travelling dot: small 9 px, normal 14 px, large 22 px"},"hand_drawn":{"enum":["follow","always","never"],"description":"follow: wobbly lines in the whiteboard, chalkboard and blueprint looks only; always: wobbly in every look; never: clean lines in every look"},"spacing":{"enum":["tight","normal","roomy"],"description":"roomy for a machine of 3 states that looks lost in the frame, tight for 7 or 8 states; the chart is still shrunk to fit the frame"},"box_size":{"enum":"<text_size>","description":"the least size of a state and the room round its name; large for a machine of few short names"}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<text_size>`: `["small","normal","large"]`

Ids:
- state: states[].id
- transition: transitions[].from->to

Actions:
- `show` (targets: state or transition ids): draws each named part in the order named Event settings, optional: `seconds` (how long it takes, 0.8 s without it), `step` (gap between the parts, 0.8 s without it).
- `enter` (targets: one state id): the thing is now in this state: it lights up, the state before goes back
- `transition` (targets: one transition id): a dot travels along it, then its target state is entered

```json
{"template":"state_machine","header":"State machine","web_data":{"direction":"right","states":[{"id":"new","label":"New","kind":"start"},{"id":"paid","label":"Paid"},{"id":"shipped","label":"Shipped","style":"success","kind":"end"}],"transitions":[{"from":"new","to":"paid","event":"pay"},{"from":"paid","to":"shipped","event":"ship"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["new","new->paid","paid","paid->shipped","shipped"]},{"action":"enter","targets":["new"]}]},{"animation":2,"events":[{"action":"transition","targets":["new->paid"]}]}]}
```

## `svg_drawing`

Use for: one simple picture (a sticker, a cartoon animal, an icon, a logo) redrawn as a sharp drawing in named parts: the parts are drawn on one by one while the narrator introduces the thing, and a part moves when the words name it (the mouth bites, the tail wiggles, the eye pulses). The model server's Unlimited SVG makes the drawing, about two minutes the first time; it is kept, so the same picture is drawn once. Never a photo, a busy scene or a page of text: the drawing would be wrong or misspelled.

`web_data` shape:

```json
{"required":["src"],"properties":{"src":{"type":"string","minLength":1,"description":"the picture the drawing is made from, named like any picture: `object:<1 or 2 everyday words>` (the 3D library: `object:t-rex`), `make:<1 to 4 plain words>` (an image model draws it), or `resource:<file name>` (the owner's own picture); one simple thing on a plain background, never a photo of a place"},"parts":{"type":"array","maxItems":8,"items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":30,"description":"the part of the drawing: its own name or a word only that name holds (`tail` for `body-and-tail`); a word no part holds is refused with the drawing's list of parts, so name one of them then"}}}},"keep_background":{"type":"boolean","description":"true keeps the white sheet the drawing is made on; left out, the drawing stands on the look's background"}}}
```

Ids:
- part: parts[].id

Actions:
- `build` (targets: part ids, or none for every part of the drawing in the order it is painted): each part is drawn on (its outline along its length, then its colour) or pops in, one after another; a drawing with a build action starts empty Event settings, optional: `seconds` (how long one part takes, 0.8 s without it).
- `move` (targets: part ids): the named parts move together: wiggle rocks, bounce lifts, pulse grows, open turns on the top left corner like a mouth that bites Event settings, optional: `seconds` (how long one move takes, 0.4 s without it).
- `hide` (targets: part ids): the named parts fade out

```json
{"template":"svg_drawing","header":"Svg drawing","web_data":{"src":"object:t-rex","parts":[{"id":"tail","name":"tail"},{"id":"eye","name":"eye"}]},"animations":[{"animation":1,"events":[{"action":"build"}]},{"animation":2,"events":[{"action":"move","targets":["tail"],"motion":"wiggle","times":3}]},{"animation":3,"events":[{"action":"move","targets":["eye"],"motion":"pulse"}]}]}
```

## `terminal`

Use for: a terminal session: a command typed letter by letter, then what it prints.

`web_data` shape:

```json
{"required":["lines"],"properties":{"title":{"type":"string","maxLength":40},"prompt":{"type":"string","maxLength":4},"lines":{"type":"array","minItems":1,"maxItems":10,"items":{"required":["id","kind","text"],"properties":{"id":{"type":"string"},"kind":{"enum":["command","output","error"]},"text":{"type":"string","minLength":1,"maxLength":60}}}}}}
```

Ids:
- line: lines[].id

Actions:
- `type` (targets: line ids): the named lines play in the order named: a command is typed over the animation; an output or error line appears whole after it; a command types at 18 letters a second and a pause of 0.35 s follows it, an output fades in over 0.25 s and a pause of 0.3 s follows it, all of it faster when the animation is too short for its lines (the settings How long a line takes and Pause after a line replace those numbers for every line of the event)
- `highlight` (targets: line ids): marks the named lines with an accent band; the ones marked before go back Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"terminal","header":"Terminal","web_data":{"title":"bash — my-site","prompt":"$","lines":[{"id":"c1","kind":"command","text":"git status"},{"id":"o1","kind":"output","text":"modified:   index.html"}]},"animations":[{"animation":1,"events":[{"action":"type","targets":["c1","o1"]}]},{"animation":2,"events":[{"action":"highlight","targets":["o1"]}]}]}
```

## `text_card`

Use for: a card of words: a quote, a definition, a myth stamped and corrected, or a quiz question with its answer revealed.

`web_data` shape:

```json
{"required":["kind"],"properties":{"kind":{"enum":["quote","definition","myth_fact","quiz"]},"text":{"type":"string","maxLength":180},"author":{"type":"string","maxLength":40},"face":{"required":["src"],"description":"quote: a photo of the person who said the words; it comes at the scene's start, before the words, so the voice can lead into the quote over the face. In a tall video it fills the whole frame and moves up as the words come in large under it, so give a tall photo, head and shoulders, at least 540 pixels wide; in a wide video it fills the whole frame and then keeps the left part as the words come in large beside it, so give a photo at least 430 pixels wide and 540 tall; a smaller one shows round above the words. Leave it out only when no free photo of that person exists","properties":{"src":{"type":"string","description":"`resource:<file>` (a picture of the request) or `photo:<the person's name>`"},"focus":{"type":"number","minimum":0,"maximum":100,"description":"which part of the photo is kept where it is cut: 0 its top, 50 its middle, 25 a face near the top; 30 when left out"}}},"term":{"type":"string","maxLength":24},"word_kind":{"type":"string","maxLength":20},"meaning":{"type":"string","maxLength":160},"example":{"type":"string","maxLength":120},"claim":{"type":"string","maxLength":120},"fact":{"type":"string","maxLength":160},"myth_word":{"type":"string","maxLength":12},"fact_word":{"type":"string","maxLength":12},"question":{"type":"string","maxLength":90},"choices":{"type":"array","minItems":2,"maxItems":4,"items":{"type":"string","maxLength":30}},"answer":{"type":"integer","minimum":0,"maximum":3,"description":"the place of the right answer among the answers to pick from, the first answer being 0"}},"allOf":[{"if":{"properties":{"kind":{"const":"quote"}},"additionalProperties":true},"then":{"required":["text","author"]}},{"if":{"properties":{"kind":{"const":"definition"}},"additionalProperties":true},"then":{"required":["term","meaning"]}},{"if":{"properties":{"kind":{"const":"myth_fact"}},"additionalProperties":true},"then":{"required":["claim","fact"]}},{"if":{"properties":{"kind":{"const":"quiz"}},"additionalProperties":true},"then":{"required":["question","choices","answer"]}}],"additionalProperties":true}
```

Ids:

Actions:
- `show` (targets: none): the card and its first part (the quote, the term, the claim, the question with its choices) Event settings, optional: `seconds` (how long a part takes, 0.5 s without it), `step` (gap between the parts, 0.15 s without it).
- `author` (targets: none): quote: the author appears Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `meaning` (targets: none): definition: the meaning appears Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `example` (targets: none): definition: the example appears Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `stamp` (targets: none): myth_fact: a stamp (MYTH, written in the video's language) lands on the claim, which fades Event settings, optional: `seconds` (how long the stamp takes, 0.35 s without it).
- `fact` (targets: none): myth_fact: the true statement appears Event settings, optional: `seconds` (how long a part takes, 0.5 s without it), `step` (gap between the parts, 0.15 s without it).
- `think` (targets: none): quiz: a bar runs down over the animation
- `reveal` (targets: none): quiz: the right choice turns green, the others fade Event settings, optional: `seconds` (how long it takes, 0.4 s without it).

```json
{"template":"text_card","header":"Text card","web_data":{"kind":"myth_fact","claim":"Incognito mode hides you from your internet provider.","fact":"It only keeps history off your own device."},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"stamp"}]},{"animation":3,"events":[{"action":"fact"}]}]}
```

## `thread_cloth`

Use for: a part of a story told over photos, in the red-thread look: each photo is printed on linen, fills the tall frame and is sewn to the next one; at each `show` the camera goes over the seam to the right or down, with no blur. On each photo a thread shows what the sentence tells, at its word (`sew`): it writes a name, stitches a year or a place, draws a person, two people hand in hand, a heart, a star, a bow tied from two loose ends, a cross, an envelope, follows the outline of a thing in the photo, falls as rain, or is pulled tight and tears (`tear`) when something fails. Tall video only. Needs one to sixteen photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For a film clip use `footage_mix`; for photos with no thread use `footage_mix` or `year_ruler`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":16,"description":"the photos in the order the voice tells them; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height; every face is kept whole. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"way":{"type":"string","enum":["right","down"],"description":"the side of the photo before that this one is sewn to; left out: two to the right, then one down. The first photo has none"},"items":{"type":"array","maxItems":6,"description":"the things the thread sews on this photo, each at its own word; none on a photo that says enough alone","items":{"required":["id","kind"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"kind":{"type":"string","enum":["stitched","written","band","person","pair","heart","star","bow","ring","cross","envelope","rays","line","rain","tear"],"description":"`stitched`: a year, a number or a place in sewn letters; `written`: a name or one short word written by the thread in one go; `band`: a title of up to about 30 letters on a band that slides in; `line`: along `points`, to follow the outline of a thing in the photo or to be a wire or a cord; `rain`: short stitches fall over the whole photo and keep off faces; `tear`: a thread across the whole width that is pulled tight at `sew` and tears at `tear`; the others are figures"},"text":{"type":"string","maxLength":34,"description":"for `stitched`, `written` and `band`: words the voice says at this moment"},"x":{"type":"number","minimum":0,"maximum":1,"description":"the middle of the thing, as a share of the frame's width; for `tear` the place where it tears. Left out: 0.5"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the middle of the thing, as a share of the frame's height; 0.13 to 0.78 is free on a phone. Left out: 0.68"},"width":{"type":"number","minimum":0.1,"maximum":1,"description":"the width of the thing as a share of the frame's width; left out: the usual size of its kind"},"colour":{"type":"string","enum":["red","navy","cream"],"description":"left out: stitched letters and rain take cream on a dark photo and navy on a light one by themselves, and everything else is red"},"filled":{"type":"number","minimum":0.1,"maximum":1,"description":"for a `heart` with a `fill` action: 0.5 fills its left half"},"points":{"type":"array","minItems":2,"maxItems":40,"description":"for `line`: the points a soft line runs through, in shares of the frame, read on the photo as it fills the frame","items":{"required":["x","y"],"properties":{"x":{"type":"number","minimum":-0.1,"maximum":1.1},"y":{"type":"number","minimum":-0.1,"maximum":1.1}}}},"lead":{"type":"string","enum":["none","in","on","both"],"description":"`in`: the thread comes over the seam from the photo before and begins this thing; `on`: it runs on over the next seam just before the camera follows it. For a figure, a line or a written word; left out: none"}}}}}}}}}
```

Ids:
- photo: photos[].id
- item: photos[].items[].id

Actions:
- `show` (targets: one photo id): the camera goes over the seam to the named photo in about a second, to the right or down, and starts a little before the word. Put it on the word the photo belongs to. The first photo is there from the scene's start; name it in a `show` of the first animation when nothing is sewn on it there, since a scene's first animation needs an action
- `sew` (targets: one item id): the thread sews the named thing in half a second to about two and a half, by its length, and it stays on its photo. Put it a little before the word that says it, between its photo's `show` and the next one
- `tear` (targets: one item id of the kind tear): the thread pulled across the photo by its `sew` trembles, its fibres open, it tears and springs back to both sides. Put it on the word that says what failed or ended, at least a second after its `sew`
- `shake` (targets: one item id of the kind line): the named line trembles for a little more than a second, as a telephone's cord when it rings. Put it on the word that says it
- `fill` (targets: one item id of the kind heart): threads fill the named heart side by side from the top down in about a second, all of it or its part `filled`. Put it on the word that says how much

```json
{"template":"thread_cloth","header":"Thread cloth","web_data":{"photos":[{"id":"start","src":"sample:example-young-tall.jpg","items":[{"id":"name","kind":"written","text":"Ada Example","y":0.7,"lead":"on"}]},{"id":"help","src":"sample:example-later-tall.jpg","way":"right","items":[{"id":"tie","kind":"bow","y":0.68}]},{"id":"loss","src":"sample:example-young-tall.jpg","way":"down","items":[{"id":"year","kind":"stitched","text":"1961","y":0.62},{"id":"thread","kind":"tear","x":0.55,"y":0.72}]}]},"animations":[{"animation":1,"events":[{"action":"sew","targets":["name"],"at":0.1}]},{"animation":2,"events":[{"action":"show","targets":["help"]},{"action":"sew","targets":["tie"],"at":0.3}]},{"animation":3,"events":[{"action":"show","targets":["loss"]},{"action":"sew","targets":["year"],"at":0.3},{"action":"sew","targets":["thread"],"at":0.35},{"action":"tear","targets":["thread"],"at":0.7}]}]}
```

## `thread_quote`

Use for: the opening of a video that starts on a person's own words, in the red-thread look: the photo is printed on linen, fills the tall frame and runs out into bare linen under the chin; from `sew` on, a needle stitches the words there large, each word while the voice says it. One word can be underlined by a thread that tears (`torn_word`: what went wrong) and one by a thread that holds and leads on into the story (`held_word`). No subtitles are burned over this scene, so the words stand once on the screen. Tall video only. Needs one tall photo of the person as one of the request's pictures (`resource:<file>`), with room under the chin, and the words as they are spoken. In any other look use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall photo of the person who said the words, the head in its upper half; the program finds the face itself"},"aim":{"required":["x","y"],"description":"the point of the photo wanted in the frame's middle, in shares of its width and height, for a photo that shows no face. Left out: the largest face","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"words":{"type":"string","minLength":2,"maxLength":160,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks: it is stitched word by word as it is spoken. Never a lead-in sentence the narrator says before the words"},"torn_word":{"type":"string","maxLength":24,"description":"one word of the quotation that names what went wrong: it is stitched in red, and the thread under it tears. Leave it out when no word says that"},"held_word":{"type":"string","maxLength":24,"description":"one word of the quotation that names what mattered: it is stitched in red, and the thread under it holds; under the quotation's last word it runs on out of the picture into the story. Leave it out when no word carries the quotation"},"still":{"type":"boolean","description":"true for the cloth that brings the words back at the end of the video: they stand whole from the first moment on the same photo as the opening, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `sew` (targets: none): the needle stitches the person's words into the linen one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"thread_quote","header":"Thread quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great.","torn_word":"famous","held_word":"great"},"animations":[{"animation":1,"events":[{"action":"sew","targets":[]}]}]}
```

## `tour_photos`

Use for: the events of a singer's life in time order (in any other video two photos at most: each `stop` after the first is the wind effect, constitution rule 37), one photo to an event, as the stops of a tour:each photo fills the tall frame while the camera travels slowly across it, from one point to another, held so every face the program finds on the photo stays whole or wholly out of the frame (when not all fit, the face nearest `from` is kept; a photo whose kept face cannot fit is refused by name); at each `stop` a fast sideways move with a blur brings the next photo, and a backstage pass on its strap drops in from the top edge with the year and the place, swings, and is pulled up again about three seconds later, so nothing with the date stays on a photo. The pass's year and place take the font of the singer's kind of music (`genre`), and its strap the colour of it. Needs two to eight photos as the request's pictures (`resource:<file>`), each with the year and the place the voice tells over it; a photo over which the voice tells neither gets no pass.

`web_data` shape:

```json
{"required":["genre","stops"],"properties":{"genre":{"type":"string","enum":["rock","metal","pop","soul","country","hiphop"],"description":"the singer's kind of music; the pass's words take its font and its strap its colour"},"stops":{"type":"array","minItems":2,"maxItems":8,"description":"the photos in time order, one to an event; every one gets its own `stop`, the first one on the scene's first word","items":{"required":["id","src","from","to"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event that fills the tall frame"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the voice says over this photo, never the year the photo was taken; left out when the voice says no year over it"},"place":{"type":"string","maxLength":22,"description":"the place of this event, as the voice names it; left out when the voice names none"},"from":{"required":["x","y"],"description":"the point of the photo in the frame's middle when the stop starts, in shares of its width and height","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}},"to":{"required":["x","y"],"description":"the point in the frame's middle when the stop ends; keep the face in the frame all the way","properties":{"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1}}}}}}}}
```

Ids:
- stop: stops[].id

Actions:
- `stop` (targets: one stop id): a fast sideways move brings the named stop's photo, the camera starts travelling across it, and the backstage pass falls in on its strap from the top edge with the stop's year and place, swings, and is pulled up out of the frame about three seconds later. Put it on the word that starts the event; the first stop's photo is on screen from the scene's start

```json
{"template":"tour_photos","header":"Tour photos","web_data":{"genre":"rock","stops":[{"id":"born","src":"sample:example-photo.jpg","year":1946,"place":"Lisbon","from":{"x":0.5,"y":0.35},"to":{"x":0.5,"y":0.55}},{"id":"band","src":"sample:example-photo.jpg","year":1970,"place":"London","from":{"x":0.45,"y":0.4},"to":{"x":0.5,"y":0.3}}]},"animations":[{"animation":1,"events":[{"action":"stop","targets":["born"]}]},{"animation":2,"events":[{"action":"stop","targets":["band"]}]}]}
```

## `train_farewell`

Use for: the moment the voice tells that the person the video is about died, in the night train look: the train rolls into a dark tunnel for two seconds, one more lamp brings the last photo; at the words of the death (`remember`) the colours leave the photo and the carriage's three lamps go out one after the other while the face stays in the light, and in the dark under it the name, the years (born to died) and the place come; after that up to two more photos (the funeral, a friend, the grave) may come at their `show`, while the name stays. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), with room under the chin. Fits only the death of the video's own person, once in a video; in the jewel case look use `jewel_farewell`, in the comic look `comic_farewell`, in a light look `memorial_fade`, in a dark look with no train `memorial_photo`.

`web_data` shape:

```json
{"required":["src","name","died"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person that fills the tall frame, the face in its upper part: the photo stays in the light in the upper half of the frame"},"name":{"type":"string","maxLength":40,"description":"the person's name as the video calls them"},"born":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person was born; give it only when the voice says that year in this scene or the video has said it (a year on the screen is a year the voice says)"},"died":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year the person died, as the voice says it in this scene"},"place":{"type":"string","maxLength":28,"description":"where the person died, when the voice says it"},"photos":{"type":"array","minItems":1,"maxItems":2,"description":"up to two photos for the sentences after the death, in the order they come","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame (at least 540 x 960); what it shows stands in its upper half"},"name":{"type":"string","maxLength":40,"description":"the name of the person on this photo when it is somebody else than the one who died (a friend, a child): it stands under the photo in place of the name and the years, which come back with the next photo. Left out on a photo of the one who died, a grave or a place"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `remember` (targets: none): the colours leave the photo and the dark rises from below while the carriage's three lamps go out one after the other; then the name, the years and the place come one after the other and stay to the scene's end. Put it on the words of the death; the scene's first three seconds belong to the tunnel and the photo's coming, so one that stands sooner waits for them. The words come in the last third of its seconds, so leave at least 3 seconds of the scene after them Event settings, optional: `seconds` (how long the light takes to go, 3.2 s without it).
- `show` (targets: one photo id): the named photo comes over the photo before it, grey as that one, in the light of one more lamp, while the name and the years stay; a photo with a `name` of its own stands over that name instead. Put it on the word that starts what the photo shows, after the `remember` has ended; the page refuses one that comes sooner

```json
{"template":"train_farewell","header":"Train farewell","web_data":{"src":"sample:example-photo.jpg","name":"Ada Example","born":1931,"died":2019,"place":"Lisbon","photos":[{"id":"friend","src":"sample:example-later.jpg"}]},"animations":[{"animation":1,"events":[{"action":"remember","targets":[]}]},{"animation":3,"events":[{"action":"show","targets":["friend"]}]}]}
```

## `train_life`

Use for: the events of a life or of one part of it in time order, one photo to an event, in the night train look: every event is a station whose photo fills the window in the light of its lamp, with its year on an enamel sign that hangs from above and its place on a second sign under it; at each `show` the next photo comes over the one before in the light of the next lamp. The train itself is not seen here: in this look it rides past once in a video, at the death (`train_farewell`). Tall video only. Needs two to eight photos as the request's pictures (`resource:<file>`), each with the year the voice says over it, if it says one. In the jewel case look use `jewel_necklace`, in a paper look `popup_life`, in a light look `year_ruler`, in the comic look `comic_page`, in a dark look with no train `film_reel`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":8,"description":"the photos in time order, one to an event; the first is on screen from the scene's start","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event, large enough to fill the tall frame (at least 540 x 960); a wide photo is cut tall around its subject first"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; left out when the voice says no year there, and the station then has no year"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its second sign: one the voice says over this photo or leaves out, never the sentence's own words"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): the named event's photo comes over the photo before it in the light of its lamp, clear after about two seconds; its year's sign runs in right after. Put it on the word that starts the event. The first event's photo is there from the scene's start; a `show` on it brings its year in at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said)
- `caption` (targets: one frame id): the named event's second sign with its place or name runs in under the year and leaves before the next photo comes. Put it on the word that names the place or the person

```json
{"template":"train_life","header":"Train life","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon"},{"id":"break","src":"sample:example-young.jpg","year":1967},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"caption","targets":["later"]}]}]}
```

## `train_photo`

Use for: one to six photos that each fill the tall frame in the night train look, the opening on the person's face above all: a lamp comes near in the dark, its light crosses the wet glass from right to left, the few raindrops go and the photo stands clear, then it comes slowly closer; the next photo comes in the light of the next lamp at its `show`; a name or a place runs in as an enamel station sign at its `caption`. Tall video only. Needs photos as the request's pictures (`resource:<file>`), each large enough to fill the tall frame. For a life's events in time order use `train_life`; for a photo that a part of needs a closer look, `spotlight_photo`.

`web_data` shape:

```json
{"required":["photos"],"properties":{"photos":{"type":"array","minItems":1,"maxItems":6,"description":"the photos in the order they come; the first comes as the scene starts","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, large enough to fill the tall frame (at least 540 x 960); a wide photo is cut tall around its subject first"},"caption":{"type":"string","maxLength":22,"description":"a name or a place for the photo's station sign, as the voice says it; it shows only at its own `caption` event. Never another phrase of the sentence, a summary or a mood (`A contract`), and a name only on a photo of that person; most photos need none"}}}}}}
```

Ids:
- photo: photos[].id

Actions:
- `show` (targets: one photo id): a lamp passes from right to left and its light brings the named photo over the photo before it, first behind a misted glass, clear after about two seconds. The first photo comes as the scene starts; its `show` stands on the scene's first word. Put it on the word that starts what the photo shows
- `caption` (targets: one photo id): an enamel station sign with the named photo's name or place runs in from the right with the train's last metres and stands until the next photo comes; it stands low in the frame, above the subtitles, or higher when a face stands there. Put it on the word that says the name

```json
{"template":"train_photo","header":"Train photo","web_data":{"photos":[{"id":"young","src":"sample:example-young.jpg"},{"id":"later","src":"sample:example-later.jpg","caption":"Ada Example"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["young"]}]},{"animation":2,"events":[{"action":"show","targets":["later"]}]},{"animation":3,"events":[{"action":"caption","targets":["later"]}]}]}
```

## `train_quote`

Use for: the person's own words in the night train look: their photo fills the window in a station's light while the voice leads into the quote; at `show` a printed paper ticket slides up from the sill, the conductor's hole is punched, and the words come on it line by line, the face above it. Tall video only. Needs the exact words and one photo of the person who said them as one of the request's pictures (`resource:<file>`), the face in its upper half with room under the chin. In the jewel case look use `jewel_quote`, in the comic look `comic_quote`; for words with no photo, or in another look, `text_card`.

`web_data` shape:

```json
{"required":["src","text"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of the person who said the words, large enough to fill the tall frame (at least 540 x 960), the chest under the face: the ticket covers the frame's lower half"},"text":{"type":"string","minLength":8,"maxLength":180,"description":"the person's exact words, without quotation marks: the ticket writes them itself"}}}
```

Ids:

Actions:
- `show` (targets: none): the ticket slides up from the window's sill, is punched, and from about 0.7 seconds on the words come in line by line over the event's seconds; all stay to the scene's end. Put it on the lead-in's last words, just before the quote is spoken, and give `seconds` about the time the quote takes to be spoken Event settings, optional: `seconds` (how long the lines take to come in, 2.4 s without it).

```json
{"template":"train_quote","header":"Train quote","web_data":{"src":"sample:example-photo.jpg","text":"I never learned to stand still, and I never wanted to."},"animations":[{"animation":1,"events":[{"action":"show","targets":[]}]}]}
```

## `train_roles`

Use for: the opening run over a person's best known roles in the night train look, with no words and only the music: a red carriage rolls past a wet platform at night, in each lit window stands the thing of one role (a crown, a pair of scales, a rocket), the train slows, and it stands with the last window, the best known role, in the middle. Tall video only. Needs four to eight things made for this video as the request's pictures (`resource:<file>`), each a solid real-looking object on a clear ground, in the order their windows pass, the best known role last. One animation with empty words; in the jewel case look use `jewel_roles`, in a paper look `popup_roles`, in a light look `role_run`, in the comic look `comic_roles`, in a dark look `sketch_strip`.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":4,"maxItems":8,"description":"the things in the order their windows pass, the best known role last: the train stands at its window","items":{"required":["id","src"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a PNG of about 1200 x 1200 pixels with one solid thing of the role on a clear (see-through) ground, seen from the front and lit warm from above; the page cuts off the clear edge, sets the thing on the window's floor and puts the curtains in front of it"}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `run` (targets: none): the scene comes out of the dark on the moving train, window after window passes from left to right, the train slows and stands with the last window in the middle when the run's seconds are over; the camera then comes to rest and the window stays to the scene's end. Six windows in 4 seconds is the pace the eye can follow Event settings, optional: `seconds` (how long until the train stands, 4 s without it).

```json
{"template":"train_roles","header":"Train roles","web_data":{"frames":[{"id":"first","src":"sample:example-photo.jpg"},{"id":"second","src":"sample:example-young.jpg"},{"id":"third","src":"sample:example-later.jpg"},{"id":"fourth","src":"sample:example-young.jpg"}]},"animations":[{"animation":1,"events":[{"action":"run","targets":[]}]}]}
```

## `transcript_quote`

Use for: the opening of a video that starts on a person's own words, once in a video: the photo fills the tall frame and pushes in slowly; at the quote's first word a card of paper in the photo's own tone comes up under the chin with a large quotation mark in the accent colour (`mark`), and the person's words are written on it large, each word coming in as the voice says it, all of them in before the scene's last line ends. No subtitles are burned over this scene, so the words stand once on the screen, on the card. Needs one tall photo of the person as one of the request's pictures (`resource:<file>`), with room under the chin, the box of the face, which you read off the photo, and the words as they are spoken.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a tall photo of the person who said the words, filling the frame; the face box is read off this very picture"},"face":{"required":["x","y","w","h"],"description":"the box of the person's face in the photo, from hairline to chin and ear to ear; the card comes up under its lower edge and never covers it. Leave it out only for a photo that shows no face: the card then takes the room its words need","properties":{"x":{"type":"number","minimum":0,"maximum":1,"description":"the box's left edge, as a share of the photo's width"},"y":{"type":"number","minimum":0,"maximum":1,"description":"the box's top edge, as a share of the photo's height"},"w":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's width, as a share of the photo's width"},"h":{"type":"number","minimum":0.02,"maximum":1,"description":"the box's height, as a share of the photo's height"}}},"words":{"type":"string","minLength":2,"maxLength":160,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks: the card writes it large, word by word as it is spoken. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the card that brings the words back at the end of the video: it stands whole from the first moment on the same photo as the opening, nothing rises, no word comes in, the photo does not move, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `mark` (targets: none): a card of paper in the photo's own tone comes up under the chin with a large quotation mark in the accent colour, and the person's words come in on it one by one, as they are spoken, to the scene's last line; the card stays to the scene's end. Put it on the quote's first word

```json
{"template":"transcript_quote","header":"Transcript quote","web_data":{"src":"sample:example-photo.jpg","face":{"x":0.395,"y":0.16,"w":0.115,"h":0.21},"words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"mark","targets":[]}]}]}
```

## `transform_plane`

Use for: a linear algebra lesson where a matrix moves the whole plane (2 x 2) or space (3 x 3) and the viewer must SEE it: the grid stretches, squeezes, slants, turns, flips or is pressed flat; the two basis arrows î and ĵ land on the columns of the matrix; shapes and arrows drawn on the grid (the letter F, a square, a circle, one arrow, a fan of arrows) move with it; the unit square's area after the move is the determinant; steps pile up (B·A) and an undo runs the last step backwards and shows the inverse; and eigenvectors show as the arrows that stay on their own line while all the others turn, each with its eigenvalue (×3, ×0.5, ×-3). Choose it for: what a matrix does to a picture, stretch, shear, rotation, reflection and projection as matrices, the determinant as an area or a volume (det 0 means flat), the product of two matrices as one step after another, the inverse as the way back, and eigenvectors and eigenvalues (also the idea behind the axes of PCA in machine learning). Choose `chalkboard` instead to WRITE the matrix and its working (the entries, the product row by row, the determinant formula, solving A v = λ v by hand): a lesson usually shows the move here and the working there. Choose `matrix` only for a 2 x 2 table of items placed in four named quadrants (urgent and important), never for a matrix of numbers. Choose `function_plot` for the graph of a formula and `geometry` for a figure with angles and lengths. Settings by lesson: a first look at a matrix needs only `matrix` actions; the eigenvector lesson takes a `fan` shape, a quiet grid (`grid_colour` muted, `show_faint_grid` false) and the actions eigen, eigenvalues and equation; the determinant lesson takes a `polygon` shape and the determinant action; a lesson on a flip takes the F shape; the 3D lesson sets `dimension` to 3d with a `cube`..

`web_data` shape:

```json
{"properties":{"dimension":{"enum":["2d","3d"],"description":"`2d` draws the plane, a 2 x 2 matrix and the eigenvector actions; `3d` draws space with a slowly turning camera, a 3 x 3 matrix and a cube; every matrix of the scene has that size. Left out: 2d"},"range":{"type":"number","exclusiveMinimum":0,"description":"left out: 4 in the plane, 3 in space"},"centre":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"},"description":"left out: [0, 0]"},"grid_step":{"type":"number","exclusiveMinimum":0,"description":"left out: 1"},"speed":{"type":"number","minimum":0.25,"maximum":4,"description":"left out: 1"},"text_size":{"enum":["small","normal","large"],"description":"left out: normal"},"start_matrix":{"type":"array","minItems":2,"maxItems":3,"items":{"type":"array","minItems":2,"maxItems":3,"items":{"type":"number"}},"description":"rows of numbers, 2 x 2 or 3 x 3; give the matrix the scene before ended with when a lesson goes on over several scenes"},"matrix_name":{"type":"string","maxLength":2,"description":"left out: A"},"panel_title":{"type":"string","maxLength":40,"description":"each step then writes its own words"},"camera":{"description":"where the camera stands in a 3d scene and how it turns; leave it out for the usual view (turn -40, height 28, speed 6)","properties":{"yaw":{"type":"number"},"elevation":{"type":"number"},"speed":{"type":"number"}}},"look":{"description":"how the picture is drawn; leave it out unless the lesson needs it: a quiet grey grid (`grid_colour` muted) and no faint grid so the eigenvector lines stand out, `show_determinant` for an area lesson, `matrix_position` none for a plane that fills the picture, `show_ghost` off when the unmoved shape would distract","properties":{"grid_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: main colour"},"faint_grid_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: quiet grey"},"axis_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: text colour"},"i_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: green"},"j_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: orange"},"k_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: red"},"shape_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: second colour"},"vector_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: red"},"highlight_colour":{"type":"string","pattern":"<grid_colour>","description":"left out: highlight colour"},"eigen_colours":{"type":"array","minItems":1,"maxItems":2,"items":{"type":"string","pattern":"<grid_colour>"},"description":"left out: the highlight colour and pink"},"line_width":{"type":"number","minimum":3,"maximum":14,"description":"left out: 6.5"},"decimals":{"type":"integer","minimum":0,"maximum":3,"description":"left out: 2"},"show_matrix":{"type":"boolean","description":"on unless set to false"},"show_faint_grid":{"type":"boolean","description":"on unless set to false"},"show_numbers":{"type":"boolean","description":"on unless set to false"},"show_basis":{"type":"boolean","description":"on unless set to false"},"show_labels":{"type":"boolean","description":"on unless set to false"},"show_ghost":{"type":"boolean","description":"on unless set to false"},"show_determinant":{"type":"boolean"},"colour_columns":{"type":"boolean","description":"on unless set to false"},"matrix_position":{"enum":["right","left","none"],"description":"left out: right"},"number_step":{"type":"number","exclusiveMinimum":0}}},"shapes":{"type":"array","maxItems":8,"items":{"required":["id","kind"],"properties":{"id":{"type":"string"},"kind":{"enum":["polygon","circle","vector","fan","cube","sphere"],"description":"a fan is many arrows of one length round the origin, for eigenvectors; a vector is one arrow in the plane or in space"},"preset":{"enum":["square","triangle","f","house"],"description":"left out: square"},"points":{"type":"array","minItems":3,"maxItems":16,"items":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number"}}},"scale":{"type":"number","exclusiveMinimum":0,"description":"left out: 1"},"at":{"type":"array","minItems":2,"maxItems":3,"items":{"type":"number"}},"radius":{"type":"number","exclusiveMinimum":0,"description":"left out: 1"},"size":{"type":"number","exclusiveMinimum":0,"description":"left out: 1"},"to":{"type":"array","minItems":2,"maxItems":3,"items":{"type":"number"}},"count":{"type":"integer","minimum":4,"maximum":36,"description":"left out: 16"},"label":{"type":"string","maxLength":10},"colour":{"type":"string","pattern":"<grid_colour>","description":"left out: the shape colour of the look"},"shown":{"type":"boolean"}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<grid_colour>`: `"^(primary|secondary|success|warning|danger|accent|muted|text|#[0-9a-fA-F]{6})$"`

Ids:
- shape: shapes[].id

Actions:
- `show` (targets: part names, or the names of shapes): the named parts fade in: grid, faint_grid, axes, basis (the two arrows), numbers, matrix, determinant (the shaded unit square) or ghost (the faint copy of each shape); a shape of the scene's data is drawn by a pen along its edge (an arrow grows from the origin, a fan opens arrow by arrow) and from then on moves with the grid. Start a lesson with `show` of its shape, then move the grid
- `hide` (targets: part names, or the names of shapes): the named parts fade out (the same names as show, and eigen for the lit eigenvector lines, equation for the written equation); hide eigen puts the faint arrows of a fan back at full strength; a hidden shape can be shown again
- `stretch` (targets: [axis, factor]): the whole grid is pulled out along the axis by the factor; the arrow on that axis grows and the matrix reads 2 0 / 0 1; with both (all in space) the picture grows from the middle. A negative factor also flips the grid
- `squeeze` (targets: [axis, factor]): the grid is pressed together along the axis to the factor (a number under 1; 0.5 is half); a stretch of x by 2 and then a squeeze of x by 0.5 give the unmoved grid again
- `shear` (targets: [direction, amount]): the grid slants: x slides by the amount for every 1 of y (in space two letters, xy: x slides for every 1 of y); the lines of one direction stay where they are and the unit square becomes a parallelogram of the same area, det 1
- `rotate` (targets: [degrees] or in space [axis, degrees]): the whole grid turns round the origin by the angle, anticlockwise (in space round the named axis); lengths and areas stay, det 1. A turn of 90 degrees gives the matrix 0 -1 / 1 0 and a plane in which no arrow stays on its line
- `flip` (targets: [mirror]): the grid is mirrored across the line (x is the x axis, y the y axis, diagonal the line y = x, anti the line y = -x; in space the plane xy, xz or yz): it squashes through the line and opens on the other side, and the determinant becomes -1. The letter F shows it best. For any other line give a matrix
- `project` (targets: [line]): the whole grid is pressed flat onto a line (a line or a plane in space): the determinant becomes 0, every area becomes 0 and nothing can bring the plane back, so an undo of it is refused. Use it for 'a matrix with no inverse'. For any other line give a matrix
- `matrix` (targets: [a, b, c, d] for the matrix [[a, b], [c, d]], row by row; 9 numbers in a space scene): any matrix the teacher gives, as one flat list of its numbers row by row (1.75, 1.25, 1.25, 1.75 is the matrix with rows 1.75 1.25 and 1.25 1.75): the basis arrows go to its columns and the grid follows; a matrix that is a turn and a stretch together does both at once, a matrix with a negative determinant is a straight blend through a squash. Use it for the lesson's own matrix, such as the symmetric one above whose eigenvalues are 3 and 0.5
- `undo` (targets: [] or [all]): the last step runs backwards (the inverse); the matrix shows the inverse, written with a small -1, and the total matrix goes back. Refused by name for a step with determinant 0, which has no inverse. Use it for 'undo it and you get the identity' and for the inverse as the way back
- `determinant` (targets: none): the unit square (in space the cube) after the matrix is shaded and its area (volume) is written; the panel adds det = ... with a note (areas grow, shrink, stay the same, are flipped, or are squashed flat); a negative determinant shades red. Say in the voice that the area is the determinant
- `eigen` (targets: [] or [next]): plane only: each real eigenvector is lit as a line through the origin with a glow, its unit arrow is shown dashed and named v1, v2, and a solid arrow lies on the line and only grows, shrinks or flips along it, never leaving it; the other arrows of a fan fade; with no real eigenvector (a rotation) the picture says 'no arrow stays on its line', with every direction (a number times the identity) 'every arrow stays on its line'. With `next`, put it before the step it waits for: the lines are lit while the grid moves and the arrow on each line is seen to stretch. Lit lines belong to the matrix standing at that moment and fade at the next step
- `eigenvalues` (targets: none): each lit eigenvector gets its factor written at the tip of its arrow, live: ×3 and ×0.5, and ×-3 where the arrow flips over to the other side of the origin. That number is the eigenvalue
- `equation` (targets: [] or [numbers]): the equation is written under the matrix: A v = λ v, or with numbers one line per lit eigenvector, A v1 = 3 v1. A new step or an undo clears it
- `camera` (targets: [yaw, elevation]): the camera glides to the new view; the slow turn goes on from there. Use it to show the cube from the side where a squash is seen

```json
{"template":"transform_plane","header":"Transform plane","web_data":{"dimension":"2d","range":4,"matrix_name":"A","start_matrix":[[1,0],[0,1]],"shapes":[{"id":"fan","kind":"fan","count":15,"radius":1}],"look":{"grid_colour":"muted","show_faint_grid":false}},"animations":[{"animation":1,"events":[{"action":"show","targets":["fan"]}]},{"animation":2,"events":[{"action":"matrix","targets":[1.75,1.25,1.25,1.75],"text":"Apply the matrix A"}]},{"animation":3,"events":[{"action":"eigen"}]},{"animation":4,"events":[{"action":"eigenvalues"}]},{"animation":5,"events":[{"action":"equation"}]},{"animation":6,"events":[{"action":"equation","targets":["numbers"]}]}]}
```

## `tree`

Use for: anything with a root and branches: an org chart, a file tree, a page's structure, a decision tree; a node can carry a second small line (a role under a name, a size under a file), and the look of the nodes, the branches and the space between them is set under `look` (plain words with no box suit a file tree).

`web_data` shape:

```json
{"required":["root"],"properties":{"direction":{"enum":["down","right"],"description":"the way the tree grows, drawn as named in a wide and in a tall video; when it is left out, a wide video draws it downward and a tall video draws the direction that fits it larger"},"root":{"$ref":"#/$defs/node"},"text_size":{"enum":["small","normal","large"],"description":"the size of every word of the tree (the boxes grow with them); `large` for a lesson watched on a phone, `small` for long node texts"},"look":{"description":"how the tree is drawn; leave it out unless the lesson needs it: `node_shape` plain for a file tree, `branch_style` right_angle for an org chart, `spacing` tight for a tree of 20 nodes, `lit_colour` for the node you talk about","properties":{"node_shape":{"enum":["rounded","pill","square","plain"],"description":"rounded: a box with rounded corners; pill: a box with fully round ends; square: a box with square corners; plain: the words alone, no box (a file tree, a table of contents)"},"branch_style":{"enum":["curved","straight","right_angle"],"description":"curved: an S-shaped line; straight: a direct line from parent to child; right_angle: a line that leaves, turns and goes in square (an org chart, a file tree)"},"line_width":{"enum":["thin","normal","thick"],"description":"thin 2 px, normal 3 px, thick 5 px; thick for a lesson watched on a phone"},"spacing":{"enum":["tight","normal","roomy"],"description":"roomy for a tree of 4 or 5 nodes that looks lost in the frame, tight for 15 nodes or more; the tree is still shrunk to fit the frame"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour a highlighted or walked-to node is lit in; the look's highlight colour when left out"},"dot_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the dot a `walk` action carries along the branches; the look's highlight colour when left out"},"dot_size":{"enum":["small","normal","large"],"description":"the size of the walk's dot: small 9 px, normal 13 px, large 20 px"}}}},"$defs":{"node":{"required":["id","label"],"properties":{"id":{"type":"string"},"label":{"type":"string","maxLength":22},"note":{"type":"string","maxLength":22,"description":"a second, smaller line under the node's text: a person's role in an org chart, a file's size in a file tree; no line when left out. Keep it to a few words: notes make the nodes taller, so a tall video draws the tree smaller"},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"},"children":{"type":"array","maxItems":5,"items":{"$ref":"#/$defs/node"}}}}}}
```

Ids:
- node: root..id

Actions:
- `show` (targets: node ids): each node appears with the branch from its parent, in the order named Event settings, optional: `seconds` (how long it takes, 0.8 s without it).
- `highlight` (targets: node ids): lights the named nodes; the ones lit before go back
- `walk` (targets: node ids from the root down): a dot runs along the branches, lighting each node it reaches

```json
{"template":"tree","header":"Tree","web_data":{"direction":"down","root":{"id":"site","label":"my-site/","children":[{"id":"src","label":"src/","children":[{"id":"app","label":"app.js"}]},{"id":"public","label":"public/","children":[{"id":"index","label":"index.html"}]}]}},"animations":[{"animation":1,"events":[{"action":"show","targets":["site","src","public"]}]},{"animation":2,"events":[{"action":"show","targets":["app","index"]}]},{"animation":3,"events":[{"action":"walk","targets":["site","public","index"]}]}]}
```

## `unit_chart`

Use for: a count made visible as a grid of small dots or squares, some coloured: "1 in 3 people" (a person is never drawn as an icon, so people are dots too); or how likely something is, told with a coin: photos of a real coin lie there and are tossed one after another, and each lands on heads (`icon` `coin`: "like tossing a coin twenty times and getting only heads"); or a room of a few places that hold things, shown by their pictures, where one thing grows into more places and pushes another out: "room for about four things, and one big worry takes three".

`web_data` shape:

```json
{"required":["total","icon","groups"],"properties":{"total":{"type":"integer","minimum":2,"maximum":200},"columns":{"type":"integer","minimum":2,"maximum":25},"icon":{"enum":["dot","square","coin"],"description":"`coin`: photos of a real coin lie with their tails side up, and `fill` tosses a group's coins until each lands on heads; a coin of no group stays on tails, and the colours do nothing. Take it only when the words speak of tossing a coin, with a `total` of at most 40"},"caption":{"type":"string","maxLength":48,"description":"**words** in it are written large in the accent colour"},"groups":{"type":"array","minItems":0,"maxItems":3,"items":{"required":["id","count"],"properties":{"id":{"type":"string"},"count":{"type":"integer","minimum":1},"style":{"type":"string","pattern":"<style>"},"label":{"type":"string","maxLength":20,"description":"the group's name for the legend (\"Vaccinated\", \"Not\"): name every coloured group so the chart says what each colour is"}}}},"show_legend":{"type":"boolean","description":"false leaves the legend out; it is drawn only for a chart whose groups have names, each entry appearing as its group is filled, and never for a room"},"show_counts":{"type":"boolean","description":"true writes the group's count after its name in the legend: Vaccinated (85)"},"icon_size":{"type":"integer","minimum":10,"maximum":260,"description":"the largest an icon may be, in pixels; the program still shrinks it to fit the grid, so set it smaller for a lighter grid, never larger than the room allows"},"gap":{"type":"number","minimum":0,"maximum":0.8,"description":"the gap between two icons as a share of one icon: 0 touching, 0.28 usual, 0.8 wide apart"},"empty_style":{"type":"string","pattern":"<style>","description":"the colour of the icons (or the empty places of a room) that no group has filled; a quiet grey lets the coloured groups stand out"},"fill_order":{"enum":["rows","columns"],"description":"rows (the default) fills the grid along each row; columns fills it down each column, which draws a share as a tall block"},"text_size":{"enum":["small","normal","large"],"description":"the size of the caption, the legend and the things' names; `large` for a phone"},"place_style":{"type":"string","pattern":"<style>","description":"the outline colour of the places a thing holds in a room; a thing's own colour wins over it"},"place_corners":{"enum":["round","square"],"description":"round (the default) or square corners of the squares and of the places a thing holds"},"show_place_borders":{"type":"boolean","description":"false draws the places a thing holds without their outline"},"things_speed":{"type":"number","minimum":0.3,"maximum":3,"description":"how fast the things in a room come in, grow, leave and are pushed out: 1 usual, 0.5 for a slow animation, 2 for a quick one; one event's own `seconds` wins"},"items":{"type":"array","maxItems":8,"description":"things that take places of a room of `square`s (a `total` of 2 to 12): each is drawn by its picture over the places it holds; `put` brings one in, `grow` gives it more places, `take_out` lifts it out and frees its places","items":{"required":["id","src"],"properties":{"id":{"type":"string"},"src":{"type":"string","description":"the thing's picture, a look as the cast names it (`object:`, `photo:`)"},"label":{"type":"string","maxLength":20,"description":"a word or two under the picture"},"style":{"type":"string","pattern":"<style>","description":"the outline colour of the places this thing holds: a red for the worry, a green for what is kept"},"places":{"type":"integer","minimum":1,"maximum":12,"description":"the places it holds when it comes in, 1 when left out"}}}}}}
```

Where the shape shows `"<name>"`, it stands for the part written here:

- `<style>`: `"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$"`

Ids:
- group: groups[].id
- item: items[].id

Actions:
- `show` (targets: none): the grid appears figure by figure; with `items`, the empty places of the room Event settings, optional: `seconds` (how long each icon takes, 0.25 s without it), `step` (gap between the icons, 0.02 s without it).
- `fill` (targets: one group id): the group's figures take its colour, one after another; coins are tossed one after another and land on heads, all inside the animation Event settings, optional: `seconds` (how long each icon takes, 0.3 s without it), `step` (gap between the icons, 0.08 s without it).
- `highlight` (targets: one group id): the other figures fade back Event settings, optional: `seconds` (how long it takes, 0.4 s without it).
- `caption` (targets: none): the caption appears under the grid Event settings, optional: `seconds` (how long it takes, 0.5 s without it).
- `put` (targets: one item id): the thing's picture comes down into the next free places of the room, as many as its `places` Event settings, optional: `seconds` (how long it takes, 0.6 s without it).
- `grow` (targets: [item id, places]): the thing grows into that many places; the things after it move along, and a thing that no longer fits is pushed out of the room and falls away Event settings, optional: `seconds` (how long it takes, 0.7 s without it).
- `take_out` (targets: one item id): the thing lifts up out of the room and fades; its places become free, and the things after it move back, so the free places are at the end, where `put` and `grow` fill next Event settings, optional: `seconds` (how long it takes, 0.8 s without it).

```json
{"template":"unit_chart","header":"Unit chart","web_data":{"total":4,"icon":"square","caption":"Room for about **four** things","groups":[],"items":[{"id":"umbrella","src":"object:umbrella","label":"Umbrella"},{"id":"call","src":"object:telephone","label":"Call back"},{"id":"gift","src":"object:gift box","label":"Gift"},{"id":"worry","src":"object:storm cloud","label":"Big worry"}]},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"caption"}]},{"animation":2,"events":[{"action":"put","targets":["worry"]},{"action":"put","targets":["umbrella"]},{"action":"put","targets":["call"]},{"action":"put","targets":["gift"]}]},{"animation":3,"events":[{"action":"grow","targets":["worry",2]}]},{"animation":4,"events":[{"action":"grow","targets":["worry",3]}]}]}
```

## `venn`

Use for: two or three overlapping sets (a Venn diagram) and the things in each part: in one set only, in two, in all three; an overlap lit to say what two things share; to compare two or three groups and show what they have in common and what only one has.

`web_data` shape:

```json
{"required":["sets","items"],"properties":{"sets":{"type":"array","minItems":2,"maxItems":3,"items":{"required":["id","name"],"properties":{"id":{"type":"string"},"name":{"type":"string","minLength":1,"maxLength":18},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the circle's colour (its line, its fill and its name); give each circle the colour its group has elsewhere in the lesson"}}}},"items":{"type":"array","maxItems":10,"items":{"required":["id","text","in"],"properties":{"id":{"type":"string"},"text":{"type":"string","minLength":1,"maxLength":18},"in":{"type":"array","minItems":1,"maxItems":3,"uniqueItems":true,"items":{"type":"string"}},"style":{"type":"string","pattern":"^(primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of this thing's outline (of its words, in the plain look); mark the one thing the lesson is about"}}}},"circle_opacity":{"type":"number","minimum":0.05,"maximum":0.6,"description":"how strongly the circles are filled (0.05 almost clear, 0.6 strong); raise it when the circles' colours carry the lesson, lower it to keep the overlap easy to read"},"lit_colour":{"type":"string","pattern":"^(accent|primary|secondary|success|warning|muted|danger|#[0-9a-fA-F]{6})$","description":"the colour of the part a highlight lights, so the shared part can stand out from the circles' own colours"},"lit_opacity":{"type":"number","minimum":0.1,"maximum":0.9,"description":"how strongly the lit part is filled (0.1 faint, 0.9 almost solid)"},"show_set_names":{"type":"boolean","description":"false leaves the circles' names out of the picture, for a diagram whose circles the narration or the title names"},"item_look":{"enum":["pill","plain"],"description":"pill (the default) draws each thing in a rounded box; plain writes only the words, which crowds less when many things sit in one part"},"text_size":{"enum":["small","normal","large"],"description":"the size of the circles' names and of the things in them; `large` for a phone, `small` for long names"}}}
```

Ids:
- set: sets[].id
- item: items[].id

Actions:
- `show` (targets: set ids, or none for every set): the named sets' circles and names appear in order Event settings, optional: `seconds` (how long it takes, 0.45 s without it), `step` (gap between the circles, 0.4 s without it).
- `place` (targets: item ids, or none for every item): each item flies into the part of the picture its sets make Event settings, optional: `seconds` (how long it takes, 0.5 s without it), `step` (gap between the things, 0.3 s without it).
- `highlight` (targets: set ids): lights the part inside every named set (one id: its whole circle; two: their overlap) Event settings, optional: `seconds` (how long it takes, 0.3 s without it).

```json
{"template":"venn","header":"Venn","web_data":{"sets":[{"id":"cats","name":"Cats"},{"id":"dogs","name":"Dogs"}],"items":[{"id":"purr","text":"Purr","in":["cats"]},{"id":"bark","text":"Bark","in":["dogs"]},{"id":"pets","text":"Kept as pets","in":["cats","dogs"]}]},"animations":[{"animation":1,"events":[{"action":"show"}]},{"animation":2,"events":[{"action":"place"}]},{"animation":3,"events":[{"action":"highlight","targets":["cats","dogs"]}]}]}
```

## `verse_book`

Use for: a moment about words somebody learns or knows by heart, in the words in the air look: an open book lies on an old school desk at a window; at `rise` its lines leave the page one word after the other, turn red and hang before the window, at `close` the book shuts and the words stay, and at `dark` the daylight goes and the words shine on alone. For poems, songs, prayers or parts learned by heart, for memory, for somebody who loses their sight. Tall video only. Needs no picture.

`web_data` shape:

```json
{"required":["lines"],"properties":{"lines":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","minLength":1,"maxLength":20},"description":"one to four short lines of a real poem or text that is free to use, word for word"},"rest":{"type":"array","maxItems":9,"items":{"type":"string","maxLength":44},"description":"the next lines of the same text; they stay in the book"}}}
```

Ids:

Actions:
- `rise` (targets: none): the words leave the page one after the other, turn red, grow and stay in the air, and the camera looks up after them. Without it they hang there from the scene's start over the closed book. Put it at the word that says somebody learns them
- `close` (targets: none): the book shuts and the words stay in the air. Only after `rise`, once the words have left the page
- `dark` (targets: none): in about 3 seconds the room goes dark and the words shine on alone: somebody cannot see any more and still has them

```json
{"template":"verse_book","header":"Verse book","web_data":{"lines":["By the shores","of Gitche Gumee,"],"rest":["By the shining Big-Sea-Water,","Stood the wigwam of Nokomis,"]},"animations":[{"animation":1,"events":[{"action":"rise","targets":[],"at":0.1}]},{"animation":3,"events":[{"action":"close","targets":[]}]}]}
```

## `verse_desk`

Use for: a moment when somebody only writes, or says aloud what they wrote, in the words in the air look: an old school desk in the morning sun with a sheet of lined paper and a pencil, alone at a window or before the empty chairs of a class. At `write` a pencil hand writes the lines, which stay silent on the paper; at `say` the words leave it one after the other, turn red, grow and hang over the chairs. For a first speech, a poem read aloud, an answer nobody spoke. Nobody is drawn. Tall video only. Needs no picture.

`web_data` shape:

```json
{"required":["place","lines"],"properties":{"place":{"type":"string","enum":["window","class"],"description":"`window`: the desk alone at a tall window, for words that stay on the paper or are said to nobody. `class`: the desk before the empty chairs of a class, for words said before others"},"title":{"type":"array","minItems":1,"maxItems":2,"items":{"type":"string","minLength":1,"maxLength":14},"description":"the poem's title or the writer's name, one or two short lines written large at the top"},"lines":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","minLength":1,"maxLength":20},"description":"the lines on the paper as a source holds them, word for word; `...` marks what is left out. Never lines you made up for a real poem or letter"},"grapefruit":{"type":"boolean","description":"true lays a whole and a cut grapefruit beside the paper, for a story in which one plays a part"}}}
```

Ids:

Actions:
- `write` (targets: none): the words come up on the paper one after the other in grey pencil, about two a second. Without it they stand there from the start
- `look` (targets: none): the camera goes down until the paper fills the picture. Put it at the word that names what is written
- `back` (targets: none): the camera goes back to the whole desk
- `face` (targets: none): the camera looks up over the desk: to the empty chairs of the class, or to the window. Put it at the word that says somebody stands before others
- `say` (targets: none): the words leave the paper one after the other, turn red, grow and stay in the air. Put it at the word that says somebody began to speak, at least 3 seconds before the scene's end

```json
{"template":"verse_desk","header":"Verse desk","web_data":{"place":"class","title":["To a River"],"lines":["You never ask","where I come from."]},"animations":[{"animation":1,"events":[{"action":"look","targets":[],"at":0.2}]},{"animation":2,"events":[{"action":"say","targets":[]}]}]}
```

## `verse_quote`

Use for: the opening of a video that starts on a person's own words, in the words in the air look: the person's photo stands as a print on an old school desk in the morning sun, and on the lined paper before it each word comes up in pencil and turns red the moment the voice says it. For a person who had to find their voice, or whose spoken words changed something. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For a person whose story has nothing to do with speaking use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the print shows a part of it a little higher than wide, with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the sheet that brings the words back at the end of the video: every word stands on it in red, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): each of the person's words comes up in pencil just before it is spoken and turns red as it is said, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"verse_quote","header":"Verse quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `versus`

Use for: two contenders set against each other: two models, two products, two teams, two ways of doing a thing; each side is a card with its name and a line, or a screen recording that plays; a VS stands between them and the stake (the task both were given) under them; a side can be lit (the winner, the other one dims) and each side gets its result badge, a tick or a cross with a few words.

`web_data` shape:

```json
{"required":["sides"],"properties":{"sides":{"type":"array","minItems":2,"maxItems":2,"items":{"required":["id","name"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"name":{"type":"string","minLength":1,"maxLength":32},"note":{"type":"string","maxLength":48},"src":{"type":"string"},"clip_start":{"type":"number","minimum":0},"speed":{"type":"number","minimum":0.25,"maximum":4},"result":{"type":"string","maxLength":24},"result_kind":{"enum":["good","bad"]},"score":{"type":"integer","minimum":0,"maximum":30},"score_of":{"type":"integer","minimum":1,"maximum":30}}}},"between":{"type":"string","minLength":1,"maxLength":8},"crown":{"type":"string","minLength":1,"maxLength":12},"between_look":{"enum":["burst","circle"]},"arcade":{"type":"boolean"},"rank_medals":{"type":"boolean"},"big_score":{"type":"boolean"},"stake":{"type":"string","maxLength":60},"text_size":{"enum":["small","normal","large"]}}}
```

Ids:
- side: sides[].id

Actions:
- `show` (targets: side ids, between, stake; none for all of them): brings the named parts in, one after another in the order named; with no target the left side, the word between, the right side and the stake; a scene with no show has every part there from its first frame Event settings, optional: `seconds` (how long a part takes, 0.6 s without it), `step` (gap between the parts, 0.25 s without it).
- `play` (targets: side ids; none for every side with a recording): plays the named sides' recordings on from where they stand, until a pause
- `pause` (targets: side ids; none for every side with a recording): stops the named sides' recordings on the picture they show
- `highlight` (targets: one side id): lights the named side in the accent colour, puts the winner ribbon on it and dims the other; a side lit before goes back
- `result` (targets: side ids; none for both): puts each named side's result badge on it: a tick for good, a cross for bad, with its words; a side with pips lights them one by one up to its score

```json
{"template":"versus","header":"Versus","web_data":{"sides":[{"id":"haiku","name":"Claude Haiku","note":"In the cloud","result":"Every page works","result_kind":"good"},{"id":"qwen","name":"Qwen3.6 IQ3_XXS","note":"On my PC","src":"sample:screen-recording.mp4","result":"Submit does nothing","result_kind":"bad"}],"stake":"Build a purchase-request app"},"animations":[{"animation":1,"events":[{"action":"show"},{"action":"play","targets":["qwen"]}]},{"animation":2,"events":[{"action":"result"}]},{"animation":3,"events":[{"action":"highlight","targets":["haiku"]}]}]}
```

## `video_shelf`

Use for: a person's roles shown as the boxes of a video shop's shelf at night: two dark wooden shelves of old video boxes standing in a row under a warm lamp, each box's cover a photo of one role (a free photo of the role, or its poster or cover) with the role's title and year printed on its spine; the camera slides slowly along the shelves on its own, and at the words that name a role (`tip`) that one box tips forward out of the row, comes close with its title and year on the cover and the rest of the shelf dimmed, then settles back into its place. The title and the year are printed on the box, so tip a box at a moment the voice does not say them: choose it for the closing scene of a biography, when the voice asks the viewer which of the person's roles to watch first, or for any list of a person's works the voice does not name one by one. It is drawn for the tall frame: the shelves end above the subtitles and nothing is written across the top. Needs 2 to 12 photos, each nearer a portrait or a square than a landscape (a photo whose shape the cover would crop below a third of it is refused). For photos told one after another in time use `film_reel`.

`web_data` shape:

```json
{"required":["boxes"],"properties":{"boxes":{"type":"array","minItems":2,"maxItems":12,"description":"the boxes in the order they stand along the shelves, left to right: the first stands on the upper shelf, the next on the lower shelf a place further on, and so on; name them in the order the camera visits them","items":{"required":["id","src","title"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>` (a picture of the request): a free photo of the role, such as a still of a stage production or a press photo, or its poster or cover; it fills the cover, cropped round `focus_x` and `focus_y`, and is never drawn over twice its size even when the box comes close"},"title":{"type":"string","minLength":1,"maxLength":24,"description":"the role or the work, printed on the box's spine and, large, on its cover when the box comes close"},"year":{"type":"string","maxLength":12,"description":"the year of the role; printed beside the title, so give it only when the photo is of that role"},"focus_x":{"type":"number","minimum":0,"maximum":100,"description":"which part of the photo's width stays on the cover when the cover crops it: 0 its left edge, 50 its middle, 80 a face near the right"},"focus_y":{"type":"number","minimum":0,"maximum":100,"description":"which part of the photo's height stays on the cover when the cover crops it: 0 its top, 50 its middle, 20 a face near the top"}}}},"filler_tapes":{"type":"boolean","description":"on, every place of the shelves that holds no role is filled with a plain dark tape with a gold line and an empty label, so the shelves look full; off, those places are empty wood"}}}
```

Ids:
- box: boxes[].id

Actions:
- `tip` (targets: one box id): the named box tips forward out of its row, comes close to the middle of the screen with its photo large and its title and year printed on the cover while the rest of the shelf dims, then goes back into its place and rocks a little; the camera has glided to it. Put it on the words that name the role. Without a `tip` the camera still slides along the shelves from the first box to the last Event settings, optional: `seconds` (how long it takes in all, 3.4 s without it).

```json
{"template":"video_shelf","header":"Video shelf","web_data":{"boxes":[{"id":"young","src":"sample:example-young.jpg","title":"First role","year":"1956","focus_x":40},{"id":"later","src":"sample:example-later.jpg","title":"Later role","year":"1966","focus_x":50},{"id":"latest","src":"sample:example-photo.jpg","title":"Last role","year":"1971","focus_x":45}]},"animations":[{"animation":1,"events":[{"action":"tip","targets":["young"]}]},{"animation":2,"events":[{"action":"tip","targets":["latest"]}]}]}
```

## `wardrobe_quote`

Use for: the opening of a video that starts on a person's own words, in the clothes rail look: the person's photo hangs as a large print on a clothes hanger in a sunlit room, and on the silk label sewn under it each word is woven in the moment the voice says it. For a person whom others dressed as they saw them, or who found out who they are. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), and the words as they are spoken. For a person whose story has nothing to do with clothes or with how others saw them use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the print shows an almost square part of it with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"still":{"type":"boolean","description":"true for the label that brings the words back at the end of the video: every word stands on it, nothing moves, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): each of the person's words is woven into the label as it is spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"wardrobe_quote","header":"Wardrobe quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `wardrobe_rail`

Use for: a part of a story that clothes tell, in the clothes rail look: on a brass rail in a sunlit room real garments of cloth come one after the other, the newest faces the viewer, and what is given up is taken away; pins can be stuck into a garment. For what others made a person wear, for a costume, a uniform or a change of who somebody is, for a gown made from a found cloth, for coat after coat. Every garment is one a source tells of, or of the kind it names. Subtitles stand over the lower part. Tall video only. Needs no picture. It is never the person's own real garment: say so in the video's description. For the person themselves use a full screen photo.

`web_data` shape:

```json
{"required":["clothes"],"properties":{"clothes":{"type":"array","minItems":1,"maxItems":9,"description":"every garment of the scene in the order they hang on the rail, from left to right; an event brings each one in, or it hangs there from the start (`there`)","items":{"required":["id","kind"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"kind":{"type":"string","enum":["school_dress","coat_1","coat_2","coat_3","coat_4","coat_5","coat_6","suit","jacket","dress","evening","dancer","robe","cloth","gown","gown_blue","gown_green","gown_cream"],"description":"the garment. `gown` is made of the same silk as `cloth`, so a cloth can become a gown: take the cloth away and hang the gown"},"there":{"type":"boolean","description":"true: it hangs on the rail when the scene opens. Left out: it comes with its `hang`"}}}}}}
```

Ids:
- garment: clothes[].id

Actions:
- `hang` (targets: one or more garment ids): the garments slide in along the rail from the right, one after the other, and swing to rest; the others move aside. One garment alone turns to the viewer; several at once hang side by side. Put it on the word that names them
- `take` (targets: one or more garment ids): the garments slide away to the left, and the others close the gap. Put it on the word that says they are given up
- `pin` (targets: one garment id): three pins with glass heads go into the garment's front, one after the other, and stay there; the second time in a scene the pins are twice as long. Only where the voice speaks of pins
- `look` (targets: one garment id): the camera comes slowly close to the garment, so its cloth is seen, and goes back with the next event of another kind

```json
{"template":"wardrobe_rail","header":"Wardrobe rail","web_data":{"clothes":[{"id":"suit","kind":"jacket","there":true},{"id":"silk","kind":"cloth"},{"id":"gown","kind":"gown"}]},"animations":[{"animation":1,"events":[{"action":"hang","targets":["silk"],"at":0.2}]},{"animation":2,"events":[{"action":"look","targets":["silk"],"at":0.1}]},{"animation":3,"events":[{"action":"take","targets":["silk"],"at":0.0},{"action":"hang","targets":["gown"],"at":0.2}]}]}
```

## `workshop_motorcycle`

Use for: a crash, or a new beginning, in the story of a rider, in the look of the motorcycle in pieces: a motorcycle of no brand stands in a bright workshop, a helmet on its seat; it tips over and falls into its thirteen parts, a truck of which only the shadow is seen runs over the helmet; or its parts are taken off down to the engine, and new ones come one after the other until a new motorcycle stands there. No road, no person and no blood are shown. Subtitles stand under it. Tall video only. It needs no picture. It is never the very motorcycle of a real crash: the voice names no brand while it shows. For a sentence about the person use a full screen photo.

`web_data` shape:

```json
{"required":[],"properties":{"motorcycle":{"type":"string","enum":["ridden","anew"],"description":"`ridden` (left out): the blue motorcycle with its scratches; `anew`: the red one. The parts that come in `build` are always the red one's"}}}
```

Ids:

Actions:
- `stand` (targets: none): the motorcycle stands there whole, the helmet on its seat, and the viewer comes slowly closer. Only before the `crash` or the `strip`
- `crash` (targets: none): the motorcycle tips over and falls into its thirteen parts, which hit the floor, bounce and lie there; the helmet falls among them. It takes 2 seconds. Put it on the word of the crash
- `helmet` (targets: none): the viewer goes close to the helmet on the floor. Only after the `crash`
- `crush` (targets: none): the shadow of a truck runs over the floor, and behind it the helmet lies crushed, its shell broken, on the tracks of a tyre. Only where the voice says so, and at least 2.1 seconds after the `crash`
- `pieces` (targets: none): the viewer goes back and up and sees all the parts on the floor. Only after the `crash`
- `strip` (targets: none): part after part is lifted off and taken away until the engine stands alone on a block of wood. It takes until the next event, 4.5 seconds at most
- `build` (targets: none): twelve new red parts come one after the other and are put on the engine, until a new motorcycle stands there. It takes until the next event, and at least 3.5 seconds. After the `strip`, or first in a scene that opens on the engine alone
- `done` (targets: none): the viewer goes back and looks at the new motorcycle. Only after the `build`

```json
{"template":"workshop_motorcycle","header":"Workshop motorcycle","web_data":{},"animations":[{"animation":1,"events":[{"action":"stand","targets":[]},{"action":"crash","targets":[],"at":0.5}]},{"animation":2,"events":[{"action":"pieces","targets":[],"at":0.3}]}]}
```

## `workshop_quote`

Use for: the opening of a video that starts on a person's own words, in the look of the motorcycle in pieces: a large print of the person hangs on the brick wall of a bright workshop, a motorcycle stands under it with a helmet on its seat, and each word comes up under the photo while the voice says it. For somebody whose story is told on a motorcycle: a rider, a racer, a builder, a person who crashed and rode again. No subtitles are burned over this scene. Tall video only. Needs one photo of the person as one of the request's pictures (`resource:<file>`), best in riding clothes, and the words as they are spoken. For a person whose story holds no motorcycle use `transcript_quote`.

`web_data` shape:

```json
{"required":["src","words"],"properties":{"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, the person who said the words; the print shows a part of it a little wider than high, with the face whole. A printed name on the photo is seen too: cut it off when the voice has not said the name yet"},"words":{"type":"string","minLength":2,"maxLength":130,"description":"the quotation as the voice says it in this scene, word for word, without the quotation marks. Never a lead-in sentence the narrator says before the words"},"motorcycle":{"type":"string","enum":["ridden","anew"],"description":"`ridden` (left out): the blue motorcycle with its scratches, for the opening; `anew`: the red one the video has built in `workshop_motorcycle`, for the end of the video"},"still":{"type":"boolean","description":"true for the frame that brings the words back at the end of the video: every word stands in it, and the narrator says nothing. Leave it out for the opening"}}}
```

Ids:

Actions:
- `write` (targets: none): the person's words come up under the photo one by one, as they are spoken, to the scene's last line; they stay to the scene's end. Put it on the quote's first word

```json
{"template":"workshop_quote","header":"Workshop quote","web_data":{"src":"sample:example-young-tall.jpg","words":"I never wanted to be famous. I wanted to be great."},"animations":[{"animation":1,"events":[{"action":"write","targets":[]}]}]}
```

## `year_ruler`

Use for: the events of a life in time order, one photo to an event: a low band at the top of the frame holds the year in large numerals and a ruler of year ticks under a needle in the accent colour; the photo of the event fills the frame below it. At each `show` the ruler runs to the event's year and its photo pushes the one before out to the side; a white tab with a bar in the accent colour slides in at `caption` with a place or a name. The band is never white: it takes the colour of the top edge of the photo on screen and runs softly into it, so the photo seems to go on behind the year. Needs two to sixteen photos as the request's pictures (`resource:<file>`), each with the year the voice says over it. Stay in this one scene for the whole life: enter it once and leave it only when the life is told.

`web_data` shape:

```json
{"required":["frames"],"properties":{"frames":{"type":"array","minItems":2,"maxItems":16,"description":"the photos in time order, one to an event; the first is on screen from the scene's start","items":{"required":["id","src","year"],"properties":{"id":{"type":"string","pattern":"^[a-z0-9_-]+$","maxLength":24},"src":{"type":"string","description":"`resource:<file>`: one of the request's pictures, a photo of this event, large enough to fill the frame under the band; a wide photo is cut tall around its subject first"},"year":{"type":"integer","minimum":1000,"maximum":2100,"description":"the year of the event the voice tells over this photo, as the voice says it; the ruler runs to it"},"caption":{"type":"string","maxLength":22,"description":"a place or a name of this event for its tab: one the voice says over this photo or leaves out, never the sentence's own words"},"focus":{"required":["x","y","w","h"],"description":"the box of one part of this photo (a face, a person, a thing the voice names), as shares of the photo's width and height from its top left; a `focus` event moves the camera in on it. Keep `h` at most about 0.3 on a tall photo: a taller box already fills the frame and leaves the camera no room to come closer. Give it only when the sentence names this very part, with those words in `named_by`","properties":{"named_by":{"type":"string","maxLength":60,"description":"the words of the sentence spoken at the `focus` that name this part, copied from it word for word; the build refuses a focus without them, since a camera that goes to a thing the voice does not name is a needless move"},"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1},"w":{"type":"number","exclusiveMinimum":0,"maximum":1},"h":{"type":"number","exclusiveMinimum":0,"maximum":1}}},"focus_next":{"required":["x","y","w","h"],"description":"a second part of the same photo, in the same shares as `focus`; a second `focus` event on this frame moves the camera on from the `focus` box to it. Give it when the voice stays on the photo for several sentences after the first focus, and choose it on the camera's one way across the photo (never back across the `focus` box)","properties":{"named_by":{"type":"string","maxLength":60,"description":"the words of the sentence spoken at the second `focus` that name this part, copied from it word for word"},"x":{"type":"number","minimum":0,"maximum":1},"y":{"type":"number","minimum":0,"maximum":1},"w":{"type":"number","exclusiveMinimum":0,"maximum":1},"h":{"type":"number","exclusiveMinimum":0,"maximum":1}}}}}}}}
```

Ids:
- frame: frames[].id

Actions:
- `show` (targets: one frame id): the ruler runs under the needle to the named frame's year while the numerals count to it, the band turns into the colour of the new photo's top edge, and the photo pushes the one before out to the left. Put it on the word that starts the event. The first frame's photo is on from the scene's start; a `show` on it brings in its year's numerals at that word, so give it on the year's word whenever the voice says the year after the scene's first word (a year is never on screen before it is said)
- `caption` (targets: one frame id): the named frame's white tab slides in over the lower part of its photo with its place or name, or right under the band when a face stands in the lower place; it leaves as the next photo pushes in. Put it on the word that names the place or the person
- `focus` (targets: one frame id): the camera moves in on the named frame's `focus` box and rests there until the next photo pushes in; a second `focus` on the same frame moves it on to the frame's `focus_next` box; it comes as close as the photo stays sharp, never past 1.25 screen pixels per photo pixel. Put it on the word that names that part, and never on a sentence that names nothing on the photo: a house does not get a move because the sentence over it is long. The page refuses a photo too small to come closer (give the event a larger photo, or a second photo of the event with its own `show`) and a box too tall to come closer (give a smaller box, about 0.3 of the photo's height at most)

```json
{"template":"year_ruler","header":"Year ruler","web_data":{"frames":[{"id":"start","src":"sample:example-photo.jpg","year":1958,"caption":"Lisbon"},{"id":"break","src":"sample:example-young.jpg","year":1967},{"id":"later","src":"sample:example-later.jpg","year":1972,"caption":"Rome"}]},"animations":[{"animation":1,"events":[{"action":"show","targets":["start"]},{"action":"caption","targets":["start"]}]},{"animation":2,"events":[{"action":"show","targets":["break"]}]},{"animation":3,"events":[{"action":"show","targets":["later"]},{"action":"caption","targets":["later"]}]}]}
```
