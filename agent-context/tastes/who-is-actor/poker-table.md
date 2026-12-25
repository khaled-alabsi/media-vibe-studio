# Taste: poker table

Style: `who-is-actor`

Changes: the look and the tools of up to six scenes. The big moments of the life happen on a worn poker table under the lamp of an old
saloon, and gloved hands move every card and chip: the roles are court cards dealt one after the other, a photo is a card on the felt, a
lucky chance is a free place in a row of cards, a fight against somebody stronger is a bet against towers of chips, and at the death the
lamp goes down over one card. The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: the back room of an old saloon late in the evening. One warm lamp over worn green felt, dark wood, leather and brass, and
everybody waits for the next card.

Feeling: the tension before a risk, the pleasure of a calm player who is not afraid of bigger ones, and a quiet table at the end.

Look: real-looking cards of old cream paper, clay chips, engraved court cards in black and red, brass plates with cut letters, grey kid
gloves; deep green, brown, brass and black, with the photos in their own colours.

Themes: a calm charmer who bet a career and stood up to somebody far stronger; a start with bad cards; luck at the right moment; an actor
who took a studio to court, walked out of a contract or played gamblers, card players and western heroes.

Not for: somebody who lost to gambling, drink or debt, a grave life with no risk in it, a child star, an actress of gowns and glamour, or
a rebel of the open road (`highway` tells that better).

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

Start a new video of this taste as a copy of its template when `agent-context/styles/examples/who-is-actor/tastes/poker-table/`
holds one, and before that as a copy of the film set taste's template with the tools below in its scenes.

The owner, of the first draft: "Yes, the design look nice, beautiful, but I don't know if it is fit for the character ... I'm not sure what
the design want to tell us." When a later draft for the same actor showed a kitchen, he pointed back to this table.

## For every worker

- The project's `style` is `black`, and the colours are the tools' own. Set no other colours.
- What happens to a card or a chip is what happened to the person. Write beside each scene on the table which event of the research note it
  is, and leave the scene out when you can write none.
- The table never speaks of money or of gambling: put no sum, no currency and no word of a game on the screen, and never let the voice say
  that the life is a game, a bet or a hand of cards. The look says it, the voice tells the life. A game the person really played is told
  like any other fact.
- Words on the screen are few: a name, a place, the rival's name, the years, the quote.

## Story

- The scenes are the style's, in its order: the roles (5 seconds, no words), the opening on the actor's photo, the life in time order, the
  quote, the death, the closing question. The first scene is a `poker_roles`, which takes the place of the style's film strip.
- The table opens the video and comes back only at its big moments: the lucky chance, the fight, the quote and the death. The rest of the
  life stands on full screen photos ("Scene plan").
- Tell the lucky chance and the fight step by step, one sentence to a move: who came, who left, who took the place, what came of it; who the
  rival was, what it took away, what the person did, what was at stake, how it ended.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv), between two of
  these scenes.

## Scene plan

- The roles: `poker_roles`. Four to seven cards of the best known roles, the best known one last, since it is the King of Spades; one
  animation with `words` "" and one `run` of 5 seconds, or 7 seconds for seven cards.
- The opening on the actor's photo: `poker_photo`. One photo of the face, and the name's `caption` at the very word that says the name. When
  the opening is spoken over more than about 8 seconds, a second photo from another occasion comes at the surprising fact.
- A lucky chance: `poker_place`, only when somebody really left a place that the person took. `row` is `cars` for a parking space and
  `cards` for a part or a seat, and `leaver` says whether a woman or a man left it. The photo is the person at about that age.
- A fight against somebody stronger: `poker_bet`. `rival` stands on the word that names it, `take` on what it took away, `raise` on the
  person's answer, `allin` on what was at stake, and `win` only when a source says the person won.
- The quote: `poker_quote`. A photo with the speaker's face in its upper half. The lead-in and the quote are one animation, with `show` at
  the lead-in's last words, so the words come onto the card as they are spoken.
- The death: `poker_farewell`. A calm photo with the face in its upper two thirds; `remember` on the words of the death, and after it one
  photo for each sentence that follows, at most two.
- The closing question: `depth_photo`, as the concept and the style say.
- The scenes between them are full screen photos that slide to the next (`footage_mix` with `how` `slide`), as constitution rule 44, step 5,
  says.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste, and no tool of the comic, the jewel case, the pop-up book,
  the night train, the highway or the quotation style's playing cards: they read as another video.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- A role's card shows one thing or one place of the role, with nobody in it. An old free photo of such a thing (a steamboat, a trailer by the
  sea) is as good as a drawing, since the tool engraves every picture in the same lines; look for one first, and credit it.
- Draw what no free photo shows in the look `engraving-source`: `mvs pick-drawing-look <project.json>` writes it into the project and prints
  its look sentence, which opens every prompt (the picture protocol's part 2). It takes the place of the style's film negative.
- Never draw the work's own design (its vehicle, its costume, its emblem), and no letters.
- Look at each card at full size on the finished frame: a thing you cannot name there gets a plainer picture with stronger light and shade.
- These pictures are seen as they are, so each drawn one goes to the protocol's critics and carries its review.

## Assembly

- Build the video on a machine whose graphics card is free: each of the six tools takes about half a minute to a minute of drawing for a
  second of video. When other machines have a free card too, let each draw scenes of its own with `scripts/draw_scenes_elsewhere.py`: its
  first lines say how, and the next build takes the finished scenes.

## Scene review

- Refuse as `major` a first scene that is not a `poker_roles` of at least four cards resting on the best known role, a card whose picture a
  viewer cannot name, a scene on the table with no event of the person's life behind it, a sum or a word of a game on the screen, a plate or
  the quote's card over a face, a plate that names something the voice does not, falling towers for a fight no source calls won, and a
  quote's card with any words but the speaker's own.
