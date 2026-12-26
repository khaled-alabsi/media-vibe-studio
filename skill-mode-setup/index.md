# Setting up skill mode

One command, `setup-skill-mode`, lets you choose which models the [agent skill](https://khaled-alabsi.github.io/media-vibe-studio/agent-skill/) gets. It
downloads the program's own files and gives you the command that installs the models on the model server.

## Which models does skill mode need?

Skill mode needs no language model, since the agent writes the outline, the narration, and the scene plans.
The voices and the drawn pictures come from the model server [mvs-sp](https://github.com/khaled-alabsi/mvs-sp),
which runs on the same computer or on another one. Each model does one job, and each size below is rounded.

| Model | What it does | Download |
| --- | --- | --- |
| Kokoro | Speaks English, and makes the reference voice that Chatterbox copies. | 0.12 GB |
| Chatterbox Multilingual | Speaks the narration in every language, each animation in its mood. | 3.21 GB |
| FLUX.2 klein 4B | Draws the pictures that no library holds, whole scenes included. | 5.48 GB |
| AnyTalker 1.3B | Makes the presenter's face speak the narration. | 24.67 GB |

mvs-sp does not offer AnyTalker, and the presenter step does not use it yet: the talking clips of a final version
come from FlashHead-Lite today, which `mvs-sp serve-models` runs and which is set up apart from this wizard (see "The
talking presenter on an NVIDIA card" in [Installation](https://khaled-alabsi.github.io/media-vibe-studio/installation/)). A draft, which is what a new video makes,
shows the presenter as a still portrait and needs no presenter model, so a setup without the presenter
(`voice-pictures` or smaller) is enough until you want the final version.

The program itself needs a small base kit, 0.25 GB in all: the fonts, the icon library, the cut-out model,
the rivers that the map draws, the stone, metal and sky pictures of the highway look, and the cloth, wood and leather
pictures of the poker table look. The wizard downloads it when it is missing.

## Which setup should I choose?

Pick the setup that fits your disk and your graphics card. Since the models never run at the
same time, a card needs the memory of the largest one.

| Setup | What you get | Download |
| --- | --- | --- |
| `least` | English narration and pictures from the libraries and photo search. No presenter. | 0.37 GB |
| `voice` | Narration in every language, pictures from the libraries and photo search. No presenter. | 3.58 GB |
| `voice-pictures` | The voice and drawn pictures. No presenter. | 9.05 GB |
| `standard` | The voice, drawn pictures, and the presenter. | 33.72 GB |
| `small-nvidia` | The voice, small pictures, and the presenter, for an NVIDIA card of 6 or 8 GB. | 30.01 GB |
| `second-machine` | Pictures and the presenter only, for a computer that works for another. | 30.14 GB |

In `small-nvidia`, SDXS-512 (1.77 GB) draws one thing at a time in place of klein. A scene that
needs a whole drawn picture then comes from a photo or from a second machine.

## How do I run the wizard?

Run `setup-skill-mode` from the repository root. It lists the setups with their download size and the graphics
memory they need, and then asks for a number or a name.

```bash
mvs setup-skill-mode
```

The wizard shows what each model of your setup does and asks before it downloads the base kit. Then it prints two
things. The first is the command that installs the models, which you run on the computer that holds mvs-sp. For
`voice-pictures` it is this one:

```bash
mvs-sp setup-model-server --models kokoro,chatterbox,klein
```

That command shows the free disk, skips what is already there, and asks before it downloads. The second is the
lines to add to `playbook.local.json`, which make Chatterbox speak German and Turkish too.

To skip the questions, name the setup and confirm it. `--list` only shows the setups.

```bash
mvs setup-skill-mode --setup voice-pictures --yes
```

## Which languages does the voice speak?

Chatterbox Multilingual speaks English, German, Turkish, and Arabic, and 19 other languages.
Media Vibe Studio accepts English, German, and Turkish today, and Arabic follows when it accepts it. Piper
(German) and Pocket TTS (Turkish) are smaller, but each speaks one language, and the lines that the
wizard prints replace them with Chatterbox.

## How much graphics memory does each model need?

| Model | Graphics memory | Card that runs it |
| --- | --- | --- |
| Kokoro | none | the processor |
| Chatterbox Multilingual | 3.5 GB | 6 GB or 8 GB, or the processor |
| FLUX.2 klein 4B | 8.4 GB | above 8 GB, or a Mac |
| SDXS-512 | 2.2 GB | 6 GB or 8 GB, or the processor |
| AnyTalker 1.3B | 7.96 GB | 8 GB only, 3.4 seconds of video at a time |

The AnyTalker figure is the peak of one 3.4 second piece on an 8 GB NVIDIA card. A longer piece did
not fit, and a 6 GB card was not measured.

## How long does the presenter take?

AnyTalker is slow. One minute of video takes about 3 hours on an 8 GB NVIDIA card, measured with a
62 second video that took 3 hours 3 minutes. On a 4 GB NVIDIA laptop one minute of video takes about 4 days,
estimated from one test in which 2 seconds of video took 3 hours 13 minutes.

The wizard does not download AnyTalker. It names the three Hugging Face repositories its files come from, for a copy
that you run by hand.

## Can a second machine do the heavy part?

Yes. Run the `second-machine` setup's command on the other computer, start `mvs-sp serve-models` there, and write its
address in `providers.image.url` and `providers.presenter.urls` of `playbook.local.json` on the
computer that makes the video. [Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/) shows how to write that entry.
