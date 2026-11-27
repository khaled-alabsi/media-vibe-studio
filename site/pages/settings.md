# Settings

Settings files let you choose the model hosts, the voices, and the image models that d2v uses on your machine.

## Which file do I change?

d2v reads `playbook.default.json`, which is kept in git and shared by every machine,
and then `playbook.local.json` on top of it, key by key.
Put your own choices in `playbook.local.json`, which exists on your machine only.
A misspelled key is refused by name, and a secret never goes in either file.

A file replaces only the keys it names. A local file that sets the English voice
keeps the German and Turkish ones.

## Which keys can I set?

| Key | What it sets | Default |
| --- | --- | --- |
| `models.default` | The model every role uses unless the role has its own entry | LM Studio, `qwen3.6-35b-a3b-mtp` |
| `models.<role>` | One role's model, like `reviewer` or `director` | The default entry |
| `lmstudioBaseUrl`, `llamacppBaseUrl` | Where each local host listens | `localhost`, ports 1234, 8080 |
| `video.burnSubtitles` | Draw the subtitles into the picture as well as the soft track | `false` |
| `narration.engines.en`, `narration.voices.en` | The English engine and voice | `chatterbox`, `bf_emma` |
| `narration.voices.de` | The German voice | `de_DE-thorsten-medium` |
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
| `harness:` | An agent outside d2v, like Claude Code | None |

Leave `structuredMethod` alone unless you have a reason, because the local hosts default to
`prompted` since constrained decoding ran far slower on LM Studio.
The `harness:` provider is what the [agent skill](~/agent-skill/) uses.

This `playbook.local.json` sends the vision review to Gemini, keeps everything else local,
and points d2v at an LM Studio on another machine.

```json
{
  "lmstudioBaseUrl": "http://192.0.2.20:1234/v1",
  "models": {"reviewer": {"spec": "gemini:gemini-2.5-flash", "apiKeyEnv": "GEMINI_API_KEY", "temperature": 0.2}}
}
```

## How do I switch to a set of settings for one run?

A profile is a file `playbook.NAME.json` that is read on top of the default and local files.
Pass `--profile NAME` to a command to use it for that run.
The repository holds, among others, `harness` (an agent answers every role),
`tiny-voca` (English spoken by two fixed game-like voices), `glm`, `glm-mlx`, `qwen-mlx`, and `qwen27b`.

```bash
mvs run --profile tiny-voca --output output/coffee.mp4 --resume
```

## Which image models can draw pictures?

`image-models.json` lists the image models d2v can draw a picture with: `iris`, `klein`,
`zimage`, and `sdxs`. The best model that fits the free GPU draws each picture,
and `sdxs` is the only one that runs on the CPU.
Name the ones this machine may use in `image.models`, and leave the key out to allow all of them.
Download them with `fetch-assets`, as [Installation](~/installation/) shows.

## Where do the voice, picture, cut-out and presenter models run?

d2v runs no voice, picture, cut-out, transcription or presenter model itself. Each kind is a
model server that `mvs serve-models` starts on the computer that holds the models, and the
computer that makes the video names its URL under `providers`:

- `providers.speech.url`, `providers.transcription.url`, `providers.image.url` and
  `providers.cutout.url`, each as `http://<address>:8791/v1`.
- `providers.presenter.urls`, a list of such addresses, tried in order.
- `apiKeyEnv`, the name of the environment variable that holds the server's key, for a server that needs one.
- `timeoutS`, the seconds one request may take.

A kind with no URL is refused by the name of its setting. In a container,
`PB_PROVIDERS__IMAGE__URL=http://host.docker.internal:8791/v1` sets one.
