# Technology choices

Check which projects and licenses Media Vibe Studio builds on, and which measurements set its defaults,
before you reuse a tool or change a default.

Media Vibe Studio lets a language model write data, an outline, a narration, and a picture description for each
scene, and uses deterministic programs to turn that data into sound and pictures.

## Which existing projects did it look at?

| Project (license)                      | What it does                                               | Why it does not build on it                                          |
| -------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------- |
| Code2Video, showlab (MIT)              | A planner, a coder that writes raw Manim code, and a critic that looks at frames | It needs hosted models and an icon API, and a local model fails often at raw Manim code. Media Vibe Studio kept the planner and critic split and the retry of one scene at a time. |
| TheoremExplainAgent, TIGER-AI-Lab (MIT) | A model writes Manim code with retrieval over the Manim docs, retries on errors, and speaks with Kokoro | It takes the same raw-code approach on hosted models. It confirmed that Kokoro and Manim work together. |
| manim-voiceover (MIT)                  | Bookmarks in the narration and word timing through Whisper | It has no local neural voice. Media Vibe Studio gets the same timing by speaking each animation on its own and measuring it. |

None of them runs on local models alone or draws the picture deterministically, and Media Vibe Studio is built
from scratch for that reason.

## Which tools does it use?

| Tool (license)                                                     | Use                                                                    |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| LangGraph, LangChain (MIT)                                         | The phase graph, the scene loop, retries, resume, and the clients for every model provider |
| pydantic (MIT)                                                     | The schema of every model answer and of the settings                          |
| Manim Community (MIT)                                              | Drawing and animating each Manim scene, in its own process                    |
| Cairo, Pango (LGPL-2.1)                                            | Manim's drawing and text layout                                               |
| Graphviz `dot` (EPL-1.0)                                           | The layout of every diagram, its node positions and edge paths                |
| FFmpeg with libx264 (GPL, the Homebrew build includes x264)        | Joining clips and audio, the H.264 encode, subtitles, and probing             |
| Chatterbox (MIT)                                                   | The English voice, copying Kokoro's `bf_emma`                                 |
| EMA Lightning (Apache-2.0)                                         | The Turkish voice                                                             |
| Pocket TTS Turkish (CC-BY-4.0, credit wite-tech)                   | The second voices of a Turkish video, with an emotion tag for each animation  |
| ZONOS3-Mini (Apache-2.0), Zyphra's MLX server                      | A voice the Studio can choose on a Mac, with 27 voices, voice copying and a mood given as numbers |
| faster-whisper (MIT)                                               | Voice-to-text, on a model server                                              |
| Kokoro-82M through kokoro-onnx (Apache-2.0 weights, MIT code)      | The English voices that the settings can choose, like `af_heart`, on onnxruntime without PyTorch |
| espeak-ng (GPL-3.0, inside kokoro-onnx and Piper)                  | Turning text into phonemes                                                    |
| Piper `piper-tts` (GPL-3.0)                                        | The German voice                                                              |
| `de_DE-thorsten-medium` (per its model card)                       | The German voice model, which its card says was fine-tuned from the English `lessac` voice. Read the card before any commercial use |
| Playwright (Apache-2.0)                                            | The headless Chromium that draws the web templates and the Studio's small pictures |
| GSAP (its standard no-charge license)                              | The animation timeline of the web templates                                   |
| three.js, cannon-es, matter-js, rough.js (MIT), D3 (ISC), ELK (EPL-2.0 or GPL-3.0+) | Libraries of the web templates, for 3D, physics, hand-drawn lines, charts, and graph layout |
| React, Vite, Mantine (MIT)                                         | The Studio's web page                                                         |
| Iris-3B, FLUX.2 klein 4B, Z-Image Turbo (Apache-2.0), SDXS-512 (OpenRAIL++) | The image models that draw what no library holds, on a model server   |
| SoulX-FlashHead-Lite (license not checked here, read its model card) | The presenter's talking clips, on a model server                           |
| Inter (SIL Open Font License)                                      | Every text in the picture, loaded from the asset folder without a system install |
| LaTeX, BasicTeX or MacTeX (LPPL and others)                        | The `equation` and `plot` templates (plot writes its axis numbers with it)   |
| Tabler Icons (MIT)                                                 | The 5,203 line icons of the `icon:` pictures                                  |
| U^2-Net `silueta` weights, as rembg publishes them (Apache-2.0)    | Cutting a photo's subject out of its background on onnxruntime, without rembg itself |
| YuNet face detector, as OpenCV's model zoo publishes it (MIT)      | Finding the faces in a photo, so the camera never zooms in on a face that already fills the picture |
| Openverse API (no key, each photo keeps its own Creative Commons license) | The `picture` template and the objects of a moving scene, with the author and license shown under the photo |
| Wikimedia Commons API (no key, only CC0, public domain, CC BY, and CC BY-SA photos) | The background of a moving scene (`scenery:`), searched first because Commons files photos under the place's own name |
| Qwen3.6-35B-A3B GGUF (Apache-2.0 for the Qwen open models, and the card of the exact GGUF you download decides) | The default model for every role, which also reads images and can be the reviewer |
| LM Studio (free to use, not open source)                           | The default local model host                                                  |
| llama.cpp `llama-server` (MIT)                                     | The open-source model host for a run with no closed software                  |

## Which measurements set the defaults?

| Decision                                                                     | Measured                                                                       |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Local hosts get the answer's JSON Schema in the prompt, and the program parses and checks the reply (`prompted`) | On LM Studio with `qwen3.6-35b-a3b-mtp`, a plain reply ran at 43 tokens/s. The same outline with `tools` ran at 0.9 to 1.7 tokens/s, and with `json_schema` produced 72 tokens in 10 minutes. |
| The reviewer runs with thinking off                                          | With thinking on, one review of two stills thought for 4.5 minutes and judged the wording of the cues instead of the picture. |
| Timing comes from the measured audio of each animation                            | The model's own length estimates only check the script, and the clip is cut to the audio to the frame. |
| A scene's length is estimated from characters per second plus pauses         | English and Turkish 15.5, German 16.7. German's two whole videos measured 17.7 and 15.77 characters per second, and the middle is the pace. Two English scripts had 5.04 and 5.73 characters per word, and one words-per-second rate misjudges one of them by 14%. |
| Text sizes, overlaps, and frame edges are checked in code, not by the vision model | The renderer writes every text's pixel box at each animation's end, and a check on those boxes is exact and costs no model call. |
| Rendering is cached by the timeline's content                                | Manim drew 10 s of 1080p30 with 3 boxes, 2 arrows, and a moving dot in 6.0 s using 0.94 GB of memory, and a scene redone with an unchanged timeline costs no render. |
| Speech is cached per animation                                                    | Kokoro int8 spoke a 21-word animation, 7.9 s of speech, in 1.5 s after a 0.8 s load. |
| A voice is handed a respelling of the words it misreads, from a list         | Kokoro said the g of "eigen" as a j ("eye-jen-vector"); the respelling "eyegunvector" gives the sounds of "eye-gen-vector". The subtitles keep the word as written. |
| Kokoro int8 instead of the full model, and onnxruntime instead of PyTorch    | The development machine had 14 GB of free disk.                                |

## Which other tools were looked at?

| Tool (license)                              | What it could add                                         | Status                                                    |
| ------------------------------------------- | --------------------------------------------------------- | --------------------------------------------------------- |
| ManimGL, 3Blue1Brown's own Manim (MIT)      | The original of the Manim Community fork that Media Vibe Studio uses    | Not needed, since the community fork is maintained and documented |
| manim-dsa, manim-physics, manim-ml          | Ready-made data-structure, physics, and machine-learning pictures | Candidate, manim-dsa for queue and log scenes     |
| D2 (open source)                            | Diagrams as code with several layout engines              | Candidate beside Mermaid, but its TALA layout engine is not open source |
| Penrose (open source)                       | Diagrams written as mathematical notation                 | Candidate for math scenes                                 |
| Motion Canvas, Revideo (MIT)                | TypeScript renderers, an open-source alternative to Remotion | Not needed while Manim draws every template            |
| F5-TTS, XTTS v2                             | High-quality voices                                       | Ruled out, since their licenses are non-commercial        |

The licenses in this table come from the projects' own descriptions as found by a web search.
Read each project's license file before you add it as a dependency.
