# Clothes rail

Garments come onto a brass rail in a sunlit room, swing and turn to the viewer, and what somebody gives up slides away.

## Videos in this design

| Video | Kind |
| --- | --- |
| Anna May Wong: homesick for it | Quotation Short |

## Inspiration

- **The coats:** as a schoolgirl she put on coat after coat against a boy's pins, until she wore six.
- **The gown:** in Peking she had a gown made from an old cloth that nobody wore, and later gave up all her American clothes.

## What it needs

| Tool | What it does here |
| --- | --- |
| `transcript_quote` | the opening: the portrait fills the screen, and each word comes in as it is spoken |
| `wardrobe_rail` | garments that come, get pins, are looked at closely and are taken away |
| `wardrobe_quote` | the portrait on a hanger with the words woven into a silk label, only for a quotation that speaks of clothes |
| `footage_mix`, `spotlight_photo` | full screen photos and films between the scenes at the rail |
| `depth_photo` | the last photo, whose person comes forward before the closing question |

The garments, the rail and the room are drawn in 3D, with cloth, plaster and wood photographed for Poly Haven (CC0) and the font Libre Caslon (Open Font License).

## Steps

1. **Find two moments with clothes in the person's life:** one in which others decide, and one in which the person does. Without both, take another design.
2. **Let the cloth fall.** `scripts/wardrobe/drape_clothes.mjs` cuts each garment, hangs it on a hanger and lets it fall, then smooths its creases. Its shape is kept in `assets/wardrobe/`.
3. **Give each garment its weave, its collar, its buttons and its edges** in `renderer_web/kit/wardrobe_pieces.mjs`.
4. **Plan the rail by its garments,** left to right in the order they come.
5. **Use the rail for two scenes,** and tell everything between them with full screen photos.
6. **Look at every garment at full size** beside a photo of a real one: its collar, its sleeves and its hem.

## How it follows the voice

Each word of the opening comes in when it is heard. A garment comes in about one second, at the word that names it, and the one that came last faces the viewer.

## Values that worked

- **A pale green wall** lets white collars, a cream gown and a white print stand out.
- **One third of a second** between garments that come together.
- **A second of rest** after the last garment, so the viewer can count.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| A portrait on a clothes hanger opened the video under words on homesickness, and nobody understood why | The portrait fills the screen, and the first garment comes at the words that tell of it |
| Six coats on one hook cut through each other | They hang side by side on the rail |
| Ragged collars | The collar lies on the mean of the cloth under it |
| Pins stuck through the next coat | A garment that turns aside has its pins pressed in |
| The white print was lost on a white wall | The wall is green, and the photo reaches the edge of its paper |

## Where its files are

- **The design's rules:** [clothes-rail.md](../agent-context/tastes/quotation/clothes-rail.md)
- **Example:** [its scenes and tools, on the page of the examples of the design](../agent-context/styles/examples/quotation/tastes/clothes-rail/README.md)

## Ideas for the next video in it

- A tailor's workshop, where the garment is seen before it is sewn.
