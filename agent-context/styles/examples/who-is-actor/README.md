# Example and template of the who-is-actor style

**The example** is the Studio sample "Who is Patrick Stewart" (`studio/samples/who-is-patrick-stewart/`), the video
published on YouTube. Open its `project.json` before you plan a video of this style: it shows every scene's tool, its
data, its spoken words and its events, and its `media/` shows what each picture is.

**The template** is `template/`: the sample's 11 scenes, tools, events and brush spots, and a 12th, the memorial, with every photo a grey card that
names what goes there, every spoken line a sentence that says what it tells, and the interview a grey placeholder clip.
A new video of this style starts as a copy of `template/` in `output/studio-projects/<name>/`: put the person's photos
into `media/` and write the words. The opening on the actor's photo and the time rail (every important event, sorted in
time) are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended (the style,
"Every video keeps two parts of the template").

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the hook | `brush_photo` | a tall portrait of the person, the newest fact, then "Who is <name>?" |
| 2 Who the person is | `brush_photo` | another portrait, the job and the two best known roles, a note with the years of the life |
| 3 Reel: childhood | `film_reel` | the place of birth, the first spark, an early friend or the school |
| 4 Reel: the first stages | `film_reel` | the first stage, the first company, the first big part, each with its year |
| 5 The break | `brush_photo` | the person in the years of the break, a note with an award and its year |
| 6 In their own words | `screen_recording` (`layout` tv) | an interview clip of the person, introduced before it plays |
| 7 A friend | `brush_photo` | one photo of the person and a friend, each face marked, a note with the city and year |
| 8 Reel: the famous years | `film_reel` | the famous role's years, what came after, the return |
| 9 The second famous role | `brush_photo` with two `photos` | the second role, then a line with a co-star |
| 10 Reel: honours | `film_reel` | the awards and honours, each with its year |
| 11 Closing: the tribute | `brush_photo` | a colleague's words about the person, then what the person leaves behind |
| 12 The death | `memorial_photo` | only when the person died: the photo turns black and white into a framed portrait, with the name, the years and the place; the voice says both years |

`internal/works/who-is-actor-template/make_template.py` made the template from the sample. When the style changes, or
a new video of it becomes the owner's approved sample, make the template again from that sample in the same change.
