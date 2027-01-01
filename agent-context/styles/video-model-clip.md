# Style: video model clip

Fits: the short video model scenes of a music video, with the singer's pictures given to the model as its reference,
cut into a clip that animated design carries. Never a whole clip on its own. **Why:** the owner, of a clip joined from
fifteen of these shots, "Stop it / It is failure / So we use the model for only short scenes to be merged in video".

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template, by the owner's word for music videos: it says what we like, what we do not like and the
goal. Its prompts and stills are in `styles/examples/video-model-clip/`, as inspiration, never as a template. The
owner asked for this style "for model generated video and add the prompt you used and the output and the feedback from
the user about the feeling of this video. So you know what is good and what is bad for next time."

## Goal

Each shot is a short, real-looking moving scene with the singer in it, cut into an animated clip where a filmed
moment serves the song (a dance, a walk down a street). The singer stays the same person in every shot.

## Tools that build its shots

The program makes each shot and joins them, called through `mvs music-video ACTION`:

- `shot` makes one shot of up to 5 seconds on the model server: `wan2.1-vace-1.3b` from a prompt and the singer's
  picture, `wan2.1-t2v-1.3b` from a prompt alone. Both models are Apache 2.0 licensed, and the maker claims no rights
  over what they make. A video model's request can also name the model's own file or folder (`--model-path`).
- `join` joins the shots into one tall clip, cutting on the song's strong beats with a short crossfade, and lays the
  song under it unchanged. `beats` gives it the strong beats.

## For every worker

- Make every shot tall, 1080 x 1920 once joined, about 5 s, and give it to the clip of another style of this playbook
  as one of its short scenes; never join these shots alone into a whole song's clip.
- Give the model the singer's picture of the body size the shot shows: her face for a close-up, her half body, her
  full body.
- Write each prompt as one shot: who she is (her hair, her clothes), what she does, where, the light, the camera's
  move, and "cinematic synthwave music video" or the song's own genre. Give every shot the same negative prompt.

## What we like

- The VACE 1.3B test shot (`vace-nova-bar-t2.5.jpg`): Nova at a neon bar counter, holding a bottle and swaying. The
  owner: "Wow". It kept her look (platinum bob, black top) and moved her naturally.
- Shots of a wet neon street at night from Wan 2.1 text-to-video 1.3B (`wan-drunk-man-t2.jpg`,
  `wan-bottle-rolls-t7.jpg`). The owner: "I do like the video generated."

## What we do not like

- A thrown thing that drifts through the air: the owner, of the bottle the man threw: "The bottle drift when the man
  throw it it's not natural." Keep throws, falls and flights out of a prompt, or cut before them.
- A jump at the cut between a video model's shot and the next scene: "the transition to the next scene is also not
  natural". Keep the same street, light and thing on both sides of a cut.
- Letters on signs and labels come out garbled; keep signs and labels out of view or far away.
- A whole clip of video model shots: the owner, of 61 s joined from fifteen VACE shots over the bottles song, "Stop it /
  It is failure / So we use the model for only short scenes to be merged in video". Reviewers refuse such a clip as
  `major`.

## Prompts used

All shots: 480 x 832, 81 frames (about 5 s), 30 steps, guidance 5, negative prompt "text, letters, logo, subtitles,
watermark, blurry, deformed hands, extra limbs, extra fingers, distorted face".

| Shot | Model | Reference | Prompt |
|---|---|---|---|
| Bar test (liked) | VACE 1.3B, seed 21 | half body | A young woman with a platinum blonde bob and a black turtleneck stands at a neon-lit bar counter at night, holding a glass bottle, and sings with feeling, swaying to the music. Magenta and cyan neon light, rows of bottles glowing behind her, slow camera push in, cinematic synthwave music video. |
| Street walk | VACE 1.3B, seed 31 | full body | A young woman with a platinum blonde bob, a black turtleneck and black leather trousers walks slowly toward the camera down a wet city street at night, neon signs in magenta and cyan reflecting in the puddles, light rain, full body, low camera, cinematic synthwave music video. |
| Bar door | VACE 1.3B, seed 32 | half body | A young woman with a platinum blonde bob and a black turtleneck pushes open the door of a dark bar at night and steps inside, magenta and cyan neon light falling on her face, she looks around and smiles, half body, camera inside the bar facing the door, cinematic synthwave music video. |
| Close-up | VACE 1.3B, seed 34 | face | Close-up of a young woman with a platinum blonde bob and a fringe singing with passion into the night, eyes half closed, magenta and cyan neon light moving across her face, soft bokeh of bar lights behind her, slow camera push in, cinematic synthwave music video. |
| Dance floor | VACE 1.3B, seed 35 | full body | A young woman with a platinum blonde bob, a black turtleneck and black leather trousers dances alone on the dance floor of a dark neon bar, turning slowly with her arms raised, magenta and cyan spotlights sweeping through haze, full body, camera circling slowly, cinematic synthwave music video. |
| Bottle to the light | VACE 1.3B, seed 36 | half body | A young woman with a platinum blonde bob and a black turtleneck holds an empty glass bottle up to a neon light and sings to it, the light glowing magenta through the glass onto her face, half body, slow camera move to the side, cinematic synthwave music video. |
| Drunk man (throw not natural) | Wan 2.1 text-to-video 1.3B, seed 11 | none | Night, a wet city street lit by neon signs. A drunk man in a crumpled coat staggers out of a bar door, sways, and throws an empty glass bottle down onto the street. Handheld camera at street level, cinematic, moody neon light, rain-soaked asphalt reflecting magenta and cyan. |
| Rolling bottle | Wan 2.1 text-to-video 1.3B, seed 12 | none | Night, close to the ground on a wet neon-lit city street. An empty glass bottle rolls slowly along the shiny asphalt toward the camera and comes to rest beside a street lamp post. Low camera at street level, shallow depth of field, puddles reflecting magenta and cyan neon, cinematic. |

VACE takes the reference picture with its background removed (`video_prompt_type` "I", `remove_background_images_ref`
1). A 5 s shot took about 13 minutes on a 16 GB graphics card.

## Open

- The whole clip of this style (39 shots over the bottles song) was stopped at 15 shots by the owner's word above;
  its shots can still serve as short scenes in other clips.
- A video model does not follow the song's voice, so her mouth does not match the words; choose shots where that does
  not show.
