# Blueprints

The owner asked for the blueprints in their own folder: "Save it in the repo / In new folder named blue prints".

A song blueprint lets you make another song of a kind the owner liked, with the same arc, words, prompt and settings.
The owner: "blueprints for song. It is a general pattern to generate kind of song ... because it make it possible to
generate such beautiful songs."

Read the blueprint whose kind the request names to its last line before you write a song's lyrics or prompt, and
follow every part of it. Write new lyrics each time: a blueprint gives the pattern, never the words of an earlier song.

## What a blueprint holds

- **The kind of song:** what it sounds like, in the owner's own words.
- **Arc:** each part of the song in order, with its genre and whether words are sung in it.
- **Lyrics rules:** how many words, which words, and the section tags the music model reads.
- **Prompt:** the music model's prompt, word for word.
- **Settings:** the model, the length, the tempo, the voice, the score and the command.
- **Example:** the lyrics of one song the owner kept, to show the rules applied.

Every blueprint makes the song with its score (`--abc --score-output <song>.abc`), since the music video's mouth tool
reads it to close the singer's mouth where no words are sung (`mvs music-video mouth --score <song>.abc`).

## Blueprints

| Blueprint | Kind of song |
|---|---|
| `techno-to-hard-rock.md` | Technoforge: starts as hard techno, turns into rock, ends as hard rock, with guitar riffs, two guitar solos and few strong words |
