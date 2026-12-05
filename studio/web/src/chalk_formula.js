// The chalkboard writes a formula in a part of LaTeX. This holds the pieces the page offers to insert into a formula, and
// reads the matrices a formula holds, so an arrow or the laser dot can name a row, a column or one entry of one.

export const MAX_FORMULA_CHARS = 90;   // the contract's `math` limit

// What the page offers to insert: the name a screen reader says, the sign the key shows (what the piece looks like
// drawn), the text it adds, and the letter in it that is selected after the key, so the next typing replaces it.
export const FORMULA_PIECE_LIST = [
  {label: "Fraction", sign: "a⁄b", text: "\\frac{a}{b}", hole: "a"},
  {label: "Power", sign: "x²", text: "x^{2}", hole: "x"},
  {label: "Index", sign: "aₙ", text: "a_{1}", hole: "a"},
  {label: "Square root", sign: "√x", text: "\\sqrt{x}", hole: "x"},
  {label: "Matrix 2 x 2", sign: "(2×2)", text: "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", hole: "1"},
  {label: "Matrix 3 x 3", sign: "(3×3)", text: "\\begin{pmatrix} 1 & 2 & 3 \\\\ 4 & 5 & 6 \\\\ 7 & 8 & 9 \\end{pmatrix}", hole: "1"},
  {label: "Sum", sign: "Σ", text: "\\sum_{i=1}^{n} i", hole: "n"},
  {label: "Integral", sign: "∫", text: "\\int_{0}^{1} x \\, dx", hole: "0"},
  {label: "Limit", sign: "lim", text: "\\lim_{x \\to 0}", hole: "0"},
  {label: "Plus or minus", sign: "±", text: "\\pm "},
  {label: "Times", sign: "×", text: "\\times "},
  {label: "Less or equal", sign: "≤", text: "\\le "},
  {label: "Greater or equal", sign: "≥", text: "\\ge "},
  {label: "Not equal", sign: "≠", text: "\\neq "},
  {label: "Infinity", sign: "∞", text: "\\infty "},
  {label: "Pi", sign: "π", text: "\\pi "},
  {label: "Theta", sign: "θ", text: "\\theta "},
  {label: "Alpha", sign: "α", text: "\\alpha "},
  {label: "Vector", sign: "v⃗", text: "\\vec{v}", hole: "v"},
];

// Give me the formula with `piece` put where the selection `start` to `end` stands, and the selection that follows it:
// the piece's letter to replace (`a` of a fraction), else the place right after the piece.
export function insertFormulaPiece(formula, start, end, piece) {
  const before = String(formula || "").slice(0, start);
  const value = `${before}${piece.text}${String(formula || "").slice(end)}`;
  const braceAt = piece.hole ? piece.text.lastIndexOf(`{${piece.hole}`) : -1;
  const holeAt = piece.hole ? (braceAt >= 0 ? braceAt + 1 : piece.text.indexOf(piece.hole)) : -1;
  const at = holeAt >= 0 ? before.length + holeAt : -1;
  return at >= 0 ? {value, selection: [at, at + piece.hole.length]} : {value, selection: [before.length + piece.text.length, before.length + piece.text.length]};
}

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

// Give me the entries of the formula's matrix number `matrixIndex` (from 0) as rows of texts, every row as long as the
// longest, so the page can show it as a grid of boxes; null when the formula has no such matrix.
export function readMatrixGrid(formula, matrixIndex) {
  const match = [...String(formula || "").matchAll(MATRIX_PATTERN)][matrixIndex];
  if (!match) {
    return null;
  }
  const rowList = match[1].split("\\\\").map((row) => row.trim()).filter((row) => row !== "").map((row) => row.split("&").map((entry) => entry.trim()));
  if (rowList.length === 0) {
    return [[""]];      // a matrix with nothing between its brackets still shows one box to type in
  }
  const columnCount = Math.max(1, ...rowList.map((row) => row.length));
  return rowList.map((row) => [...row, ...Array(columnCount - row.length).fill("")]);
}

// Give me the formula with its matrix number `matrixIndex` written from `grid` (rows of texts), its brackets kept.
export function writeMatrixGrid(formula, matrixIndex, grid) {
  let index = -1;
  return String(formula || "").replace(MATRIX_PATTERN, (whole, body) => {
    index += 1;
    if (index !== matrixIndex) {
      return whole;
    }
    const written = grid.map((row) => row.map((entry) => entry.trim()).join(" & ")).join(" \\\\ ");
    return whole.replace(body, () => ` ${written} `);
  });
}

// Give me the grid with a row or a column added at the end (`"row"`, `"column"`), each new box holding 0, or the last
// row or column taken off (`"-row"`, `"-column"`); a grid keeps at least one row and one column.
export function resizeMatrixGrid(grid, change) {
  const columnCount = grid[0].length;
  if (change === "row") {
    return [...grid, Array(columnCount).fill("0")];
  }
  if (change === "column") {
    return grid.map((row) => [...row, "0"]);
  }
  if (change === "-row") {
    return grid.length > 1 ? grid.slice(0, -1) : grid;
  }
  return columnCount > 1 ? grid.map((row) => row.slice(0, -1)) : grid;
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
