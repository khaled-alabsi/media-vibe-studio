# Silk that leans with the sound

Long lengths of silk hang from a high ceiling and lean in the wind like flags. Each one leans as far as its own sound is loud,
and the sun shines through it. A dancer can turn into silk threads that the same wind carries off.

## Which program makes it

Shaders run by three.js do all of it, in `song_visualizer/scenes/silkhall.js` and
`song_visualizer/kit/dancing-dancer.js` of `mvs-sp`. No cloth is simulated: every point is worked out from the time and the
sound alone, so each frame can be drawn by itself.

## How it is made

1. **Make one length out of a fine grid,** 26 by 70 fields, and draw it 20 times at once.
2. **Bend it like a flag.** The upper edge stays where it is, and a point leans the more, the further down it is. As it leans,
   it also rises a little, or the cloth would seem to get longer.
3. **Run waves down it,** a slow large one and a fast small one, and make both stronger with the sound.
4. **Give each length folds of its own.** Their number differs, they wander, and they open on the way down. With the same folds
   everywhere the lengths look like corrugated metal.
5. **Let the edges flutter** apart from the middle, and turn up a corner of the hem.
6. **Light it from three sides:** the sun on its front, the sun through it from behind, and a soft shine along the folds. The
   light from behind gets stronger with the sound.
7. **Draw it once more upside down** below the floor, and lay the floor over it half see-through. That is its reflection.
8. **For the threads,** draw thin upright lines on the filmed dancer that bend with her folds, and level ones that begin at her
   edge and run off with the wind.

## The code

How far a point leans. `down` is 0 at the ceiling and 1 at the hem, `level` how loud the sound is:

```glsl
float lean = min(1.25, level) * 0.78 * (0.85 + 0.3 * own);
float away = tall * lean * pow(down, 2.3) / 2.3, lifted = tall * lean * lean * pow(down, 3.6) / 7.2;
```

## What to look out for

- **Wind towards the camera** is hardly seen. Let it blow from the side.
- **Lengths that touch each other** read as a closed curtain. Leave gaps and use several rows.
- **Loose threads that end in a straight line** show the edge of the clip. Fade them out before it.
