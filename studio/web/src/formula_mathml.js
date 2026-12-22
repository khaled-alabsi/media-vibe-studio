// A formula's LaTeX read into the browser's own maths markup (MathML), so the page can show the formula drawn beside
// its box while the person types it, with no maths library. Only the LaTeX the board draws is read: fractions, roots,
// powers and indices, matrices, brackets, Greek letters and signs, words in \text. A piece the reader does not know is
// shown as its own letters, never dropped.

const SYMBOLS = {
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ε", theta: "θ", lambda: "λ", mu: "μ", pi: "π", sigma: "σ",
  phi: "φ", omega: "ω", Delta: "Δ", Sigma: "Σ", Omega: "Ω", cdot: "·", times: "×", div: "÷", pm: "±", leq: "≤",
  geq: "≥", neq: "≠", approx: "≈", infty: "∞", to: "→", rightarrow: "→", sum: "∑", int: "∫", prod: "∏", circ: "°",
  cdots: "⋯", ldots: "…", le: "≤", ge: "≥", ne: "≠", in: "∈", partial: "∂", nabla: "∇",
};
const NAMED_WORDS = new Set(["lim", "sin", "cos", "tan", "log", "ln", "exp", "max", "min"]);
const SPACES = new Set([",", ";", "!", " ", "quad", "qquad"]);
const WORD_COMMANDS = new Set(["text", "mathrm", "mathbf", "operatorname"]);
const MATRIX_BRACKETS = {pmatrix: ["(", ")"], bmatrix: ["[", "]"], vmatrix: ["|", "|"], matrix: ["", ""]};
const LETTER = /[A-Za-z]/;
const DIGIT = /[0-9.]/;

const leaf = (tag, text) => ({tag, text});
const row = (children) => (children.length === 1 ? children[0] : {tag: "mrow", children});

// Give me the formula `latex` as a tree of MathML elements: each node is {tag, text} or {tag, children}; the whole is
// one `math` node. An empty formula gives a `math` node with no children.
// Give me the formula with every slash between two whole numbers written as a fraction (`1/2` as `\frac{1}{2}`), as the
// board draws it; a slash between letters (`km/h`) stays a slash. The board page holds the same rule.
export function writeSlashFractions(latex) {
  return latex.replace(/(^|[^\w}.])(\d+)\s*\/\s*(\d+)(?![\w{.])/g, "$1\\frac{$2}{$3}");
}

export function readFormulaTree(latex) {
  const source = writeSlashFractions(String(latex || ""));
  let at = 0;

  const readCommandName = () => {           // at a backslash: the command's letters, or the one sign after it
    at += 1;
    if (at >= source.length) {
      return "\\";
    }
    if (!LETTER.test(source[at])) {
      at += 1;
      return source[at - 1];
    }
    const start = at;
    while (at < source.length && LETTER.test(source[at])) {
      at += 1;
    }
    return source.slice(start, at);
  };
  const skipSpace = () => {
    while (at < source.length && source[at] === " ") {
      at += 1;
    }
  };
  const readBraced = () => {                // a `{...}` group's text, or the next one sign when there are no braces
    skipSpace();
    if (source[at] !== "{") {
      at += 1;
      return source[at - 1] ?? "";
    }
    let depth = 0;
    const start = at + 1;
    for (; at < source.length; at += 1) {
      depth += source[at] === "{" ? 1 : source[at] === "}" ? -1 : 0;
      if (depth === 0) {
        at += 1;
        return source.slice(start, at - 1);
      }
    }
    return source.slice(start);             // a group not closed yet, while the person types
  };
  const readArgument = () => row(readFormulaTree(readBraced()).children);

  const readMatrix = (kind) => {
    const end = source.indexOf(`\\end{${kind}}`, at);
    const body = source.slice(at, end < 0 ? source.length : end);
    at = end < 0 ? source.length : end + `\\end{${kind}}`.length;
    const rows = body.split("\\\\").map((line) => line.trim()).filter((line) => line !== "");
    const table = {tag: "mtable", children: rows.map((line) => ({tag: "mtr", children: line.split("&").map((cell) => (
      {tag: "mtd", children: readFormulaTree(cell).children}))}))};
    const [open, close] = MATRIX_BRACKETS[kind] || ["", ""];
    return row([...(open ? [leaf("mo", open)] : []), table, ...(close ? [leaf("mo", close)] : [])]);
  };

  const readAtom = () => {                  // one piece, before its power or index; null for a piece that draws nothing
    if (at >= source.length) {              // the person has typed "x^" and not yet what follows it
      return null;
    }
    const sign = source[at];
    if (sign === "{") {
      return readArgument();
    }
    if (sign === "\\") {
      const name = readCommandName();
      if (SPACES.has(name)) {
        return null;
      }
      if (name === "frac") {
        const top = readArgument();
        return {tag: "mfrac", children: [top, readArgument()]};
      }
      if (name === "sqrt") {
        skipSpace();
        if (source[at] === "[") {
          const close = source.indexOf("]", at);
          const index = row(readFormulaTree(source.slice(at + 1, close < 0 ? source.length : close)).children);
          at = close < 0 ? source.length : close + 1;
          return {tag: "mroot", children: [readArgument(), index]};
        }
        return {tag: "msqrt", children: [readArgument()]};
      }
      if (name === "begin") {
        const kind = readBraced();
        return readMatrix(kind);
      }
      if (name === "left" || name === "right") {
        skipSpace();
        if (at >= source.length) {          // "\left" with its bracket not typed yet
          return null;
        }
        if (source[at] === "\\") {
          const bracket = readCommandName();
          return bracket === "{" || bracket === "}" ? leaf("mo", bracket) : bracket === "|" ? leaf("mo", "‖") : null;
        }
        at += 1;
        return source[at - 1] === "." ? null : leaf("mo", source[at - 1]);
      }
      if (WORD_COMMANDS.has(name)) {
        return leaf("mtext", readBraced());
      }
      if (name === "vec" || name === "overline" || name === "hat") {
        const marks = {vec: "→", overline: "‾", hat: "^"};
        return {tag: "mover", children: [readArgument(), leaf("mo", marks[name])]};
      }
      if (NAMED_WORDS.has(name)) {
        return leaf("mi", name);
      }
      if (name in SYMBOLS) {
        const shown = SYMBOLS[name];
        return /[α-ωΑ-Ω]/.test(shown) ? leaf("mi", shown) : leaf("mo", shown);
      }
      return leaf("mtext", `\\${name}`);    // a piece the reader does not know: its own letters
    }
    at += 1;
    if (DIGIT.test(sign)) {
      let number = sign;
      while (at < source.length && DIGIT.test(source[at])) {
        number += source[at];
        at += 1;
      }
      return leaf("mn", number);
    }
    if (LETTER.test(sign)) {
      return leaf("mi", sign);
    }
    if (sign === " " || sign === "}") {
      return null;
    }
    return leaf("mo", sign === "-" ? "−" : sign === "*" ? "·" : sign);
  };

  const children = [];
  while (at < source.length) {
    // a power or an index with nothing before it stands on an empty base
    let base = source[at] === "^" || source[at] === "_" ? leaf("mi", "") : readAtom();
    if (base === null) {
      continue;
    }
    let power = null, index = null;
    for (;;) {
      skipSpace();
      if (source[at] === "^" && power === null) {
        at += 1;
        power = readOne();
      } else if (source[at] === "_" && index === null) {
        at += 1;
        index = readOne();
      } else {
        break;
      }
    }
    if (power && index) {
      base = {tag: "msubsup", children: [base, index, power]};
    } else if (power) {
      base = {tag: "msup", children: [base, power]};
    } else if (index) {
      base = {tag: "msub", children: [base, index]};
    }
    children.push(base);
  }
  return {tag: "math", children};

  function readOne() {                      // the power or index after `^` or `_`: a group, a command or one sign
    skipSpace();
    if (source[at] === "{") {
      return readArgument();
    }
    return readAtom() || leaf("mi", "");
  }
}
