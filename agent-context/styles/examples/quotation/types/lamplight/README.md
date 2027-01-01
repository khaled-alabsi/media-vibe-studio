# Example and template of the quotation style, taste lamplight

**The example** is the Studio sample "Lillian Gish: the high mark" (`studio/samples/quotation-lillian-gish/`). Open its `project.json`
before you plan a video of this taste: it shows at which word the furniture goes, when the child wakes and sees the lamp, when each dress
comes onto the wall, and which sentences leave the room for full screen photos and films.

**The template** is `template/`: the example's 11 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, label and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the photo of the parent with the child, the other photos and the film into
`media/`, write the words, and write in `tasteReason` what the parent did at night for the children, and what the family lost. The words
that open the video, the words again and the closing question are kept in every video; the scenes between them are guidance and can be
redesigned, enhanced and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the parent and the child over the whole screen, the words on a card under their faces (kept in every video) |
| 2 Who said it, and to whom | `footage_mix` | full screen photos: the parent, the child's success, and how the parent came to be alone |
| 3 The home is lost | `lamp_room` with `view` `day` | the furnished room, then the furniture goes at the word, until the lamp stands on the floor |
| 4 The child begins to work | `spotlight_photo` | full screen photos: the person as a child, then a portrait |
| 5 What the work cost | `footage_mix` | photos and films of the very work the words were about |
| 6 The praise, and more work | `film_reel` | the person in the next works |
| 7 The parent needs the child | `spotlight_photo` | full screen photos: the news, the journey, the years of care |
| 8 What the child said of the parent | `film_reel` | two portraits, many years later |
| 9 The room at night | `lamp_room` with `view` `bed` | seen from the child's bed: the lamp, the cloth, the first dress, then the morning with both |
| 10 The words again | `transcript_quote` with `still` | the opening's photo and card, silent (kept in every video) |
| 11 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste lamplight`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
