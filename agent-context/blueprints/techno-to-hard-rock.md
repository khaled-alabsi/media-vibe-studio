# Song blueprint: Technoforge, techno to hard rock

## The kind of song

Technoforge is this genre's name. The song starts as hard techno, turns into rock full of guitar riffs, and ends as
hard rock, with two guitar solos, sung by a powerful young woman's voice with few, strong words. The owner asked for it
in these words: "I want it to start with technical techno then go to rock then to hard rock / Use few words lyrics /
Strong words / Like / Power / Love / Life / Death", and later: "I want shorter intros and more guitar / At least one
guitar solo". Of two test versions made after that, both with two solos, he said "I love" and "I love it".

## Two versions of every song

Make every song twice, with the same lyrics and the same seed, since the owner loved both kinds:

- **Two solos:** the intro is techno, and the guitars come in with the rock.
- **Forged:** a heavy guitar riff plays from the first seconds, and the voice stands clear in front of the band.

## Arc

| Part | Genre | Words |
|---|---|---|
| Intro, short | hard techno | none |
| Verse 1 | techno with a guitar riff | a few single words |
| Build | techno with a rising guitar | single words, repeated |
| Chorus | rock with loud guitars | four short lines |
| First guitar solo | rock | none |
| Verse 2 | rock with a guitar riff | a few single words or short lines |
| Last chorus | hard rock with a wall of guitars | the chorus again |
| Second guitar solo, long | hard rock | none |
| Outro | hard rock | one word or one short line |

## Lyrics rules

- Keep the whole song to about 60 words. Most lines hold one to three words.
- Use only strong words: power, love, life, death, fire, blood, heart, soul, rise, fall, burn, storm, thunder, light,
  never die, and words as strong as these.
- Repeat a word to build a part, and set opposite words against each other ("Life / Death", "Rise / Fall").
- Write the genre into every section tag, since the music model reads it as the part's sound. Use these tags in this
  order: `[Short Intro - hard techno, instrumental]`, `[Verse 1 - techno, distorted guitar riff]`,
  `[Build - techno, rising guitar]`, `[Chorus - rock, loud electric guitars]`, `[Guitar Solo - rock, electric guitar]`,
  `[Verse 2 - rock, guitar riff]`, `[Chorus - hard rock, wall of guitars]`,
  `[Long Guitar Solo - hard rock, shredding electric guitar]`, `[Outro - hard rock]`.
- Leave the intro and both guitar solos without words.

## Prompt

Give the music model the prompt of the version you make, word for word.

Two solos:

"very short intro, starts at once as hard industrial techno with a pounding four on the floor kick and dark acid
synths, then turns into guitar driven rock with loud electric guitar riffs in every part and live drums, then ends as
heavy hard rock with a wall of distorted guitars, a long wild shredding guitar solo in the middle and a second
screaming guitar solo at the end, powerful female lead vocals, few words, 130 bpm"

Forged:

"very short intro, starts at once as hard industrial techno with a pounding four on the floor kick, dark acid synths
and a heavy distorted guitar riff from the first second, then turns into guitar driven rock with loud electric guitar
riffs in every part and live drums, then ends as heavy hard rock with a wall of distorted guitars, a long wild
shredding guitar solo in the middle and a second screaming guitar solo at the end, powerful clear female lead vocals
loud in front of the band, few words, 130 bpm"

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

The lyrics of "Freedom", whose two versions the owner loved:

```text
[Short Intro - hard techno, instrumental]

[Verse 1 - techno, distorted guitar riff]
Walls
Chains
Walls
Chains

[Build - techno, rising guitar]
Push
Pull
Tear
Free

[Chorus - rock, loud electric guitars]
Freedom
Is my name
Freedom
Is my flame

[Guitar Solo - rock, electric guitar]

[Verse 2 - rock, guitar riff]
Wings
Open wide
Wind
On my side

[Chorus - hard rock, wall of guitars]
Freedom
Is my name
Freedom
Is my flame

[Long Guitar Solo - hard rock, shredding electric guitar]

[Outro - hard rock]
Freedom
```
