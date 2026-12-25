// Moves the paper of the old book once (`kit/book_paper.mjs`: a page turned, a page torn, about 20 seconds of work) and keeps the points in
// assets/book/, so a page of the book look opens at once. Run it again after a change to `book_paper.mjs`; a test compares the two.
//
// Usage: node renderer_web/make_book_moves.mjs [<folder>]

import {writeFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";

import {packStates, simulateTear, simulateTurn} from "./kit/book_paper.mjs";

const folder = process.argv[2] || path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "assets", "book");
for (const [name, simulate] of [["page-turn", simulateTurn], ["page-tear", simulateTear]]) {
  const packed = packStates(simulate());
  await writeFile(path.join(folder, `${name}.bin`), Buffer.from(packed.buffer));
  console.log(`${name}: ${packed.byteLength} bytes`);
}
