# Settings

Settings files let you choose the model hosts, the voices, and the image models that Media Vibe Studio uses on your machine.

## Which file do I change?

The settings files are in the `settings/` folder. Media Vibe Studio reads `playbook.default.json`,
which is kept in git and shared by every machine, and then `playbook.local.json` on top of it, key by key.
Put your own choices in `playbook.local.json`, which exists on your machine only.
A misspelled key is refused by name, and a secret never goes in either file.

A file replaces only the keys it names. A local file that sets the English voice
keeps the German and Turkish ones.

Any key can also be set by an environment variable that starts with `PB_`,
with `__` between the parts, like `PB_PROVIDERS__IMAGE__URL`. This is how a container takes its settings.
`MVS_MODELS_DIR` names the folder that holds the downloaded models for one run, over `modelsDir`.

## Which keys can I set?

| Key | What it sets | Default |
| --- | --- | --- |
| `models.default` | The model every role uses unless the role has its own entry | LM Studio, `qwen3.6-35b-a3b-mtp` |
| `models.<role>` | One role's model, like `reviewer` or `director` | The default entry |
| `lmstudioBaseUrl`, `llamacppBaseUrl` | Where each local host listens | `localhost`, ports 1234, 8080 |
| `modelsDir` | The folder that holds the downloaded models on this machine, such as an external drive; read by a model server that shares this settings file; set it in `playbook.local.json` | `assets/downloaded/models` |
| `extraModelsDirs` | More folders that already hold downloaded models, searched in this order after `modelsDir`, such as a model kept on the computer's own disk while the rest sit on an external drive; each holds its Hugging Face models in a `huggingface` folder; set it in `playbook.local.json` | `[]` |
| `modelServer.directory` | The folder of the model server [mvs-sp](https://github.com/khaled-alabsi/mvs-sp) on this machine; the Studio and `mvs draw` start it from there when no server answers, and start none when it is empty; set it in `playbook.local.json` | empty |
| `modelServer.python` | The Python that holds the packages of mvs-sp; set it in `playbook.local.json` | The `.venv` of `modelServer.directory` |
| `modelServer.idleMinutes` | Minutes a model may stay in the model server's memory unused before the server frees it, for every model; 0 never frees one | `30` |
| `modelServer.idleMinutesByModel` | A model's own idle minutes by its id, such as `{"zimage": 10, "kokoro": 0}`; it replaces `idleMinutes` for that model | `{}` |
| `video.defaultFormat` | The shape of a new video, `shorts` for tall or `landscape` for wide | `shorts` |
| `video.burnSubtitles` | Draw the subtitles into the picture as well as the soft track | `false` |
| `video.shortsBurnCaptions` | Write the narration on the picture of a tall video, line by line while it is spoken (`run --no-captions` leaves it out of one run) | `true` |
| `presenter.defaultFace` | The face of a new narrated video | `young-woman` |
| `presenter.defaultStage` | `draft` shows her as a still portrait, and `final` animates her | `draft` |
| `presenter.flashheadDir`, `presenter.flashheadPython` | The presenter's code folder and its Python, on a computer with an NVIDIA card | Not set |
| `providers.<kind>.url` | The model server of a kind, as shown below | Not set |
| `narration.engines.en`, `narration.voices.en` | The English engine and voice | `chatterbox`, `bf_emma` |
| `narration.voices.de` | The German voice | `de_DE-thorsten-medium` |
| `narration.zonos3.modelDir`, `narration.zonos3.sourceDir` | Where ZONOS3-Mini keeps its files on the model server's computer | Folders under `assets/downloaded/models/` |
| `narration.savedVoicesDir` | The folder of the sounds uploaded to copy a voice from, on the model server's computer | `voices/` of the program |
| `narration.speed` | Speaking speed, where 1.0 is the voice's own pace | 1.0 |
| `render.isReviewOn` | Let a vision model look at each scene's still frames | `true` |
| `render.allowedTemplates` | The picture templates the workers may choose from | All of them |
| `budgets.maxAttempts` | Tries per scene before it becomes a plain text card | 6 |
| `image.models` | The image models this machine may draw with | All in `image-models.json` |

To speak English with Kokoro instead, set `narration.engines.en` to `kokoro`
and `narration.voices.en` to `af_heart`.

`mvs models` shows which model each role resolves to.

## Which model does each role use?

A model entry under `models` takes these keys:

- `spec`, written as `provider:model`.
- `temperature`, `topP`, and `sampling`, for extra fields such as `top_k`.
- `maxTokens`, `numCtx`, and `requestTimeoutS`.
- `reasoningEffort`, where `none` turns thinking off.
- `baseUrl` and `apiKeyEnv`, the name of the environment variable that holds the key.
- `structuredMethod`, which sets how the answer's JSON is obtained.

The prefix of `spec` picks the model provider.

| `spec` prefix | Host | Key |
| --- | --- | --- |
| `lmstudio:` | LM Studio | None |
| `llamacpp:` | llama.cpp `llama-server` | None |
| `openai-compatible:` | Any OpenAI-style URL in `baseUrl` | Optional, from `apiKeyEnv` |
| `gemini:` | Google Gemini | `GEMINI_API_KEY` |
| `openrouter:` | OpenRouter | `OPENROUTER_API_KEY` |
| `harness:` | An agent outside the program, like Claude Code | None |

Leave `structuredMethod` alone unless you have a reason, because the local hosts default to
`prompted` since constrained decoding ran far slower on LM Studio.
The `harness:` provider is what the [agent skill](https://khaled-alabsi.github.io/media-vibe-studio/agent-skill/) uses.

This `playbook.local.json` sends the vision review to Gemini, keeps everything else local,
and points the program at an LM Studio on another machine.

```json
{
  "lmstudioBaseUrl": "http://192.0.2.20:1234/v1",
  "models": {"reviewer": {"spec": "gemini:gemini-2.5-flash", "apiKeyEnv": "GEMINI_API_KEY", "temperature": 0.2}}
}
```

## How do I switch to a set of settings for one run?

A profile is a file `settings/playbook.NAME.json` that is read on top of the default and local files.
Pass `--profile NAME` to a command to use it for that run.
The repository holds, among others, `harness` (an agent answers every role),
`tiny-voca` (English spoken by two fixed game-like voices), `glm`, `glm-mlx`, `qwen-mlx`, and `qwen27b`.

```bash
mvs run --profile tiny-voca --output output/coffee.mp4 --resume
```

## Which image models can draw pictures?

`settings/image-models.json` lists the image models the program can draw a picture with: `iris`, `klein`,
`zimage`, and `sdxs`. The best model that fits the free GPU draws each picture,
and `sdxs` is the only one that runs on the CPU.
Name the ones this machine may use in `image.models`, and leave the key out to allow all of them.
The model server holds them: install the ones you want there with `mvs-sp setup-model-server`.

## Where do the voice, picture and presenter models run?

The models fall into three groups, and each group has its own place.

1. **Replaceable models, one URL each: the language model, voices, voice-to-text and pictures.** Each is a model
   server that speaks the requests of the known hosted providers, which lets you swap one provider for another by
   changing a URL. [mvs-sp](https://github.com/khaled-alabsi/mvs-sp) is one such server, for the computer that holds the models; a hosted provider or
   another local server is another.
2. **The cut-out of a photo: the model server's BEN3 first, then a small model inside the program.** Every cut-out the
   program makes asks the server `providers.backgroundRemoval.url` names first, which keeps hair and fine edges. With no URL,
   or when the server does not answer or gives no picture (one `warning:` line says why), a small model (U^2-Net `silueta`,
   about 4 MB) lifts the photo's subject off its background. It runs on the processor inside the program and inside the
   container image. Its weights come with `mvs fetch-assets` (the base kit). With no weights and no answering server, a
   photo stays framed.
3. **The presenter, a video model, one optional URL list.** "Portrait and speech in, a video of the face speaking out",
   as a job: create it, ask until it is done, fetch the clip. `mvs-sp serve-models` answers it on a computer with a
   graphics card, and `providers.presenter.style = "fal"` sends it to fal.ai instead. With no URL, the video has no
   presenter clips.

The keys of the kinds in groups 1 and 3:

- `providers.speech.url`, `providers.transcription.url`, `providers.image.url` and `providers.backgroundRemoval.url`
  (`PB_PROVIDERS__BACKGROUND_REMOVAL__URL` in a container), each as `http://<address>:8791/v1`. The last one is
  optional: with none, the small model inside the program cuts the photo out.
- `providers.pointing.url` (`PB_PROVIDERS__POINTING__URL` in a container), a model server with Molmo 3 (`mvs-sp serve-models`
  on a Mac). A `screen_recording` scene uses it for a mark that names its place in words (`find`: "the Save button")
  instead of x, y, width and height: the program points at the words on one picture of the recording and puts a box
  round the first point. With no URL, or when the server fails or finds nothing, the scene is refused by the mark's name,
  never guessed.
- `providers.svg_drawing.url` (`PB_PROVIDERS__SVG_DRAWING__URL` in a container), a model server with Unlimited SVG
  (`mvs-sp serve-models` on a Mac). An `svg_drawing` scene sends it its picture and gets back a drawing in named parts,
  about two minutes the first time. Each drawing is kept in `assets/drawings-made/`, so the same picture is drawn once
  and a kept drawing needs no server. With no URL and no kept drawing, the scene is refused by this setting's name.
- `providers.presenter.urls`, a list of such addresses, tried in order, and `providers.presenter.style`: `"openai"` (the
  default, the job above) or `"fal"` (fal.ai's queue, each URL being `https://queue.fal.run/<model-id>`).
- `model`, the provider's own name for the model, where it differs from the program's name.
- `apiKeyEnv`, the name of the environment variable that holds the server's key, for a server that needs one.
- `timeoutS`, the seconds one request may take.

A kind with no URL is refused by the name of its setting. In a container,
`PB_PROVIDERS__IMAGE__URL=http://host.docker.internal:8791/v1` sets one.

## Which providers answer each kind of model?

Each provider below is listed because its own documentation (read when this page was written) shows it answering the
request of that kind. "Not checked" marks what the documentation did not settle. Prices, model names and shutdown dates
change: read the provider's page before you rely on one.

**Language model** (`POST /v1/chat/completions`, set under `models`, not `providers`)

| Provider | Base URL | Key | Settings example |
| --- | --- | --- | --- |
| LM Studio | `http://localhost:1234/v1` | none by default | `{"spec": "lmstudio:<model>"}` |
| Ollama | `http://localhost:11434/v1` | any text | `{"spec": "openai-compatible:<model>", "baseUrl": "http://localhost:11434/v1"}` |
| vLLM | `http://localhost:8000/v1` | `--api-key` or `VLLM_API_KEY`, optional | `{"spec": "openai-compatible:<model>", "baseUrl": "http://localhost:8000/v1"}` |
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `{"spec": "openai-compatible:<model>", "baseUrl": "https://api.openai.com/v1", "apiKeyEnv": "OPENAI_API_KEY"}` |
| OpenRouter | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `{"spec": "openrouter:<model>"}` |
| Groq | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `{"spec": "openai-compatible:<model>", "baseUrl": "https://api.groq.com/openai/v1", "apiKeyEnv": "GROQ_API_KEY"}` |
| Together | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `{"spec": "openai-compatible:<model>", "baseUrl": "https://api.together.ai/v1", "apiKeyEnv": "TOGETHER_API_KEY"}` |

llama.cpp's `llama-server` is also a host (`llamacpp:`); its documentation calls its chat route OpenAI compatible but the
page does not print the path, and that is not checked here.

**Voices** (`POST /v1/audio/speech`, `providers.speech`)

| Provider | Base URL | Key | Settings example |
| --- | --- | --- | --- |
| `mvs-sp serve-models` | `http://<address>:8791/v1` | none | `{"providers": {"speech": {"url": "http://192.0.2.20:8791/v1"}}}` |
| Kokoro-FastAPI | `http://localhost:8880/v1` | none by default | `{"providers": {"speech": {"url": "http://localhost:8880/v1", "model": "kokoro"}}}` |
| Speaches | `http://localhost:8000/v1` | none | `{"providers": {"speech": {"url": "http://localhost:8000/v1", "model": "speaches-ai/Kokoro-82M-v1.0-ONNX"}}}` |
| LocalAI | `http://localhost:8080/v1` | not stated | `{"providers": {"speech": {"url": "http://localhost:8080/v1"}}}` |
| Ollama | `http://localhost:11434/v1` | any text | `{"providers": {"speech": {"url": "http://localhost:11434/v1"}}}` |
| Together | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `{"providers": {"speech": {"url": "https://api.together.ai/v1", "apiKeyEnv": "TOGETHER_API_KEY"}}}` |
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `{"providers": {"speech": {"url": "https://api.openai.com/v1", "apiKeyEnv": "OPENAI_API_KEY", "model": "gpt-4o-mini-tts"}}}` |

OpenAI lists `tts-1`, `tts-1-hd` and `gpt-4o-mini-tts` as deprecated, to shut down on 2027-01-06. vLLM's documentation
lists no speech route: not checked.

**Voice-to-text** (`POST /v1/audio/transcriptions`, `providers.transcription`)

| Provider | Base URL | Key | Settings example |
| --- | --- | --- | --- |
| `mvs-sp serve-models` | `http://<address>:8791/v1` | none | `{"providers": {"transcription": {"url": "http://192.0.2.20:8791/v1"}}}` |
| Speaches | `http://localhost:8000/v1` | none | `{"providers": {"transcription": {"url": "http://localhost:8000/v1", "model": "Systran/faster-whisper-small"}}}` |
| LocalAI | `http://localhost:8080/v1` | not stated | `{"providers": {"transcription": {"url": "http://localhost:8080/v1"}}}` |
| Groq | `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | `{"providers": {"transcription": {"url": "https://api.groq.com/openai/v1", "apiKeyEnv": "GROQ_API_KEY", "model": "whisper-large-v3-turbo"}}}` |
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `{"providers": {"transcription": {"url": "https://api.openai.com/v1", "apiKeyEnv": "OPENAI_API_KEY", "model": "whisper-1"}}}` |
| Ollama, vLLM, Together | their base URLs above | as above | each lists the route; set `url` the same way |

Groq answers `json`, `verbose_json` and `text` only. llama.cpp's audio route and `faster-whisper-server` itself are not
checked.

**Pictures** (`POST /v1/images/generations`, `providers.image`)

| Provider | Base URL | Key | Settings example |
| --- | --- | --- | --- |
| `mvs-sp serve-models` | `http://<address>:8791/v1` | none | `{"providers": {"image": {"url": "http://192.0.2.20:8791/v1"}}}` |
| LocalAI | `http://localhost:8080/v1` | not stated | `{"providers": {"image": {"url": "http://localhost:8080/v1"}}}` |
| Together | `https://api.together.ai/v1` | `TOGETHER_API_KEY` | `{"providers": {"image": {"url": "https://api.together.ai/v1", "apiKeyEnv": "TOGETHER_API_KEY", "model": "<model>"}}}` |
| DeepInfra | `https://api.deepinfra.com/v1/openai` | `DEEPINFRA_API_KEY` | `{"providers": {"image": {"url": "https://api.deepinfra.com/v1/openai", "apiKeyEnv": "DEEPINFRA_API_KEY", "model": "<model>"}}}` |
| OpenAI | `https://api.openai.com/v1` | `OPENAI_API_KEY` | `{"providers": {"image": {"url": "https://api.openai.com/v1", "apiKeyEnv": "OPENAI_API_KEY", "model": "gpt-image-1-mini"}}}` |

The program asks for `response_format: "b64_json"` and adds three fields of its own (`seed`, `steps`, `guidance`) that a provider
which does not know them should ignore. Whether each hosted provider above accepts those fields is not checked, and
Together answers a picture as a URL unless it is asked for base64. Fireworks documents only chat on its inference
address and is not listed. vLLM's picture route is not checked.

**Presenter, a video from a portrait and a speech file** (`providers.presenter`)

The program asks it the way OpenAI's video request is shaped: `POST /v1/videos` creates a job with the model, a prompt, the
portrait as `input_reference` and the speech file as an extra `audio` part; `GET /v1/videos/{id}` is read until its
`status` is `completed`; `GET /v1/videos/{id}/content` is the clip. OpenAI's own documentation of that request (read
when this page was written) says its Sora models and Videos API were shut down on 2026-09-24, with no replacement, which means
no hosted OpenAI model answers it any more.

| Provider | Address | Key | Settings example |
| --- | --- | --- | --- |
| `mvs-sp serve-models` (talking-face model, on a computer with a graphics card) | `http://<address>:8791/v1` | none | `{"providers": {"presenter": {"urls": ["http://192.0.2.20:8791/v1"]}}}` |
| fal.ai, HeyGen Avatar 6 Turbo | `https://queue.fal.run/heygen/avatar-6/turbo/image-to-video` | `FAL_KEY` | `{"providers": {"presenter": {"style": "fal", "apiKeyEnv": "FAL_KEY", "urls": ["https://queue.fal.run/heygen/avatar-6/turbo/image-to-video"]}}}` |
| fal.ai, Kling Avatar v2 standard | `https://queue.fal.run/fal-ai/kling-video/ai-avatar/v2/standard` | `FAL_KEY` | `{"providers": {"presenter": {"style": "fal", "apiKeyEnv": "FAL_KEY", "urls": ["https://queue.fal.run/fal-ai/kling-video/ai-avatar/v2/standard"]}}}` |
| fal.ai, Kling Avatar v2 pro | `https://queue.fal.run/fal-ai/kling-video/ai-avatar/v2/pro` | `FAL_KEY` | the same with `.../ai-avatar/v2/pro` |

With `style = "fal"`, the program sends `{"image_url", "audio_url"}` (the two files as `data:` URLs) to the model's queue address
with `Authorization: Key <FAL_KEY>`, reads the status address the answer names until it says `COMPLETED`, reads the
result's `video.url`, and downloads that file without the key. fal.ai's documentation says its three model pages accept
base64 data URLs for files and warns that large files may be slow; its REST page does not discuss data URLs, and the
audio and image size limits are not stated. HeyGen Avatar 6 Turbo is priced per second of video ($0.050 at 1080p),
Kling Avatar's price is not stated. FlashTalk (`fal-ai/flashtalk`) takes the same two fields, but its page says it is
no longer supported, and you should use it only if it answers again. A fal address needs the key in `FAL_KEY`; a key is never put
in a settings file.
