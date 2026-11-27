// The chalkboard writes a formula in a part of LaTeX. This holds the pieces the page offers to insert into a formula, and
// reads the matrices a formula holds, so an arrow or the laser dot can name a row, a column or one entry of one.

export const MAX_FORMULA_CHARS = 90;   // the contract's `math` limit

// What the page offers to insert, each with the name shown on its button and the text it adds.
export const FORMULA_PIECE_LIST = [
  {label: "Fraction", text: "\\frac{a}{b}"},
  {label: "Power", text: "x^{2}"},
  {label: "Index", text: "a_{1}"},
  {label: "Square root", text: "\\sqrt{x}"},
  {label: "Matrix 2 x 2", text: "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"},
  {label: "Matrix 3 x 3", text: "\\begin{pmatrix} 1 & 2 & 3 \\\\ 4 & 5 & 6 \\\\ 7 & 8 & 9 \\end{pmatrix}"},
  {label: "Sum", text: "\\sum_{i=1}^{n} i"},
  {label: "Integral", text: "\\int_{0}^{1} x \\, dx"},
  {label: "Limit", text: "\\lim_{x \\to 0}"},
  {label: "Plus or minus", text: "\\pm"},
  {label: "Times", text: "\\times"},
  {label: "Less or equal", text: "\\le"},
  {label: "Greater or equal", text: "\\ge"},
  {label: "Not equal", text: "\\neq"},
  {label: "Infinity", text: "\\infty"},
  {label: "Pi", text: "\\pi"},
  {label: "Theta", text: "\\theta"},
  {label: "Alpha", text: "\\alpha"},
  {label: "Vector", text: "\\vec{v}"},
];

const MATRIX_PATTERN = /\\begin\{(?:p|b|v)matrix\}([\s\S]*?)\\end\{(?:p|b|v)matrix\}/g;

// Give me each matrix a formula holds, in the order it is written, as {rowCount, columnCount}.
export function findMatrices(formula) {
  const matrixList = [];
  for (const match of String(formula || "").matchAll(MATRIX_PATTERN)) {
    const rowList = match[1].split("\\\\").map((row) => row.trim()).filter((row) => row !== "");
    const columnCount = Math.max(0, ...rowList.map((row) => row.split("&").length));
    matrixList.push({rowCount: rowList.length, columnCount});
  }
  return matrixList;
}

// Give me the places an arrow's end or the laser dot can name in a formula's matrices, as the board reads them:
// `row 1`, `column 2`, `entry 1 2` (row, then column), and `matrix 2 row 1` when the formula holds several matrices.
export function listMatrixPlaces(formula) {
  const matrixList = findMatrices(formula);
  const placeList = [];
  matrixList.forEach(({rowCount, columnCount}, matrixIndex) => {
    const prefix = matrixList.length > 1 ? `matrix ${matrixIndex + 1} ` : "";
    for (let row = 1; row <= rowCount; row += 1) {
      placeList.push(`${prefix}row ${row}`);
    }
    for (let column = 1; column <= columnCount; column += 1) {
      placeList.push(`${prefix}column ${column}`);
    }
    for (let row = 1; row <= rowCount; row += 1) {
      for (let column = 1; column <= columnCount; column += 1) {
        placeList.push(`${prefix}entry ${row} ${column}`);
      }
    }
  });
  return placeList;
}
