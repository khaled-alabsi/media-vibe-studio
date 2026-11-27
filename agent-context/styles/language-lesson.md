# Style: language lesson

Fits: a short lesson that teaches one piece of a foreign language (pronouns, the articles, a verb's forms, numbers,
greetings) to a beginner, for YouTube Shorts, TikTok or Reels. Not for a news story, and not for a topic that only
happens to be about a country.

Concept: `teaching` (`agent-context/concepts/teaching.md`). Tastes: `signature-cast`, the eight signature
characters with their kept voices (`agent-context/tastes/language-lesson/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The video is tall (1080 x 1920), with the talking presenter as the teacher. Its length follows from the pace a
  beginner needs, never the other way round: a lesson of seven words runs about five minutes, each word about half a
  minute.
- The lesson is slow and repeats a lot: a beginner learns a word by hearing it many times in different sentences.
  Each taught word gets a scene of its own: the word alone, then three short everyday sentences with it ("Ich mag
  Tee.", "Ich wohne hier.", "Ich komme aus Spanien."), each said first in the viewer's language by the teacher and then
  repeated in the taught language by the native. The owner, on a lesson that taught a set in under two minutes: "too
  fast ... you need a lot of repeating ... take your time by each pronoun".
- Every person in the video is a talking avatar: a photo of a real person's face from `assets/presenters/` that
  speaks with moving lips. The teacher is the presenter; the natives are script characters given other faces. Each
  avatar has a name and a personality it keeps for the whole video. Drawn people and 3D people are never used in this
  style.
- Two languages: the teacher explains in the viewer's language (English unless the request says another), and every
  word of the language taught is said by a native avatar with that language's voice. The viewer hears each new word,
  sees it written, and hears it again in short sentences. The teacher never says a word of the taught language.
- Two natives, a man and a woman, take turns: one native says everything of one word's scene, the other native the
  next word's. The viewer hears both voices and both faces, and a word is never tied to one speaker.
- The lesson teaches, it never acts out a story: no imagined place (a café, a restaurant, a street), no "imagine you
  are ...". The screen holds the words, the sentences and the avatars who say them.
- The lesson goes from what the viewer knows to what is new, in this order:
  1. The topic and its purpose: what the lesson is about and what the viewer can do after it ("Today: the German
     personal pronouns, the words for I, you, he, she, it, we and they.").
  2. What the thing is, as a general rule in the viewer's language, with an example in that language: "A pronoun
     stands for a person or a thing, so you do not repeat the name: 'Tom is hungry. He wants to eat.'"
  3. One scene per taught word, each in the same pattern: the teacher says what the word is for and how it differs
     from the viewer's word, the native says the word alone, then three example sentences, then one line that sums
     them up.
  4. A practice: the teacher asks in the viewer's language, a pause, the native answers.
  5. The summary table of every word, and the teacher's goodbye.
- No roadmap: the video has no agenda scene and no list of the parts to come.
- One lesson is one small set the viewer can keep: the German subject pronouns are one lesson; their cases are another.
- Every new word stands on screen in large letters in a chalk box, the taught word first and its meaning under it,
  smaller ("du" / "you, one friend"). Words of the language taught keep their own spelling and capital letters (Sie).
- Every example sentence is short, everyday and true to how natives speak (no textbook sentence a native never says).

## Planner

- Plan these parts in order: (1) the intro (kind `title`), which says the lesson's topic and purpose in a few
  sentences; (2) what the thing is, with the rule and an example in the viewer's language (kind `chalkboard`); (3) one
  scene per taught word, in the order the language's own table lists them (for pronouns: the first person, the second,
  the third, then the plural words), kind `chalkboard`, each with the word alone and three example sentences in both
  languages; (4) a short practice scene (kind `chalkboard`: a question, a pause, the answer); (5) a summary scene
  (kind `table`) that shows the whole set at once, and ends with the teacher's goodbye.
- Name a scene for its word and its meaning ("ich: I", "ihr: you all"); the scene's title is the line written at the top
  of its board.
- A word that shares its spelling with another meaning (sie for she and they) gets one scene per meaning, or the second
  meaning waits for a scene about the trap: plan a scene for the trap a beginner falls into (look-alike words) after
  the word scenes and before the practice only when the set has look-alike words the lesson teaches.
- Plan the words that depend on earlier ones as such: the plural word's scene (wir, ihr) names the singular word it
  grows from (ich, du), so the scene can show the link.
- Give each word's meaning in a scene's goal as the taught language uses it, never as the viewer's word is used. German
  `es` is "it" for the weather, the time and a neuter noun, never "it, for a thing": a thing is `er`, `sie` or `es` by
  its gender (der Tisch is `er`), and a goal that says "for a thing" is copied into the script as a false rule. The goal
  also names the three example sentences in the taught language, so the scriptwriter starts from them.
- The intro says what the lesson teaches and what for. Never open on an imagined situation ("Imagine you are in a
  café ...") or a question about one: the viewer came to learn the topic, so name it.
- The intro's four sentences: `question` asks what the viewer wants to say ("How do you say 'she' in German?"),
  `situation` says what they can do after the lesson, `topic` names the taught set, `promise` says how the lesson
  goes (one word at a time, each in three easy sentences, slowly).
- Plan no agenda or roadmap scene.
- Plan each word's scene for about 30 seconds: every native line is heard twice with a pause, so one example sentence
  in both languages takes about eight to ten seconds. The intro takes about 25 seconds, what the thing is about 20, the
  practice about 25, the summary about 18. Never squeeze a word into a few seconds to keep the video short.

## Scriptwriter

- The narrator is the teacher and speaks the viewer's language. The natives are characters with the taught language
  (`language: "de"` for German), one man and one woman, each with a `face` from the presenter list, never the teacher's
  face; each one's name is the face's name (Zoe, Finn), and it says only words and sentences of that language, one
  short animation each. Give the words to the natives by turns: a word's scene belongs to one of them from its first native
  animation to its last, and the next word's scene to the other.
- Every native animation has `repeat: 2`: the native says it, a pause leaves the learner time to say it along, and the
  native says it again. Write the word or sentence once in `text`; the voice says it twice, a little louder than the
  teacher. The owner: the natives "have to be a little bit louder and they have to repeat, pause and repeat two times
  at least".
- The intro has five animations, each said by the teacher: the question, what the viewer can say after the lesson, the topic
  ("Today we learn the German personal pronouns, the short words for people."), how the lesson goes ("one word at a
  time, each in three easy sentences, nice and slowly"), and how many words the viewer will know at the end and who
  helps (the natives, by name).
- The "what it is" scene is four animations in the viewer's language before any taught word: what a pronoun is, an example
  where the name is said again and again (surprised: "That sounds strange, right?"), the same example with the pronoun,
  and a closing animation that names the pronoun in it and what it saves.
- A word's scene is nine animations, always in this order:
  1. The teacher says what the word is for and how it differs from the viewer's word, then "Listen to <the native's
     name>."
  2. The native says the word alone (`repeat: 2`), nothing else in the animation.
  3. For each of three examples, two animations: the teacher says the sentence in the viewer's language, then the native
     repeats it in the taught language. Every example is a different everyday situation, short enough to say along
     (three to six words), and uses only words the lesson already taught or the viewer can guess.
  4. One closing animation of the teacher that sums up what the word did in the three sentences ("Three sentences, and each
     time the short word stood for one man."), and, when one example was a question, says where the word stands in a
     question.
  Say what the word is for as the taught language uses it, even when the outline's goal says it more loosely: "es is
  for the weather, the time and some things", never "es is for a thing", since a German thing can be `er` or `sie` too.
  Where the viewer's language has one word for two meanings (English "you": one friend, or several), the teacher's
  English line says which ("You are loud, all of you."), and the cue writes that same line.
- An example that names a person names the lesson's other native, so the viewer meets the faces they see: the woman
  says "his name is" sentences about the man and the man says "her name is" sentences about the woman.
- A lesson on a sentence pattern rather than on single words (a verb's forms, word order) adds an animation after an example:
  the teacher explains the whole sentence word by word ("wohne is live, with the -e that goes with ich; Spanien is
  Spain, and German writes it with a capital S because every noun has one.").
- In the practice scene the teacher opens (excited: "Now it is your turn! I ask in English, and you answer in
  German."), then asks three questions, each followed by a pause ("Pause the video and say it out loud.") and then the
  native's answer, the word alone. Ask about words from the later part of the set, and give the answers to the
  natives by turns.
- The summary scene has three animations: the teacher says the table holds every word with its meaning, a native says all
  the words in the table's order in one animation, and the teacher says goodbye ("Say them every day, and see you in the
  next lesson!").
- Write the taught words exactly as the language spells them; never put them inside the teacher's animations, where the
  wrong voice would say them.
- A cue that writes a sentence on the board writes the sentence its animation says, word for word: an animation that says "Tom is
  hungry. He wants to eat." writes `He wants to eat.`, never `He is hungry.`. The viewer reads along while the voice
  speaks, and a board that shows other words than the voice teaches the wrong sentence. The cue names the line's place
  as well: the teacher's English line is written in the soft colour, and the native's line "above it, with a line
  under it".
- Moods: warm for the teacher's greeting and explanations, happy for a solved example, surprised for the trap.

## Fact critic

- Check every taught word, its meaning, its spelling and each example sentence's grammar in the taught language; a
  sentence a native would not say is a major fault.
- Check that every word-by-word explanation is right (what each word is, why it has its ending or its capital).
- Check that no taught word is said by the teacher's voice.
- Check that every sentence a cue writes on the board is the sentence its animation says; a cue that writes other words
  ("He is hungry." for an animation that says "He wants to eat.") is a minor fault.
- Check that the intro names the topic and does not imagine a situation.
- Check that every taught word has three example sentences, each given in both languages, the teacher's first; a word
  with fewer is a major fault.
- Check that an example naming a person names the lesson's other native and that the pronoun fits that person.

## Director and casting

- Every scene is words on the board, with the native avatar who says them: never an imagined place and never a drawn
  or 3D person. The video's `style` is `chalkboard`, its `music` the soft `lofi-ukulele-loop`, and its `cast` is empty
  (the faces come from the script's characters).
- The intro uses the `title` template: the title and a subtitle that lists the taught words. The what-it-is scene, each
  word's scene and the practice use the `chalkboard` template; the summary uses `table`. Never a drawn board and never
  a drawn chalk stick: the owner found both cheap.
- The words, sentences and small diagrams are written on a chalkboard (the `chalkboard` template): a real photo of a
  school board, the chalk written as the voice says it, with the sound of chalk.
- Each word's scene starts on a wiped board: the earlier words are gone, and the scene's board holds only its own word
  and its three sentences. Only the lesson's first board scene (what the thing is) opens the lesson's board. Every
  board scene writes everything live, slowly, at a hand's pace, one letter after another, each thing in the animation whose
  words name it, in the order the voice says it: the teacher's English line, then the native's German line above it.
  A plural word's scene writes the singular word it grows from small beside the taught word in its last animation, with an
  arrow from it (ich to wir, du to ihr).
- A word keeps its chalk colour through the lesson, so a colour always means the same thing: yellow for the taught word,
  its box, the rings and the arrows; white for the native's sentences and their lines; the soft colour for the
  viewer's language and the meanings.
- Faces, shot by shot (`layout`): every shot of every scene is `small`, the intro, a word's scene, the practice and
  the summary alike. The teacher's face stays in its round window; no face fills the screen, none is swiped to, and
  `partner` stays `""`.
- In a `small` shot the teacher is a small round face at the top right, the native who speaks in this scene a larger
  round face in the middle of the board under the title, and in the practice both natives side by side. Leave both
  faces' places free of words and drawings.
- A word scene's shots say what the chalk writes at that animation ("chalk writes `Ich mag Tee.` above it, white line under
  it"), in the order of the script's animations.
- The trap scene, when there is one, uses `compare`: two or three columns, the same spelling, a different meaning.
- The summary is a `table`: the taught word, its meaning, one row per word; it is the only summary table.
- The practice scene shows the question first, the answer word only when the native says it.

## Scene designer

- A word's scene is a `chalkboard` with `clean_board` and `title_written` true and a yellow `underline`; its `header` is
  `<word>: <meaning>`, which the board writes as its title.
- The taught word is one cell (`frame` box, `colour` yellow, stage 1) with its meaning as the `note`, the largest text
  on screen (at least 90 px tall in the tall frame) and its note at about half that size. It is written in animation 1
  (`at` about 0.3 s, so the pen starts as the voice does) and `mark`ed in animation 2, when the native says it.
- The three examples are six `sentences`: each German line first in the list, then its English line, so the German
  stands above the English. The German line has `underline` white and `mark` yellow, the English line `colour` soft.
  The English line is written in the animation the teacher says it, the German line in the animation the native says it. A
  German line that points at one word (a question's `du`) has `mark_word`.
- The last animation `mark`s the three German lines together while the teacher sums up. A plural word's last animation writes the
  singular word's cell (stage 2, `frame` box, its note) and an arrow from it to the taught word, yellow.
- From the top, the board is: the title with the teacher's round face at its right, the native's round face in the
  middle, the taught word and its meaning under it, then the sentence pairs, all clear of both faces.
- The what-it-is scene opens the lesson board (`title_written` true, no `clean_board`): the term in a box with its
  meaning, the example with the name repeated (white line), the same example with the pronoun (yellow line), an arrow
  from the name to the pronoun and a ring round the pronoun.
- The practice scene wipes the board and writes each question as a cell with `=` after it (`we =`), its answer as a
  yellow boxed cell next to it in the animation the native says it, and one soft sentence asking the viewer to say it out
  loud.
- The summary `table` has a column for each group of the lesson's own grouping (for pronouns: one person, more people)
  and one cell per word reading `word = meaning`; keep each cell short so that every row is set in one size, none like
  a footnote.
- A word appears on the animation the native says it, and stays until the board is wiped for the next word.

## Voice

- The teacher speaks the viewer's language in the narrator's voice; the native speaks every taught word in the taught
  language's own voice, a man's or a woman's as its face is (German: Piper `de_DE-thorsten-medium` for a man,
  `de_DE-kerstin-low` for a woman). The teacher's English voice is the voice of the teacher's face.
- A German woman's line of one word ("Wir!") is played from a real native speaker's recording (Natschoba on Lingua
  Libre, fetched by the program), never synthesised: the owner heard every synthetic woman's voice as broken on a word
  said alone. So write a word the native says alone as an animation of that one word, with nothing else in it.
- A word said alone is said slowly and clearly; the sentence after it at normal speed.

## Assembly

- Soft background music, low under every voice, never louder than the native's words.
- The chalk sound follows the hand, stroke by stroke: a small tap when the chalk touches the board, a scratch only
  while it moves, louder and higher where it moves fast, silent when it lifts between strokes. What was on the board
  before the scene makes no sound. There are only two chalk sounds, the one the owner chose and the same one pitched a
  little higher; a colour keeps one of them for the whole video, and strokes of one colour differ only very slightly.
  The board is heard from a few metres away, never with the ear on it: soft, with a little of the room's echo. One stroke, a circle too, is one steady scratch from
  start to end, never several. The chalk stays quiet, well under the voices. Never one scratch per letter (the owner:
  "a broken engine"), never one sound laid over a whole word.
- The captions show the teacher's words in the viewer's language and the native's words in the taught language,
  unchanged.

## Tools

- The native's voice: a script character with its own `language` (`de`) is spoken by that language's engine inside a
  video narrated in another language.
- The talking avatars (the teacher and the natives) are made with the presenter's talking-clip tool (FlashHead, or
  AnyTalker when free) from the real-person faces in `assets/presenters/`, on a machine with a free GPU.

## Reviewers and final critic

- Check that the intro names the topic and its purpose, and that no scene acts out an imagined place.
- Check that the lesson explains what the thing is, with an example in the viewer's language, before the first taught
  word.
- Check that every taught word is on screen, large in its box, while it is said, spelled as the language spells it.
- Check that each word's scene starts on a wiped board and shows its three sentences, the taught language's line above
  the viewer's, and that the summary table holds every row in one size.
- Check that no drawn or 3D person appears, and that the video has no agenda scene.
- Check that the native's face talks while the native speaks and listens otherwise (it blinks and moves its head a
  little, its mouth closed), never a frozen picture, and that no word or drawing covers either face.
- Check that no face fills the screen or half of it, and that no swipe goes to a face.
- Check that every native line is heard twice with a pause between, and is a little louder than the teacher.
- Check the pace: every taught word has its own time, with three example sentences, each said in the viewer's language
  by the teacher and then in the taught language by the native. A word passed in a few seconds, or a set taught in a
  minute or two, is a major fault: the lesson is too fast for a beginner.
- Check that the teacher never says a taught word, and that the summary table holds every word the video taught.
