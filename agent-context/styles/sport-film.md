# Style: sport film

Fits: workout music and other songs that shall make the listener train, as a long video and a Short: a short sport film cut on the beat, with
one athlete, one place, hard light from behind, sweat and will. It is made of generated pictures that look like photos, with short filmed
scenes between them. Leave it for songs about love, loss or a joke, whose feeling an athlete does not carry.

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template, since each song gets an athlete and a place of its own. Its examples are the designs in
`design-playbook/index.md`, "Sport film": `design-playbook/sport-film-of-photos.md` for the pictures and their layers, and
`design-playbook/player-in-the-empty-arena.md` for the filmed scenes.

## What the viewer sees

1. **One athlete, the same from the first to the last second.** Each song gets an athlete of its own, a woman or a man from eighteen to
   about fifty. The films together show a balanced mix: trained, strong people one looks up to, and somebody else in between.
2. **One place at one time of day,** taken from the words of the song: a night road, an empty arena, a factory hall in a storm.
3. **Movement on the beat:** a step, a ball or a barbell lands on the kick.
4. **An equalizer that is a thing of the place:** lamps on the seats, the lines of the lanes, the windows of the city. Never bars laid over
   the picture.
5. **A new picture on every drop,** with the strongest one on its first beat.
6. **The artist's name once,** in the last seconds, on a thing of the place.

## What works

- Hard warm light from behind that draws the edge of the body.
- The eyes and the face close, then the whole body in full movement, then the athlete small in a wide place.
- About seventeen different filmed scenes of 2 to 4 seconds in a film of three minutes: each a deed with a start and an end, laid on the beat.
- The shout inside a training scene: a second take of the boxing, the run or the lift, in which the athlete shouts while going on.
- A story in few turns: the start alone, the pain, the moment where it nearly ends, the win.

## What to avoid

| Never | Because |
| --- | --- |
| A 3D figure or a 3D place as the main thing | it reads as a game and motivates nobody |
| Animals, jokes, cute or sad pictures | the video shall make one want to train |
| Skin that is smooth and evenly shiny | it reads as plastic: pores, sweat and uneven skin must show |
| A bar, a ball or a rope that goes through the body | one single frame of it breaks the film |
| An exercise no coach would show | a pull-up has the bar before the face and the chin over it, a lift passes before the throat and ends over the head |
| Steps that repeat one leg, jump back or swap sides | left and right come in turn, a step lasts 0.25 to 0.8 seconds |
| An athlete who stops in the middle of a run, or a photo of one that stands for longer than a second | it looks as if the video had stopped while the music goes on: let them run on, or slow the run and let the camera circle them |
| A filmed scene that starts again inside its shot | the viewer sees at once that the same few seconds repeat |
| One filmed scene in more than three shots of a film | the video gets boring: the viewer has seen it and waits for something new |
| A run or an exercise that keeps one speed while the music gets faster | the body then ignores the song |
| A coat, a suit, street clothes or a thick knitted sweater on the athlete | the film is about sport, so the clothes are too |
| A shout as a scene of its own in every film | it repeats from film to film and stands apart from the training |
| Letters, brand marks or numbers on clothes | the picture models like to add them |
| A close picture of feet, hands or legs that do not stand as in life | two big feet that point at each other look like a mistake, also when each one is drawn well |
| A lamp that is half lit and half dark | the light then lies over the picture instead of coming from the lamp |

## The film's list

`internal/works/song-visualizer/sport-style/<song>.json`, below called `<list>`, holds every picture and every scene with its words, so that
anybody can make them again. Copy the list of a finished film and change it.

## Song idea

1. Take the place, the hour and the story from the words of the song. Four turns are enough: alone at the start, the pain, the moment where
   it nearly ends, the win.
2. Choose an athlete no other film has: another age from eighteen to about fifty, another face, hair, build and clothes. Read the athletes of
   the two films before this one and the two after it first. When a film right beside it has a heavy, a very thin or an untrained person,
   take a trained, strong one here, whose look alone makes one want to train. When the song tells of somebody older than fifty, show another
   person of the song: for "Grandma Beat Me" the runner she beat. Dress the athlete in what one trains in for this sport and
   this weather: a running top with shorts or tights and running shoes, a light running jacket in the cold, a boxer's shorts. This holds also
   when the words of the song tell of a job, a journey or a night out. The clothes are plain, with nothing printed on them.
3. Choose the thing of the place that plays the song: lamps, windows, lines on the ground.
4. Write the film's list: the portraits, the key pictures and the scenes to film. Count the shots that show the athlete, and write one scene
   for every three of them. Let each one add to the story: another deed, another spot of the place, another side of the athlete. The same deed
   from another side counts as a new scene only when it is filmed anew.
5. Compare it with the designs in `design-playbook/index.md`, "Sport film". Change what a viewer has seen in another one.

**Go on when** every picture and scene in the list can be traced to a line or a part of the song, no framing comes twice in a row, and
somebody who reads only the words about the clothes can name the sport.

## Athlete

1. Draw three portraits of the same description:

   ```bash
   bash scripts/song-videos/try_picture_models.sh <list> h3-image 0 1344x768 <folder> <picture ids>
   ```

2. Look at each one at full size. Keep the one a stranger would call a photo of a real, strong person, with pores, sweat and uneven skin.
3. Save it as `hero.png` in the list's `ref_dir`. Every other picture of the athlete gets it as `ref`, and its words begin with
   "The woman in <Picture 1> is <Subject 1>". When a list gets a new athlete, move every picture and clip of the person before into a
   folder `person-before/` in the same turn, so that none of them is packed into the film by its name.

4. Lay the portrait beside the `hero.png` of the two films before it and the two after it. Draw another athlete when the person looks younger
   than eighteen or much older than fifty, when a heavy, a very thin or an untrained person stands in two films in a row, or when three
   films in a row show people of the same age.

**Go on when** the portrait resembles no known person, shows sport clothes, shows no letters, no brand mark and no jewellery, and passes
point 4.

## Key pictures

1. Draw the start picture of each scene, with the command that drew the portrait. Take the moment with the most energy: the ball raised, the
   bar above the head.
2. Draw a tall picture of the same moment when the middle of the wide one cuts off the hands, the bar or the head.
3. Draw each place with nobody in it, and once more with its lamps lit. The film shows the lit picture only where the sound reaches:

   ```bash
   .venv/bin/mvs draw <list> --only <picture ids> --size 1344x768
   ```

4. Give everybody who runs, rides or rows a way that goes on: the lanes, the road or the rails run the way they move, before and behind them
   to the far end of the picture. No edge, grass, wall or line lies across that way. Write it into the words of the picture and of its
   scene. When the model still draws a way that ends, cut the person out, lay them over the empty place with its straight lanes, one person
   in the middle of each lane, and give that picture as `ref`.
   Show somebody who goes up stairs or a slope from behind or from the side. From the front the models like to build the stairs up behind the
   person, who then comes down: write there that the camera hangs high above and looks down, that the steps behind the person lie lower and
   lower, and that the walls and lamps sink with them. When you see the front sides of the steps behind the person, draw the picture again.
5. Look at every picture at full size: the same person, two arms, two legs, five fingers on each hand, nothing that passes through the body,
   no letters, no stranger in the background. Follow the way of each runner with the eye: where would the next twenty steps lead? Compare
   each exercise with how a coach shows it, at its lowest and its highest point. In a close picture of feet, hands or legs, stand the same way
   yourself and compare: both feet point forward, side by side, seen from where a person could stand. Leave the picture out when it differs.
   Enlarge the vest, the shorts, the gloves and the shoes until each fills the screen, since a small mark is lost at full size: a company's
   sign, a label or a letter goes through the whole filmed scene. Paint it out and look at the place enlarged again:

   ```bash
   .venv/bin/python scripts/song-videos/paint_marks_out.py <picture> <left,top,right,bottom in shares of the picture>
   ```

   For a run seen from the side, take a wall or a fence that runs along with the runner. When the street or the room goes away into the
   depth there, the runner is filmed running on the spot.
6. Choose the pictures yourself, and film as soon as they pass point 5: the user sees the whole draft, never the pictures before it. Draw a
   picture with a fault again before you film from it: that takes about a minute, and a filmed scene costs about seven.

**Go on when** every picture passes point 5 without an excuse.

## Filmed scenes

1. Write each scene into the list's `scenes`: its start picture, the seconds, a seed, and one deed with a start and an end ("she slams both
   ropes down"). Say how fast it goes, what stays still, and that nothing new comes into the picture.
2. Give every film a run or an exercise from the front, one from behind or from the side, a face that breathes and stares, and the shout as
   a second take of a training scene.
3. Film a lift, a jump or a stand up from its highest point downwards. The film plays it backwards later.
   A running athlete never just stops. Either they keep running, or the run gets slow while the camera flies all the way round them, at least
   360 degrees: film this as extreme slow motion, in which the steps, the drops and the dust go on slowly. Lay a shot in which they run
   fast right before it and another one right after it. Never hold a photo or one frame of a clip. This holds for a small athlete far off in
   a wide place too.
4. Write one line for each scene into `internal/works/song-visualizer/scenes-to-film.txt` (`<song> <scene id>`), and start the filming in
   the background, never two at once:

   ```bash
   .venv/bin/python -u scripts/song-videos/film_listed_scenes.py --card 0
   ```

   A scene whose light flashes is filmed again with another seed, three times at most.
5. Lay every third frame of each clip on one sheet and look at it, then look at six frames at full size. Write down the seconds that are
   right. Refuse steps that repeat one leg, a bar that jumps behind the head, fingers that melt, colours that turn, a mark on the clothes.
6. Pack the clips that are right:

   ```bash
   .venv/bin/python scripts/song-videos/pack_moving_scenes.py <list> <scene ids>
   ```

`design-playbook/player-in-the-empty-arena.md`, "Making the moving scenes", says how to paint out a mark or darken a stranger.

**Go on when** each scene has at least 2 seconds without a fault, and `python3 scripts/song-videos/find_light_jumps.py <clips>` calls those
seconds steady.

## Cut on the beat

1. Pack the places: `.venv/bin/python scripts/song-videos/pack_sport_pictures.py <list> pack`.
2. Copy `scenes/heartropes.js` of the song visualizer to `scenes/<effect>.js`. Its first part names every shot, its second part lays the
   shots on the song.
3. Lay every hit on a beat with `play`: a path of pairs of a beat and a second of the clip. A foot, a fist or a bar lands on the kick.
4. Let the athlete get faster when the music does, and slower when it calms down, also in the middle of a shot. Change only how fast the
   scene is played, never the song. Give every run and exercise that repeats `paces: [quiet, loud]` in its `play`, such as `[0.5, 1]`: how many
   beats of the path go by on one beat of the song. Take numbers with which a step lasts 0.25 to 0.8 seconds in both.
5. Change the shot every 4 beats in loud parts and every 8 in quiet ones. Every drop starts a new shot, and the strongest one comes first.
   Always change to another scene before a filmed scene starts again from its beginning. In the fast part a clip is over sooner: with a path
   of 6 beats and `paces: [1, 2]` its shot lasts 3 beats at most. Give such a shot its own length, `"rain/3"`, and fill the time with the
   place and with other scenes, never with the same clip twice in a row.
6. Give each shot a view for the wide video and one for the tall video. Set `isTopHeld: true` where a head or a fist nearly touches the
   upper edge.
7. Test the plan: `node scripts/song-videos/check_film_plan.mjs ~/projects/mvs-sp <effect>`.

**Go on when** the test prints `RIGHT`.

## Sound and light

1. Let the thing you chose for the equalizer play the song: each lamp or window lights up as far as its own sound is loud.
   Where one sees single lamps, each one burns whole with one sound of its own, or stays dark. This finds them, and draws a ring round each
   on `<lit>-lamps.jpg`: look whether every lamp has one ring. Give the list to the shot as `lamps`:

   ```bash
   .venv/bin/python scripts/song-videos/find_lamps.py <folder> <kit file> <dark picture>:<lit picture>
   ```

2. Lay dust, sweat, smoke, rain or sparks over the picture, stronger in the loud parts. Let the light flare on the kick.
3. Keep the two or three biggest moments (a storm, a wall of light) for the loudest parts.
4. Show the artist's name once, in the last seconds, on a thing of the place.
5. Draw stills of every shot, wide and tall, at most 40 in one call:

   ```bash
   bash scripts/song-videos/draw_stills_on_pc.sh <effect> <song> stills.mjs --features <song> --stills 5,20,40 --size 1920x1080 --card 3060
   ```

**Go on when** no still cuts through a head, a hand or a foot in either shape, and the thing of the place clearly shows how loud the song is.

## Song draft

- Look at every shot with the athlete in it, the small and far ones too, at 8 frames a second. Send the draft back when a
  runner stands in one pose for longer than a second, or when a run gets slow while the camera does not travel round the runner.
- Lay 10 frames a second of every run, blow and lift side by side. Left and right step in turn, no frame jumps back, and nothing passes
  through the body. Watch each of these shots to its end: send the draft back when the clip starts again before the picture changes.
- Count how often each filmed scene comes. Send the draft back when one comes more than three times, and film new scenes for the others.
- Go to each moment where the music turns from slow to fast, and count the steps or lifts in the 4 seconds before and after it. Send the
  draft back when the athlete does not get faster there.
- Look at the clothes in every shot. Send the draft back when they are not what one trains in.
- Look at one full-size frame of every place with lamps, in a loud and in a quiet part. Send the draft back when a lamp is cut into a lit and
  a dark half, or when light lies where no lamp shines.
- Look at one full-size frame of every close picture of feet, hands or legs, wide and tall. Send the draft back when a person cannot stand or
  hold that way.
- Look at the highest and the lowest point of each exercise at full size.
- Look at one full-size frame of every shot with a runner. Send the draft back when the way they run ends in grass, at a wall or at a line
  across it, when they run across the lanes, or when somebody who shall climb goes down.

## Song video

- **Before the drawing:** enlarge the places and pack them again:

  ```bash
  bash scripts/song-videos/enlarge_sport_pictures.sh <list> "RTX 3060"
  .venv/bin/python scripts/song-videos/pack_sport_pictures.py <list> pack
  ```

- **Texts:** write the film's own words into `internal/works/song-visualizer/sport-film-texts.json`, and
  `.venv/bin/python scripts/song-videos/write_sport_film_texts.py <song>` makes the three upload texts from them. Name MiniMax in no credits
  and in no caption: write "an AI picture model" and "an AI video model". Both upload scripts refuse a text whose credits hold a name of
  `agent-context/youtube/never-credited.json`.
- **Label:** the video goes up with the label for AI-generated content on every channel, since its people look real. The upload scripts
  switch it on: read "the label for AI-generated content: on" in the output.

## How long it takes

| Work | Time |
| --- | --- |
| One picture of the athlete with MiniMax H3-Image | 43 to 84 seconds on the RTX 5060 Ti |
| One filmed scene | about 7 minutes on the RTX 5060 Ti |
| One whole draft | about 6 minutes on the RTX 3060 |
| One video in full HD | 4 to 5 minutes on the RTX 3060, with nothing else on the card |

While one film's draft waits for the user's answer, draw the pictures of the next one and film it.
