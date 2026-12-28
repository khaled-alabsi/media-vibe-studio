# Example and template of the quotation style, taste braille-note

**The example** is the Studio sample "Helen Keller: a little island of joy" (`studio/samples/quotation-helen-keller/`). Open its
`project.json` before you plan a video of this taste: it shows at which word the camera reads the newspaper, when it goes to the sheet
that looks empty, when the light sinks and the braille comes up, when one lamp is left, and which sentences leave the design for full
screen photos.

**The template** is `template/`: the example's 11 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, label and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the portrait and the other photos into `media/`, write the words, and write in
`tasteReason` what everybody could read about the person and what was meant for the person alone. The newspaper and the note belong to
one story: draw both anew with `scripts/braille-note/scene.py` for another person. The words that open the video, the words again and
the closing question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the portrait over the whole screen, the words on a card under the face (kept in every video) |
| 2 Who wrote it, and about what | `footage_mix` | an old, small film of the person whole on a strip of film (`"as": "film_strip"`) with the name, then a photo |
| 3 What the person had believed before | `spotlight_photo` | full screen photos, one for each sentence |
| 4 How the secret began | `footage_mix` | full screen photos: who was missing, the person alone, the one who came |
| 5 What the person wrote by hand | `spotlight_photo` | the page whole, then its written words close; then full screen photos |
| 6 The secret comes out | `film_reel` | photos and the real newspaper item, each a copy in the reel's narrow shape with a `keep` box, so no word is cut |
| 7 The newspaper and the empty sheet | `braille_note` with `start` `day` | the camera reads the item, goes to the empty sheet, then the light sinks and the dots come up |
| 8 How it ended | `film_reel` | the person alone |
| 9 One lamp over the note | `braille_note` with `start` `risen` | the note in the low light, then one lamp on it and the dark round it |
| 10 The words again | `transcript_quote` with `still` | the opening's photo and card, silent (kept in every video) |
| 11 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste braille-note`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
