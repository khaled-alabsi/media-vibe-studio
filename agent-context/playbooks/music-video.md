# Playbook: music video

Fits: a video for a song a music model made, which shows the song itself: its beat, its words and its feeling. The song visualizer draws it
as a world, a dive or a film, or a singing avatar carries it with a design around it.

Every video of this playbook:

- Gets its song from a music model, and never changes the song's audio after it is made. Only a version made for a second channel may play the whole
  video a little faster, or slower for sleep, picture and sound together (`scripts/song-videos/music_channel_version.py`). A song of a kind that has a song
  blueprint (`agent-context/blueprints/`) is made by that blueprint: read it to its last line before you write
  the lyrics or the prompt.
- Has a picture of its own that comes from the song's words, and that no other video has.
- Cuts and moves on the song's beats and loud parts, and gives the song's drops and hits an effect of their own, so
  the clip feels live.
- Brings in something new in more than one way, so that the viewer always wants to see more. When the same device opens each new part (a gate one flies
  through, a flash, one same move of the camera), the viewer knows the pattern after the second time and gets bored. Take the way to the next part
  from a thing of the picture itself, and another thing each time. A reviewer refuses a third use of one device.
- Is carried by design rendered by the program. A video model makes only short scenes
  that are cut into that video, never the whole clip and never most of it. The owner, of a clip joined from
  fifteen video model shots: "Stop it / It is failure / So we use the model for only short scenes to be merged in
  video". Every reviewer refuses, as `major`, a clip made wholly or mostly of video model shots.
- Puts every model's output in the clip only after its licence is read and allows publishing it.

The style `sleep-loop` is the one exception to the first and the third of these: it calms its song for sleep, and its picture follows no beat.

Styles:

| Style | What the viewer sees | Take it for |
| --- | --- | --- |
| `sport-film` | one athlete in pictures that look like photos and in short filmed scenes, cut on the beat | workout music |
| `fractal-dive` | one flight without a cut into a world that opens inside itself again and again | techno, psychedelic techno |
| `dancing-music` | one dancer whose moves are looped on the beat, on a stage of light and effects | techno and other music one dances to |
| `dream-dance` | dancers, most often two or three in changing clothes, who move slowly through a world that grows, with a few filmed close views of the same world | slow, dreaming songs such as psychedelic rock and soul |
| `sleep-loop` | one dark picture that breathes and drifts for hours, over a sound that never surprises | sleep music, white noise and mixes of both, for babies or adults |
| `3d-world` | a world built for one song, with one main figure and great moments | every other song |
| `avatar-singer` | an avatar sings through scenes of effects that hide her: fire, thunder, breaking glass, her face floating among stars | a song whose singer shall be seen |
| `techno` | animated scenes, with short video model scenes of the singer listening, dancing and banging her head, the avatar used little | a techno song with few words whose singer shall be seen |
| `video-model-clip` | how to make the short video model scenes the avatar styles cut in, with the singer's pictures as the model's reference | never a whole clip on its own |
| `avatar-design-video-mix` | the avatar, animated design and video model shots in one clip | to be done |

Choose the style first. When the request does not ask for a singer on the screen, take one of the first six by the kind of music.
When it asks for a dancer, take `dream-dance` for a slow song and `dancing-music` for every other one.
Let techno songs take turns, so that both come equally often: one gets a `fractal-dive`, the next one `dancing-music` with a fractal dive inside
the dance.

## In the styles drawn by the song visualizer

This holds for `sport-film`, `fractal-dive`, `dancing-music`, `dream-dance` and `3d-world`. Each has a workflow of its own: `mvs workflow --style <style>` prints its steps
in order, each with its part of the style. Follow it step by step, and go on to the next step only when the "Go on when" line of the last
one holds.

- **Taking over a video somebody else began:** look for the first step whose "Go on when" does not hold yet, and start there.
- **Folders:** run every command from the folder of Media Vibe Studio, unless the step names another one. The song visualizer is in
  `~/projects/mvs-sp/song_visualizer/`.
- **Names:** `<song>` is the song's folder name (`round-twelve`), and `<effect>` is one new word for this video's picture (`lastbell`). No
  other video may have it, and it stays the same in every file.
- **The PC:** a second computer with two NVIDIA cards, reached as `ssh pc`. The RTX 5060 Ti (card 0) makes pictures and films scenes, the
  RTX 3060 (card 1) draws the videos. Read who uses it before each job. Run one model at a time on each card, and never two filmings side by
  side, nor a filming beside pictures drawn with MiniMax H3-Image: each needs about 25 GB of the PC's main memory.
- **How a frame is made:** a page in a browser without a window draws one second of the song after the other, 30 frames for each second, and
  ffmpeg joins them with the sound. Nothing is recorded from a screen, so no frame is lost and each one lies on the beat.
- **Effects:** before you build one, look in `design-playbook/effects/index.md` whether it exists, with its code. When the draft is right,
  write the design's page and the page of each new effect, as `agent-context/design-brief.md`, "How the work goes", steps 5 and 6, say.

## In the styles with a singer on the screen

This holds for `avatar-singer`, `techno`, `video-model-clip` and `avatar-design-video-mix`.

- Give the song a voice that matches the singer on screen (a young woman's voice gets a young woman's face).
- Show the singer at every body size across the clip: her face, her half body and her full body, as a talking avatar
  or in a video model's shots of her, as its style says.
- Never show the avatar's face plainly for long. The main goal is to hide what makes an avatar look made by a
  computer: each shot of her face is short, and an effect lies over its details (glass, smoke, grain, colour, light,
  distance, a dissolve). The owner: "when we use the avatar we will try to not show the face too long and always hide
  the detail with some nice effect to hide [the] AI feeling ... that is the main goal I think in this concept".
- Fill the screen with effects and colour that entertain the viewer, so they watch the atmosphere, the music scene
  and the feeling more than the avatar.
- Move her mouth only where the song's words are sung; wherever no words are sung, her mouth is closed, also where
  the voice split from the song still holds sound (an echo, a hum, an instrument leaking in). The owner: "it's bad
  when the character should not sings because there is no lyrics, but the [mouth] is moving". The song is made with
  its score, which says where the voice rests, and the mouth is closed by the score as well as by the voice's
  loudness.

The owner has not decided yet how the styles of the avatar and their types split: "We are not sure yet how we will do that. We
might have different styles on the tastes."
