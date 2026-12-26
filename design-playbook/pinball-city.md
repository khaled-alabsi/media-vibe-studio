# Pinball city

A city at midnight is one endless pinball table, and a dented red sports car is its ball. Round diners kick it away, drawbridges hit it back up the hill, and all traffic
lights are red when the chorus tells it to run.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Run the Red Light | long video and Short |

## Inspiration

- **The words of the song:** "Heart on the wheel, no finish line" and "Run, run, run the red light" give the car and its traffic lights.
- **A pinball machine:** every part of the table becomes a real building of a city, built at full size.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the car, the city and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the car alone in grey light,** from all sides and in a hard corner. Go on when it looks like a real old car of metal, in a shape of your own and without a badge.
2. **Turn each part of the table into a building.** Bumpers are round diners, slingshots are bridges with rubber bands, flippers are drawbridges, and targets are billboards
   that fall.
3. **Let the car obey its weight.** It leans, jumps and lands on its springs, and never glides.
4. **Give each part of the song its own quarter** with its own light.
5. **Build three great moments** and place them in the three best loud parts.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Strong beats | the car is hit, bounces or lands |
| Low to high sounds | lamps set in the road and the windows of the towers |
| Chorus | every traffic light is red |
| Loud parts | hundreds of vehicles pour down the table, the table is lifted and the car drives up its wall, or a spring shoots the car above the towers |

## Values that worked

- **Colours:** cherry red against a deep blue night, warm yellow windows, and wet streets that mirror it all.
- **The eye:** low behind the car, from a bumper as the car flies at it, and from so high that one sees the whole table.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/pinball.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/pinball-*.js` (car, buildings, machines, course, world, events, guests)

## Ideas for the next video in it

- Another game at the size of a city, such as a train set or a board game.
