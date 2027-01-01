# Style: podcast

Paused: the owner judged the Nvidia demo, two AnyTalker avatars chatting at a table, "very bad ... a fail with
avatars". No video is made in this style, and no worker picks it, until the owner takes it up again.

Fits: a short chat between two hosts about one question, filmed as a podcast at a table. Not for news, a lesson told
to the viewer, or cartoon characters.

Playbook: `conversation` (`agent-context/playbooks/conversation.md`). Types: none yet

How this style is built: the owner gives each point on the videos made in it, and each point is written here, in the
part of the worker it concerns, as how to do it right. It holds what the owner has said so far; the rest is still the
workers' own instructions.

## For every worker

- The hosts are real people: two faces of `assets/presenters/` (the young men and women with a `voice_id`),
  never a cartoon or a drawn animal, and never the characters of another style (the news style's donkeys). "People"
  in a request means these faces.
- The video is a talk, not a report: nobody reads news, nobody speaks to a camera as an anchor.
- The hosts talk to each other, so they look at each other: while one speaks or both think something through, their
  eyes and faces turn to the other host, not to the camera (the owner: "when they talk to each other or seem to be
  thinking together, they have to look at each other"). Only a greeting or the goodbye to the viewers goes to the
  camera.

## Planner and casting

- Choose two faces whose `fits` line matches their part in the talk, one woman and one man when the request names
  none: the first example paired Mia (`young-woman-mia`, a dry, funny friend, `bf_isabella`) who asks and jokes, and
  Malik (`young-man-malik`, `am_puck`) who answers. The owner found the first Malik too AI-made once animated; he
  and Elias were drawn again as plain phone photos. A face marked `needs_enhancement` in
  `assets/presenters/credits.json` is never cast until it is drawn again, and every face is judged on its
  animated sample, not on its still.
- A face drawn again to look real is drawn from words that ask for unretouched skin (pores, small blemishes and red
  spots, light stubble, uneven tone, slight phone noise, "no beauty filter, no skin smoothing"), never from the old
  picture as a reference: FLUX.2 klein copies the reference's smooth skin back (the owner: Elias's skin "so pure, it
  looks blurred"). Its whole prompt, seed and model go into the face's credits.
- The host on the left of the picture speaks first.

## Scriptwriter

- One question for the whole talk, said in the first turns ("Will robots take our jobs?").
- Short turns that answer each other, one or two sentences each, taking turns; a small joke from the funny host; the
  host who opened closes with a line to the viewers ("See you next week!").
- About 20 to 30 seconds for a test, words written out (numbers in words), as the voices read them.

## Picture

- Every picture of this part is drawn and checked by the picture protocol (`agent-context/base/picture-protocol.md`);
  this style's look is the plain phone photo described below.
- One wide picture (1344 x 768) of both hosts side by side at one table, each behind a microphone, drawn with FLUX.2
  klein 4B from the two face pictures as references, left face first.
- It looks like an ordinary unedited phone photo of a real room. Everything is sharp, the background as sharp as the
  people; flat everyday light; natural skin with pores and small blemishes; slightly wrinkled clothes; true colours.
  Say in the prompt: "No bokeh, no blur, no glow, no cinematic colour grading, no glossy finish." The model's own taste
  is a blurred, glowing studio with smooth skin, which the owner saw at once as AI-made ("too polished ... especially
  the background").
- Both faces fully visible and well apart, the microphones below the mouths, mouths closed, from the chest up.
- The hosts are drawn turned toward each other, about three quarters, eyes on the other host: AnyTalker moves the
  lips and the head a little but keeps the gaze the picture gives, so a pair drawn staring at the camera stays
  staring at it for the whole talk. Both faces stay visible enough for the lips (never a full profile).
- Exactly one microphone per host, and no board, sign, menu or screen with writing in view: the model fills them with
  letters that read as nothing, which gives the picture away. Say "one microphone each" and "plain walls, no writing
  anywhere" in the prompt. Of six rooms drawn, the kitchen gave each host two microphones, the small studio added
  spare ones, and the office whiteboard and cafe chalkboards were covered in fake writing; the living room and the
  bedroom desk were clean.
- Nothing in view that would move in a real room: no window onto a street (cars, passers-by), no screen showing a
  picture, no pet, no other person. AnyTalker moves only the two hosts, so anything else that should move stays frozen
  and gives the video away (the owner, on the cafe room with a car behind its window). Say "no window to the street,
  nothing moving behind them" in the prompt; a window showing only sky or a wall is fine.
- The picture is the base of every later step, so it gets the most care: draw several rooms and setups (a living
  room, a kitchen, a small podcast room, an office, a cafe, a student's desk), animate the same short piece of the
  talk (about 2 seconds, one host talking, one listening) in each, and choose from those clips, never from the stills:
  only the moving clip shows whether a turned head, a hand or the room holds up (the owner: "we will never know which
  one is usable before animating them"). Rooms that work are kept for other talks.
- A room the owner rejected is deleted with every clip made from it and never shown again, not even to try out a
  camera move or another tool.

## Voice

- Each host speaks in the voice of their face (`voice_id`). Chatterbox copies it with feelings where it can load; on
  a Windows machine, Smart App Control can block a file Chatterbox needs, so Kokoro speaks it there.
- Every line is read back and must say its own words.
- Each host's lines are laid on their own track, silent while the other speaks, with 0.45 seconds between turns; both tracks have the talk's length.

## Presenter: AnyTalker

- AnyTalker 1.3B on an NVIDIA machine animates both faces in the one picture: two voice files, the first for the leftmost face.
  The talking host's lips follow the voice; the listener keeps the lips closed and moves the head a little.
- Its caption says the hosts look at each other while they talk ("they look at each other"), never only "talk".
- At 832 x 448, 45 frames per piece do NOT fit the 8 GB card: `nvidia-smi` showed 7.9 GB, but Windows had moved 3.9 GB
  more into main memory, and a piece took 17 minutes instead of 3 (6.5 before sampling, 3 sampling, 9 after). Read
  the spill with `Get-Counter '\GPU Adapter Memory(*)\Shared Usage'` during a piece. Sampling itself fits (6.4 GB on
  the card, no spill). The spill comes from decoding the finished piece in 32-bit: AnyTalker never frees that memory,
  so the next piece's face and audio preparation runs about 4.5 GB in main memory for minutes, and a 29-frame piece
  takes 9.5 minutes, of which under 2 are sampling. A patched AnyTalker copy frees the memory after each decode
  (a small patch to its decoding step); a new AnyTalker copy gets that patch first.
  The talk is cut at the same quiet points on both tracks (a splitting script with a maximum frame count per piece),
  and the pieces are joined back under the whole talk.
- Cost: about 11 minutes to load the model once per run, then per piece the time measured at the chosen size.

## Camera

- The owner wants the camera to move like a real podcast edit: zoom in to the host who speaks, zoom out, pan left or
  right, tilt up or down, and cut between angles.
- Zoom, pan and tilt are a smooth crop on the finished clip, no model:
  a crop script with a move (zoom-in), a focus point (the speaker's x,y) and a zoom of 1.3. Up to about
  1.3x an 832 x 448 clip stays sharp; a closer zoom needs an upscaler first.
- A zoom that follows the speaker keeps the other host's whole face in the frame. At 1.3x on the two-host shot the
  listener's face was cut at the frame's edge; zoom at most about 1.15x while both hosts are in view, or cut to a
  whole shot of the speaker alone instead of zooming across.
- Other angles (a close-up of one host) are drawn as their own stills of the same room and people with FLUX.2 klein,
  the two-host picture as reference, each animated by AnyTalker, then cut together. Camera-control video models are
  not used: none follows the voice, they redraw the faces, and most need far more than 8 GB.
- A host whose head is turned more than three quarters away cannot be turned back; draw faces no further than three
  quarters (toward each other, see Picture), and keep a more turned host as the listener.

## Reviewers

- A picture is refused when it looks made: a blurred or glowing background, glossy skin, cinematic colour, or a
  studio look. It must pass as a phone photo of a real room. It is refused too for more than one microphone per host,
  or for any writing in view that does not read as real words, or for anything behind the hosts that would move in
  real life (a car through a window, a person, a pet, a moving screen).
- A frame is refused when the listener's lips move with the other host's words, or a microphone covers a mouth.
- A picture or a clip is refused when the hosts both stare at the camera during the talk instead of at each other.
