# Inspiration for the avatar singer style: the bottles clip

**These files are inspiration, never a template.** Do not copy this clip's design into the next clip. Read it to see
how one clip reached the style's goal: hiding the avatar's face behind effects and glass, so the viewer watches the
atmosphere, the music and the feeling. The owner: "copy ... the example of the last video ... as inspiration but not as
a template ... Inspiration for the avatar, the effect we used and everything." Every new clip finds its own design.

The clip is on YouTube: https://www.youtube.com/watch?v=QeWZXJFNsP8 (180 s, tall, sung by Nova).

## How it was made

1. **The song.** ACE Music V1 Flash sang `bottles-song.lyrics.txt` (synthwave, a young woman's voice, 180 s). Demucs
   (`htdemucs`) split the voice from the music, so the singer is made from the voice alone.
2. **The beats.** `prepare_beats.py` read the song's beats and loudness with librosa into `bottles-song-beats.json`.
   Every scene starts on a strong beat, and the biggest jumps in loudness get the drop effects.
3. **The singer.** Vidu S3 Avatar (in Wan2GP, `vidu_s3_avatar_mini_w4a8`, 544 x 960, 3 steps, prompt "She sings into the
   camera with feeling, her mouth following the song, with small natural head moves.") made Nova
   (`assets/presenters/young-woman-nova.png`) sing the split voice. A second Vidu clip of 12 s, with silence as the
   voice, gave her a listening face with her mouth closed. `make_lipsync_face.py` lays the listening clip over every
   stretch where the voice is silent, so her mouth moves only while she sings. Vidu's licence bans some regions: read
   it before you publish.
4. **The scenes.** `bottles_story_page.html` is a three.js page with one builder per scene idea: the shown bottle, a
   bar's shelf (a real photo of a shelf behind one bottle, her face in one bottle at a time), the rolling bottle on a
   real photo of a night street, rain, wine filling the glass, the desert genie, spin the bottle, the vanishing, the
   bursting bottle, the ghost, and the message in a bottle at sea. `bottles-story-spec.json` names each scene's start,
   the face clip in each bottle with its tint, and the drop effects. `render_dancer.mjs` renders the page frame by
   frame with the song.

## The parts to copy: what the owner liked

Copy these four parts into the next clips. Everything else in this clip is only one way to do it. The owner: "you will
copy the things that I liked in the style ... You need to point it out."

1. **The face flying through space** (`bottles-song-v8-t0152.jpg`, the ghost scene from 146.6 s). No bottle: only her
   face, with an effect on it (grains, a flicker), and tiny white star dots moving past, as if she flies through
   space. The owner: "This scene there was no bottle, there only the avatar and some effect on it and some stars
   around it, very tiny white dot moving as if the avatar is flying through space ... that is very usable scene for
   me."
2. **Fire on the guitar solo** (`bottles-song-v8-t0130.jpg`, from 129.8 s, 15 s long). The owner: "I like this fire on
   the guitar solo."
3. **Glass breaking** over the whole screen on a drop (at 98.6 s): cracks from a point of impact, pieces that fall, and
   what falls stays gone. The owner: "I liked this glass breaking."
4. **Thunder** (lightning flashes) on the song's hits (at 34.5, 81.8, 114.5, 147.0 and 166.5 s). The owner: "I like
   thunder."

The bottles themselves hide her face small, tinted and behind glass; they are one way to draw the eye away from the
face, never a part to copy.

## What the owner sent back, and how it was fixed

- An equalizer on a drop: removed ("Remove the equaliser").
- A wine pour and lines that crossed her face, and wine that looked fake: real see-through wine with bubbles, and
  nothing in front of the face.
- A face that kept bouncing after its bottle burst: a face with no bottle only floats.
- A spin repeated on every beat ("boring"): one spin that builds to a stop.
- Scenes shown twice: every idea once.
- Her mouth moving while the voice was silent: the listening clip over every silence.
- A drawn bar and a drawn street that looked fake ("very ugly"): real photos behind the bottles, and a calm camera.
- The singer still there after the glass fell ("weird"): the pieces fall onto black, and she does not come back.

## Files

| File | What it is |
|---|---|
| `bottles_story_page.html` | the three.js page with every scene builder and the drop effects |
| `bottles-story-spec.json` | the clip's scenes, faces, pictures and drops (its paths point at the experiment's own folder) |
| `bottles-song.lyrics.txt` | the lyrics given to the music model |
| `bottles-song-beats.json` | the song's beats and loudness |
| `prepare_beats.py` | reads a song's beats and loudness |
| `make_lipsync_face.py` | closes the singer's mouth wherever the voice is silent |
| `render_dancer.mjs` | renders a page with a song into a video |
| `bottles-song-v8-*.jpg` | stills of the clip at 15, 25, 33, 40, 130 and 152 s, and a sheet of the whole clip |
