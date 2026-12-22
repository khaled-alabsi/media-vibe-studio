// A formula's LaTeX read into the browser's maths markup, for the drawn preview beside the formula's box.
// Run: node --test studio/tests/formula_mathml.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFormulaTree, writeSlashFractions} from "../web/src/formula_mathml.js";

// the tree as one short line of markup, to compare by eye
const show = (node) => (node.text !== undefined ? `<${node.tag}>${node.text}</${node.tag}>`
  : `<${node.tag}>${node.children.map(show).join("")}</${node.tag}>`);

test("a formula is shown drawn while it is typed, not only as its LaTeX defect", () => {
  // Defect: a formula's box showed only its LaTeX ("\frac{1}{2}"); what the board would draw was seen only on the board,
  // at the animation that writes it. Fix: the box has a drawn preview under it, read from the LaTeX into MathML.
  assert.equal(show(readFormulaTree("x^2 + 1 = 5")), "<math><msup><mi>x</mi><mn>2</mn></msup><mo>+</mo><mn>1</mn><mo>=</mo><mn>5</mn></math>");
  assert.equal(show(readFormulaTree("\\frac{1}{2}")), "<math><mfrac><mn>1</mn><mn>2</mn></mfrac></math>");
  assert.equal(show(readFormulaTree("\\sqrt{x+1}")), "<math><msqrt><mrow><mi>x</mi><mo>+</mo><mn>1</mn></mrow></msqrt></math>");
  assert.equal(show(readFormulaTree("\\sqrt[3]{8}")), "<math><mroot><mn>8</mn><mn>3</mn></mroot></math>");
  assert.equal(show(readFormulaTree("a_{12}^{2}")), "<math><msubsup><mi>a</mi><mn>12</mn><mn>2</mn></msubsup></math>");
  assert.equal(show(readFormulaTree("\\alpha \\cdot 2")), "<math><mi>α</mi><mo>·</mo><mn>2</mn></math>");
  assert.equal(show(readFormulaTree("\\begin{pmatrix}1 & 2 \\\\ 3 & 4\\end{pmatrix}")),
               "<math><mrow><mo>(</mo><mtable><mtr><mtd><mn>1</mn></mtd><mtd><mn>2</mn></mtd></mtr>"
               + "<mtr><mtd><mn>3</mn></mtd><mtd><mn>4</mn></mtd></mtr></mtable><mo>)</mo></mrow></math>");
  assert.equal(show(readFormulaTree("\\text{Fläche} = a")), "<math><mtext>Fläche</mtext><mo>=</mo><mi>a</mi></math>");
});

test("a typed 1/2 is drawn as a fraction, as the board draws it, and km/h stays a slash defect", () => {
  assert.equal(writeSlashFractions("1/2 + 1/4 = 3/4"), "\\frac{1}{2} + \\frac{1}{4} = \\frac{3}{4}");
  assert.equal(writeSlashFractions("km/h"), "km/h");
  assert.equal(writeSlashFractions("x_{1}/2"), "x_{1}/2", "a slash after a group is left as it is");
  assert.equal(writeSlashFractions("2.5/3"), "2.5/3", "a decimal is left as it is");
  assert.equal(readFormulaTree("1/2").children[0].tag, "mfrac");
});

test("every half-typed step of a formula can be drawn, so typing a power never empties the page defect", () => {
  // Defect: typing "x^" on the way to "x^2" emptied the whole Studio page, and since the half-typed formula was saved, the
  // scene emptied the page again each time it was opened. Fix: at the end of the text the reader gives an empty place
  // instead of a sign with no letter, which the preview could not draw.
  const listBrokenNodes = (node) => (typeof node.text === "string" ? []
    : Array.isArray(node.children) ? node.children.flatMap(listBrokenNodes) : [node]);
  const formulaList = ["A = \\pi r^2", "a_{12}^{2}", "x_1", "\\frac{1}{2}", "\\sqrt[3]{8}", "\\left( x \\right)", "\\vec{v}",
                       "\\begin{pmatrix}1 & 2 \\\\ 3 & 4\\end{pmatrix}", "\\text{km}"];
  for (const formula of formulaList) {
    for (let length = 0; length <= formula.length; length += 1) {
      const typed = formula.slice(0, length);
      assert.deepEqual(listBrokenNodes(readFormulaTree(typed)), [], `"${typed}" holds a piece that cannot be drawn`);
    }
  }
  assert.equal(show(readFormulaTree("x^")), "<math><msup><mi>x</mi><mi></mi></msup></math>", "a power not typed yet");
});

test("a formula half typed or holding an unknown piece still shows what it can", () => {
  assert.equal(show(readFormulaTree("\\frac{1}{")), "<math><mfrac><mn>1</mn><mrow></mrow></mfrac></math>", "a fraction not closed yet");
  assert.equal(show(readFormulaTree("^2")), "<math><msup><mi></mi><mn>2</mn></msup></math>", "a power with nothing before it");
  assert.equal(show(readFormulaTree("\\foo x")), "<math><mtext>\\foo</mtext><mi>x</mi></math>", "an unknown piece keeps its letters");
  assert.equal(show(readFormulaTree("")), "<math></math>");
  assert.equal(show(readFormulaTree("\\left( x \\right)")), "<math><mo>(</mo><mi>x</mi><mo>)</mo></math>");
});
