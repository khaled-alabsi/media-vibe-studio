# Style: what if fight

Fits: an imagined fight between two invented fighters, each built on the fighting traits of a real fighter, actor or
hero the viewer knows, as a tall YouTube Short of up to 170 seconds, told in English by one narrator over free photos
and comic drawings.

Concept: `what-if` (`agent-context/concepts/what-if.md`). Tastes: none yet.

Example and template: `agent-context/styles/examples/what-if-fight/`. Start a new video from its
`template/project.json`.

The video is a fight poster that comes alive: paper with torn edges, two corner colours, heavy comic lettering, and two
invented 3D fighters who fight move by move in a 3D yard. The two colours hold for the whole video: the first fighter is teal, the second ember orange, on the
poster, their fact pages, their names, their costumes and the bar that shows who leads.

## For every worker

- The corners stay: the first fighter is always first, on the left or the top, and teal.
- Our world is shown on the poster and the fact pages, with photos in frames of their own shape. The imagined world is
  shown only in comic drawings, on the panels and the decision card. A drawing never stands beside a real photo.

## Premise

- A pair of fighters: real fighters, or an actor or a hero known for how he fights. Name each one's weapon (fists,
  kicks, throws, a blade, a suit that flies) before you compare them: the fight needs two ways of fighting that answer
  each other badly.
- Both real people need a free photo in a fighting pose, or in training gear, that no other finished video shows. When
  only one has it, the other's portrait stands on the poster against it.

## Planner

Five scenes, each with its tool:

1. The poster (`duel_poster`): both photos, both names, "Imagined fight", then the two meet at "VS". Where the words
   leave our world, the paper turns to one drawing of the two invented fighters alone, their names come in, then the
   rule of the place, and the winner's name grows. About 23 seconds.
2. Our world (`duel_files`): a page for each real fighter with their photos and their measures and skills as short
   rows, then a page for the real test that came closest. About 40 seconds.
3. The fight (`duel_strip`): the drawn fighters by their own names, 8 to 12 panels, one for each turn, with the bar
   that shows who leads. About 80 seconds.
4. The decision (`duel_verdict`): the winner's drawing, at most three reasons as short plates, then the card turns to
   what turns the result round. About 25 seconds.
5. The question (`duel_poster`): the two drawn fighters face to face, a wordless moment, then one question to the
   viewer. About 8 seconds.

## Scriptwriter

- Name the two drawn fighters for what one sees of them or how they fight ("the Sparrow", "the Tower"), and say once,
  where they come in, which real fighter's way each has.
- Plan at most 330 spoken words in about 25 lines, about 130 of them on our world, and count them before the words are
  checked: a longer script passes 170 seconds.
- A turn is one sentence of at most 18 words, so the panel it stands on is seen no longer than it needs.
- Say a fighting term in everyday words where it first comes ("his jab, a quick straight punch"), and say a measure by
  what one sees ("with both arms stretched out, from hand to hand"), never by the term alone.
- Say how the fight ends on the screen before the decision: who cannot go on or gives up, and why.
- A row on a fact page holds at most 14 characters for the label and 20 for the value, in the words the voice says.

## Scene designer

- Give each panel a label of at most 26 characters that names what changed, and its `lead` from the turns file, so the
  bar moves with the story.
- Give each panel's label a `label` event on the word it repeats or sums up, and its `hit` event on the word that
  lands a blow, on no other word.
- Give the fact pages the same `tag` as the poster.
- Give each name on the bar a `name` event on the word that first says it, and write no fighter's name on a label.
- On the opening poster, give `back` a drawing from the fight, and put `turn` on the first words about the invented
  fighters, each `name` on the word that says it, `rule` on the words of the rule and `win` on the words that say who
  wins.
- On the decision card, put `rule` on the words that give the other rules (`other_rule`), and `result` on the word that
  says who wins there.
- One reason plate for each reason the voice gives, on its word.

## Voice

The narrator speaks calm and clear, with no moods, at speed 1.0.

## Imagined drawings

- Every prompt opens with the look sentence: "Full colour comic book art with bold black ink outlines, flat cel shading
  with strong warm light from the left and cool blue shadows, a painted background with depth, clearly a drawing and not
  a photo, no text, no letters, no speech bubbles."
- Each fighter wears their corner colour, teal or ember orange, and a costume of their own that no film, game or
  athlete wears.
- Draw each panel tall, about 896 by 1152, both fighters whole, the one who acts larger in the frame.

## Assembly

- The music is a driving action track with drums, quiet under the voice.
- The thumbnail is the poster of the first scene, complete, with no subtitle.
