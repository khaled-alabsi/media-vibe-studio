# Sleeping animal in a night loop

A small animal or toy sleeps in a wide dark night for five hours. It breathes, stars twinkle over it, clouds drift below it, and after one minute
the picture is back at its start without anybody noticing.

Sleep loop is the style, whose steps are in [its own file](../agent-context/styles/sleep-loop.md).

## Videos in this design

| Video | What sleeps where |
| --- | --- |
| Warm White Noise | a woollen bear on the crescent of the moon, over a sea of clouds |

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the picture, 2720 x 1536 | MiniMax H3-Image Community License |
| `scripts/song-videos/picture_loop_page.html`, code of our own | lays the slow life over the picture | in this repository |
| `scripts/song-making/make_sleep_sounds.py`, code of our own | makes the noise and calms the songs | in this repository |
| `scripts/song-videos/draw_sleep_thumbnail.py`, code of our own | takes the thumbnail from the loop and lights it up | in this repository |

## Steps

1. **Choose a picture with a large calm part.** The sleeper takes a quarter of it, the night takes the rest.
2. **Darken it** to about 80 percent, so a bedroom stays dark.
3. **Let the sleeper breathe** by a soft swelling of its body, 14 times a minute. Its face stays still.
4. **Let the stars twinkle:** what is small and brighter than the dark sky round it gets lighter and darker at its own pace.
5. **Send one thing through the sky:** a star with a faint tail, or a ragged cloud in the sky's own blue. It comes after 6 seconds, needs 48 for its way
   and fades out before the minute ends. What is brighter than the night sky, such as a moon or a balloon, stands in front of it.
6. **Let the clouds drift** as two copies half a turn apart. Each one is unseen in the moment it jumps back.
7. **Let each lamp glow and fade** at a pace of its own.
8. **Move the eye** on a small circle, 3 thousandths of the picture wide.
9. **Encode the minute with one key picture** and join it to itself for five hours without encoding it again.
10. **Take the thumbnail from the loop,** lit up until its brightest hundredth is nearly white, at most 1.7 times.

## Faults it had

| What one saw | Why | What helped |
| --- | --- | --- |
| Blocks at the edge of the moon | the twinkling of the stars took its bright edge for a star | stars twinkle only where the picture round them is dark |
| A thin dark line across the whole picture | the graphics card read a tiny copy of the picture at the edge of the drifting part | the picture is read at a fixed sharpness, and the check names every picture with a line |
| The clouds showed double edges | they drifted too far in one turn | a way of 2 hundredths of the picture, three turns a minute |
| The travelling cloud was a grey patch | an even, round shape in one grey | an edge torn by noise, and the sky's own colour made lighter |
| The dark sky jumped a little every two seconds | the video had a key picture every two seconds and few bits between them | one key picture a minute, more bits for dark parts |
