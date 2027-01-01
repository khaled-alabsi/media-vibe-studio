# Taste: book

Style: `quotation`

Changes: the look and the tools of the words, the story and the words' return. The whole story is read in one real old book on a
wooden table: the person's words stand on its first page and a pencil underlines them, then page after page is turned, each with a
photo and the sentence the voice reads, and a page is torn where two people part. The order of the parts, the words, the voice and the
music stay the style's.

Example and template: `agent-context/styles/examples/quotation/tastes/book/` (its `README.md` names the sample, and `template/` is the
start of a new video).

Atmosphere: a quiet afternoon at a wooden table by a tall window, alone with an old book. Soft daylight on yellowed paper, prints laid
between the pages, the small sound of nobody else in the room.

Feeling: close and honest, as if the person had written it down for you alone. Calm and a little wistful; it aches when a page is torn or
an empty one comes, and it is at peace at the end.

Look: a real 3D book seen from above. Cream paper, dark brown book letters, brown-grey photos with a pale rim, green cloth and warm
wood; pages that bend and fall over as paper does, one torn edge, pencil lines at the start only.

Themes: somebody who wrote (memoirs, letters, a diary, poems, plays) or whose words stand in a book; an honest look back at one's own
life; a thoughtful, tender or changeable character; love and parting, joy beside sorrow; a life of before about 1930 that has good still
photos and little film.

Not for: a loud, fast or funny life, a story whose best proof is moving film, a person of today whose colour photos would look strange in
an old book, or a story about something made by hand.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything else the
style says of that scene still holds (what it tells, when things come in, which photo to choose).

The owner, of the first draft: "Need enhancement to make it more realistic and natural". Of the second, with a real table, daylight
and paper that moves by itself: "Yes, nice one", and: "This underlining is okay at the start, but it should not continue, because it will
be boring."

## Every video

- The project's `style` is `whiteboard`. The colours are the book's own; set no others.
- The pencil underlines the person's own words in the opening and nothing after them.
- Give every scene of the book the same `title`: the name of the person's own book when the words stand in one, else the person's name.
- A page holds the words the voice reads, word for word, with years and numbers in figures ("In 1864, she married ..."). No subtitles
  stand over the book.

## Scene plan

- The words: `book_quote`, with one to three `marked_words` only when they carry the quotation.
- The story: `book_pages`, the whole of it in one scene of up to 32 pages, so the book is never left. Only a film of the person in the
  middle makes two scenes of it; the second then counts `first_page` on from the first.
- One page to nearly every sentence, one new photo to each page, and none open for more than about 6 seconds. A long sentence that names
  two things goes on two pages.
- Tear one page of the video, two at most: at the word that says two people parted or something ended. Two people of that sentence stand
  side by side on it, the one who goes on the right. An empty page once at most, for a silence or somebody who is gone.
- Show a picture out of a book or a newspaper as it was printed, cut to the picture itself: never a photo of a page on a page.
- A free recording of the person's own voice plays while a page with their portrait lies open, with the spoken words on it.
- A film of the person goes into one `footage_mix` scene, between two scenes of the book.
- The words again: `book_quote` with `still` true, 7 seconds. The closing question: `depth_photo`, as the concept says.
- Use no `transcript_quote`, `film_reel`, `spotlight_photo`, `year_ruler`, `text_card` or `thread_` tool in this taste: they read as
  another video.

## Scene review

- Refuse as `major` a pencil line on any page after the opening, a page whose words differ from the voice, a page turned before its sentence is
  read, a torn page at words that speak of no end, and a photo in which the page cut a face.
