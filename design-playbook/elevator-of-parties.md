# Elevator of parties

An elevator of glass and brass climbs an art deco tower at night, and every floor is another party. Two dancers made of small mirrors ride in it and never stop
dancing.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Midnight Elevator | long video and Short |

## Inspiration

- **The song's words:** two strangers press two buttons, a mirror ball hangs above their heads, and every floor is a party.
- **Art deco buildings:** brass, dark wood, cut glass and an arrow that shows the floor.
- **The mirror ball:** the dancers are made of its tiles, so they throw spots of light on the walls. They have no faces and need none.
- **An even disco beat:** the song is never very loud, so the picture lives from the dance and from a new room every few seconds.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws tower, rooms and dancers | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the two dancers alone in grey light,** in six poses from the front and the side. Go on when they read as sculptures that dance, not as shop-window dolls.
2. **Set at least ten dance moves** from key poses, with the weight going from foot to foot on each beat. Check each move as a strip of 12 stills for feet that slide.
3. **Build the car** with its gate, arrow, buttons and cables.
4. **Build the rooms.** Each has a material, a light and a joke of its own, such as a library whose books open on the beat or a kitchen whose copper pans swing.
5. **Build the city outside,** and let each chorus lie higher: over the roofs, through the clouds, among the stars.
6. **Build three great moments** and the calm bridge on the roof.
7. **Order the views by their distance,** so that no two in a row are alike.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | a dance step |
| First beat of a bar | the car rises one floor and settles with a soft bounce |
| Chorus | the car glides without a stop |
| Low to high sounds | rays of glass under the dancers' feet, columns of light on the floors, the windows of the tower |
| Three loudest parts | the tower ties itself into a knot, the mirror ball grows as large as a stadium, the tower opens like a fan |
| Calm bridge | the car stands on the roof, and the two dance slowly under the stars |

## Values that worked

- **One strong light and one against it,** with another pair of colours for each floor. The shaft is never nearly black.
- **One guest in a view at most,** such as a floating tray or a paper plane.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/elevator.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/elevator-*.js` (dancers, car, rooms, city, light, events)

## Ideas for the next video in it

- Rooms that belong to the song's own story, one for each verse.
