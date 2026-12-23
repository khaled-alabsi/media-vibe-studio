# Style: avatar singer

Fits: a music video for one sung song, about three minutes long, as a tall Short, where one avatar singer sings
through scenes of effects that hide her face's details.

Concept: `music-video` (`agent-context/concepts/music-video.md`). Tastes: none yet.

The owner has not decided yet how this style splits into tastes. Its first clip, a singer inside glass bottles, is
its example: https://www.youtube.com/watch?v=QeWZXJFNsP8.

This style has no template, by the owner's word: every clip needs its own design, so the style says its goal, what we
like and what we do not like instead. The owner: "I don't think we can give instruction what we want as a template ...
We can only say what we like and what we don't like and what our goal." The bottles clip's files (its page, its spec,
its singer's scripts and stills) are in `styles/examples/avatar-singer/` as inspiration for the avatar and the
effects, never as a template; its README points out the four parts to copy.

## Goal

Draw the viewer's eye away from the avatar's face, so they see less of its flaws, and give them so many effects and
so much colour that they watch the atmosphere, the music scene and the feeling more than the avatar. The owner: "we
cannot make every video with bottles, but the idea behind the bottles is to make some diversion from the face, avatar
face, so people see less imperfection of AI avatar that is the goal and give a lot of effect and some color and stuff
just to entertain the viewer to focus less on the avatar and more on the atmospheric music scene and the feeling."

The bottles were one way to reach this goal, never a part every clip keeps: each clip finds its own way to draw the
eye away from the face.

## For every worker

- Make every clip tall, 1080 x 1920, and about three minutes long: the whole song. Make a wide version of it too,
  1920 x 1080, from the same spec with `resolution` [1920, 1080], and look at every scene of it on a full-size frame.
  The owner: "I want you to do the music video also in long video format ... I want them also in long video format."
- Give every part of the song its own scene idea and design, where something happens. Never use one idea twice in a
  clip, and never let one scene carry a long part of the song: give that part two scenes.
- Make every scene's move build to something and end; never repeat the same move on every beat.
- Show the singer at every body size: her face, her half body and her full body, each in scenes of its own.
- Keep the singer's face short and hidden on screen: behind glass, smoke, grain, colour, light or distance, never
  large and plain for long.
- Keep the parts the owner praised, and use them often:
  - The face singing as if in space: no bottle, only her face with an effect on it (grains, a flicker), and tiny
    white star dots moving past, as if she flies through space. The owner:
    "I like this scene where there was avatar singing as if it sing in the space ... there was only the face as it
    traveled in space. There was these stars all around. That was a very nice thing that could be often used very
    often."
  - Fire when the guitar solo starts, burning for a long while. The owner: "I like this fire effect when guitar solo
    started it was very nice effect", and earlier "The fire is nice, makes it last longer".
  - Thunder and breaking glass on the song's drops, and other effects that make it feel live; later, explosions. The
    owner: "some thunder or glass effect or anything that make it more live maybe in the future, explosion or stuff."
  - The ghost dissolve: when the singer's face leaves its place, it falls apart into grains at its edge, flickers,
    drifts up and fades out among white sparks.
  - The neon city design: her face on a billboard, a wall of TVs and game machines, her half body in
    a train window, her full body in a phone booth, on a glowing grid and on a rooftop, in magenta, cyan and violet
    light, with no bottle. The owner, of the neon city clip: "I love this design, very good job."
- Use no equalizer (bars that jump with the sound).
- Never use the car scene `drive`: its car is a few flat boxes on wheels. The owner: "never use this car scene again ...
  the car is very cheap, you need to enhance it for next time." A car comes back only as a new scene with a car that
  looks real on a full-size frame. Judge every large thing a scene builds the same way, alone and at full size, before
  the scene goes into a clip.

## Tools that build its scenes

The program has a tool for each step of this style, all called through `mvs music-video ACTION`, so the next clip
starts from them instead of from a hand-made page:

- `beats` reads the song's beats, loud parts and drops into a beats file. `split-voice` takes the singing voice out of
  the song (the Demucs model on the model server). `sing` makes the avatar's singing clip and her listening clip with
  Vidu S3 Avatar; its licence bans any use in the European Union, the United Kingdom, the United States and South
  Korea without its maker's written permission, so read it before you cast her. Make every song with its score (ACE
  Music's `--abc --score-output <song>.abc`), and by the song blueprint of its kind when one exists
  (`agent-context/blueprints/`, such as `techno-to-hard-rock.md`). `mouth` closes her mouth wherever the voice is silent, and with
  `--score <song>.abc` also wherever the score's singing voice rests 1.5 s or more, after it has moved the
  score to where its melody lies on the sung one: the split voice can stay loud where
  no words are sung (the neon song's voice was loud with no words from 60 to 70 s, and her mouth moved). Before
  `mouth`, look at the listening clip's lips every half second and cut it to the part where they stay closed: Vidu's
  listening clip parts her lips for a second now and then, and `mouth` loops that clip over every silence. `mask --clip
  <her clip>` makes a mask clip that follows her through her own singing clip (a mask about every fifth of a second,
  grown only 4 px), and the page plays it in step with her: make one for every full body and half body clip and name it
  as that face's `mask` in the spec. A still mask (`mask --picture`) has to be grown 18 px for her moves, and that
  margin showed the clip's dark backdrop as a ring round her whole body on every bright stage; her black clothes match
  the backdrop's colour, so the ring cannot be keyed out. Her outline is cut by the background remover BEN3 (start
  `mvs-sp serve-models` and name it in `providers.background_removal.url`); `mask` refuses to run without it, since silueta
  cut her black clothes away on the dark backdrop, and the scenes showed her head alone in a car and the club's wall
  through her body.
- `plan` writes the scene list from the beats (one scene about every 14 seconds, each starting on a strong beat, her
  faces taking turns), and `render` draws it as a tall 1080 x 1920 clip with the song's audio unchanged, but faded in
  and out when the song starts or ends loud (the music model can cut a song off while it still plays). `make` runs
  the whole path from song to clip.
- `check --spec <spec> --output <check.mp4>` draws, before the whole clip, 1.5 s at the start, the middle and the end
  of every scene and at every drop, one after another with their own sound (about 1 minute of check clip, drawn in about
  7 minutes, where the whole clip takes 25 to 50), and writes beside it `<check>-windows.json`, the list of what each
  stretch shows. Run it after every change to the spec, the scenes or her clips, look at it and give it to the fresh
  checker, and render the whole clip only when the check passes: faults found only after a full render cost a music
  video 17 full renders.
- The scenes are in the page `renderer_web/music_clip/music_clip.html`: the bottle scenes (`show`, `shelf`, `wine`,
  `genie`, `spin`, `vanish`, `broken`, `rain`, `sea`), `space`, her face floating among stars, and the neon city's
  scenes with no bottle (the owner: "Another design / Use all body sizes for our singer in this video", then "No
  bottels"): `billboard`, `tvwall` and `arcade` show a face clip on a screen, `train` a half body clip in a
  train's window (`drive`, the car, is never used again), `booth`, `grid` and `rooftop` a full body clip standing in the open; `tunnel` shows a face
  clip at the end of a neon tunnel, `hologram` and `club` a half body clip as a street hologram and on a club's stage with
  lasers behind her, `highway` a full body clip on a highway with light trails. With these twelve, no neon scene needs
  to carry more than about 15 s of a three-minute song. A second world, one storm from its first far lightning to the
  sun that breaks it, has eleven scenes, each building to an end: `lighthouse`, `heart` and `rose` (a stained-glass
  window) show a face clip, `ship` and `coils` (two coils throwing lightning) a half body clip, `plain`, `tornado`,
  `eclipse`, `wings` (wings of embers), `stones` and `dawn` a full body clip; give the half and full body clips their
  masks. Never mix the two worlds in one clip. Its drop effects are
  `lightning`, `crack` (breaking glass) and `fire` for the solo. The contract
  `renderer_web/music_clip/music_clip.contract.json` lists every scene kind and effect and the plan's format. A scene
  idea this page cannot draw is a tool missing from it: add it to the page, never draw it in another one.

## Planner

- Read the song before the plan: its beats, its loud and quiet parts, its drops and the solo's start. Put one scene on
  each part, with its start on a strong beat, and name the effect each drop and the solo gets.
- Plan at least one scene of the singer's face in space among stars, and fire from the solo's first second.

## Director and casting

- Cast the singer whose voice the song has: a young woman's voice is sung by a young woman's face, never a man's or an
  older woman's.
- Make the singer's face, half body and full body clips from pictures of the same person.
- Make the mouth move only where words are sung, and stay closed everywhere else: close it with `mouth --score`, from
  the song's score, never from the voice's loudness alone. The owner, twice: "when there is no singing, the lips are
  moving anyway", then "it's bad when the character should not sings because there is no lyrics".

## Scene designer

- Breaking glass covers the whole frame and looks like real glass: cracks run from a point of impact across the
  screen, bend and break off, and pieces catch the light and fall. What falls stays gone: the pieces fall onto black,
  and the singer does not come back behind them in that scene.
- A face with nothing around it (in space, after its glass bursts) only floats; it never pulses on the beat.
- Anything that comes out of an object (smoke, sparks, a pour) starts exactly at its opening.
- Nothing crosses the singing face: no pour, line or prop in front of it. A screen hides her face's details with fine
  moving grain, never with scan lines; a flicker (a hologram, a screen turning on) changes her brightness, never makes
  her see-through, since the city's windows then show through her face; a stage light or beam stands behind her body,
  never in front of it; and a half body ends behind something in front of her (a desk, a window's frame), never in a
  soft cut floating over the wall.
- Keep her face, hair included, under about a fifth of the frame's width at every second of every scene, a camera's
  last stop included: a screen, a billboard or a window holding her face clip stays under about two fifths of the
  width. A camera that ended 25 units from a billboard showed her face two fifths wide and plain through the whole
  opening, and the hologram, the arcade and the tunnel ended over a quarter wide.
- A screen holding her face that the frame's edge cuts shows static, never half of her face (the page does it for the
  arcade's row of screens and the TV wall); a screen she left after breaking glass shows static too, never a dark
  frame.
- Draw no people besides her: no crowd of dark heads, no riders in a window (the constitution's rule 13). A club's
  front is lit by stage light cans, a train's windows show an empty lit carriage.
- Give every scene something that moves besides the camera (searchlights, rain, light trails, flickering windows), and
  fill the frame: no plain black slab over most of it.
- An effect leaves no trace while it is off: no thin line of fire or light on the frame's edges.

## Reviewers and final critic

- Judge the check clip of `check` first, stretch by stretch with its windows list, before the whole clip is rendered;
  then judge the whole clip once. A fault found in one scene is looked for in every scene that has the same part (every
  floor, every window, every screen holding her face).
- Refuse, as `major`: a clip that is not tall or far from three minutes; a scene idea that comes twice; a scene with
  one move repeated on every beat; a body size of the singer missing; her face large and plain for long; a mouth that
  moves where no words are sung; a face that pulses with no object around it; the singer back behind fallen glass;
  an equalizer; a drop or the solo's start with no effect of its own; the car scene `drive`; a large thing (a car, a
  ship, a building close to the camera) that looks cheap on a full-size frame: flat boxes, no detail, no real light.
- Look at frames every quarter second at each drop and at the solo's start, and at the frame's top and bottom 60 px at
  a second with no effect.
- Refuse, as `major`: a dark ring or box round her body (look at every full body and half body scene on its brightest
  frame at full size), a part of her body or clothes missing or the scene showing through her, a drawn person besides
  her, a screen or a frame left dark and empty for more than a second, and a scene whose frame is mostly plain black.
- Measure her face, hair included, on a full-size frame at each scene's first, middle and last second, the face in
  space included: wider than
  about a fifth of the frame is `major`, and so is a screen showing part of her face at the frame's edge.
- List the score's rests of 1.5 s or more (and the intro, the instrumental parts and the solo), and look at her mouth
  every half second in each: it is closed. A score can run far off the song (one ran 14.7 s behind): move its rests by
  the shift the mouth tool finds from the melody (`find_score_shift` in `singer_mouth_service`), never by one you measure
  from two entries: a check that did was 2.5 s wrong and called a sung word a rest. After the score's last note, the
  heard voice says where she sings. Never judge it from the voice's loudness
  alone, which stays loud in parts with no words.
