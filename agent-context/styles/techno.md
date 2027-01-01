# Style: techno

Fits: a music video for a techno song with few words, such as one made by the blueprint `techno-to-hard-rock`
(`agent-context/blueprints/techno-to-hard-rock.md`), as a tall Short of about three minutes, carried by animated
scenes that follow the song's parts, with short video model scenes of the singer cut in.

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template and no example yet, by the owner's word for music videos: it says the goal, what we like
and what we do not like, and its first clip becomes its example. The owner gave it as a guideline to grow: "that is
the guideline of the new style, techno style created, please. And uh feel free to enhance it in your next video."
Write what each clip teaches into this file.

## Goal

Show the singer Nova living the music, never mostly singing it. A techno song has few words, so a singing avatar
would stand with her mouth closed most of the time. The owner: "Since we don't talk too much in this video, we cannot
show the avatar too much. So we use the video model. We use the video model to generate from our character different
scene. And maybe we use the avatar a little bit or not at all. It's depend. We can experiment in this."

## For every worker

- Make every clip tall, 1080 x 1920, about three minutes long: the whole song. Make a wide version of it too,
  1920 x 1080, as the style `avatar-singer` says; its video model shots are made again wide (832 x 480, the shot
  list's `resolution`), since a tall shot fills a wide frame only by losing most of its height.
- Carry the clip with the program's animated scenes (the neon scenes or the storm scenes of `avatar-singer`, one world for
  the whole clip, and new ones the song needs), prompt the video model's scenes in that same world,
  and cut in short video model scenes of Nova, never the whole clip or most of it from the video model. The owner, of a
  clip joined from fifteen video model shots: "Stop it / It is failure / So we use the model for only short scenes to
  be merged in video". Give the model Nova's picture of the shot's body size as its reference, so she is the same
  person in every scene.
- Use the singing avatar little or not at all. Where words are sung, it may show her singing for a short scene; try
  how much fits each song and write the result here.
- Give every part of the song a scene of its own that shows what the music does there:
  - **Intro:** Nova listens and enjoys the music, with a little head movement and an easy dance, or no dance at all,
    while the camera dances around her: it spins around her and rises and falls, to give the long intro action. The
    owner: "intro as you noticed in the first song is too long. So maybe we show ... Nova, the listening and enjoying
    the music and some head movement and very easy dancing or not dancing at all ... the camera is dancing around. So
    the camera are spinning around up and down to give some action."
  - **The techno part:** Nova does a techno dance. The owner: "when the techno part start, it can do some techno
    dance".
  - **The hard rock part:** Nova bangs her head like a metal fan, also with her short hair. The owner: "another scene
    with hard rock start, it can do some this metal head movement ... when they have long hair, but they don't have long
    hair, so but it doesn't matter."
- Collect several such scenes for each part, and play with the camera, the light and effects. The owner: "So we can
  collect multiple scenes and we can play with cameras and some lighting and some effect."
- Keep the parts the owner praised in the music video styles where they fit: fire when the guitar solo starts,
  lightning and breaking glass on the song's drops.

## Tools that build its scenes

The style uses the tools of `video-model-clip` (`agent-context/styles/video-model-clip.md`), called through
`mvs music-video ACTION`:

- `shot` makes one shot of up to 5 seconds with `wan2.1-vace-1.3b`, from a prompt and Nova's picture. Write in each
  prompt what she does (listens, dances, bangs her head), the camera's move (circles, rises, falls) and the light.
- `join` joins the shots under the song unchanged, cutting on its strong beats; `beats` gives it the strong beats and
  the drops, and shows where the techno part and the hard rock part begin.
- `sing` and `mouth --score` make a short singing scene with the avatar, when a clip uses one.
- `check --spec <spec> --output <check.mp4>` draws a clip drawn by the music clip page as a short check first (the
  `avatar-singer` style's tools say how), and the whole clip is rendered only after the check passes.

## Reviewers and final critic

- Refuse, as `major`: a clip that is not tall or far from three minutes; a part of the song with no scene of its own;
  an intro where Nova and the camera both stand still; a techno part with no dance, or a hard rock part with no head
  banging; a singer who is not the same person from shot to shot; an avatar that sings where no words are sung; a clip
  made wholly or mostly of video model shots.
