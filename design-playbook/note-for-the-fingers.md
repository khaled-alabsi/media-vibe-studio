# Note for the fingers

A folded newspaper of 1916 lies on an oak table, and everybody can read what it says about her. A white sheet lies beside it and looks empty. When the light sinks
low across the table, raised dots come up on the sheet: a note in braille, which only her fingers can read.

## Videos in this design

| Video | Kind |
| --- | --- |
| Helen Keller: a little island of joy | Quotation Short |

## Inspiration

- **The note:** in 1916 Helen Keller's mother sent her fiancé out of the house and would not let the two speak. "But he wrote me a note in braille, telling where he
  would be." (Helen Keller, "Midstream", 1929.)
- **The newspaper:** she learned that the papers had the story before she had told anybody. The item on the table is a real one, "Report Helen Keller to Wed", from
  the Lowell Sun of 18 November 1916.
- **The lamp:** she called that love "a little island of joy surrounded by dark waters". At the end one pool of light lies on the note, and the table is dark.
- **Left out:** water, waves and an island, since the picture has to come from what happened. The text of the note is not known, so the dots spell her own later words.

## What it needs

| Tool | What it does here | Licence |
| --- | --- | --- |
| Blender with Cycles | draws the note, the dots and the light | GPL, the pictures are ours |
| Poly Haven, `oak_veneer_01` | the table | CC0 |
| A page of a real newspaper of the year | what everybody could read | public domain |

## Steps

1. **Find the message that only one person could read,** and what the others read at the same time, in the sources.
2. **Fetch the table:** `.venv/bin/python scripts/braille-note/fetch_assets.py <models folder>`.
3. **Cut the newspaper's page** round the real item, and give it the colour of old paper.
4. **Draw the pictures:** `blender -b -P scripts/braille-note/scene.py -- <models folder> <newspaper picture> <out folder> 100 note-000 note-005 ... lamp`. With 24
   in place of 100 it draws a small test in 7 seconds.
5. **Test the meaning without words:** show somebody the stills, and ask what lies on the table and whom the sheet is for.

## How it follows the voice

The light sinks and the dots come up at the words that tell of the note. The lamp comes at the last thing the story says of that love.

## Values that worked

- **Dots larger than real braille** (4.7 mm from dot to dot in place of 2.5 mm), so that a phone shows each one.
- **Light from 13 cm above the table** at the end, and from 60 cm at the start: the same sheet looks empty in the one and full in the other.
- **Correct braille,** letter by letter, three lines of at most eight letters.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The newspaper cut through the sheet | The sheet lies on top of the paper and rises towards its far edge |
| The dark red table made the whole picture gloomy | Light oak |
| The newspaper lay there like a rigid board | Four loose pages, each a little shifted against the next |
| The dots looked like small cones | Soft, low domes |
| The sheet looked too clean to be old | A fold, faint stains and a gentler climb over the paper |
| The scene ended before the last dots had come up | The page refuses a note that starts less than 4.2 seconds before the scene's end |

## Where its files are

- **The scene:** [scene.py](../scripts/braille-note/scene.py)
- **The design's rules:** [braille-note.md](../agent-context/tastes/quotation/braille-note.md)
- **How the dots come up:** [Something that grows slowly](effects/something-that-grows-slowly.md)

## Ideas for the next video in it

- A letter in a secret writing, or a page of notes in shorthand, in place of the braille.
