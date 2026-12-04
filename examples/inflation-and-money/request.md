# Video request

Write what you want under any heading below, in your own words, and leave the rest empty: an empty section changes
nothing, and the program decides that part as it always does. Each section goes only to the worker it is named for,
in the order they work, and what you write there comes before that worker's general rules. The hints between `<!--`
and `-->` are for you; no worker reads them.

Pictures you want in the video go in `resources/` beside this file, as PNG, JPG or SVG. Name one in the Director or
the Scene designer section as `resource:<file name>`, such as `resource:logo.png`.

Make the video, from the repository root:

    mvs run --request examples/inflation-and-money --output output/inflation-and-money.mp4

## The video

<!-- What the video is about. Only the idea is needed; the length and the language here are used when the command line does not give them (the language is en, de or tr). -->

Idea: why the same banknote buys less every year, and what that means for money kept in a wallet or a drawer
Audience: adults who never learned what inflation is
Length in seconds: 60
Language: en

## Planner

<!-- The scenes in the order you want them, each with what it must show or teach. Leave it empty and the planner chooses the scenes. -->

Two body scenes, in this order:
1. A basket of the same groceries costs a little more each year, so one banknote buys fewer of them.
2. Money kept in a drawer stays the same number but buys less, while money that earns interest can keep up.

## Scriptwriter

<!-- The tone, words to use or to avoid, and characters who speak besides the narrator (a name, a woman's or a man's voice). -->

Warm and plain, like explaining it to a neighbour. Say "prices rise" and "buys less", never "purchasing power".

## Director

<!-- The look (dark, whiteboard, chalkboard, blueprint or neon), the cast and how each part looks. A picture of yours is named resource:<file name>. -->

Whiteboard look. Use my banknote, `resource:banknote.png`, as the one banknote that stays the same in every scene.

## Scene designer

<!-- Scene by scene, what each picture shows; a heading such as ### Scene 1 per scene helps. A picture of yours is named resource:<file name>, such as resource:logo.png. -->

### Scene 1

The banknote on the left, a basket of groceries on the right. Show the basket full at the start, then with fewer
items at the end, the banknote unchanged.

### Scene 2

`resource:cash-stack.png` beside `resource:empty-wallet.png`: the stack stays the same size while its price tag falls.
Then `resource:gold-coins-stack.png` growing, for money that earns interest.

## Notes

<!-- Anything else. Every worker above reads it. -->

Pictures in `resources/` come from the program's own prop library (banknote: Twemoji, CC BY 4.0; the others CC0).
