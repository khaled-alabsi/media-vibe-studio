# What the chalkboard can draw

One picture for each thing, or group of things, the `chalkboard` template writes. A board picture shows the finished
board; a strip shows the board after each step, left to right, as the voice would explain it. The fields each one
uses are in `renderer_web/templates/chalkboard.contract.json`.

The board places every word and sentence itself. A word or a sentence dragged in the studio keeps the drag as its
`move` (across, then down, as fractions of the frame's width and height), and its frame, meaning and arrows go with it.

## Words, pointing and arrows

| Picture | What it shows |
|---|---|
| [words](words.jpg) | words in a box or a circle, each with its small note under it, in their own chalk; a sentence with its underline |
| [pointing](pointing.jpg) | a formula pointed at with a chalk line under it (`mark`), and one word of a sentence ringed (`mark_word`) |
| [arrows](arrows.jpg) | arrows from one word to the next: a chain of cause and effect |
| [matrix_arrows](matrix_arrows.jpg) | a band along a matrix's row and down another's column, then the sum it gives |

## Maths signs

| Picture | What it shows |
|---|---|
| [powers](powers.jpg) | powers of e, a power of a power, an index: `e^{i\pi} + 1 = 0`, `a_{n+1} = a_{n} \cdot q` |
| [fractions](fractions.jpg) | a fraction inside a fraction, roots inside roots, the n-th root, the quadratic formula |
| [calculus](calculus.jpg) | an integral with bounds, a limit, brackets as tall as the fraction they hold, d/dx, partial derivatives |
| [sums](sums.jpg) | a sum and a product with their bounds, a binomial, sin and cos squared, a logarithm |
| [sets](sets.jpg) | sets and logic: ∈, ℝ, ∪, ⊂, ∀, ∃, ⇒, ⇔, ¬ |
| [vectors_signs](vectors_signs.jpg) | an absolute value, vectors with arrows, a norm, a determinant, a function in cases |

## Diagrams from pieces (`plot`)

| Picture | What it shows |
|---|---|
| [points](points.jpg) | 2D axes with ticks, named points, a triangle through them |
| [scatter](scatter.jpg) | a scatter plot with named axes, its three clusters ringed in their own chalk |
| [curve](curve.jpg) | a function's curve with its name, a point on it, a straight line |
| [space](space.jpg) | 3D axes, a point with the lines that show where it stands, the vector to it |
| [free_pieces](free_pieces.jpg) | free drawing step by step: an angle with its name, a circle, a pie slice, a shaded area with a word |

## Ready-made diagrams (`chart`), drawn step by step

| Picture | What it shows, step by step |
|---|---|
| [bar_chart](bar_chart.jpg) | the axes, then one bar a step with its value |
| [histogram](histogram.jpg) | the axes, the bars, the bell curve that fits them |
| [pie_chart](pie_chart.jpg) | the circle, then one slice a step with its share and name |
| [line_chart](line_chart.jpg) | the axes with the day names, the points, the line through them |
| [scatter_clusters](scatter_clusters.jpg) | the axes, one group's points a step, the rings round the groups |
| [regression](regression.jpg) | the points, the best line with its equation, each point's miss |
| [classes](classes.jpg) | the axes, class one, class two, the line between them, one side shaded |
| [number_line](number_line.jpg) | the line with its numbers, a marked point, an interval with a closed and an open end |
| [unit_circle](unit_circle.jpg) | the axes and the circle, the radius at an angle, its cos and sin |
| [venn](venn.jpg) | set A, set B, the shared part shaded and named |
| [network](network.jpg) | the nodes, then one weighted edge a step |
| [triangle](triangle.jpg) | a right triangle, its angles and the right angle's square, its sides' names |
| [normal_curve](normal_curve.jpg) | the axis with μ and σ, the bell, the shaded share, its percentage |
| [vectors](vectors.jpg) | the axes, a, b from a's tip, their sum, the parallelogram |
| [point_3d](point_3d.jpg) | the 3D axes, the point and where it stands, the arrow to it |

The pictures are made by the scripts in `scripts/` beside this file (`showcase.py` the maths signs and diagrams from
pieces, `charts.py` the ready-made diagrams, `abilities.py` the words, pointing, arrows and free drawing), run from
the repository root; each writes its full-size pictures to `temp/chalkboard-gallery/`, and they are saved here as JPEG at a smaller
size.
