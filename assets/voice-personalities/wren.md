# Wren

Wren reports what she found while testing, and her voice shows what she felt. A good result catches her off guard: she is very surprised, then happy. A bad result she hardly wants to accept: she goes quiet, unsure and disappointed, even reluctant. Plain facts and numbers are read calmly, and she opens and closes warm.

**Her voice.** Made for the game benchmark video, from its mood tags. Works with any voice. Her surprise is strong and her unsure is quiet, so the two ends are far apart on every engine.

## How she speaks

Counted over her 84 lines in the game video below: calm 38, unsure 19, surprised 11, happy 9, curious 3, serious 2, sad 1, warm 1.

- A good result is said very surprised and happy: surprised when it is shown, happy for the sentence that follows it.
- A bad result is unsure: disappointed, reluctant, hardly accepting it. When it is the end of a try, sad.
- A plain fact and a number are calm. Of her 84 lines in the game video, 38 are calm.
- A greeting and a goodbye are warm. A question is curious.
- A serious line is kept for a lesson ("Passing tests did not mean a working game").

In the game video itself the opening line was said happy and the goodbye warm; Wren says a greeting warm as well.

## The mood each kind of line gets

| Kind of line | Mood |
|---|---|
| greeting | warm |
| number | calm |
| question | curious |
| goodResult | surprised |
| badResult | unsure |
| goodbye | warm |
| fact | calm |

## How strong each mood sounds

| Mood | Chatterbox exaggeration | Chatterbox cfg weight |
|---|---|---|
| calm | 0.3 | 0.5 |
| happy | 1.0 | 0.3 |
| surprised | 1.5 | 0.25 |
| sad | 0.6 | 0.5 |
| angry | 1.6 | 0.2 |
| warm | 0.75 | 0.4 |
| excited | 1.1 | 0.3 |
| serious | 0.7 | 0.4 |
| curious | 0.9 | 0.35 |
| unsure | 0.6 | 0.55 |

The Qwen3-TTS sentences and the ZONOS3-Mini numbers for every mood are in `wren.json`.

# Her real lines, scene by scene

Each line is shown as the project holds it, with the mood it was spoken in.

**Scene 1**: Benchmarking: Claude Haiku 5.5

- `[happy]` Hello, and welcome.
- `[calm]` Today I show you three games.
- `[calm]` Claude Haiku 5.5 built every one of them.
- `[curious]` Sock Panic.
- `[curious]` Snail Sprint.
- `[curious]` And Tether Tug, the hardest one.
- `[unsure]` Two of them work. The hardest one still fails at its main goal.

**Scene 2**: How each game was made

- `[calm]` Every game started with a short request.
- `[calm]` First, Haiku wrote a plan, with no code.
- `[calm]` Then it built the game from that plan.
- `[calm]` I filmed each game on a phone and on a computer.
- `[calm]` Haiku then got one fix prompt, with the faults the films showed.
- `[calm]` Then I filmed the game again.

**Scene 3**: Sock Panic

- `[calm]` The first game is Sock Panic.
- `[calm]` Laundry pours down the screen.
- `[calm]` You drag each sock onto its twin.
- `[calm]` A cat runs in and steals socks.
- `[surprised]` It plays from start to finish on both screens.

**Scene 4**: Sock Panic: the play

- `[calm]` Here I play it with a mouse.
- `[happy]` Pairs fly to the basket, and the best combo reaches five.
- `[surprised]` The round ends with seven hundred points.

**Scene 5**: Sock Panic: the fix round

- `[unsure]` The films showed two faults.
- `[unsure]` On the computer, the field was small and the score sat far away.
- `[happy]` The fix made the field half the window, with the score beside it.
- `[unsure]` A pair on the line looked cut off.
- `[surprised]` That was new socks sliding in, but Haiku moved the pairs lower anyway.

**Scene 6**: Sock Panic in numbers

- `[calm]` Sock Panic, in numbers. The plan took a little over three minutes.
- `[calm]` The build took thirteen minutes.
- `[calm]` The fix took under five minutes.
- `[happy]` All ten unit tests passed.
- `[calm]` Twenty-nine of thirty-four checklist items were ticked.

**Scene 7**: Snail Sprint

- `[calm]` The second game is Snail Sprint.
- `[calm]` A pigeon goes for the leader.
- `[calm]` You tap fast to make your snail crawl.
- `[calm]` Lettuce speeds it up, and salt slows it down.
- `[surprised]` I won first place in every film.

**Scene 8**: Snail Sprint: the play

- `[calm]` Here I play it on the phone, by touch.
- `[surprised]` A ring shows which salt is in reach.
- `[happy]` I tap the pigeon, and it flies away.

**Scene 9**: Snail Sprint: the fix round

- `[unsure]` The first build had two faults.
- `[unsure]` Salt was drawn on top of the lettuce.
- `[unsure]` And you could not see which salt was in reach.
- `[unsure]` Only six of one hundred and fourteen taps brushed it off.
- `[happy]` After the fix, salt and lettuce are drawn to look different.
- `[surprised]` The ring appeared, and Haiku added tests that failed on the old code.
- `[unsure]` One thing was not fixed.
- `[unsure]` A fast tapper finishes the race in forty-four seconds.
- `[unsure]` The request asked for at least one minute.

**Scene 10**: Snail Sprint in numbers

- `[calm]` Snail Sprint, in numbers. The plan took a little over three minutes.
- `[calm]` The build took fifteen minutes.
- `[calm]` The fix took under four minutes.
- `[happy]` All twenty-eight unit tests passed.
- `[surprised]` Twenty-six of twenty-seven checklist items were ticked.

**Scene 11**: Tether Tug

- `[calm]` The third game is the hardest one.
- `[calm]` Tether Tug is a 3D space game, written with no game library.
- `[calm]` You fly a tug and throw a tether to catch crates.
- `[calm]` You tow each crate to a turning space station.
- `[surprised]` The planet, the station and the tug are drawn in real 3D.

**Scene 12**: Tether Tug: the play

- `[calm]` Here I fly it with the mouse.
- `[unsure]` I throw the tether, and it snaps.
- `[unsure]` The cargo line stays at none for the whole flight.
- `[sad]` Not one crate arrives.

**Scene 13**: Tether Tug: the fix round

- `[unsure]` The films showed three faults.
- `[unsure]` The hull broke after three bumps.
- `[happy]` After the fix, one bump costs much less.
- `[unsure]` On the phone, the tug was eight pixels wide.
- `[surprised]` Now it is about thirty pixels, with arrows to the station.
- `[unsure]` The third fault stayed. No crate can be delivered.

**Scene 14**: Tether Tug in numbers

- `[calm]` Tether Tug, in numbers. The plan took over five minutes, with almost eight hundred lines.
- `[calm]` The build took nineteen minutes.
- `[calm]` The fix took over five minutes.
- `[surprised]` All forty-two browser tests passed.
- `[unsure]` Yet only eighteen of thirty-six checklist items were ticked.

**Scene 15**: Side by side

- `[calm]` Here are the three games side by side.
- `[calm]` Sock Panic took twenty-one minutes in all.
- `[calm]` Snail Sprint took twenty-two minutes.
- `[serious]` Tether Tug took thirty minutes, the longest at every stage.

**Scene 16**: What I learned

- `[happy]` The two small games came out playable after one fix round.
- `[serious]` Passing tests did not mean a working game.
- `[calm]` The faults Haiku missed were the ones you only see by playing.

**Scene 17**: The final score

- `[calm]` Here is the final score.
- `[surprised]` Sock Panic and Snail Sprint both work.
- `[unsure]` Tether Tug still cannot deliver a crate.
- `[warm]` Thank you for watching. Goodbye.

