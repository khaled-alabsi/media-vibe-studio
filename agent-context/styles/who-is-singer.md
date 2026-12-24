# Style: who is singer

Fits: a short biography of one singer or band, told by a narrator over photos, as a tall YouTube Short of up to three
minutes. An actor has `who-is-actor`, a place `who-is-place`.

Concept: `who-is` (`agent-context/concepts/who-is.md`). Tastes: three designs of the whole video
(`agent-context/tastes/who-is-singer/`), `stage-and-records`, the look this file describes; `concert-poster`, printed
concert posters in daylight colours; and `sound-picture`, photos in the shapes of sound (columns, rings, a plucked string,
a wave). The last two have their own tools for the opening, the life, the songs, the quote and the death.
A project with no taste is made as this file says.

Choose the design of every new video by the theme of its story, never at random and never because the last video had it or
had another. The owner: "The worker should choose depending on the theme. We explain each design atmosphere and theme, the
worker chooses." Do it when the story is written, before the scene plan:

1. Run `mvs pick-design who-is-singer`. It prints each design's atmosphere, the themes it fits and the stories it is not for.
2. Write the story's theme in one sentence from its `thread`: what the singer wanted, what it cost, and the feeling it leaves.
3. Take the design whose atmosphere has that feeling and whose themes hold that story, and none whose "Not for" names it.
   ❌ "It has not been used for a while." ✅ "Her story is about a voice she did not trust, and this design is about finding a voice."
4. Run `mvs pick-design who-is-singer --project <project.json> --design <name> --why "<what of the story it fits>"`, and read
   that taste's file with this one. The build refuses a new video with no design or no reason.

When the owner names a design, take that one, and write that as the reason. A new version of a finished video keeps the design
it has. A new design joins the list (`video_designs` in `who-is-singer.workflow.json`) once the owner accepted its draft, with
its own `Atmosphere:`, `Themes:` and `Not for:` lines, which name stories no other design names.

Every rule of the concept holds: the eight parts, the face from the first second, one narrator with no moods, music
made new for the person, real photos before drawings, the closing question in its own scene. This file adds only what
is a singer's own: the designs of the stage and the record, and the music. The designs were built and kept one by one
on the Freddie Mercury draft (`output/who-is-freddie-mercury-draft/project.json`), which is the example until a
singer video is published.

## Every worker

- Nothing on screen plays the singer's music, since the singer's recordings are under copyright and are never played:
  no turning record, no needle, no running tape, no play button. The owner: "showing a playing record that we cannot
  play it's a bad idea."
- Every object on screen is cut from a real photo, never drawn as flat shapes. The owner sent back a flat red sleeve
  ("Cheap"), a drawn disc and a drawn record crate.
- The words on screen take the look of the singer's kind of music, named once for the video as `genre` in every
  singer tool: `rock`, `metal`, `pop`, `soul`, `country` or `hiphop`. The owner: "the text should be dynamic depending
  on the character. So if it's hard metals, it would be like another font, maybe with some skulls on it."
- A singer's mother, father or partner with no photo of their own is told over a stage photo of the singer already on
  screen, never over a new close portrait of the singer: a viewer takes a glamour portrait that comes in at "she lost
  her mother" for the mother (the concept's scene plan rule on another person).
- No date stays on a photo: the year and the place come in at their word, stay about 2.5 seconds and leave again. The
  owner: "Something that is stuck on the image, I don't like it. If it's something it show and hide after that in very
  very creative way, it would be nicer."

## Scene plan

The parts every video of this style keeps, in this order:

1. **The opening, `stage_bar`.** The portrait fills the frame; a bar across the full width comes in under the chin,
   with the singer on stage in a small window on its left (stage photos with a moving camera) and the best-known song
   and the name on its right, each printed at its word. The owner picked it: "Yes use this". The small window is a
   picture on a picture, which the owner allows for this bar only. The window's camera keeps every face of its photo
   whole inside the window for its whole move: the owner, of a face slid half out of it, "Faces are moved in this
   video out of the box".
2. **The life, `tour_photos`.** The life photo after photo, each filling the frame while the camera travels across it,
   a fast sideways move to the next, and a backstage pass with the year and the place that drops in and is pulled up.
   The owner: "I like how you are sliding the images and the animation." This scene is the one exception to the
   constitution's rule 37, which allows one such sweep in a video: keep the sweeps in this scene only.
3. **The songs, `gold_disc_wall`.** The best-known songs as records on a red felt wall, the camera close on each at the
   word that names its song, then down to the next, and out to the whole wall at the end. Never a drawn box or crate
   that a record pops out of. A song hangs as a gold or platinum record only when the research note holds that record
   award for it (`certified`); a song with none hangs as a plain black record, the tool's default. A sentence
   that says another award (an Oscar, an Emmy, a Grammy) is never spoken over this wall: it goes to the scene before or
   after, where the award itself fills the frame at its word (`footage_mix`, `spotlight_photo`), and the wall starts with
   the next sentence. The build refuses such a sentence on the wall. ❌ "Their song Falling Slowly won an Oscar" over the
   song's record: "The speaker says oscar for song But the scene shows a disck?" ✅ The statuette closes the scene of the
   film, then the wall opens on the song. The owner,
   of Dolly Parton's wall that showed "I Will Always Love You" and "9 to 5" as gold records with no such award in her
   research: "if it's [an Emmy], you should show an [Emmy]. If it's a film reward, you should show film reward. If it's
   got no reward, you should just show it as a normal, let's say, CD player or a tape."
4. **The death, `memorial_photo`**, when the singer died, and **the closing question, `depth_photo`**, in its own
   scene over a new photo. Take one whose clothes stand out from the background: of a singer in black on a black stage only
   the head is cut out, and the build refuses it.

Between them, general tools fit the other parts: `spotlight_photo` (a place, a statue, an honour), and
`screen_recording` with `layout` `tv` for the singer's own speaking voice from a free interview, never a song.

## Voice and music

- The narrator is the concept's: Savannah, with no moods.
- The music is a new piece in the mood of the best-known song's most remembered part: its instruments, its tempo and
  its feeling, never its tune or its words, a short part looped under the whole video. The owner, of Freddie
  Mercury: "music similar to Bohemian, the song that says Mama, I Got to Go, just a small part of it and keep repeating
  it." Write the song and the part it follows into the music prompt, and listen to the loop before it goes into a
  video.
