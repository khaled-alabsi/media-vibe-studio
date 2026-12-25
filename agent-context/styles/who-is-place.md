# Style: who is place

Fits: a short portrait of one interesting place (a holiday place, a place few people know, a place with a dark
story, a wonder), told by a narrator over real clips of the place, photos the camera moves through, and maps, as a
YouTube Short. A person has
`who-is-actor` or `who-is-politician`. Not for a news event at a place (`news`).

Concept: `who-is` (`agent-context/concepts/who-is.md`). Tastes: `vacation`, `hidden-gem`, `horror`, `special`
(`agent-context/tastes/who-is-place/`), one for each kind of place.

Templates: `agent-context/styles/examples/who-is-place/` (`README.md` lists them), one for each taste. Start a new
video of this style as a copy of the template of its taste (constitution rule 39). The style's example is the Studio
sample `who-is-place-bikini-atoll-mvs` (Bikini Atoll, the horror taste): the fall from space, the story on film and
photos, and the closing that plays the fall backwards.

In this style the subject of the video is a place, not a person. Where a part of the concept that this style keeps
says "the person", read it as the place: its photos are photos of the place, and its own free channels are the
pages of the people who run or protect it (a park, a museum, a town).

The place is named in the request. When the request names none, suggest five places of the taste the request asks
for, each with one line on why it makes a story, and the owner picks one. Never suggest a place the style's
covered-stories file holds. Suggest a place for its story first: one with facts that surprise, and with free
clips or pictures that show those facts themselves (the event filmed, the ruin it left, the change seen from
space). A place known only as a nice place to visit is never suggested. The owner, of a draft about a holiday
island: "I think the topic itself is boring ... Maybe this place by itself is boring." Before you suggest a place, count its pictures that are free to use (its category on
Wikimedia Commons with its subcategories, then Openverse): a video needs about 14, the story's old ones included.
Suggest a place with fewer only when maps and pictures from the air can carry the scenes that lack one, and say so in
its line. A named place is rarely on a stock site: what such a site shows under its name is often another place.

A video of this style names its taste, since the kind of place decides the look, the music and the tone of the
words. When the request names no taste, choose it by the place: a place people travel to for a holiday is
`vacation`, a place few people know is `hidden-gem`, a place known for a dark story (abandoned, a haunting people
tell of, or a disaster or catastrophe made by nature, by people or by both) is `horror`, and a wonder, natural or built, is
`special`.

Every video keeps five parts: the opening cut of the place's most interesting clips, where it is (the earth, then
the map), the story walk (the place's story in time order), going there, and the closing line in its own scene. Every other
scene can be redesigned, extended or left out when the place has nothing for it.

Follow the concept's rules for every worker first; this style adds what is its own, and replaces the concept's
parts that are about a person. Follow the part written for you, and read the other parts to know what the rest of
the team is doing.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into
the part of the worker it concerns, as how to do it right, in the turn it is given.

## Every video (replaces)

Every video of this style:

- Opens on the place's most interesting clips, cut together, filling the frame from the first second, with the
  music made for the place under them and the most surprising true fact about it, said with the place's name in the
  first sentence (constitution rule 2; the owner called an opening that named the place only in its fifth sentence
  "weird"). The owner: "we
  start with the clips that more most interesting, somehow merged or remixed together with some background music
  that fit to the theme." It never opens on a map, a title or a question such as "What is ...?": the video is the
  answer.
- Is carried by real footage of the place. A scene shows a clip of the place first. Where no free clip shows what
  the sentence says, a sharp photo fills the frame, and the camera moves in on what the voice names in it. The owner: "I would show clips, video clips, gathered video clips from these beautiful places or the places were
  affected from some historical changes, catastrophe ... And if not there are no clips, I would show image with
  zoom walking around it as if it's video. I would look for high quality images."
- Tells only what a viewer does not know yet: the place's history, its views, and the facts that surprise. The
  owner, of a draft that said where the place is and what a visitor finds there: "There is nothing interesting also
  in this video. It's just a place that you can visit. I mean, why should anyone look at it? ... I only interested
  in interesting information, like history, views, something that people don't know." Before a sentence goes into
  the video, ask whether a travel page says the same of many places ("white houses over a blue sea", "a popular
  holiday island"). If it does, leave it out, and give its seconds to a fact only this place has.
- Writes every year, date and name on the footage as one tag in one look at one place: the top left of the
  picture, where it covers nothing the viewer looks at. Every scene sets the tools' `tag` setting to this style's
  tag: `{"look": "line", "left": 120, "top": 90}`, bold words over an accent line, 90 px from the top and 120 px
  from the left (a phone's player cuts about 100 px off each side, never off the top). The owner: "this text tags
  where you add date or name, they are just randomly. They don't have a fixed position ... you can put the date tag
  on the top left of the image to not block any view", then "It should be on top left, always top left, with some
  little bit margin around it", then "this tool are different used in different videos, so it should take position
  as argument. So each style can configure it", and "Maybe also you create a new design for the tag".
- Shows where the place is before it tells its story: the earth turns to the country, then the map pins the place.
- Tells the place's story in time order after that, each part saying its year.
- Says whether the viewer can go there, and how.
- Is told by one narrator voice over photos, clips and maps; no host on screen.
- Is in English.
- Ends on what the place is today, then one last sentence that closes the story: it goes back to the opening's
  fact and says where it stands now, over a last picture held while the music fades. Never a question to the viewer
  that nothing before it leads to. The owner, of a closing question: "it seems like pop up from nowhere ... It
  doesn't need to be a question ... Find another way." Bad: "Would you dive a fleet sunk by an atom bomb?" after the
  price of a dive. Good: "Seventy years after the last bomb, the lagoon is quiet again, and the people it was taken
  from still cannot come home."
- Moves the camera with sense. At the word that names a thing seen in the photo, the camera goes to that thing. At every
  other sentence the photo only has the tool's own very small push, which no viewer takes for a move to something. The
  owner: "I really like how you made the images look like a video by zooming in and moving the camera", then, of a gorge
  zoomed in on its rock while the voice said a woman's name: "I expected to see what the speaker says but it seems like
  random camera movement ... I like camera movement. It's very beautiful but it should make sense. Or the movement should
  be very tiny when ... we cannot add any sense to it."
- Shows people, and shows each person it names. A person is named only when a picture of that person is on screen at the
  name; a person nobody has a free picture of is told by who they were ("a mother who lived there"), over a picture of the
  people of that place and time. Between the views of the place come the people who lived and worked there, what they did,
  and the things they used. The owner: "you mentioned a lot of people but you never show none of them. So that is boring
  ... we need to make this ... doco more alive. So we need more photos ... than showing ... mountains or some hills or some
  boring stuff."
- Has a YouTube title that feels like horror and danger and hides the place's name: it says the place's strongest
  fact, and the video names the place. The owner: "for this style I need a very interesting name. It feels like
  Horror and Danger", then "let's make the YouTube title more mysterious by hiding the name". Good: "These islands
  were bombed 23 times, and their people still cannot go home". Bad: "You won't believe this island", which says no
  fact. Every word of the title is a fact of the research note, as in the script.

Anti-patterns, never in any video of this style:

- **Never send the viewer into danger or onto closed ground.** When a place is closed, private, unsafe or forbidden,
  say so in plain words in "Going there", and never tell how to get in anyway.
- **Never tell a rumour as a fact.** A ghost, a curse or a legend is told as what people tell ("local people say",
  "the newspaper reported"), with who tells it.
- **Never mock the people who live at the place or who died there.** A disaster or a crime is told with its facts,
  its year and the number the sources give, and no more.
- **Never an advert.** No "must see", "paradise" or "best kept secret": say what is there and let the picture show
  it.
- **Never a picture on a carrier.** A photo or a clip of the place is never shown on a postcard, in a notebook, in
  a file, on a card or in a window (constitution rule 4): the place itself fills the screen. The owner, of a story
  told on postcards: "showing postcard is kind of lame".
- **Never a camera move to a thing the voice does not name.** ❌ "In nineteen fifty, Olga Soter arrived with her husband"
  while the camera zooms in on a rock ledge. ✅ The same words over a photo of a family at the town in those years, with
  the tool's own very small push. ✅ "Asbestos waste was spread on the racecourse" while the camera goes to the racecourse.
- **Never landscape after landscape.** Two sentences in a row of the story are never both told over a hill, a rock, a
  cliff or an empty valley: a picture of people, of work, of a building or of a thing of the story comes between.
- **Never an event told over a picture of something else.** A sentence about an earthquake, a fire or a flood is
  spoken over a picture or a clip of that event or of what it left behind. A pretty picture of the place today
  under it tells the viewer nothing. With no such picture the sentence leaves the video. The owner, of an
  earthquake told over a windmill: "you speak from earthquake and you show something irrelevant to the
  earthquake".

## The parts of the video (replaces)

- The opening is a cut of the place's 3 to 5 most interesting clips, each about 2 seconds, filling the frame from
  the first second (the constitution's rules 18 and 27). Never a title card, and never the map first. The voice
  starts in the first second, and the music made for the place starts with the first clip.
- The clips to look for: each shows at once something that makes the place unlike any other (the blue roofs over
  the sea, the ship's shape of the island, the lake's drowned trees), sharp, steady, in good light, with no
  watermark, no words burnt in and no person filling it. Take the moments a viewer would stop scrolling for, and
  order them so the last one shows the thing the surprising fact is about.
- A place with no free clip opens on its 3 most striking photos the same way, the camera moving through each. Say
  so in the plan, with the searches that found no clip. The first of them is a real photo of the place, never one of
  the story walk's drawings: a Lake Nyos draft opened on its drawn night and the owner: "Never start with drawing".
- A clip or a picture used in the opening is not used again later (rule 28): the opening takes seconds of a clip no
  later scene plays.
- Each event of the story walk shows its year as the caption of its picture, so the viewer always sees where in the
  place's story they are.
- The eight parts, in this order:
  1. **Hook** (about 8 seconds, the fact begun in the first 3): the most surprising true fact about the place, over
     the cut of its most interesting clips, then its name.
  2. **Where it is**: the country and the region, the nearest city a viewer knows and how far it is.
  3. **What you see there**: what a visitor sees today, in the order they would see it.
  4. **How it came to be**: the story walk. Every important event of the research note, sorted in time, each with
     its year.
  5. **The turning point**: the one event that made the place what it is today: it was found, built, abandoned,
     flooded, protected or opened, or the thing happened that people still tell of.
  6. **Facts**: two or three surprising facts, one scene each.
  7. **Going there**: at most two sentences: whether a visitor may go, and the one thing they would not expect. For a
     place nobody may enter: why, and from where it can be seen.
  8. **Ending**: what the place is today, then the closing line in its own last scene: a pause of about 1.5 seconds
     with no words over a new picture of the place, not used before in the video, then one sentence that goes back to
     the opening's fact and says where it stands now. No question to the viewer.

## For every worker

- The video is tall (1080 x 1920) and uses the full length YouTube gives a Short: about 170 seconds, never 180
  seconds or more. The owner: "the focus is the short video format ... at least the short video format should be
  there."
- Every picture shows the place, its people or a thing of its story. A picture of another place of the same kind (another
  beach, another mine) never stands in for it. A portrait comes only where the sentence names or tells of that person.
- Every person the words name stands in the project's `people` with the pictures that show them (`{"name": "Roger Cook",
  "pictures": ["cook.jpg"]}`), and every other name of two words or more in `otherNames` (`["Port Hedland"]`). The build
  refuses a person named while none of their pictures is on screen.
- A picture shows the time the sentence speaks of (constitution rule 40): the story of 1974 is told over a picture
  of that time, never over today's.
- Every number has its unit and is one a viewer can feel: a height beside something known, a distance as a drive or
  a walk, a price in the country's money and in euros or dollars as the source gives it.
- The taste decides the look, the music and the tone of the words. Read the taste's parts after this file's.

## Timeline research

- Collect first the list of what people do not know about the place: at least 8 facts, each with its source, and
  each one true of this place only. Look where a travel page does not: its history before it was known, what was
  lost or hidden there, a record it holds, a number nobody expects, what a famous view really shows, a rule or a
  ban of its own, what scientists found there. For each fact, find the picture or the clip that shows it, and write
  the fact with no picture on the gap list. A place is never dropped because its free pictures are few or small
  (constitution rule 28): fill the gaps with what the style can make of them. A small photo is enlarged (Research
  enhancement), a picture from space shows the place's change over the years (a lake that turned colour, a town that
  is gone), and the story walk's 2 drawings show the moments no picture holds. The owner: "we cannot always find what
  the taste want there is not always free resources ... You will not just ignore these free resources".
- For a place, the events are: how the land or the building came to be, who lived or worked there, each change of
  owner or use, the event that made it known, what was lost or saved, and what it is today.
- Collect the facts of the place beside its story: the country and region, the coordinates, the nearest city and the
  distance, its size (height, length, area, depth) with units, and how many people visit in a year.
- Collect the facts of a visit from the place's own page or its keeper's (a park, a town, a museum): whether it is
  open, the hours, the price, the season, what is forbidden, and the day you read them. Where a place is closed or
  unsafe, the source that says so.
- A legend or a haunting goes into the note as what is told, with who tells it and since when, apart from the
  events that are documented.
- Collect what the best-known voices said about the place's story: political figures and parties of any side (left,
  right or other), religious leaders and religious groups, and public opinion (a known person, a movement, a group of
  the people it touched). For each one write who said it, what they said in their own words, when and where, and its
  source. The owner: "we want the most known political opinion to the topic. Maybe religious people and maybe public
  opinion from any political side, left, right, whatever. I mean, what the people say, the most known people as a
  person or as a group about the topic. That will be a very good enrichment for this video and future one."
- For every person, group or animal the place's story hurt or moved, collect what came of them, with its source:
  who fell ill or died, how many, how soon, where they were taken, whether they came back. Write "no source found"
  beside one you searched for and did not find, so the script tells only what is known.
- For every person the note names, search a free photo or film of that person by name (Wikimedia Commons, Flickr, Openverse,
  the archives of the country, the person's office or party), and write the file or "no free picture found, searched ..."
  beside the name. Then search pictures of life at the place in its time: the families, the workers at work, the school,
  the shop, a feast, a protest, a court, and the known people who spoke, sang or wrote of it. A note whose pictures are
  nearly all land and ruins is not finished.
- For media, search video clips of the place first: clips from the air, clips of what a visitor sees, and clips of
  what its story left behind (the ruins, the flooded valley, the empty town). Search the sites whose clips are free
  to use (Wikimedia Commons' videos, Pexels, Pixabay, the films of a public body such as NASA, and the place's
  keeper's own films where their licence allows it). Then search sharp, large photos of the same things, old
  photos of the story's events, and maps. A clip or a photo found by a web search with no free licence is never
  used (constitution rule 29).

## Research enhancement

- For each event of the story walk, look for a picture taken in its time (an old photo, an old postcard, a press
  photo that is free to use), before one of today.
- For each voice the research collected (political, religious or public), search for a picture or a recording of
  them saying it, free to use: the speech, the statement, the protest, the service.
- For each usable item, write also the year it was taken and from where it looks at the place (from the air, from
  the sea, inside), so the scene plan can order a visitor's walk.
- Look at every clip before it counts as usable (a sheet of its frames a few seconds apart). For each one write
  what it shows second by second, the seconds worth using, whether the camera is steady, and whether words or a
  logo are burnt in. A clip nobody looked at is not usable media.
- Mark the 3 to 5 most interesting moments of the clips for the opening cut, each with its clip and its seconds and
  why a viewer would stop for it, and the best picture or clip for the closing line.
- For each photo write its size in pixels. Send every photo under about 2700 px tall that the camera will move
  through to the model server's photo enlarger (`POST /v1/images/upscale`, four times as wide and as tall), and list
  the enlarged file as the usable one, with the credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann, CC BY
  4.0". Look at the enlarged photo at full size before you list it: a face or a word the enlarger made up is not
  usable.

## Event ranking

- Score the facts people do not know about the place beside its events, on the same scale.

## Story (replaces)

- There is no separate content step: you read the ranked events, the research note, the usable media and the gap list
  yourself and write the story from them. Every fact is from the note.
- Build every scene round one thing the viewer does not know, taken from the research note's list of such facts,
  the strongest in the hook. Beside each scene write that fact in one line, and why a viewer would stay for it. A
  scene with no such fact is left out, "What you see there" and "Facts" included: "Where it is" and "Going there"
  stay short and carry one such fact each where the note has one (how far from anything it lies, the one day a
  year it opens).
- Of two people who tell the same thing, take the one a free picture shows. Write beside each scene the people it names,
  each with their picture; a person with no picture is written as who they were, with no name, and a scene of the story
  with no picture of people, of work or of a thing of the story gets one searched now.
- Tell an event only when the usable media shows it or what it left behind. An event with no such picture stays on
  the gap list and out of the plan, however important it is.
- Take the template's scene list as a menu, never as the plan. Keep the five parts every video keeps: the opening
  cut of the place's most interesting clips, where it is, the story walk, going there, and the closing line's own scene. For
  every other scene, ask whether the place has facts and pictures behind it: keep it when it has, leave it out when
  it has not, and add the scenes this place needs.
- Plan the eight parts as scenes, in their order; part 6 is two or three scenes, part 8 two (what the place is
  today, then the closing line's own scene), every other part one.
- Give the most time to parts 4 and 5, the story: about 60 seconds together. The hook takes about 8 seconds, "Where
  it is" about 10, "Going there" about 8, the ending about 15.
- Beside each scene, name the clip that carries it, with its seconds. A scene with no clip names the photo the
  camera moves through. Plan the opening cut from the moments the research marked for it.
- Beside each scene, list the events and the facts of the note it tells, by their ids.
- A scene whose events have no usable picture gets one now: search and fetch it (the concept's "Fetch a missing
  picture the moment a step finds it missing"), and only when nothing is found keep the event on the gap list.
- A scene's `kind` is a first guess at its tool. The scene plan chooses the tool after the voice exists.
- No agenda scene: the hook leads straight into "Where it is".
- Give the outline an `agenda` whose `stops` are the years of the place's story, oldest first (3 to 5 stops, each a
  year and the scenes it covers). The last stop is this year and covers the ending.
- The hook's `opening_image` is the best picture of the place, chosen as "The parts of the video" says.

## Scriptwriter (replaces)

- The video's first words say the most surprising true fact about the place, then its name. Good: "Five thousand
  people once lived on this rock, closer together than anywhere on earth. Today nobody does. This is Hashima
  Island, in Japan." Bad: "What is Hashima Island?" and "Have you ever heard of this place?": each asks instead of
  telling. Never a greeting first.
- Every sentence tells something only this place has. Read each sentence with another place's name in it: when it
  is still true, it says nothing, so rewrite it with this place's own fact or cut it. Bad: "Santorini is one of
  the most beautiful islands of Greece, loved for its white villages." Good: "The sea in the middle of Santorini
  fills the hole a volcano left when it blew the island apart."
- Write only the words. Never a tool, an action word or a picture file in a cue: where the program asks for a cue,
  write what the viewer sees in plain words ("the island from the sea").
- Read the research note and the usable media before you write. Tell the place as one story: each fact is led to by
  the sentence before it (why it happened, what it caused, what came next), never put after it as the next item of a
  list. A sentence the voice needs more than about 6 seconds for is split in two. Years are said as they are spoken
  ("in nineteen seventy-four"). The owner, of a draft built of facts one after another: "It's just a throwing fact
  without preparing the viewer, without context, without smooth transition". Bad, from that Bikini Atoll draft: "In
  their lagoon, the navy anchored ninety-five warships, as targets. On the ships' decks it left pigs, goats and five
  thousand rats. The second bomb went off underwater." Good: "The navy wanted to know what an atom bomb does to a
  fleet, so it filled the lagoon with ninety-five old warships. To see what it does to living things, it left pigs,
  goats and rats on their decks. Then came two bombs: the first in the air, the second underwater." A jump of years
  says why the story goes there ("Eight years later, the bombs had grown a thousand times stronger.").
- A place's story is full of people it hurt or moved: the ones who lived there, worked there, were sent away or
  were struck by what happened there. Each one the script names gets their outcome from the research note: who fell
  ill or died, how many, where they went, whether they came back. The owner, of a Bikini Atoll draft that said the
  bomb's ash fell on a fishing boat and its men and said no more: "So what's happening? You are omitting information.
  Was it harmful? In which way?", and of the islanders sent back home and taken away again: "So what happened with
  these people?" Good: "Its ash fell on a Japanese fishing boat, and all twenty-three men fell sick. Their radio
  operator, Aikichi Kuboyama, died seven months later."
- "Where it is" names the country, then the nearest city a viewer knows, then the distance as a trip ("three hours
  by road from Almaty"), each from the research note: the country in one sentence, then the city with its distance in
  the next ("The capital, Yaoundé, is about three hundred and fifteen kilometres away."), since the fall shows the city
  at its name.
  A sentence about the region's hills or green land is true of many places: leave it out.
- Name a person only when the usable media holds a picture of that person. Otherwise say who they were: ❌ "In nineteen
  fifty, Olga Soter arrived with her husband and children" with no picture of her. ✅ "In nineteen fifty, a mother arrived
  with her husband and children." A person named only to be told apart from others is left out.
- Say how and when a thing started, with the year, never only that it happened.
- When the story has a solution (a pipe, a dam, a wall, a law), tell the solution first, then the technical
  explanation of why it works, in the same scene right after it: how the danger builds up, and what the solution does
  to that. Never put the technical explanation before the event or the solution, where nothing yet asks for it. The
  owner, of a Lake Nyos draft that explained the magma and the gas in the deep water before the night of the
  disaster: "first we explain the solution, then we explain why it work by showing the technical explanation".
- A legend is told as what people tell, in a sentence that says who tells it, and the documented fact beside it
  comes in its own sentence.
- "Going there" is at most two sentences: whether it is open, and the one thing a visitor would not expect (of the way
  there, the time or the price). A place that is closed or unsafe is said to be so, with the reason, and the script
  never tells a way in. The reason comes from the place's own story, never a danger of the region the story did not cause (Lake
  Nyos: the lake's own warning, never the region's armed fighting).
- The ending is one closing sentence led to by the story: it goes back to the opening's fact and says where it stands
  now ("Seventy years after the last bomb, the lagoon is quiet again, and its people still cannot come home."). No
  question to the viewer.
- The first scene holds the surprising fact and the place's name, and nothing more: where it is goes to part 2.
  Part 2 goes on from the hook and never says its fact again (constitution rule 35).
- A quote is word for word from the research note and said to be one, in a whole sentence before it, and it comes
  right after the story it belongs to.
- Tell what the best-known voices said about the story, from the research note: a political figure or party, a
  religious leader or group, or the public, whichever the note holds as the most known. Say it as theirs, with who
  said it and when, right after the event they spoke of ("When the gas was found, the bishop of the region said
  ..."), never as the video's own view.

## Fact critic (replaces)

- Check every date, number, name, distance, price and quote against the research note; a line the note does not
  support is refused.
- Refuse as `major` a script whose first sentence does not say the surprising fact, a question the words before it
  already answered (constitution rule 5), and an opening that asks what or where the place is.
- Refuse as `major` a legend told as a fact: read every sentence about a ghost, a curse or a mystery for who tells
  it.
- Refuse as `major` a sentence that tells how to enter a closed, private or unsafe place, and a "Going there" whose
  price, hours or season the note does not hold.
- Refuse as `major` a name of a person the usable media holds no picture of: list every person the script names, and write
  the file that shows each one beside the name. The fix says who the person was in place of the name.
- Refuse as `major` an advert word ("paradise", "must see", "best kept secret", "breathtaking"): the script says
  what is there.
- What a newspaper reported is told as "the Guardian reported", never as plain fact.
- Refuse as `major` a script that leaves out what the best-known voices said (political, religious or public) when
  the research note holds it, and an opinion told as the video's own view or as a fact: read every opinion for who
  holds it and when they said it.
- Refuse as `major` a person, a group or an animal the script puts in harm's way or moves without saying what came of
  them: after each such sentence, ask "and what happened to them?", and name the outcome the research note holds.
- Refuse as `major` a technical explanation of how the danger works that comes before the solution, when the story
  has one: find the sentence that names the solution and the sentences that explain the mechanism, and check the
  explanation comes right after the solution.
- Refuse as `major` a fact the sentence before it does not lead to, inside a scene too: read the script aloud in
  order and mark each sentence you could move elsewhere without anything breaking.
- Refuse as `major` a sentence that is true of many places: read each sentence with another place's name in it.
  Refuse as `major` a script in which fewer than half of the sentences tell a fact of the research note's list of
  what people do not know, and name the facts of that list the script leaves out.

## Scene plan (replaces)

- You plan one scene at a time, after the voice is made. For every sentence of the scene write one line: the second
  it starts (from the narration's timing), the picture on screen while it is spoken, what moves or changes in that
  picture, and the tool that shows it. A scene has one tool unless its words need a second.
- Name a picture only from the usable media, by its file and its line on what it really shows, or as "new sketch:"
  with the moment to draw. A picture that shows another place or another year than the sentence names is never
  planned as if it were the right one.
- When a sentence has no usable picture, search and fetch one first. Only when that finds nothing, order a sketch
  as "Draw sketches" allows, with the searches you made beside it, or hold the nearest true picture with a move.
- Every picture or word on screen comes in at the word that names it, never before (constitution rule 3). A
  sentence the voice needs more than about 6 seconds for gets a second change on screen.
- Beside every sentence write three things: the person it names and the picture that shows them; the camera move, with the
  spoken words that name the thing it goes to (they go into the part's `named_by`), or "own small push"; and the kind of
  picture (`people`, `work`, `building`, `thing`, `land`). Two `land` lines never follow each other in the story.
- Place every year, date and name tag top left, in every scene and every tool: in `footage_mix` a `text` with
  `place` set to `top_left`, in `spotlight_photo` a `label` with `place` set to `top_left`, in `place_dive` the
  name's own tag, in `screen_recording` a `text` with `place` set to `top_left`. Give every scene of these tools the
  style's `tag` setting, `{"look": "line", "left": 120, "top": 90}`. Before you hand the plan on, list every tag of
  the video with its scene, its place and its look, and change each one that differs.
- For a sentence about an event, name the picture or the clip that shows the event or what it left, and write
  beside it what in the picture shows that. When you can write nothing there, the sentence goes back to the
  scriptwriter to be cut: never plan another picture of the place under it.
- Read the whole plan once before you hand it on: no picture in two scenes, no tool in two scenes in a row, no tool
  in more than 2 scenes (constitution rule 37, which the build checks), and no scene whose words name something the
  plan never shows. Photos of one visit count as one photo, at most two in the video: Bikini Atoll's draft showed
  four photos of UNESCO's 2005 visit, and closed on that visit's beach right after its reef, the same sea and
  surf. The owner: "You are showing the same screen where you stopped before the last scene, then you showed the
  same image with the brush effect."
- Write the plan into the video's direction file, scene by scene, in plain words a person can read.
- No scene shows a title (every scene's `header` is ""; in a Studio project every scene has `titleIsDefault` true).
- No presenter, no `object:` pictures of the library, no icons.
- The tools of this style, by part:
  - **Hook**: the opening cut on `footage_mix`, the style's mixing tool: 3 to 5 clips of the place in its
    `footage`, each about 2 seconds, each taking the screen with a `show` at its word in a short crossfade (never
    through black), the last one on the thing the fact is about; the name comes in as a short label (`text`) at
    its word. The owner: "a mixing tool that mixes videos and images and background music. Mixing is not merging.
    Maybe you insert something between something, or cut or expand." So mix: `insert` a photo or a second clip
    into a running clip for a detail the words name, `cut` a clip on to its better second, and `stretch` a clip
    that is shorter than its words. A clip is an `.mp4`; the tool cuts it to the tall frame's film place itself. A
    place with no free clip puts its photos into the same `footage`, each with a `move`.
  - **Where it is**, one scene: `place_dive`, one fall from space: the earth turns to the country at the word that
    names it (`country`; the scene's `country` field writes the country's name under the marker at that step, so set it
    only when this scene's words name the country there, and leave it out when the hook already said it: an Armero
    draft wrote "Colombia" over a sentence that named only Cali), the nearest city a viewer knows comes in beside the place with a line to it at the word that
    names the city (`city`, the scene's `city` with its name, latitude and longitude; a city under about 220 km away in a
    straight line is refused, so name a bigger city farther off, and measure the distance from the two places'
    coordinates before the words are written: Armero's sources gave Bogotá as 169 km away, its coordinates put it 97 km
    away, and the fall refused it after the voice; the city's dot and name show only once the camera has closed in,
    about 1 second after the `city` step starts, so start the step about 1 second before the city's word: an Aral Sea
    draft started it at 0.75 of "The nearest city with an airport is Nukus." and the name came after the sentence),
    the camera falls into the map round the place (`map`), then on through real pictures
    from space, from the widest to the closest (`zoom`), the place's name comes in at its word (`name`), and a
    photo or the place seen from above closes it (`photo`). The owner, of this fall kept in real pictures:
    "Nice". Every video of this style keeps it. Give each picture from space the width of ground it shows in
    kilometres; the tool refuses a step that would enlarge a picture more than 2 times, and only after the voice, so make
    each closer picture at least half as wide as the one before it (22 km, then 11 km, never 8). With no free picture of
    the place from space: two scenes, `globe`, then `map`. For a place in open sea (an island far from any
    coast, an atoll), leave out the `map` step: the map round it is plain blue water, and a draft showed a flat
    blue screen with one dot there. Go from `country` straight to the widest picture from space. The same holds deep
    inside one country (a lake far from any border or coast): the map round it is one flat colour, and a Lake Nyos
    draft showed a beige screen with one dot. The tool leaves its map out by itself wherever it would be one colour, and wherever no sea is in view (an inland
    place on a border: an Aral Sea draft showed two beige tones and a dashed line). A satellite
    scene lies tilted in its file with empty corners round it: cut each picture inside the scene, in the tall
    frame's shape, with the place and a margin round it, before you give it its width. A whole Landsat scene of
    Bikini Atoll showed grey triangles for 2 seconds of the fall. A ready-made cloudless map of the whole earth has
    holes over open sea and fills them with one flat blue: for a place at a coast or on an island, cut the pictures from
    one clear day of a satellite (Sentinel-2) that covers the whole area. The build refuses a picture with
    such a hole over more than 10% of its area.
  - **What you see there**: `footage_mix`: clips of the place, one to a sentence, in the order a visitor sees it,
    with a photo mixed in (its `move` set) where a sentence has no clip. Never a photo beside a list of points.
  - **The story walk**: one picture for each event, in time order: `spotlight_photo` with `photos` and `light`
    set to `none`, so each photo fills the frame in even light and the camera glides to what the sentence names
    like filmed footage (a sentence that names nothing in the photo gets no `focus`), with the year as the caption of each. Use photos about 2700 px tall or more, so the
    camera can close in, a small one enlarged first (Research enhancement). An event whose
    trace was filmed (the dug-out town, the ruin, the dam) is told over that clip in the scene of "The turning
    point" or "What you see there" when its words belong there. All events of the walk go on this one scene, never
    on several scenes of the tool.
  - **The turning point**: the one picture of that event in a tool the scenes beside it do not use: `year_ruler` with a
    second picture of what the event left, or `footage_mix` while the video has one of its two scenes free, the camera
    moving in (`focus`) on the thing the voice names. Never the brush (constitution rule 37). In `footage_mix` a year is the
    style's tag, top left, and only where the voice says it.
  - **Facts**: a number is a `stat_blocks` scene, the number beside the same measure of a thing the viewer knows. A
    fact a source printed is said by the voice, with who printed it ("the BBC reported"), over the picture of the
    thing, never as a clipping or a card laid over the photo: that is a picture on a picture (constitution rule 4),
    and a Lake Nyos draft was sent back for it. Leave `clipping_photo` out of this style.
  - **Going there**: `map` with the way from the nearest city, when the way is part of the story. In a tall video
    the map tool still draws a region on a card between black bands, inside the words' safe area (a Lake Nyos draft):
    until the tool fills the frame, say "Going there" over a photo of the place in the scene before. Its price, hours
    and season are said in words over a picture of the place, in the scene that tells who may go there, never as a
    chart of numbers: a flat chart of coloured blocks breaks the look of real footage the rest of the video has. The
    owner, of such a chart before the closing scene: "why this scene is needed and why this design doesn't fit ...
    we're showing number and color, okay, but is it relevant?" Say only the numbers a viewer can feel, and leave out a
    price or a season that adds nothing to the story.
  - **Ending**: `footage_mix`: a clip of the place today, not shown before in the video. With the hook and "What
    you see there" this is the tool's third scene, which the build allows only in a video of 24 scenes or more (one
    tool builds 2 scenes, or one for every 8 scenes); in a shorter video the ending is a `spotlight_photo` with
    `light` set to `none`.
  - **The closing line**: its picture is one no earlier scene showed, from another shoot, and plainly
    different from the picture the scene before ends on. Until the owner picks a design: `place_dive` with only the widest
    picture of "Where it is" (the closer ones are cuts of one shoot, and the build counts each place they show) and
    one `rise` step at the pause, so the camera rises from the place back out to the
    earth while the closing sentence is spoken, and the video ends where it began. Since the rise opens on that
    widest picture from space, the scene before the closing ends on no picture from space (a picture from space earlier
    in that scene is no fault, since the cut shows only its last picture): a Lake Nyos draft ended
    "Going there" on its 24 km picture, and the closing opened on the 48 km picture of the same shoot, the same green
    screen twice.
- This order of tools keeps rule 37 as it stands. When you change a scene's tool, count again.
- A `screen_recording` scene of this style sets `film_under_captions` to true, so the place's film fills the frame down
  to its bottom with the captions on it; without it the tool keeps a solid strip under the film for the captions, which
  reads as a black band under the clip (an Aral Sea draft). Give every clip of `screen_recording` and `footage_mix` its
  `clip_end`, the last of the seconds the research marked worth using, and check that `clip_start` plus the scene's
  seconds times `speed` stays inside it: a film from space that starts its years over in its last seconds showed the
  full sea of another year under "the small northern sea came back" (an Aral Sea draft), and the build now refuses a
  clip played past its `clip_end`. Give every `point` after the first in such a scene `"keep": true`, so each place the
  voice names stays on screen until the scene ends (constitution rule 18): without it each arrow went when the next
  came, and an Aral Sea draft's dam arrow was gone while the voice still spoke of the sea behind it.
- A picture from space or a map that a source annotated (drawn outlines, red rings, arrows, words such as "Land
  Bridge" or "laboratory") shows words and marks the voice never says (constitution rule 3), and a camera move carries
  them to the frame's edge (rule 8). Before you plan it, look for drawn marks on it: cut a copy without them, or remove
  them in a copy (fill each mark from the ground round it) and look at the copy at full size for a smear, or choose
  another picture. An Aral Sea draft showed NASA's "Land Bridge" and "Kantubek (laboratory)" labels for 20 seconds.
- A photo is shown whole and large. A wide photo goes to a tool that fills the tall frame by moving across it
  (`spotlight_photo`), never small between empty bands, and no tool pads a photo with a copy of itself
  (constitution rule 4).
- A year written on a picture is the year the voice says over it (constitution rule 12), and the picture shows
  that time, or what that event left behind (rule 40).
- A caption names only what the research note holds and the picture shows.

## Words against plan

- Add to the check of each scene: the plan keeps the five parts of the style (the opening cut of the place's most
  interesting clips;
  where it is, the earth then the map; the story walk with every event of the note in time order; going there; the
  closing line's own scene). A missing one is a fault. A closing question to the viewer is a fault too, and so is a
  closing line that does not go back to the opening's fact.
- Add these faults: a picture of another place standing in for this one; a picture of today under a sentence about
  the past while a picture of that time is in the usable media; a map or a globe on screen for more than about 8
  seconds with nothing moving; a photo planned for a sentence while the usable media holds a clip that shows the
  same thing; an opening planned on one picture while the usable media holds clips.
- Go through the plan twice more, and mark each of these as a fault. First the people: write down every person the words
  name and what is on screen at the name; a rock, a house or a sign under a person's name is a fault. Then the camera:
  write down every camera move, the thing it goes to and the spoken word that names that thing; a move with no such word is
  a fault, and its fix is no move or another photo, never a word added to the script for it. Then read the kinds of picture
  in order: two of land in a row in the story are a fault.

## Draw sketches

- The story walk is this style's time rail: it holds at most 2 drawings.
- Never draw the place as it is today: its photo exists. Draw only a moment of the past that no photo shows (the
  place before it was flooded, a building that is gone, the scene a legend tells), and only when it is an
  interesting moment.
- A drawing of a legend shows the place and what is told, never a ghost's face, blood or a body.

## Scene designer

- Build each scene as its checked scene plan says. In `spotlight_photo`, read each box off the picture itself: the
  thing the sentence names, never the middle of the picture. On a wide photo the camera crosses it one way, each box
  once: a Lake Nyos shore panorama went water, near bank, hills, water again, torn bank, hills again, and the owner:
  "Never move left and right in image like drunk bitch".
- In a `map` scene, the pin drops at the word that names the place and the route is drawn at the word of the
  distance; the map is zoomed so the place and the nearest city both stand inside the middle of the frame, away
  from the 120 px a phone cuts off each side.

## Voice

- The narrator is the woman's voice of the actor videos, ZONOS3 `default_de4d191ca7574982` (the project's `voice`
  `zonos3:default_de4d191ca7574982`; its seed, tone and pace come from the program's settings). The owner: "the
  default voice has changed for this style from the male Michael to the female, the one used in the actor style."
  Speak her at speed 1.0, her own pace. When a version of a video needs another take or speed, set the project's
  `voiceTake` (the take of every line without its own `take`) and `voiceSpeed` (1.1 is 10% faster), never a `take` on
  each line.
- The music is made new for each video by the music model, from a request of two parts: the mood, which the taste
  gives, and the sound of the place's own country or region (its instruments and its rhythm). The owner: "if it's a
  city in Spain, we can ask it to create excited Spain music background theme or horror Spain music scene depending
  on that." For a Greek island in the `vacation` taste: excited, warm Greek island music. Where the concept's part
  says "in the spirit of the person's best-known work", read: in the spirit of the place and its country.
- Listen to the music before it goes into the project, and say in one word the mood you hear. When that word is not
  the taste's mood, make it again. Never take a track of the library by its description in place of it. **Why:** a
  holiday draft got a library loop described as relaxing, and the owner: "it feel scary. Do you want to give a scary
  atmosphere?"
- The music starts with the opening's first clip. The opening scene sets `musicInPauses` to `up`, so the music
  rises to 10 dB under the voice wherever nobody speaks in it, as the owner asked for clips "merged or remixed
  together with some background music".

## Scene review

- Refuse as `major` a video that does not open on the place itself, one that opens on one still picture while the
  usable media holds clips of the place, one whose "Where it is" comes before the hook, one with no "Going there",
  and one whose story walk is not in time order.
- Refuse as `major` a photo or a clip shown on a carrier (a postcard, a notebook page, a file, a card, a window), and a
  scene told over a photo while the usable media holds a clip that shows the same thing.
- Refuse as `major` a camera that goes to a thing the voice does not name then, and a person named while the screen does not
  show them. Go through the video sentence by sentence and write for each: who or what the voice names, what the screen
  shows, and where the camera goes. A viewer who hears a name looks for a face.
- Refuse as `major` two sentences in a row of the story told over land alone (a hill, a rock, a cliff, an empty valley).
- Count the seconds of the video that show a clip. When the usable media holds clips and they fill less than a
  third of the video, say so as a `major` fault of the plan.
- Refuse as `major` a picture of another place shown as this one, and a legend shown as a fact (a "ghost photo", a
  drawn ghost).
- Refuse as `major` a video whose year, date and name tags do not all stand top left in one look: look at every
  frame that shows a tag and write down where it stands.
- Refuse as `major` a sentence about an event spoken over a picture that shows neither the event nor what it left
  behind, and a scene whose words tell nothing a viewer does not know.
- Refuse as `major` a frame with an empty part: a black strip under a clip, the grey or black corner of a
  picture from space, a flat blue screen in the fall. Look at the fall from space every half second.
- A scene of this style that is plainer than the template's scene of the same part is a `major` fault.
- Refuse as `major` a closing scene that opens on a picture like the one the scene before ended on, and a third photo
  of one visit in the video: put the two stills of each cut side by side, and list every photo's source and day.
  Pictures from space of one shoot count as one picture too: they come in the fall and the closing rise only.
- Refuse as `major` a clipping, a card or a quote box laid over a photo, and anything a brush draws on a picture.

## Assembly

- The finished file is under 180 seconds; a longer one is not a Short and is cut back at the story step, never sped
  up.
