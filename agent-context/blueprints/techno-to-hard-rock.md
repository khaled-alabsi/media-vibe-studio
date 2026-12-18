# Song blueprint: techno to hard rock

## The kind of song

The song starts as hard techno, turns into rock, and ends as hard rock, sung by a powerful young woman's voice with
few, strong words. The owner asked for it in these words: "I want it to start with technical techno then go to rock
then to hard rock / Use few words lyrics / Strong words / Like / Power / Love / Life / Death". Of the three songs made
from this blueprint he said: "they are amazing".

## Arc

| Part | Genre | Words |
|---|---|---|
| Intro | hard techno | none |
| Verse 1 | techno | a few single words |
| Build | techno | single words, repeated |
| Chorus | rock | four short lines |
| Verse 2 | rock | a few single words or short lines |
| Guitar solo | hard rock | none |
| Last chorus | hard rock | the chorus again |
| Outro | hard rock | one word or one short line |

## Lyrics rules

- Keep the whole song to about 60 words. Most lines hold one to three words.
- Use only strong words: power, love, life, death, fire, blood, heart, soul, rise, fall, burn, storm, thunder, light,
  never die, and words as strong as these.
- Repeat a word to build a part, and set opposite words against each other ("Life / Death", "Rise / Fall").
- Write the genre into every section tag, since the music model reads it as the part's sound. Use these tags in this
  order: `[Intro - hard techno, instrumental]`, `[Verse 1 - techno]`, `[Build - techno]`, `[Chorus - rock]`,
  `[Verse 2 - rock]`, `[Guitar Solo - hard rock]`, `[Chorus - hard rock]`, `[Outro - hard rock]`.
- Leave the intro and the guitar solo without words.

## Prompt

Give the music model this prompt, word for word, for every song of this kind:

"starts as hard industrial techno with a pounding four on the floor kick and dark acid synths, then turns into driving
rock with electric guitars and live drums, then ends as heavy hard rock with distorted guitars and a guitar solo,
powerful female lead vocals, few words, 130 bpm"

## Settings

- **Model:** ACE Music V1 Flash (`acemusic`), started with `service start --precision int4`.
- **Length:** 180 s.
- **Tempo:** 130 beats a minute, named in the prompt.
- **Voice:** a powerful young woman's voice, named in the prompt.
- **Seed:** any; a new seed gives a new song from the same lyrics.
- **Score:** always, with `--abc --score-output`.

The command for one song:

```bash
acemusic run --json --lyrics-file <song>.lyrics.txt --duration 180 --seed <seed> --abc --score-output <song>.abc --format wav -o <song>.wav "<prompt>"
```

## Example

The lyrics of "Power", one of the three songs the owner kept:

```text
[Intro - hard techno, instrumental]

[Verse 1 - techno]
Power
Power
Feel the power

[Build - techno]
Life
Death
Life
Death

[Chorus - rock]
Love is power
Power is life
Life is fire
Fire is love

[Verse 2 - rock]
Rise
Fall
Rise again

[Guitar Solo - hard rock]

[Chorus - hard rock]
Love is power
Power is life
Life is fire
Fire is love

[Outro - hard rock]
Power
```
