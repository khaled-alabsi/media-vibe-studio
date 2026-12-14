# Templates of the who-is place style

**The templates** are one for each taste, in `tastes/<taste>/template/`: the style's scenes in its order, each with the tool
the style's scene plan names, every picture a grey card that names what goes there, every clip a grey placeholder clip,
every spoken line a sentence that says what it tells in the taste's tone, and every name, year, number and quote a
placeholder. A new video of this style starts as a copy of its taste's template in `output/studio-projects/<name>/` (the
Studio's start screen offers each one): put the place's photos and clips into `media/`, its pictures from space and its
coordinates into the fall from space and the closing, and write the words.

**The example**: the style has none yet. The first video of the style the owner approves becomes it, and the templates
are then made again from it.

Every video keeps five parts: the hook on the place's best picture, where it is (the fall from space), the story walk
(every event in time order, each with its year), going there, and the closing line in its own last scene. Every
other scene is guidance and can be redesigned, extended or left out when the place has nothing for it.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Hook | `spotlight_photo` | the place's best picture comes up out of the dark, the light falls on what the fact names, and the place's name rises as a caption (kept in every video) |
| 2 Where it is | `place_dive` | the earth turns to the country at its word, the camera falls into the map, then on through two pictures from space, the wide one and the close one (each closer one shows at least half the ground of the one before), and the place's name comes in as the top-left tag (kept) |
| 3 What you see there | `screen_recording` (layout `full`) | four clips of the place in the order a visitor sees it, one to a sentence; with no free clip of the place, a `picture` scene: a real photo with up to three points beside it |
| 4 The story walk | `spotlight_photo` with `photos` | a photo of its time for each event, in time order, the light on what the sentence names and the year as its caption (kept) |
| 5 The turning point | `brush_photo` | the one picture of that event painted in, the video's one brush circle on the thing, its year written beside it |
| 6 Fact: a number | `stat_blocks` | the number beside the same measure of a thing the viewer knows |
| 7 Fact: a thing in the picture | `clipping_photo` | a photo of the thing, and what a source printed about it on a clipping that keeps clear of it |
| 8 Going there | `map` | whether a visitor may go, and the way from the nearest city; a price, the hours or the season said in words, never as a chart of numbers (kept) |
| 9 Ending | `screen_recording` (layout `full`) | a clip of the place today, not shown before in the video; with no free clip, a `picture` scene as in scene 4 |
| 10 The closing line | `place_dive` with one `rise` step | the fall played backwards: a pause of 1.5 s on the fall's widest picture, then one sentence that goes back to the opening's fact and says where it stands now while the camera rises out to the earth, which holds with the pin; no question to the viewer, never the brush (kept; the owner, of it: "Look nice to me") |

Since no tool builds more than two scenes of a video and two scenes in a row never share a tool (constitution rule 37),
the hook and the story walk keep the spotlight, the fall from space and the closing take the dive, the other parts take
the clip, the clipping and the brush, and the brush stays under a tenth of the video. A closing scene of the dive lasts
6 seconds or more: the tool refuses a rise with less time.

What each taste's template changes:

- **`vacation`**: the look `whiteboard` with the accent `#e2572b`. "What you see there" is one day, from the morning to
  the evening, and "Going there" starts at the nearest airport or port and says the best months and one day's cost in words.
- **`hidden-gem`**: the look `whiteboard` with the accent `#2f6b4f`. After the fall, a map draws the way in stretch by
  stretch (the city, the last town, the road's end, the place), "What you see there" follows the way in with the first sight last,
  and "Going there" gives the last stretch, the walk's length and time, and how many visitors the place lets in.
- **`horror`**: the look `black` with the pale paper accent `#d9d4c7`, never the look's own gold, so the pictures carry
  the colour. A newspaper's words (`clipping_photo`) follow the story walk,
  whose cards ask for old photos and postcards, the spotlight's light is small and moves slowly, and "Going there" says
  who may enter, from where the place can be seen, since when it is closed and how far the viewpoint is.
- **`special`**: the look `whiteboard` with the accent `#1d4e89`. "What you see there" opens from the air, and the facts
  are three: how the place was made as a source printed it (`clipping_photo`), its size beside a thing the viewer knows
  (`stat_blocks`), and a thing in the picture. "Going there" says the hours, the price and the visitors let in, in words.

The templates are made by a script of the owner's private repository. When the style or a taste changes, make the
templates again in the same change.
